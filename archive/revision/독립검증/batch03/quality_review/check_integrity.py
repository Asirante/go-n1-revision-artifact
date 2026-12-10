import pathlib,json,subprocess,hashlib
OUT=pathlib.Path(__file__).resolve().parent
import sys,datetime
BASE=OUT.parent
PACKETS=OUT.parents[2]/'가림패킷'
REPOS=pathlib.Path('/home/researcher/projects/go-n1/repos')
records=[]
for group,ids in [('executor_b',range(49,90)),('executor_a',range(90,130))]:
 if len(sys.argv)>1 and group!=sys.argv[1]:continue
 seen=set()
 for i in ids:
  p=json.loads((PACKETS/f'RV-{i:03}.json').read_text())
  key=p['repository'].replace('/','__')
  if key in seen:continue
  seen.add(key)
  repo=REPOS/key;copy=BASE/group/'copies'/key
  if not copy.exists():continue
  paths=subprocess.check_output(['git','-C',str(repo),'ls-tree','-r','--name-only',p['commit']],text=True).splitlines()
  changed=[];missing=[];hashes=[]
  source_paths=[path for path in paths if path.endswith('.go') and not path.endswith('_test.go') and 'mock' not in pathlib.PurePosixPath(path).name.lower() and not set(pathlib.PurePosixPath(path).parts)&{'test','tests','testdata','eval','dyn','mock','mocks'}]
  payload=''.join(f'{p["commit"]}:{path}\n' for path in source_paths).encode()
  archive=subprocess.check_output(['git','-C',str(repo),'cat-file','--batch'],input=payload)
  offset=0
  for path in source_paths:
   newline=archive.index(b'\n',offset)
   size=int(archive[offset:newline].split()[-1]);offset=newline+1
   raw=archive[offset:offset+size];offset+=size+1
   dest=copy/path
   if not dest.exists():missing.append(path);continue
   actual=dest.read_bytes()
   if actual!=raw:changed.append(path)
   hashes.append({'path':path,'sha256':hashlib.sha256(actual).hexdigest()})
  added=[str(x.relative_to(copy)) for x in copy.rglob('*.go') if str(x.relative_to(copy)) not in paths]
  records.append({'executor':group,'repo':key,'commit':p['commit'],'changed_original_go':changed,'missing_go':missing,'added_go':added,'hashes':hashes})
dest=OUT/(sys.argv[1]+'_final_integrity.json' if len(sys.argv)>1 else 'copy_integrity.json')
dest.write_text(json.dumps(records,indent=2))
print(json.dumps({'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'output':dest.name,'repos':len(records),'checked':sum(len(x['hashes']) for x in records),'changed':[(x['repo'],x['changed_original_go']) for x in records if x['changed_original_go']],'missing':[(x['repo'],x['missing_go']) for x in records if x['missing_go']]},indent=2))


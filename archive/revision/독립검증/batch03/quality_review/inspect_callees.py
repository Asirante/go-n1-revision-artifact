import pathlib,json,re,subprocess
out=pathlib.Path(__file__).resolve().parent
targets=json.loads((out/'independent_source_identity.json').read_text())
repos=pathlib.Path('/home/researcher/projects/go-n1/repos')
skip={'First','Find','Get','Where','Error','Scan','T','String','GetName','Size','ID','SelectContext','QueryRowContext','cb','add','exp','isTrue','parseDate'}
groups={}
for p in targets:
 name=p['identity']['callee'].split('.')[-1]
 if name in skip or not re.fullmatch(r'\w+',name):continue
 groups.setdefault((p['repository'],p['revision']),[]).append((p['packet_id'],name))
records=[]
for (repo,rev),ids in groups.items():
 root=repos/repo.replace('/','__')
 files=subprocess.check_output(['git','-C',str(root),'ls-tree','-r','--name-only',rev],text=True).splitlines()
 files=[f for f in files if f.endswith('.go') and not f.endswith('_test.go') and not set(pathlib.PurePosixPath(f).parts)&{'test','tests','testdata','eval','dyn','mock','mocks'} and 'mock' not in pathlib.PurePosixPath(f).name.lower()]
 data=subprocess.check_output(['git','-C',str(root),'cat-file','--batch'],input=''.join(f'{rev}:{f}\n' for f in files).encode())
 offset=0
 for f in files:
  nl=data.index(b'\n',offset);size=int(data[offset:nl].split()[-1]);offset=nl+1
  lines=data[offset:offset+size].decode().splitlines();offset+=size+1
  for j,line in enumerate(lines):
   for pid,name in ids:
    if not re.match(r'^func (?:\([^)]*\) )?'+re.escape(name)+r'\(',line):continue
    end=next((k for k in range(j+1,len(lines)) if lines[k].startswith('func ')),len(lines))
    records.append({'packet_id':pid,'repository':repo,'file':f,'line':j+1,'name':name,'source':'\n'.join(f'{k+1}: {lines[k]}' for k in range(j,end))})
(out/'independent_callee_extracts.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
print('pinned definitions',len(records),'packets',len({r['packet_id'] for r in records}))

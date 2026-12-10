import pathlib,json,subprocess,tarfile,io,hashlib,datetime
b=pathlib.Path(__file__).resolve().parent;records=[];seen=set()
excluded={'eval','dyn','AGENTS','node_modules','test','tests','testdata','.git'}
for pf in sorted(b.glob('RV-*/packet.json')):
 p=json.loads(pf.read_text());repo=p['repository']
 if repo in seen:continue
 seen.add(repo);dest=b/'copies'/repo.replace('/','__');cmd=['git','-C','/home/researcher/projects/go-n1/repos/'+repo.replace('/','__'),'archive',p['commit']];rr=subprocess.run(cmd,capture_output=True,check=True);hashes=[];changes=[]
 with tarfile.open(fileobj=io.BytesIO(rr.stdout)) as tf:
  members=tf.getmembers();original_names={m.name for m in members}
  for m in members:
   path=pathlib.PurePosixPath(m.name)
   if not m.isfile() or path.suffix!='.go' or path.name.endswith('_test.go') or path.name.startswith('test_') or any(x in excluded for x in path.parts):continue
   expected=hashlib.sha256(tf.extractfile(m).read()).hexdigest();f=dest/m.name;actual=hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None;hashes.append({'path':m.name,'pinned_sha256':expected,'copy_sha256':actual})
   if actual!=expected:changes.append(m.name)
 added=[]
 for f in dest.rglob('*.go'):
  rel=f.relative_to(dest).as_posix()
  if rel in original_names or any(x in excluded for x in pathlib.PurePosixPath(rel).parts):continue
  added.append({'path':rel,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
 records.append({'repository':repo,'commit':p['commit'],'git_archive_command':cmd,'original_production_changes':changes,'added_go':added,'go_source_hashes':hashes});print(repo,'production_files',len(hashes),'changes',changes,'added',len(added),flush=True)
(b/'source_integrity.json').write_text(json.dumps({'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'excluded_prohibited_test_paths':sorted(excluded),'records':records},ensure_ascii=False,indent=2))
assert all(not x['original_production_changes'] for x in records)

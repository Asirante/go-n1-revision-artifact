import pathlib,json,subprocess,tarfile,io,hashlib,datetime
b=pathlib.Path(__file__).resolve().parent;out=[];seen=set()
for pfile in sorted(b.glob('RV-*/packet.json')):
 p=json.loads(pfile.read_text());repo=p['repository'];
 if repo in seen or repo=='writefreely/writefreely':continue
 seen.add(repo);source='/home/researcher/projects/go-n1/repos/'+repo.replace('/','__');dest=b/'copies'/repo.replace('/','__');cmd=['git','-C',source,'archive',p['commit']];rr=subprocess.run(cmd,capture_output=True,check=True);go=[];names=set();changes=[]
 with tarfile.open(fileobj=io.BytesIO(rr.stdout)) as tf:
  for m in tf.getmembers():
   if not m.isfile() or not m.name.endswith('.go') or m.name.endswith('_test.go') or any(x in m.name.split('/') for x in ['eval','dyn','AGENTS','node_modules']):continue
   names.add(m.name);expected=hashlib.sha256(tf.extractfile(m).read()).hexdigest();f=dest/m.name;actual=hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None;go.append({'path':m.name,'pinned_sha256':expected,'copy_sha256':actual})
   if expected!=actual:changes.append(m.name)
 added=[str(f.relative_to(dest)) for f in dest.rglob('*.go') if str(f.relative_to(dest)) not in names]
 out.append({'repository':repo,'commit':p['commit'],'git_archive_command':cmd,'original_production_changes':changes,'added_go':added,'go_source_hashes':go});print(repo,'checked',len(go),'changed',changes,'added',added,flush=True)
(b/'source_integrity.json').write_text(json.dumps({'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'records':out},ensure_ascii=False,indent=2))
for rfile in b.glob('RV-*/result.json'):
 r=json.loads(rfile.read_text());r['evidence_files']+=['../source_integrity.json','../exposure_log.json'];rfile.write_text(json.dumps(r,ensure_ascii=False,indent=2))

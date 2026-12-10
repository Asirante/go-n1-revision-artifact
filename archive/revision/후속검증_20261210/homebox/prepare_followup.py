from pathlib import Path
import json,subprocess,tarfile,io,hashlib,datetime
B=Path(__file__).resolve().parent
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
records=[]
for key,packet in [('sysadminsmedia__homebox','RV-011'),('writefreely__writefreely','RV-012')]:
 p=json.loads((B/packet/'packet.json').read_text());source=Path('/home/researcher/projects/go-n1/repos')/key;dest=B/'copies'/key
 if dest.exists():raise RuntimeError('Refuse existing source copy')
 dest.mkdir(parents=True)
 cmd=['git','-C',str(source),'archive',p['commit']];data=subprocess.check_output(cmd)
 with tarfile.open(fileobj=io.BytesIO(data)) as tf:
  members=[m for m in tf.getmembers() if not m.name.endswith('_test.go') and not any(x in {'test','tests','testdata','eval','dyn','.git','node_modules'} for x in Path(m.name).parts)]
  tf.extractall(dest,members=members,filter='data')
 files=[{'path':q.relative_to(dest).as_posix(),'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in sorted(dest.rglob('*')) if q.is_file() and (q.suffix=='.go' or q.name in {'go.mod','go.sum'})]
 target=dest/p['file'];assert hashlib.sha256(target.read_bytes()).hexdigest()==p['full_source_sha256']
 for pid in (['RV-011','RV-046'] if key.startswith('sysadminsmedia') else ['RV-012']):(B/pid/'target_source.go').write_bytes(target.read_bytes())
 records.append({'repository':p['repository'],'commit':p['commit'],'archive_command':cmd,'files':files,'target_source_matches':True})
dump(B/'source_copy_manifest.json',records)
cache=Path('/home/researcher/go/pkg/mod');module='github.com/mattn/go-sqlite3';version='v1.14.28'
paths=[cache/(module+'@'+version),cache/'cache/download'/module/'@v'/(version+'.zip'),cache/'cache/download'/module/'@v'/(version+'.mod')]
availability={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'network_used':False,'required_module':module,'required_version':version,'entries':[{'path':str(p),'exists':p.exists(),'bytes':p.stat().st_size if p.is_file() else None} for p in paths],'go_version':subprocess.check_output(['/home/researcher/.local/go/bin/go','version'],text=True).strip()}
dump(B/'RV-012/offline_dependency_availability.json',availability)
print(json.dumps({'source_repositories':len(records),'sqlite_required_cache_exists':[p.exists() for p in paths],'go_version':availability['go_version']}))

import pathlib,json,hashlib,subprocess,tarfile,io
b=pathlib.Path(__file__).resolve().parent;unique={};instruction_entries=[]
for pf in sorted(b.glob('RV-*/packet.json')):
 p=json.loads(pf.read_text());repo='/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__');o=pf.parent;cmd=['git','-C',repo,'show',p['commit']+':'+p['file']];data=subprocess.check_output(cmd);h=hashlib.sha256(data).hexdigest();assert h==p['full_source_sha256'];(o/'target_source.go.txt').write_bytes(data);(o/'source_hash.json').write_text(json.dumps({'expected':p['full_source_sha256'],'actual':h,'command':cmd}));unique[p['repository']]=p
 for par in [pathlib.PurePosixPath('.'),*pathlib.PurePosixPath(p['file']).parents]:
  f=str(par/'AGENTS.md');key=(p['repository'],p['commit'],f)
  if any(tuple(x['key'])==key for x in instruction_entries):continue
  rr=subprocess.run(['git','-C',repo,'show',p['commit']+':'+f],capture_output=True)
  if rr.returncode==0:instruction_entries.append({'key':key,'content':rr.stdout.decode()})
(b/'repo_instructions.json').write_text(json.dumps(instruction_entries,ensure_ascii=False,indent=2))
for repo,p in unique.items():
 dest=b/'copies'/repo.replace('/','__');dest.mkdir(parents=True,exist_ok=True);cmd=['git','-C','/home/researcher/projects/go-n1/repos/'+repo.replace('/','__'),'archive',p['commit']];data=subprocess.check_output(cmd)
 with tarfile.open(fileobj=io.BytesIO(data)) as tf:
  ms=[m for m in tf.getmembers() if not m.name.endswith('_test.go') and not any(x in m.name.split('/') for x in ['eval','dyn','AGENTS','node_modules'])];tf.extractall(dest,members=ms,filter='data')
 (b/(repo.replace('/','__')+'_archive.json')).write_text(json.dumps({'command':cmd,'files':len(ms),'excluded':'original *_test.go and eval/dyn/AGENTS/node_modules path components'}));print('archived',repo,flush=True)
print('instructions',[(x['key'][0],x['key'][2]) for x in instruction_entries])

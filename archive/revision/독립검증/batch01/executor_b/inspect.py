import json,pathlib,subprocess,hashlib
base=pathlib.Path('/mnt/d/Portfolio/Projects/Paper Go DB/작성/재심준비_20261209/dashboard/revision')
out=base/'독립검증/batch01/executor_b'
rows=[]
for i in range(7,13):
 p=json.loads((base/'가림패킷'/f'RV-{i:03}.json').read_text(encoding='utf-8-sig'))
 repo='/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__')
 names=subprocess.check_output(['git','-C',repo,'ls-tree','-r','--name-only',p['commit']],text=True).splitlines()
 agents=[n for n in names if n.split('/')[-1]=='AGENTS.md' and (n=='AGENTS.md' or p['file'].startswith(n.rsplit('/',1)[0]+'/'))]
 d=out/p['packet_id'];d.mkdir(exist_ok=True)
 for n in agents:
  data=subprocess.check_output(['git','-C',repo,'show',p['commit']+':'+n]);(d/('AGENTS__'+n.replace('/','__'))).write_bytes(data)
  print(p['packet_id'],n,data.decode())
 data=subprocess.check_output(['git','-C',repo,'show',p['commit']+':'+p['file']]);(d/'target_source.go').write_bytes(data)
 (d/'tree_paths.json').write_text(json.dumps([n for n in names if not n.endswith('_test.go')],indent=2))
 rows.append({'packet_id':p['packet_id'],'repo':repo,'file':p['file'],'sha256':hashlib.sha256(data).hexdigest(),'expected':p['full_source_sha256'],'agents':agents})
 print(p['packet_id'],data.decode())
(out/'source_inventory.json').write_text(json.dumps(rows,indent=2))
(out/'environment_access.log').write_text('Initial default sandbox WSL: E_ACCESSDENIED. Escalated -d Ubuntu: WSL_E_DISTRO_NOT_FOUND. Escalated default WSL: successful; python3 /usr/bin/python3; go version go1.27.1 linux/amd64. Pre-execution access diagnostics, no app execution. Model identity unknown. No prohibited old results accessed.\n')

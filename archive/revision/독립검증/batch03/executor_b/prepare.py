import json,pathlib,subprocess,tarfile,io,hashlib
out=pathlib.Path(__file__).resolve().parent;base=out.parents[2];seen=set();inventory=[]
for i in range(49,90):
 id=f'RV-{i:03}';p=json.loads((base/'가림패킷'/f'{id}.json').read_text(encoding='utf-8-sig'));s=json.loads((base/'가림패킷'/f'{id}_callsite.json').read_text(encoding='utf-8-sig'));d=out/id;d.mkdir(exist_ok=True);(d/'packet.json').write_text(json.dumps(p,ensure_ascii=False,indent=2));(d/'callsite.json').write_text(json.dumps(s,ensure_ascii=False,indent=2));repo='/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__');data=subprocess.check_output(['git','-C',repo,'show',p['commit']+':'+p['file']]);(d/'target_source.go').write_bytes(data);inventory.append({'packet':id,'repo':repo,'commit':p['commit'],'target':p['file'],'hash':hashlib.sha256(data).hexdigest(),'expected':p['full_source_sha256']})
 if p['repository'] in seen:continue
 seen.add(p['repository']);dest=out/'copies'/p['repository'].replace('/','__');dest.mkdir(parents=True,exist_ok=True);archive=subprocess.check_output(['git','-C',repo,'archive',p['commit']]);agents=[]
 with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
  for m in tf:
   path=pathlib.PurePosixPath(m.name)
   if not m.isfile() or m.name.endswith('_test.go') or any(x in ('test','tests','testdata','eval','dyn','.git','.github','docs') for x in path.parts):continue
   target=dest/m.name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(tf.extractfile(m).read())
   if path.name=='AGENTS.md':agents.append(m.name)
 print('COPIED',p['repository'],'AGENTS',agents,flush=True)
(out/'source_inventory.json').write_text(json.dumps(inventory,indent=2));(out/'blinding_log.json').write_text(json.dumps({'model':'unknown','prohibited_exposure':None,'input_scope':'RV049..089 packet/sidecar, specified commits, same protocol; prior own batch01/02 harness experience only; no old labels or study outputs','parent_assignment':'Next contiguous frozen block; not outcome-based selection'},indent=2))


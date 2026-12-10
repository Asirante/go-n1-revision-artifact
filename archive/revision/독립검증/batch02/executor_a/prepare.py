import pathlib,json,subprocess,hashlib
b=pathlib.Path(__file__).resolve().parent;seen=set();logs=[]
for out in sorted(b.glob('RV-*')):
 p=json.loads((out/'packet.json').read_text());repo='/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__')
 args=['git','-C',repo,'show',p['commit']+':'+p['file']];r=subprocess.run(args,capture_output=True);logs.append({'command':args,'exit':r.returncode});(out/'target_source.go.txt').write_bytes(r.stdout);digest=hashlib.sha256(r.stdout).hexdigest();(out/'source_hash.json').write_text(json.dumps({'expected':p['full_source_sha256'],'actual':digest}));print(p['packet_id'],digest==p['full_source_sha256'])
 if repo in seen:continue
 seen.add(repo);ls=subprocess.run(['git','-C',repo,'ls-tree','-r','--name-only',p['commit']],capture_output=True,text=True).stdout.splitlines()
 for f in ls:
  if pathlib.PurePosixPath(f).name=='AGENTS.md':
   rr=subprocess.run(['git','-C',repo,'show',p['commit']+':'+f],capture_output=True);(out/('instructions_'+f.replace('/','_'))).write_bytes(rr.stdout);print('INSTRUCTIONS',p['repository'],f,rr.stdout.decode(errors='replace'))
(b/'source_reads.json').write_text(json.dumps(logs,indent=2))

import pathlib,json,subprocess,hashlib,datetime
base=pathlib.Path(__file__).resolve().parent
packets=base.parents[2]/'가림패킷'
log=[]
for i in range(1,7):
 p=json.loads((packets/f'RV-{i:03}.json').read_text()); out=base/p['packet_id']; out.mkdir(exist_ok=True)
 repo='/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__')
 def run(args):
  r=subprocess.run(args,capture_output=True); log.append({'command':args,'exit':r.returncode,'stdout':r.stdout.decode(errors='replace'),'stderr':r.stderr.decode(errors='replace')}); return r.stdout
 tree=run(['git','-C',repo,'ls-tree','-r','--name-only',p['commit']]).decode().splitlines()
 agents=[x for x in tree if pathlib.PurePosixPath(x).name=='AGENTS.md']
 for a in agents:
  txt=run(['git','-C',repo,'show',p['commit']+':'+a]); (out/('instructions_'+a.replace('/','_'))).write_bytes(txt)
 source=run(['git','-C',repo,'show',p['commit']+':'+p['file']]); (out/'target_source.go.txt').write_bytes(source)
 (out/'source_metadata.json').write_text(json.dumps({'packet':p,'actual_sha256':hashlib.sha256(source).hexdigest(),'agents':agents},ensure_ascii=False,indent=2))
 plan={'packet_id':p['packet_id'],'phase':'pre-execution','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'call_identity':p['file']+':'+str(p['call_line']),'input_plan':'Inspect pinned implementation and normal input origin, then construct N=1,5,20 inputs only where operationally permitted. Execute each twice in independent processes.','branch_plan':'Reach the specified callee at its original call site; distinguish other calls on same line if applicable. Record fixed-source bounds or branch failures explicitly.','instrumentation':'Add tests and runtime tracing only to archived workspace copies. Record target reach, iteration count, SQL with arguments and call stack; exclude setup/cleanup from observation window. Real database driver where SQL is reachable.','observations':['I(N)','target C(N)','SQL q(N)','distinct arguments d(N)','branch reach','errors','cross-iteration state dependency'],'retry_policy':'At most one justified environment/harness repair after an execution failure.','model_identity':'unknown','exposure':'No prohibited old result or label seen. Initial protocol read had encoding corruption; reread UTF-8.'}
 (out/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2))
 print(p['packet_id'], 'sha_match',hashlib.sha256(source).hexdigest()==p['full_source_sha256'],'AGENTS',agents)
(base/'initial_commands.json').write_text(json.dumps(log,indent=2))

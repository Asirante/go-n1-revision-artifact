import subprocess,pathlib,json,os,signal,datetime
b=pathlib.Path(__file__).resolve().parent
rows=[]
for l in subprocess.check_output(['ps','-eo','pid=,ppid=,args='],text=True).splitlines():
 s=l.strip().split(None,2)
 if len(s)==3:rows.append((int(s[0]),int(s[1]),s[2]))
roots=[pid for pid,ppid,args in rows if args=='python3 '+str(b/'run_job.py')+' cloudreve'];target=set(roots)
while True:
 more={pid for pid,ppid,args in rows if ppid in target}-target
 if not more:break
 target|=more
record={'reason':'Parent control-overlap instruction: hold113/117. Existing shared harness/build evidence auxiliary only; no054 inference. Stop own shared runner immediately.','time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'roots':roots,'terminated_processes':[{'pid':p,'ppid':pp,'args':a} for p,pp,a in rows if p in target]}
for i in [113,117]:(b/f'RV-{i:03d}/control_hold.json').write_text(json.dumps(record,indent=2))
for pid in sorted(target,reverse=True):
 try:os.kill(pid,signal.SIGTERM)
 except ProcessLookupError:pass
print('terminated',len(target),'own processes')

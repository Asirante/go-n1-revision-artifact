import subprocess,pathlib,json,os,signal
b=pathlib.Path(__file__).resolve().parent
ps=subprocess.check_output(['ps','-eo','pid=,ppid=,args='],text=True);rows=[]
for l in ps.splitlines():
 s=l.strip().split(None,2)
 if len(s)==3:rows.append((int(s[0]),int(s[1]),s[2]))
roots=[pid for pid,ppid,args in rows if 'python3 '+str(b/'run_job.py')+' wakapi'==args]
target=set(roots)
while True:
 more={pid for pid,ppid,args in rows if ppid in target}-target
 if not more:break
 target|=more
record={'reason':'Source-only pre-execution review found RV118 exact66 branch requires historical heartbeat and newer summary; current increasing-time fixture misses designated call. Stop current shared build before app observations to amend118.090 fixture unchanged.','roots':roots,'terminated_processes':[{'pid':p,'ppid':pp,'args':a} for p,pp,a in rows if p in target]};(b/'RV-118/preexecution_interruption.json').write_text(json.dumps(record,indent=2))
for pid in sorted(target,reverse=True):
 try:os.kill(pid,signal.SIGTERM)
 except ProcessLookupError:pass
print('terminated',len(target),'scoped processes')

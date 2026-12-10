import pathlib,subprocess,os,json
b=pathlib.Path(__file__).resolve().parent
logs=[]
for pkt,test in [('RV-001','TestRV001'),('RV-005','TestRV005')]:
 for n in [1,5,20]:
  for rep in [1,2]:
   out=b/pkt; args=[str(b/'semaphore.test'),'-test.run=^'+test+'$','-test.v','-test.count=1','-test.coverprofile='+str(out/f'n{n}_r{rep}.cover')]
   r=subprocess.run(args,env=os.environ|{'RV_N':str(n)},cwd=b/'copies/semaphoreui__semaphore',capture_output=True,text=True)
   (out/f'n{n}_r{rep}.log').write_text(r.stdout+r.stderr);logs.append({'packet':pkt,'n':n,'rep':rep,'command':args,'exit':r.returncode});print(pkt,n,rep,r.returncode,flush=True)
   if r.returncode:print((r.stdout+r.stderr)[-2000:]);break
  if r.returncode:break
(b/'semaphore_runs.json').write_text(json.dumps(logs,indent=2))

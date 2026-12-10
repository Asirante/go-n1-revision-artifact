import pathlib,subprocess,sys
B=pathlib.Path(__file__).resolve().parent
for i,pkg in [(57,'./db/sql'),(75,'./services/project')]:
 d=B/f'RV-{i:03}'
 with (d/'orchestration.log').open('w') as f:r=subprocess.run([sys.executable,str(B/'run_harness.py'),'semaphoreui__semaphore',pkg,f'TestBlindRV{i:03}',d.name],stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)

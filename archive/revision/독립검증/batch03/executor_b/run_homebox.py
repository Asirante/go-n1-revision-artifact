import pathlib,subprocess,sys
B=pathlib.Path(__file__).resolve().parent
for i,pkg in [(58,'./internal/core/services'),(61,'./internal/data/repo')]:
 d=B/f'RV-{i:03}'
 with (d/'orchestration.log').open('w') as f:r=subprocess.run([sys.executable,str(B/'run_harness.py'),'sysadminsmedia__homebox/backend',pkg,f'TestBlindRV{i:03}',d.name],stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)

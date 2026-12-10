import pathlib,subprocess,sys
B=pathlib.Path(__file__).resolve().parent
for i in (55,59,83,89):
 d=B/f'RV-{i:03}'
 with (d/'orchestration.log').open('w') as f:r=subprocess.run([sys.executable,str(B/'run_harness.py'),'casdoor__casdoor','./object',f'TestBlindRV{i:03}',d.name],stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)

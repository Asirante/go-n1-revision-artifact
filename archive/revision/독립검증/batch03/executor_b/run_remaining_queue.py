import pathlib,subprocess,sys,time,json
B=pathlib.Path(__file__).resolve().parent;d=B/'RV-080'
while True:
 logs=list(d.glob('n*_r*.command.json'))
 failed=any(json.loads(x.read_text())['exit']!=0 for x in logs)
 log=(d/'orchestration.log').read_text() if (d/'orchestration.log').exists() else ''
 if failed or 'build 1' in log or (d/'n20_r2.command.json').exists():break
 time.sleep(5)
for i,key,pkg in [(78,'cloudreve__Cloudreve','./application/migrator'),(63,'zhenorzz__goploy','./cmd/server/task/deploy'),(67,'apache__answer','./internal/controller'),(73,'ArtalkJS__Artalk','./server/handler')]:
 d=B/f'RV-{i:03}';cmd=[sys.executable,str(B/'run_harness.py'),key,pkg,f'TestBlindRV{i:03}',d.name]
 with (d/'orchestration.log').open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)

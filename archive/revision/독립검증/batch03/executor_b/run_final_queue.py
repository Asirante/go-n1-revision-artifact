import pathlib,subprocess,sys
B=pathlib.Path(__file__).resolve().parent
for i,key,pkg in [(82,'muety__wakapi','./services'),(80,'cloudreve__Cloudreve','./pkg/filemanager/driver/onedrive'),(66,None,None),(64,'cloudreve__Cloudreve','./pkg/filemanager/fs/dbfs'),(69,'cloudreve__Cloudreve','./pkg/filemanager/fs/dbfs')]:
 d=B/f'RV-{i:03}'
 if i==66:
  with (d/'repair_orchestration.log').open('w') as f:r=subprocess.run([sys.executable,str(B/'repair_run66.py')],stdout=f,stderr=subprocess.STDOUT)
 else:
  cmd=[sys.executable,str(B/'run_harness.py'),key,pkg,f'TestBlindRV{i:03}',d.name]
  with (d/'orchestration.log').open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)
 if i==64 and r.returncode:break

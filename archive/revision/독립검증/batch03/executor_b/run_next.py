import pathlib,subprocess,sys
B=pathlib.Path(__file__).resolve().parent
for i,key,pkg in [(65,'flipped-aurora__gin-vue-admin/server','./service/system'),(81,'usememos__memos','./store/db/postgres')]:
 d=B/f'RV-{i:03}'
 with (d/'orchestration.log').open('w') as f:r=subprocess.run([sys.executable,str(B/'run_harness.py'),key,pkg,f'TestBlindRV{i:03}',d.name],stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)

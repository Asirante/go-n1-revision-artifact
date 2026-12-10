import pathlib,subprocess,sys
B=pathlib.Path(__file__).resolve().parent
for i,key,pkg in [(68,'flipped-aurora__gin-vue-admin/server','./utils/ast'),(74,'flipped-aurora__gin-vue-admin/server','./plugin/plugin-tool/utils'),(77,'miniflux__v2','./internal/reader/rss'),(84,'apache__answer','./internal/schema')]:
 d=B/f'RV-{i:03}'
 with (d/'orchestration.log').open('w') as f:r=subprocess.run([sys.executable,str(B/'run_harness.py'),key,pkg,f'TestBlindRV{i:03}',d.name],stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)

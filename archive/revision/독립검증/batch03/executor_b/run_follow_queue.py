import pathlib,subprocess,sys,time,json
B=pathlib.Path(__file__).resolve().parent
d=B/'RV-078'
while True:
 logs=list(d.glob('n*_r*.command.json'))
 failed=any(json.loads(x.read_text())['exit']!=0 for x in logs)
 bc=d/'build_command.json'
 buildfailed=bc.exists() and json.loads(bc.read_text()).get('exit',0)!=0
 if failed or buildfailed or (d/'n20_r2.command.json').exists():break
 time.sleep(5)
jobs=[(70,'writefreely__writefreely','.',None),(79,'writefreely__writefreely','.',None),(88,'apache__answer','./internal/migrations',None),(82,'muety__wakapi','./services',None),(87,'zhenorzz__goploy','./cmd/server/task',None)]
for i,key,pkg,cover in jobs:
 d=B/f'RV-{i:03}';cmd=[sys.executable,str(B/'run_harness.py'),key,pkg,f'TestBlindRV{i:03}',d.name]
 if cover:cmd.append(cover)
 with (d/'orchestration.log').open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)

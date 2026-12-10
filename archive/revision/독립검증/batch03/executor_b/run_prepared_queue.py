import pathlib,subprocess,sys,time,json
B=pathlib.Path(__file__).resolve().parent
# Wait only for the already-running Homebox runner, without restarting it.
while True:
 logs=list((B/'RV-061').glob('n*_r*.command.json'))
 failed=any(json.loads(x.read_text())['exit']!=0 for x in logs)
 if failed or (B/'RV-061/n20_r2.command.json').exists():break
 if (B/'RV-061/orchestration.log').exists() and 'build 1' in (B/'RV-061/orchestration.log').read_text():break
 time.sleep(5)
jobs=[(58,'sysadminsmedia__homebox/backend','./internal/core/services',None),(57,'semaphoreui__semaphore','./db/sql',None),(75,'semaphoreui__semaphore','./services/project',None),(65,'flipped-aurora__gin-vue-admin/server','./service/system',None),(81,'usememos__memos','./store/db/postgres',None),(60,'mlogclub__bbs-go','./internal/services','bbs-go/internal/services,bbs-go/internal/services/eventhandler'),(62,'gotify__server','./router','github.com/gotify/server/v3/api,github.com/gotify/server/v3/plugin,github.com/gotify/server/v3/api/stream,github.com/gotify/server/v3/ui,github.com/gotify/server/v3/router'),(72,'cloudreve__Cloudreve','./application/migrator',None),(78,'cloudreve__Cloudreve','./application/migrator',None)]
for i,key,pkg,cover in jobs:
 d=B/f'RV-{i:03}';cmd=[sys.executable,str(B/'run_harness.py'),key,pkg,f'TestBlindRV{i:03}',d.name]
 if cover:cmd.append(cover)
 with (d/'orchestration.log').open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 print(d.name,r.returncode,flush=True)

import pathlib,subprocess,concurrent.futures,json,os
out=pathlib.Path(__file__).resolve().parent
jobs=[('cloudreve__Cloudreve','./application/migrator',['RV-013']),('usememos__memos','./server/api/v1',['RV-014','RV-026']),('sysadminsmedia__homebox/backend','./internal/data/repo',['RV-015']),('apache__answer','./internal/service/activity',['RV-018','RV-028']),('AlistGo__alist','./drivers/139',['RV-019']),('semaphoreui__semaphore','./services/project',['RV-020']),('cloudreve__Cloudreve','./pkg/filemanager/manager',['RV-022']),('cloudreve__Cloudreve','./pkg/filemanager/driver/obs',['RV-024'])]
env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(out/'gocache'),GOTMPDIR=str(out/'gotmp'),TMPDIR=str(out/'tmp'))
for k in ('GOCACHE','GOTMPDIR','TMPDIR'):pathlib.Path(env[k]).mkdir(exist_ok=True)
def run(job):
 key,pkg,ids=job;cmd=['/home/researcher/.local/go/bin/go','test','-c','-p','1','-vet=off',pkg];cwd=out/'copies'/key
 with (out/ids[0]/'preflight.log').open('w') as f:r=subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
 for id in ids:
  if id!=ids[0]:(out/id/'preflight.log').write_bytes((out/ids[0]/'preflight.log').read_bytes())
  (out/id/'preflight_command.json').write_text(json.dumps({'cmd':cmd,'cwd':str(cwd),'exit':r.returncode,'purpose':'offline target-package compilation before adding harness','env':{k:env[k] for k in ('GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOCACHE','GOTMPDIR','TMPDIR')}},indent=2))
 print(ids,'preflight',r.returncode,flush=True)
 return {'packets':ids,'exit':r.returncode}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:res=list(pool.map(run,jobs))
(out/'preflight_status.json').write_text(json.dumps(res,indent=2))

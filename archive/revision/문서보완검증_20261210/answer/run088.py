from pathlib import Path
import subprocess,json,datetime
O=Path(__file__).resolve().parent;W='/mnt/d/'+str(O.relative_to(Path('D:/'))).replace('\\','/')
env={'GOTOOLCHAIN':'local','GOMODCACHE':'/home/researcher/go/pkg/mod','GOCACHE':W+'/gocache','GOTMPDIR':W+'/gotmp','TMPDIR':W+'/tmp','GOPROXY':'https://proxy.golang.org','GOSUMDB':'sum.golang.org','CGO_ENABLED':'0','GOMAXPROCS':'3'}
cmd=['wsl','-e','env']+[k+'='+v for k,v in env.items()]+['/home/researcher/.local/go/bin/go','test','-p=3','-vet=off','-c','-o',W+'/historical_init.test','./internal/migrations']
(O/'build088_historical_attempt1.command.json').write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cwd':W+'/historical_copies/N20','command':cmd},indent=2))
with (O/'build088_historical_attempt1.log').open('wb') as f:r=subprocess.run(cmd,cwd=O/'historical_copies/N20',stdout=f,stderr=subprocess.STDOUT)
print('historical build',r.returncode,flush=True)

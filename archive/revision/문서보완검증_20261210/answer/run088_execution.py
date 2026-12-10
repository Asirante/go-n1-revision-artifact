from pathlib import Path
import subprocess,json,datetime,sqlite3,hashlib
O=Path(__file__).resolve().parent;W='/mnt/d/'+str(O.relative_to(Path('D:/'))).replace('\\','/')
go='/home/researcher/.local/go/bin/go'
env={'GOTOOLCHAIN':'local','GOMODCACHE':'/home/researcher/go/pkg/mod','GOCACHE':W+'/gocache','GOTMPDIR':W+'/gotmp','TMPDIR':W+'/tmp','GOPROXY':'https://proxy.golang.org','GOSUMDB':'sum.golang.org','CGO_ENABLED':'0','GOMAXPROCS':'4'}
def run(args,cwd,name,extra=None):
 cmd=['wsl','-e','env']+[k+'='+v for k,v in (env|(extra or {})).items()]+args
 (O/(name+'.command.json')).write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cwd':str(cwd),'command':cmd},indent=2))
 with (O/(name+'.log')).open('wb') as f:r=subprocess.run(cmd,cwd=cwd,stdout=f,stderr=subprocess.STDOUT)
 print(name,r.returncode,flush=True);return r.returncode
for n in [5,1]:
 if run([go,'test','-p=4','-vet=off','-c','-o',W+f'/historical_init_N{n}.test','./internal/migrations'],O/f'historical_copies/N{n}',f'build088_historical_N{n}_attempt1'):raise SystemExit(1)
if run([go,'test','-p=4','-vet=off','-c','-covermode=count','-o',W+'/rv088.test','./internal/migrations'],O/'copy088','build088_target_attempt1'):raise SystemExit(1)
for n in [20,5,1]:
 for rep in [1,2]:
  name=f'runs088/N{n}_repeat{rep}';d=O/name;d.mkdir(parents=True,exist_ok=True)
  binary=W+('/historical_init.test' if n==20 else f'/historical_init_N{n}.test')
  if run([binary,'-test.run=^TestHistoricalNormalInit$','-test.v','-test.timeout=90s'],O/f'historical_copies/N{n}',name+'/historical_init',{'ANSWER_OLD_DB':W+'/'+name+'/fixture.sqlite','GOPROXY':'off','GOSUMDB':'off'}):raise SystemExit(1)
  raw=(d/'fixture.sqlite').read_bytes();(d/'historical_fixture.sqlite').write_bytes(raw)
  with sqlite3.connect('file:'+str((d/'fixture.sqlite').resolve())+'?mode=ro',uri=True) as c:
   obs={'sha256':hashlib.sha256(raw).hexdigest(),'version':c.execute('select * from version').fetchall(),'site_info_types':c.execute('select type from site_info order by id').fetchall()}
  (d/'historical_fixture.json').write_text(json.dumps(obs,indent=2))
  if run([W+'/rv088.test','-test.run=^TestDocumentRV088$','-test.v','-test.timeout=90s','-test.coverprofile='+W+'/'+name+'/coverage.out'],O/'copy088',name+'/migration',{'ANSWER_OUT':W+'/'+name,'ANSWER_N':str(n),'GOPROXY':'off','GOSUMDB':'off'}):raise SystemExit(1)

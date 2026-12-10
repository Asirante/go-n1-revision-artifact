from pathlib import Path
import subprocess,os,json,datetime,hashlib
O=Path(__file__).resolve().parent
W='/mnt/d/'+str(O.relative_to(Path('D:/'))).replace('\\','/')
go='/home/researcher/.local/go/bin/go'
env=dict(os.environ,GOTOOLCHAIN='local',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=W+'/gocache',GOTMPDIR=W+'/gotmp',TMPDIR=W+'/tmp',GOPROXY='off',GOSUMDB='off',CGO_ENABLED='0',GOMAXPROCS='4')
for name in ['gocache','gotmp','tmp','runs']:(O/name).mkdir(exist_ok=True)
(O/'copy/ui/build').mkdir(exist_ok=True)
(O/'copy/ui/build/research-placeholder.txt').write_text('Compile-only asset. The UI is not exercised.\n')
mod=O/'copy/go.mod'
if 'replace github.com/apache/answer-plugins/notification-slack' not in mod.read_text():
 with mod.open('a') as f:f.write('\nrequire github.com/apache/answer-plugins/notification-slack v0.0.0\nreplace github.com/apache/answer-plugins/notification-slack => ../plugins/notification-slack\n')
def run(args,name,extra=None):
 e=env| (extra or {})
 cmd=['wsl','-e','env']+[k+'='+v for k,v in e.items() if k in ['GOTOOLCHAIN','GOMODCACHE','GOCACHE','GOTMPDIR','TMPDIR','GOPROXY','GOSUMDB','CGO_ENABLED','GOMAXPROCS','ANSWER_OUT','ANSWER_ENABLED']]+args
 (O/(name+'.command.json')).write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cwd':W+'/copy','command':cmd},indent=2))
 with (O/(name+'.log')).open('wb') as log:r=subprocess.run(cmd,cwd=O/'copy',stdout=log,stderr=subprocess.STDOUT)
 print(name,r.returncode,flush=True);return r.returncode
if run([go,'mod','download','-json','github.com/apache/answer-plugins/util@v1.0.3-0.20250107030257-cf94ebc70954'],'dependency_util',{'GOPROXY':'https://proxy.golang.org','GOSUMDB':'sum.golang.org'}):raise SystemExit(1)
if run([go,'test','-mod=mod','-p=4','-vet=off','-c','-covermode=count','-coverpkg=./internal/controller,./internal/schema,github.com/apache/answer-plugins/notification-slack','-o',W+'/rv084.test','./internal/controller'],'build084_attempt2',{'GOPROXY':'https://proxy.golang.org','GOSUMDB':'sum.golang.org'}):raise SystemExit(1)
run([go,'list','-m','-json','all'],'module_versions')
for enabled in ['true','false']:
 for rep in [1,2]:
  name=f'runs/notification_{enabled}_repeat{rep}';(O/name).mkdir(exist_ok=True)
  if run([W+'/rv084.test','-test.run=^TestDocumentRV084$','-test.v','-test.timeout=60s','-test.coverprofile='+W+'/'+name+'/coverage.out'],name+'/execution',{'ANSWER_OUT':W+'/'+name,'ANSWER_ENABLED':enabled}):raise SystemExit(1)

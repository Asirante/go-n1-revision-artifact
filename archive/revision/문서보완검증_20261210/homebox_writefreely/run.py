from pathlib import Path
import subprocess,os,json,hashlib,datetime,sys,shutil
B=Path(__file__).resolve().parent;GO='/home/researcher/.local/go/bin/go'
env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='file://'+str(B/'cache/download_modules/cache/download'),GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(B/'cache/build'),GOTMPDIR=str(B/'cache/tmp'),TMPDIR=str(B/'cache/tmp'),GOMAXPROCS='2',GOTELEMETRY='off',GOFLAGS='-mod=readonly')
for k in ['GOCACHE','GOTMPDIR']:Path(env[k]).mkdir(parents=True,exist_ok=True)
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def command(cmd,cwd,out,extra=None):
 meta=dict(command=list(map(str,cmd)),cwd=str(cwd),environment={k:env[k] for k in ['GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOCACHE','GOTMPDIR','GOMAXPROCS','GOTELEMETRY','GOFLAGS']},started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 if extra:meta.update(extra)
 dump(out.with_suffix('.command.json'),meta)
 with out.open('w') as stream:r=subprocess.run(cmd,cwd=cwd,env=env,stdout=stream,stderr=subprocess.STDOUT)
 meta.update(exit_code=r.returncode,ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());dump(out.with_suffix('.command.json'),meta);print(str(out.relative_to(B)),r.returncode,flush=True);return r.returncode
mode=sys.argv[1];attempt=sys.argv[2] if len(sys.argv)>2 else 'attempt1'
assert attempt in ('attempt1','attempt2')
if mode.startswith('build'):
 project=mode.split('-')[1];build=B/(project+'_build')/attempt;build.mkdir(parents=True,exist_ok=False)
 if project=='homebox':repo=B/'copies/sysadminsmedia__homebox/backend';pkg='./app/api';tags=[];cover=['-coverpkg=./app/api,./internal/data/repo']
 else:repo=B/'copies/writefreely__writefreely';pkg='.';tags=['-tags=sqlite'];cover=[]
 before={f:hashlib.sha256((repo/f).read_bytes()).hexdigest() for f in ['go.mod','go.sum']}
 code=command([GO,'test','-c','-p','2','-vet=off','-covermode=count',*cover,*tags,'-o',str(build/'harness.test'),pkg],repo,build/'build.log')
 after={f:hashlib.sha256((repo/f).read_bytes()).hexdigest() for f in before};dump(build/'module_integrity.json',dict(before=before,after=after,unchanged=before==after))
 assert before==after
 if not code:dump(build/'binary_hash.json',dict(sha256=hashlib.sha256((build/'harness.test').read_bytes()).hexdigest()))
 sys.exit(code)
pid=mode;plan=json.loads((B/pid/'plan.json').read_text());out=B/pid/attempt;out.mkdir(exist_ok=False)
project='writefreely' if pid=='RV-012' else 'homebox';binary=B/(project+'_build')/attempt/'harness.test'
if not binary.exists():binary=B/(project+'_build')/'attempt1/harness.test'
repo=B/'copies'/('writefreely__writefreely' if project=='writefreely' else 'sysadminsmedia__homebox/backend')
source=repo/('document_test.go' if project=='writefreely' else 'app/api/document_test.go');shutil.copyfile(source,out/'executed_harness.go')
dump(out/'binary_hash.json',dict(path=str(binary),sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),harness_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
for scenario in plan['scenarios']:
 for n in [1,5,20]:
  for rep in [1,2]:
   env.update(DOC_N=str(n),DOC_SCENARIO=scenario)
   stem=out/f'{scenario}_n{n}_r{rep}'
   code=command([str(binary),'-test.run','^TestDocument'+pid.replace('-','')+'$','-test.v','-test.timeout=90s','-test.coverprofile='+str(stem.with_suffix('.cover'))],repo,stem.with_suffix('.log'),dict(N=n,replicate=rep,scenario=scenario,DOC_N=str(n),DOC_SCENARIO=scenario))
   if code:sys.exit(code)

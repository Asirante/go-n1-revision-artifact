from pathlib import Path
import json,subprocess,os,hashlib,time,sys,shutil,datetime
B=Path(__file__).resolve().parent
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
env=os.environ.copy()
env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(B/'gocache'),GOTMPDIR=str(B/'gotmp'),TMPDIR=str(B/'gotmp'),GOMAXPROCS='3',GOTELEMETRY='off')
for k in ['GOCACHE','GOTMPDIR']:Path(env[k]).mkdir(exist_ok=True)
GO='/home/researcher/.local/go/bin/go'
def command(cmd,cwd,out,extra=None):
 meta={'cmd':list(map(str,cmd)),'cwd':str(cwd),'env':{k:env[k] for k in ['GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOCACHE','GOTMPDIR','TMPDIR','GOMAXPROCS','GOTELEMETRY']},'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 if extra:meta.update(extra)
 dump(out.with_suffix('.command.json'),meta)
 with out.open('w') as log:
  result=subprocess.run(cmd,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
 meta['exit']=result.returncode;meta['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();dump(out.with_suffix('.command.json'),meta)
 print(out.relative_to(B),result.returncode,flush=True);return result.returncode

mode=sys.argv[1]
if mode=='homebox':
 repo=B/'copies/sysadminsmedia__homebox/backend';h=repo/'internal/core/services/followup_test.go'
 shutil.copyfile(B/'followup_homebox_test.go',h)
 for pid in ['RV-011','RV-046']:
  d=B/pid/'attempt1';d.mkdir(exist_ok=False);shutil.copyfile(h,d/'executed_harness.go')
 build=B/'homebox_build';build.mkdir(exist_ok=False)
 code=command([GO,'test','-c','-p','3','-vet=off','-covermode=count','-coverpkg=./internal/core/services,./internal/data/repo','-o',str(build/'harness.test'),'./internal/core/services'],repo,build/'build.log')
 if code:sys.exit(code)
 for pid in ['RV-011','RV-046']:
  d=B/pid/'attempt1';failed=False
  for n in [1,5,20]:
   for rep in [1,2]:
    env['FOLLOWUP_N']=str(n)
    code=command([str(build/'harness.test'),'-test.run','^TestFollowup'+pid.replace('-','')+'$','-test.v','-test.timeout=90s','-test.coverprofile='+str(d/f'n{n}_r{rep}.cover')],repo,d/f'n{n}_r{rep}.log',{'N':n,'rep':rep,'FOLLOWUP_N':str(n)})
    if code:failed=True;break
   if failed:break
elif mode=='writefreely':
 repo=B/'copies/writefreely__writefreely';d=B/'RV-012/attempt1';d.mkdir(exist_ok=False)
 source=B.parents[1]/'독립검증/batch01/executor_b/copies/writefreely__writefreely/blind_rv012_test.go'
 # Prior fixture reused only after recording its provenance; pinned modules remain unmodified.
 shutil.copyfile(source,repo/'followup_rv012_test.go');shutil.copyfile(source,d/'executed_harness.go')
 dump(d/'harness_provenance.json',{'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'prior_result_viewed':True,'not_blind':True,'driver_version_replacement_forbidden':True})
 sys.exit(command([GO,'test','-c','-p','2','-vet=off','-tags=sqlite','-covermode=count','-o',str(d/'harness.test'),'.'],repo,d/'build.log'))
else:raise ValueError(mode)

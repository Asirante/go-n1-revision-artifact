from pathlib import Path
import sys,json,shutil,hashlib,os,subprocess
from datetime import datetime,timezone,timedelta
F=Path(__file__).resolve().parent; H=F.parent; O=F/'goploy'; C=O/'copy'
def dump(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def setup():
 if (O/'plan.json').exists():raise SystemExit('Preserve existing plan')
 old=H/'독립검증/batch02/executor_a/copies/zhenorzz__goploy'
 dump(O/'plan.json',{'time':datetime.now(timezone(timedelta(hours=9))).isoformat(),'cases':['RV-041','RV-044','RV-063'],'blinded':False,'human_expert':False,'prior_results_seen':True,'repairs':{'041044':'Use seeded administrator row instead of duplicate INSERT; preserve seed schema and actual cronTask.','063':'Record mysql error Number only, supported by pinned driver; no nonexistent SQLState.'},'runtime':'N1,5,20 each2 fresh processes; local isolated MySQL only; no deployment worker started; queued tasks never executed','acceptance':'normal target reach, SQL stack/args, all6 success, source unchanged; C1-C4 original criteria','retry_limit':'planned attempt plus one specific environment/harness repair'})
 shutil.copytree(old,C,ignore=shutil.ignore_patterns('.git','node_modules','*.test','*.bin','rv_*_test.go','blind*_test.go','__pycache__'))
 harness=(old/'cmd/server/task/deploy/rv_blind_test.go').read_text(encoding='utf-8')
 before='_,e=conn.Exec("INSERT INTO user(id,account,password,name,super_manager) VALUES(1,\'rvadmin\',\'fixture\',\'Review administrator\',1)");rvCheck(t,e);'
 after='var seeded int;rvCheck(t,conn.QueryRow("SELECT COUNT(*) FROM user WHERE id=1 AND super_manager=1").Scan(&seeded));if seeded!=1{t.Fatal("expected seeded administrator",seeded)};'
 assert before in harness
 harness=harness.replace(before,after).replace('rv_a_goploy_','rv_fu_goploy_')
 (C/'cmd/server/task/deploy/rv_followup_test.go').write_text(harness,encoding='utf-8')
 src=H/'독립검증/batch03/executor_b/copies/zhenorzz__goploy/cmd/server/task/deploy/blind_rv063_test.go'
 text=src.read_text(encoding='utf-8').replace('number=%d state=%s type=%T','number=%d type=%T').replace('me.Number,me.SQLState,e','me.Number,e').replace('rv063_%d','rvfu063_%d')
 (C/'cmd/server/task/deploy/rv063_followup_test.go').write_text(text,encoding='utf-8')
 diffs=[str(p.relative_to(old)) for p in old.rglob('*.go') if not p.name.endswith('_test.go') and sha(p)!=sha(C/p.relative_to(old))]
 assert not diffs
 dump(O/'source_integrity.json',{'non_test_go_differences':diffs,'source':str(old),'go_files':sum(1 for p in old.rglob('*.go') if not p.name.endswith('_test.go')),'target_sha256':sha(C/'cmd/server/task/deploy/deploy.go')})
 print('plan and isolated copy prepared')
def repair():
 dst=O/'TestBlindRV063';backup=O/'attempt0_RV063'
 shutil.copytree(dst,backup)
 p=C/'cmd/server/task/deploy/rv063_followup_test.go';shutil.copy2(p,backup/p.name)
 text=p.read_text(encoding='utf-8');assert "'[]')" in text
 p.write_text(text.replace("'[]')","'{}')"),encoding='utf-8')
 dump(O/'repair.json',{'case':'RV-063','number':1,'maximum':1,'reason':'Project.Script is struct ProjectScript. Invalid [] fixture failed GetData before SetRun. Use valid empty object {}, same as project schema and healthy fixture.','before':sha(backup/p.name),'after':sha(p)})
def run():
 env=os.environ.copy(); env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(H/'独立-unused'))
 # Existing build cache is only a compilation cache, not research evidence.
 env['GOCACHE']=str(H/'독립검증/batch02/executor_a/gocache');env['GOMAXPROCS']='2'
 for k in ['TMPDIR','GOTMPDIR']:
  q=O/'tmp';q.mkdir(exist_ok=True);env[k]=str(q)
 env['RV_REPO']=str(C)
 args=['/home/researcher/.local/go/bin/go','test','-c','-vet=off','-p=2','-covermode=count','-coverpkg=github.com/zhenorzz/goploy/cmd/server/task/deploy,github.com/zhenorzz/goploy/internal/model','-o',str(O/'test.bin'),'./cmd/server/task/deploy']
 dump(O/'build_command.json',{'args':args,'cwd':str(C),'env':{k:env[k] for k in ['GOTOOLCHAIN','GOPROXY','GOSUMDB','GOCACHE','GOMODCACHE','RV_REPO']}})
 with (O/'build.log').open('w') as f:r=subprocess.run(args,cwd=C,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=600)
 print('build',r.returncode,flush=True)
 if r.returncode:return
 for test in (['TestBlindRV063'] if (O/'repair.json').exists() else ['TestRV041044','TestBlindRV063']):
  dst=O/test;dst.mkdir(exist_ok=True);records=[]
  for n in [1,5,20]:
   for rep in [1,2]:
    env.update(RV_N=str(n),BLIND_N=str(n));stem=f'n{n}_r{rep}'
    args=[str(O/'test.bin'),'-test.run=^'+test+'$','-test.v','-test.timeout=60s','-test.coverprofile='+str(dst/(stem+'.cover'))]
    dump(dst/(stem+'.command.json'),{'args':args,'cwd':str(C),'N':n,'repetition':rep})
    with (dst/(stem+'.log')).open('w') as f:r=subprocess.run(args,cwd=C,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=75)
    records.append({'N':n,'repetition':rep,'exit':r.returncode,'log':stem+'.log','coverage':stem+'.cover'})
    dump(dst/'runs.json',records);print(test,n,rep,r.returncode,flush=True)
    if r.returncode:break
   if r.returncode:break
if __name__=='__main__':{'setup':setup,'run':run,'repair':repair}[sys.argv[1]]()

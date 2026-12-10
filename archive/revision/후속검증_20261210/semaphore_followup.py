from pathlib import Path
import sys,json,shutil,hashlib,os,subprocess,tempfile
from datetime import datetime,timezone,timedelta
F=Path(__file__).resolve().parent;H=F.parent;O=F/'semaphore';C=O/'copy'
def dump(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def setup():
 if (O/'plan.json').exists():raise SystemExit('preserved')
 old=H/'독립검증/batch02/executor_b/copies/semaphoreui__semaphore'
 plan={'time':datetime.now(timezone(timedelta(hours=9))).isoformat(),'case':'RV-020','blinded':False,'prior_results_seen':True,'cause':'SQLite migration disk I/O on Windows-mounted test temp directory','change':'Linux native temporary SQLite file; pinned production, migrations and driver unchanged','inputs':'original BackupDB.load; N integration rows with distinct real aliases; N1,5,20 each2 processes','acceptance':'6 successful runs; exact caller coverage and stack-selected GetIntegrationAliases query/args; production hash equality','retry_limit':1,'network':'off; no integration jobs execute'}
 dump(O/'plan.json',plan)
 shutil.copytree(old,C,ignore=shutil.ignore_patterns('.git','node_modules','*.test','*.bin','blind*_test.go','rv_*_test.go'))
 p=old/'services/project/blind_rv020_test.go';text=p.read_text(encoding='utf-8')
 text=text.replace('util.Config=&util.ConfigType','oldConfig:=util.Config;t.Cleanup(func(){util.Config=oldConfig});util.Config=&util.ConfigType')
 (C/'services/project/rv_followup_test.go').write_text(text,encoding='utf-8')
 (C/'AGENTS/plans/followup_20261210').mkdir(parents=True,exist_ok=True)
 (C/'AGENTS/plans/followup_20261210/plan.md').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
 diffs=[str(p.relative_to(old)) for p in old.rglob('*.go') if not p.name.endswith('_test.go') and sha(p)!=sha(C/p.relative_to(old))];assert not diffs
 dump(O/'source_integrity.json',{'non_test_go_differences':diffs,'target_sha256':sha(C/'services/project/backup.go')})
 print('prepared')
def repair():
 backup=O/'attempt0';backup.mkdir(exist_ok=False)
 for p in O.glob('n*_*.*'):shutil.copy2(p,backup/p.name)
 for n in ['runs.json','build_command.json','build.log']:shutil.copy2(O/n,backup/n)
 p=C/'services/project/rv_followup_test.go';shutil.copy2(p,backup/p.name)
 text=p.read_text(encoding='utf-8')
 text=text.replace('import(', 'import("context";"database/sql";"database/sql/driver";')
 text=text.replace('s.Sql().TraceOn("",h);', 'raw:=s.Sql().Db.Db;sql.Register("rv020_observed",rvSqlDriver{raw.Driver(),h});observed,e:=sql.Open("rv020_observed",util.Config.SQLite.DbName);require.NoError(t,e);require.NoError(t,observed.Ping());s.Sql().Db.Db=observed;require.NoError(t,raw.Close());')
 text += '''
type rvSqlDriver struct{driver.Driver;h *blindTrace}
type rvSqlConn struct{driver.Conn;h *blindTrace}
type rvSqlStmt struct{driver.Stmt;q string;h *blindTrace}
func(d rvSqlDriver)Open(s string)(driver.Conn,error){c,e:=d.Driver.Open(s);if e!=nil{return nil,e};return rvSqlConn{c,d.h},nil}
func(c rvSqlConn)Prepare(q string)(driver.Stmt,error){s,e:=c.Conn.Prepare(q);if e!=nil{return nil,e};return rvSqlStmt{s,q,c.h},nil}
func(c rvSqlConn)BeginTx(ctx context.Context,o driver.TxOptions)(driver.Tx,error){if v,ok:=c.Conn.(driver.ConnBeginTx);ok{return v.BeginTx(ctx,o)};return c.Conn.Begin()}
func(h *blindTrace)actual(q string,a any,e error){if e==driver.ErrSkip{return};st:=string(debug.Stack());target:=strings.Contains(st,"(*SqlDb).GetIntegrationAliases")&&strings.Contains(st,"backup.go:258");read:=strings.HasPrefix(strings.ToUpper(strings.TrimSpace(q)),"SELECT");args,_:=json.Marshal(a);if target&&read&&e==nil{h.q++;h.d[string(args)]=true};b,_:=json.Marshal(map[string]any{"event":"sql","sql":q,"args":string(args),"target":target,"read":read,"stack":st,"error":fmt.Sprint(e)});fmt.Println(string(b))}
func(c rvSqlConn)QueryContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Rows,error){if v,ok:=c.Conn.(driver.QueryerContext);ok{r,e:=v.QueryContext(ctx,q,a);c.h.actual(q,a,e);return r,e};return nil,driver.ErrSkip}
func(c rvSqlConn)ExecContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Result,error){if v,ok:=c.Conn.(driver.ExecerContext);ok{return v.ExecContext(ctx,q,a)};return nil,driver.ErrSkip}
func(s rvSqlStmt)Query(a []driver.Value)(driver.Rows,error){r,e:=s.Stmt.Query(a);s.h.actual(s.q,a,e);return r,e}
'''
 p.write_text(text,encoding='utf-8')
 dump(O/'repair.json',{'number':1,'maximum':1,'reason':'gorp trace formats *int as pointer address; addresses are not SQL argument values. Preserve first6 runs as auxiliary, record real database/sql driver converted values in supported real driver wrapper for final6 runs.','old_harness_sha256':sha(backup/p.name),'new_harness_sha256':sha(p)})
def run():
 env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(H/'독립검증/batch02/executor_b/gocache'),GOMAXPROCS='2')
 with tempfile.TemporaryDirectory(prefix='msdiq_fu_rv020_') as temp:
  env.update(TMPDIR=temp,GOTMPDIR=temp)
  args=['/home/researcher/.local/go/bin/go','test','-c','-vet=off','-p=2','-covermode=count','-o',str(O/'test.bin'),'./services/project']
  dump(O/'build_command.json',{'args':args,'cwd':str(C),'native_temporary_directory':temp})
  with (O/'build.log').open('w') as f:r=subprocess.run(args,cwd=C,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=600)
  print('build',r.returncode,flush=True)
  if r.returncode:return
  records=[]
  for n in [1,5,20]:
   for rep in [1,2]:
    env['BLIND_N']=str(n);stem=f'n{n}_r{rep}';args=[str(O/'test.bin'),'-test.run=^TestBlindRV020$','-test.v','-test.timeout=60s','-test.coverprofile='+str(O/(stem+'.cover'))]
    dump(O/(stem+'.command.json'),{'args':args,'N':n,'repetition':rep,'cwd':str(C),'TMPDIR':temp})
    with (O/(stem+'.log')).open('w') as f:r=subprocess.run(args,cwd=C,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=75)
    records.append({'N':n,'repetition':rep,'exit':r.returncode,'log':stem+'.log'});dump(O/'runs.json',records);print(n,rep,r.returncode,flush=True)
    if r.returncode:return
if __name__=='__main__':{'setup':setup,'run':run,'repair':repair}[sys.argv[1]]()

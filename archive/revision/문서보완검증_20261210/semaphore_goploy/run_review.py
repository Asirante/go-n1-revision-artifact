from pathlib import Path
import datetime, hashlib, io, json, os, subprocess, sys, tarfile, tempfile

O=Path(__file__).resolve().parent
H=O.parent.parent
F=H/'후속검증_20261210'
GO='/home/researcher/.local/go/bin/go'
CASES={
 'RV-020': {'project':'semaphore','repo':'semaphoreui__semaphore','commit':'a74639670a106d6a832f778b0a0798602602c9c4','package':'./services/project','test':'TestBlindRV020','target':'services/project/backup.go','line':258},
 'RV-063': {'project':'goploy','repo':'zhenorzz__goploy','commit':'436d5e3f34718eb53e123e58d46e35857709a9dd','package':'./cmd/server/task/deploy','test':'TestBlindRV063','target':'cmd/server/task/deploy/deploy.go','line':118},
}
def dump(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def setup():
 assert not (O/'plan.json').exists(), 'Existing plan must be preserved'
 dump(O/'plan.json',{
  'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'authorization':'REDACTED_888ac2a0a8a5',
  'scope':'new copies and evidence only; original followup, labels, manuscripts, statistics and dashboards preserved',
  'blinded':False,'human_expert':False,'prior_results_seen':True,'cases':CASES,
  'sequence':{'N':[1,5,20],'repetitions':2,'fresh_process_per_measurement':True,'stop_on_first_failed_measurement':True,'max_attempts_per_case':2,'repair_limit':1},
  'changes_before_first_attempt':{'RV-020':'Sql().Db is already *sql.DB; observe converted driver args on actual query; SQLite native temp directory; original BackupDB.load and N real integration/alias fixtures.',
                                  'RV-063':'Retain valid {} Project.Script fixture; capture real MySQL failure at Prepare in addition to Exec/Query; log hook and coverage establish original err.Error() at deploy.go:118.'},
  'predeclared_scope_exception_RV063':'Supported MySQL session READ ONLY creates real operational error1792, after successful project lookup. This is conditional error-path execution, not healthy deployment success. Prepare failure occurs before driver execution/binding, so bound update args unavailable and must remain null; project IDs are observed in actual preceding SELECTs. Formatter concrete implementation plus original call coverage support structural no-read conclusion.',
  'networks':'GOPROXY=off GOSUMDB=off; only owned local mysql container 127.0.0.1:58306; no remote or production service; no deployment worker or integration job started',
  'acceptance':'all six process exits success, original callsite count N, observed real values for RV020 q=d=N; RV063 N real1792 errors plus N original error log calls, zero enqueue, concrete error formatter source closure; all tracked source hashes unchanged',
  'deferred':['RV-098/RV-128 Pro implementation required','RV-103 no deterministic supported queue-full recipe, no queue mutation','RV-054/RV-076/RV-086/RV-113/RV-117 excluded, no retry'],
  'instructions_read':['semaphore AGENTS.md and .claude/CLAUDE.md','goploy AGENTS.md'],
  'instruction_scope':'User specifically requests external evidence folder; plan stored here. No production change or generated-doc update. Semaphore harness uses require and no added global variables.'
 })
 for packet,c in CASES.items():
  d=O/c['project']; copy=d/'copy';copy.mkdir(parents=True)
  repo='/home/researcher/projects/go-n1/repos/'+c['repo']
  data=subprocess.check_output(['git','-C',repo,'archive',c['commit']])
  with tarfile.open(fileobj=io.BytesIO(data)) as tar:tar.extractall(copy,filter='data')
  tracked=subprocess.check_output(['git','-C',repo,'ls-tree','-r','--name-only',c['commit']]).decode().splitlines()
  baseline={p:sha(copy/p) for p in tracked if (copy/p).is_file()}
  dump(d/'source_baseline.json',{'commit':c['commit'],'sha256':baseline})
  if packet=='RV-020':
   source=F/'semaphore/copy/services/project/rv_followup_test.go'
   harness=source.read_text(encoding='utf-8').replace('s.Sql().Db.Db','s.Sql().Db')
   harness=harness.replace('require.NoError(t,observed.Ping());','observed.SetMaxOpenConns(1);require.NoError(t,observed.Ping());')
   harness=harness.replace('require.Len(t,b.integrations,n);','require.Len(t,b.integrations,n);require.Equal(t,n,h.q);require.Len(t,h.d,n);')
   harness=harness.replace('"N":n,"target_read_queries"','"N":n,"pid":os.Getpid(),"target_read_queries"')
   dest=copy/'services/project/document_review_test.go'
  else:
   source=F/'goploy/copy/cmd/server/task/deploy/rv063_followup_test.go'
   harness=source.read_text(encoding='utf-8').replace('rvfu063_%d','rvdoc063_%d')
   harness=harness.replace('"github.com/go-sql-driver/mysql"','"github.com/go-sql-driver/mysql";log "github.com/sirupsen/logrus"')
   before='s,e:=c.Conn.Prepare(q);if e!=nil{return nil,e};return blindGPStmt{s,q},nil'
   after='s,e:=c.Conn.Prepare(q);if e!=nil{blindGPSQL(q,nil,e);return nil,e};return blindGPStmt{s,q},nil'
   assert before in harness
   harness=harness.replace(before,after)
   harness=harness.replace('fmt.Println("WINDOW_START");blindGPActive.Store(true);','hook:=&documentHook{};log.AddHook(hook);fmt.Println("WINDOW_START");blindGPActive.Store(true);')
   harness=harness.replace('if deployList.Len()!=0','if hook.calls!=n{t.Fatalf("original error-log calls=%d expected=%d",hook.calls,n)};if deployList.Len()!=0')
   harness=harness.replace('"N":n,"target_calls":n','"N":n,"pid":os.Getpid(),"target_calls":hook.calls')
   harness=harness.replace('observed.Close();admin.Exec("DROP DATABASE "+name);admin.Close()','observed.Close();_,dropErr:=admin.Exec("DROP DATABASE "+name);fmt.Printf("OWNED_DB_CLEANUP success=%v\\n",dropErr==nil);if dropErr!=nil{t.Error(dropErr)};admin.Close()')
   harness+='\ntype documentHook struct{calls int}\nfunc(h *documentHook)Levels()[]log.Level{return log.AllLevels}\nfunc(h *documentHook)Fire(e *log.Entry)error{if blindGPActive.Load()&&strings.HasPrefix(e.Message,"publish task set run fail, detail:"){h.calls++;b,_:=json.Marshal(map[string]any{"event":"target_error_log","message":e.Message,"stack":string(debug.Stack())});fmt.Println(string(b))};return nil}\n'
   dest=copy/'cmd/server/task/deploy/document_review_test.go'
  dest.write_text(harness,encoding='utf-8')
  subprocess.run([str(Path(GO).with_name('gofmt')),'-w',str(dest)],check=True)
  dump(d/'harness_manifest.json',{'derived_from':str(source.relative_to(H)),'prior_harness_sha256':sha(source),'new_harness':str(dest.relative_to(d)),'new_harness_sha256':sha(dest),'plan_sha256':sha(O/'plan.json')})
 print('Prepared fresh pinned copies and fixed plan; no test/application execution.',flush=True)

def integrity(d):
 base=json.loads((d/'source_baseline.json').read_text(encoding='utf-8'))
 diff=[p for p,s in base['sha256'].items() if not (d/'copy'/p).is_file() or sha(d/'copy'/p)!=s]
 dump(d/'source_integrity.json',{'tracked_files':len(base['sha256']),'differences':diff,'all_unchanged':not diff,'commit':base['commit']})
 assert not diff

def repair_goploy():
 import shutil
 d=O/'goploy';assert not (d/'repair.json').exists()
 src=F/'goploy/copy/web/dist';dst=d/'copy/web/dist'
 assert not dst.exists()
 records={str(p.relative_to(src)):sha(p) for p in src.rglob('*') if p.is_file()}
 dump(d/'repair.json',{'number':1,'maximum':1,'before_next_attempt':True,'reason':'Fresh git archive lacks ignored generated web/dist required by go:embed. Compile failed before any app execution.',
  'action':'Copy only the pre-existing prior harness web/dist placeholder asset; no production Go edit, no npm/network build.',
  'source':str(src.relative_to(H)),'files_sha256':records,'limitation':'Compile-only embed placeholder; no UI execution or UI correctness claim. Internal cronTask and MySQL target source remain exact pinned bytes.'})
 shutil.copytree(src,dst)
 print('Recorded and applied sole RV063 build-environment repair.',flush=True)

def repair_semaphore():
 d=O/'semaphore';assert not (d/'repair.json').exists()
 p=d/'copy/services/project/document_review_test.go';before=p.read_text(encoding='utf-8')
 (d/'attempt0/document_review_test.go').write_text(before,encoding='utf-8')
 old='SQLite: &util.DbConfig{DbName: filepath.Join(t.TempDir(), "db.sqlite")}'
 new='SQLite: &util.DbConfig{Hostname: filepath.Join(t.TempDir(), "db.sqlite")}'
 assert old in before
 after=before.replace(old,new)
 old='observed, e := sql.Open("rv020_observed", util.Config.SQLite.DbName)'
 new='cfg, e := util.Config.GetDBConfig(); require.NoError(t,e); dsn, e := cfg.GetConnectionString(true); require.NoError(t,e); observed, e := sql.Open("rv020_observed", dsn)'
 assert old in after
 after=after.replace(old,new)
 dump(d/'repair.json',{'number':1,'maximum':1,'before_next_attempt':True,'reason':'Initial migration used public SQLite DSN based on Hostname while observer opened raw DbName as a different empty database. Original BackupDB.load failed before target with no such table.',
 'action':'Set supported SQLite Hostname to native temporary file; obtain observer DSN using same GetDBConfig/GetConnectionString(true) as original connector.',
 'pinned_source_basis':'util/config.go:2186-2188 and db/sql/SqlDb.go:511-526',
 'before_harness_sha256':sha(p),'scope':'Connection setup repair only; target SQL/loop/driver/migrations unchanged; no fake rows or query result replacement.'})
 p.write_text(after,encoding='utf-8');subprocess.run([str(Path(GO).with_name('gofmt')),'-w',str(p)],check=True)
 dump(d/'harness_manifest_repair.json',{'harness_sha256':sha(p),'repair_sha256':sha(d/'repair.json'),'source':'copy/services/project/document_review_test.go'})
 print('Recorded and applied sole RV020 DSN setup repair.',flush=True)

def run(packet,attempt=0):
 assert attempt in [0,1]
 c=CASES[packet];d=O/c['project'];copy=d/'copy';a=d/f'attempt{attempt}'
 if attempt:assert (d/'repair.json').exists()
 assert not a.exists(),'Do not overwrite an existing attempt'
 a.mkdir(); integrity(d)
 env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE='/home/researcher/.cache/go-build',GOMAXPROCS='2',RV_REPO=str(copy))
 with tempfile.TemporaryDirectory(prefix='msdiq_doc_'+packet+'_') as tmp:
  env.update(TMPDIR=tmp,GOTMPDIR=tmp)
  args=[GO,'test','-c','-vet=off','-p=2','-covermode=count','-o',str(a/'test.bin')]
  if packet=='RV-063':args+=['-coverpkg=github.com/zhenorzz/goploy/cmd/server/task/deploy,github.com/zhenorzz/goploy/internal/model']
  args+=[c['package']]
  dump(a/'build_command.json',{'args':args,'cwd':str(copy),'env':{k:env[k] for k in ['GOTOOLCHAIN','GOPROXY','GOSUMDB','GOCACHE','GOMODCACHE','TMPDIR']},'harness_manifest_sha256':sha(d/'harness_manifest_repair.json') if (d/'harness_manifest_repair.json').exists() else sha(d/'harness_manifest.json'),'plan_sha256':sha(O/'plan.json')})
  with (a/'build.log').open('w') as log:r=subprocess.run(args,cwd=copy,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=900)
  print(packet,'build',r.returncode,flush=True)
  dump(a/'build_result.json',{'exit_code':r.returncode})
  if r.returncode:return
  records=[]
  for n in [1,5,20]:
   for rep in [1,2]:
    env.update(BLIND_N=str(n),RV_N=str(n));stem=f'n{n}_r{rep}'
    args=[str(a/'test.bin'),'-test.run=^'+c['test']+'$','-test.v','-test.timeout=90s','-test.coverprofile='+str(a/(stem+'.cover'))]
    dump(a/(stem+'.command.json'),{'args':args,'N':n,'repetition':rep,'cwd':str(copy)})
    with (a/(stem+'.log')).open('w') as log:r=subprocess.run(args,cwd=copy,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=105)
    records.append({'N':n,'repetition':rep,'exit':r.returncode,'log':stem+'.log','log_sha256':sha(a/(stem+'.log')),'coverage':stem+'.cover'})
    dump(a/'runs.json',records);print(packet,n,rep,r.returncode,flush=True)
    if r.returncode:integrity(d);return
  integrity(d)

if __name__=='__main__':
 if sys.argv[1]=='setup':setup()
 elif sys.argv[1]=='repair_goploy':repair_goploy()
 elif sys.argv[1]=='repair_semaphore':repair_semaphore()
 elif sys.argv[1]=='run':run(sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 0)

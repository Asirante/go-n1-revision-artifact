import pathlib,json,shutil,subprocess,concurrent.futures
out=pathlib.Path(__file__).resolve().parent;c=out/'copies'
d=out/'RV-029';a=d/'attempt1';a.mkdir(exist_ok=True)
for p in list(d.iterdir()):
 if p.is_file() and (p.suffix in ('.log','.cover') or p.name.endswith('.command.json') or p.name=='build_command.json'):shutil.move(str(p),str(a/p.name))
p=c/'ArtalkJS__Artalk/internal/notify_pusher/blind_rv029_test.go';s=p.read_text();(a/'harness.go').write_text(s);p.write_text(s.replace('"github.com/artalkjs/artalk/v2/internal/dao"','"github.com/artalkjs/artalk/v2/internal/dao";"github.com/artalkjs/artalk/v2/internal/config"').replace('cfg.Email.Enabled=true','cfg.Email=&config.AdminEmailConf{Enabled:true}'))
(d/'repair.json').write_text(json.dumps({'repair_number':1,'reason':'Harness Email config pointer was nil before entrypoint; initialize actual AdminEmailConf as normal configuration does. No production change.'},indent=2))
p=c/'usememos__memos/server/api/v1/blind_batch02_test.go';s=p.read_text().replace("'fixture','DATABASE','{}'","'fixture','EXTERNAL','{}'");p.write_text(s)
(out/'RV-014/plan_amendment.json').write_text(json.dumps({'before_execution':True,'branch':'Use supported EXTERNAL storage type for unbound owned attachment records. Storage deletion has no external network request; subsequent DB deletion retained. Replaces pre-run invalid DATABASE enum draft.'},indent=2))
jobs=[('ArtalkJS__Artalk','./internal/notify_pusher','TestBlindRV029','RV-029'),('usememos__memos','./server/api/v1','TestBlindRV014','RV-014'),('usememos__memos','./server/api/v1','TestBlindRV026','RV-026'),('sysadminsmedia__homebox/backend','./internal/data/repo','TestBlindRV015','RV-015')]
def run(job):
 with (out/job[3]/'orchestration.log').open('w') as f:r=subprocess.run(['python3',str(out/'run_harness.py'),*job],stdout=f,stderr=subprocess.STDOUT)
 print(job[3],r.returncode,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,jobs))

import pathlib,json,shutil,subprocess,concurrent.futures
out=pathlib.Path(__file__).resolve().parent;c=out/'copies'
def preserve(id,path,reason,fn):
 d=out/id;a=d/'attempt1';a.mkdir(exist_ok=True)
 for p in list(d.iterdir()):
  if p.is_file() and (p.suffix in ('.log','.cover') or p.name.endswith('.command.json') or p.name=='build_command.json'):shutil.move(str(p),str(a/p.name))
 p=c/path;s=p.read_text(encoding='utf-8-sig');(a/'harness.go').write_text(s);p.write_text(fn(s));(d/'repair.json').write_text(json.dumps({'repair_number':1,'reason':reason},indent=2))
preserve('RV-015','sysadminsmedia__homebox/backend/internal/data/repo/blind_rv015_test.go','Seed required EntityType edge revealed by Ent validation before target.',lambda s:s.replace('entity,e:=cl.Entity.Create()', 'et,e:=cl.EntityType.Create().SetName("item").SetGroup(g).SetIsLocation(false).Save(ctx);if e!=nil{t.Fatal(e)};entity,e:=cl.Entity.Create().SetEntityType(et)'))
preserve('RV-018','apache__answer/internal/service/activity/blind_batch02_test.go','Use valid full-length question ID >=10^16; source uid.DeShortID interprets smaller numeric IDs as short IDs. Initial failure occurred before target.',lambda s:s.replace('10010001','10010000000000001'))
(out/'RV-028/plan_amendment.json').write_text(json.dumps({'before_execution':True,'shared_harness_adjustment':'Use >=10^16 full numeric question ID in shared harness per source uid.DeShortID (discovered RV018 initial attempt); RV028 has not executed.'},indent=2))
jobs=[('sysadminsmedia__homebox/backend','./internal/data/repo','TestBlindRV015','RV-015'),('apache__answer','./internal/service/activity','TestBlindRV018','RV-018'),('apache__answer','./internal/service/activity','TestBlindRV028','RV-028')]
def run(job):
 with (out/job[3]/'orchestration.log').open('w') as f:r=subprocess.run(['python3',str(out/'run_harness.py'),*job],stdout=f,stderr=subprocess.STDOUT)
 print(job[3],r.returncode,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,jobs))

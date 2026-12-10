import pathlib,json,datetime,shutil
B=pathlib.Path(__file__).resolve().parent;d=B/'RV-078';h=B/'copies/cloudreve__Cloudreve/application/migrator/blind_rv078_test.go'
a=d/'attempt1';a.mkdir(exist_ok=False);shutil.copy2(h,a/'executed_harness.go')
for p in list(d.iterdir()):
 if p.name in ('build.log','build_command.json','harness.test','orchestration.log') or p.name.startswith('n1_r1'):shutil.move(str(p),a/p.name)
s=h.read_text();s=s.replace('cl:=ent.NewClient(ent.Driver(es.OpenDB(dialect.SQLite,raw)))','raw.SetMaxOpenConns(1);if _,e=raw.Exec("PRAGMA foreign_keys=ON");e!=nil{t.Fatal(e)};cl:=ent.NewClient(ent.Driver(es.OpenDB(dialect.SQLite,raw)))');h.write_text(s)
(d/'repair.json').write_text(json.dumps({'repair_number':1,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'initial_failure':'Schema.Create rejects SQLite foreign_keys pragma off before target','repair':'enable foreign_keys on real single connection before original Ent Schema.Create; no production source changed','no_further_retry':True},indent=2))
# Prospective correction to unexecuted071 based on pinned schema prerequisite, not a runtime retry.
p=B/'copies/cloudreve__Cloudreve/inventory/blind_rv071_test.go';s=p.read_text();s=s.replace('raw.SetMaxOpenConns(1);cl:=','raw.SetMaxOpenConns(1);if _,e=raw.Exec("PRAGMA foreign_keys=ON");e!=nil{t.Fatal(e)};cl:=');p.write_text(s)
(B/'RV-071/pre_execution_amendment.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reason':'Ent SQLite schema requires FK pragma before creation; source/harness prerequisite observed in own078','change':'enable FK on single connection before Schema.Create, still before first071 execution','retry_count':0},indent=2))

import pathlib,json,shutil,subprocess,concurrent.futures
out=pathlib.Path(__file__).resolve().parent;c=out/'copies';p=c/'AlistGo__alist/drivers/139/blind_rv019_test.go';p.write_text(p.read_text(encoding='utf-8-sig').replace('"testing";','"testing";"time";'))
d=out/'RV-020';a=d/'attempt1';a.mkdir(exist_ok=True)
for p in list(d.iterdir()):
 if p.is_file() and (p.suffix in ('.log','.cover') or p.name.endswith('.command.json') or p.name=='build_command.json'):shutil.move(str(p),str(a/p.name))
p=c/'semaphoreui__semaphore/services/project/blind_rv020_test.go';s=p.read_text(encoding='utf-8-sig');(a/'harness.go').write_text(s);p.write_text(s.replace('s:=&sq.SqlDb{}','s:=sq.CreateDb(util.DbDriverSQLite)'));(d/'repair.json').write_text(json.dumps({'repair_number':1,'reason':'Source CreateDb initializes internal dialect used by GetMigrations; zero struct incorrectly selected non-SQLite migration sequence. Use normal constructor, fresh isolated DB.'},indent=2))
jobs=[('semaphoreui__semaphore','./services/project','TestBlindRV020','RV-020'),('AlistGo__alist','./drivers/139','TestBlindRV019','RV-019')]
def run(job):
 with (out/job[3]/'orchestration.log').open('w') as f:r=subprocess.run(['python3',str(out/'run_harness.py'),*job],stdout=f,stderr=subprocess.STDOUT)
 print(job[3],r.returncode,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,jobs))

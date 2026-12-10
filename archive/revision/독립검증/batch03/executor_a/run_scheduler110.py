import pathlib,json,os,subprocess,concurrent.futures,shutil
b=pathlib.Path(__file__).resolve().parent
subprocess.run(['python3',str(b/'run_job.py'),'scheduler110'],check=True)
binary=pathlib.Path('/tmp/rv_executor_a_batch03/scheduler110/test.bin')
if not binary.exists():raise SystemExit(0)
env=os.environ|{'GOMAXPROCS':'2','TMPDIR':str(b/'gotmp')}
def run(pair):
 n,rep=pair;o=b/'RV-110';cover=o/f'n{n}_r{rep}.cover';args=[str(binary),'-test.run=^TestRV110$','-test.v','-test.count=1','-test.timeout=25m','-test.coverprofile='+str(cover)];r=subprocess.run(args,cwd=b/'copies/semaphoreui__semaphore',env=env|{'RV_N':str(n)},capture_output=True,text=True);(o/f'n{n}_r{rep}.log').write_text(r.stdout+r.stderr);record={'n':n,'rep':rep,'args':args,'exit':r.returncode};(o/f'n{n}_r{rep}.command.json').write_text(json.dumps(record));print(n,rep,r.returncode,flush=True);return record
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:records=list(pool.map(run,[(n,r) for n in [1,5,20] for r in [1,2]]))
(b/'RV-110/runs.json').write_text(json.dumps(records,indent=2))

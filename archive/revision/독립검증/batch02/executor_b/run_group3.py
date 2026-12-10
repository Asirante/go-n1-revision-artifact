import pathlib,subprocess,concurrent.futures
out=pathlib.Path(__file__).resolve().parent
jobs=[('Cloudreve__Cloudreve','./pkg/filemanager/driver/obs','TestBlindRV024','RV-024'),('semaphoreui__semaphore','./services/project','TestBlindRV020','RV-020')]
def run(job):
 with (out/job[3]/'orchestration.log').open('w') as f:r=subprocess.run(['python3',str(out/'run_harness.py'),*job],stdout=f,stderr=subprocess.STDOUT)
 print(job[3],r.returncode,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,jobs))

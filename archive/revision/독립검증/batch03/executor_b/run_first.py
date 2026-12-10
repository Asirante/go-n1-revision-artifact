import pathlib,subprocess
out=pathlib.Path(__file__).resolve().parent
jobs=[('go-admin-team__go-admin','./app/admin/service','TestBlindRV049','RV-049'),('cloudreve__Cloudreve','./pkg/filemanager/workflows','TestBlindRV050','RV-050'),('cloudreve__Cloudreve','./pkg/filemanager/fs','TestBlindRV051','RV-051')]
for job in jobs:
 with (out/job[3]/'orchestration.log').open('w') as f:r=subprocess.run(['python3',str(out/'run_harness.py'),*job],stdout=f,stderr=subprocess.STDOUT)
 print(job[3],r.returncode,flush=True)

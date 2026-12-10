import pathlib,subprocess
out=pathlib.Path(__file__).resolve().parent
for job in [('apache__answer','./internal/controller/template_render','TestBlindRV052','RV-052'),('usememos__memos','./store/db/sqlite','TestBlindRV053','RV-053')]:
 with (out/job[3]/'orchestration.log').open('w') as f:r=subprocess.run(['python3',str(out/'run_harness.py'),*job],stdout=f,stderr=subprocess.STDOUT)
 print(job[3],r.returncode,flush=True)

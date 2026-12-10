import pathlib,subprocess,os,json
b=pathlib.Path(__file__).resolve().parent;o=b/'RV-002';logs=[]
for n in [1,5,20]:
 for rep in [1,2]:
  args=[str(o/'test.bin'),'-test.run=^TestRV002$','-test.v','-test.count=1','-test.coverprofile='+str(o/f'n{n}_r{rep}.cover')];r=subprocess.run(args,cwd=b/'copies/apache__answer',env=os.environ|{'RV_N':str(n)},capture_output=True,text=True);(o/f'n{n}_r{rep}.log').write_text(r.stdout+r.stderr);logs.append({'command':args,'n':n,'rep':rep,'exit':r.returncode});print(n,rep,r.returncode,flush=True)
  if r.returncode:print((r.stdout+r.stderr)[-2500:],flush=True);break
 if r.returncode:break
(o/'runs.json').write_text(json.dumps(logs,indent=2))

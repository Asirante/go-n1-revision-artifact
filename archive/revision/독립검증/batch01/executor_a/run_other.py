import pathlib,subprocess,os,json
b=pathlib.Path(__file__).resolve().parent
for pkt,repo,ns in [('RV-003','cloudreve__Cloudreve',[1,5,20]),('RV-004','songquanpeng__one-api',[17]),('RV-006','writefreely__writefreely',[1,5,20])]:
 logs=[]
 for n in ns:
  for rep in [1,2]:
   o=b/pkt;args=[str(o/'test.bin'),'-test.run=^Test'+pkt.replace('-','')+'$','-test.v','-test.count=1','-test.coverprofile='+str(o/f'n{n}_r{rep}.cover')];r=subprocess.run(args,cwd=b/'copies'/repo,env=os.environ|{'RV_N':str(n)},capture_output=True,text=True);(o/f'n{n}_r{rep}.log').write_text(r.stdout+r.stderr);logs.append({'command':args,'n':n,'rep':rep,'exit':r.returncode});print(pkt,n,rep,r.returncode,flush=True)
   if r.returncode: print((r.stdout+r.stderr)[-1500:],flush=True);break
  if r.returncode:break
 (b/pkt/'runs.json').write_text(json.dumps(logs,indent=2))

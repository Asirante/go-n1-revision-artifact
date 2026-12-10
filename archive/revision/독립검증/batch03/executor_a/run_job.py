import pathlib,json,os,subprocess,sys,shutil,hashlib
b=pathlib.Path(__file__).resolve().parent;job=json.loads((b/(sys.argv[1]+'.job.json')).read_text(encoding='utf-8-sig'));repo=b/'copies'/job['repo'];out=b/job['name'];out.mkdir(exist_ok=True)
for d in ['gocache','gotmp']:(b/d).mkdir(exist_ok=True)
env=os.environ|{'GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','GOCACHE':str(b/'gocache'),'GOTMPDIR':str(b/'gotmp'),'TMPDIR':str(b/'gotmp'),'GOMODCACHE':'/home/researcher/go/pkg/mod','GOMAXPROCS':'4','RV_REPO':str(repo)}
args=['/home/researcher/.local/go/bin/go','test','-c','-vet=off','-p=4','-covermode=count','-coverpkg='+job['coverpkg'],'-o',str(out/'test.bin'),job['pkg']];(out/'build_command.json').write_text(json.dumps({'args':args,'env':{k:v for k,v in env.items() if k.startswith('GO') or k in ['TMPDIR','RV_REPO']}}));r=subprocess.run(args,cwd=repo/job.get('module_dir','.'),env=env,capture_output=True,text=True);(out/'build.log').write_text(r.stdout+r.stderr);print(job['name'],'build',r.returncode,(r.stdout+r.stderr)[-2500:],flush=True)
if r.returncode:sys.exit(0)
runtime_dir=pathlib.Path('/tmp/rv_executor_a_batch03')/job['name'];runtime_dir.mkdir(parents=True,exist_ok=True);runtime_binary=runtime_dir/'test.bin';shutil.copyfile(out/'test.bin',runtime_binary);runtime_binary.chmod(0o700);source_hash=hashlib.sha256((out/'test.bin').read_bytes()).hexdigest();runtime_hash=hashlib.sha256(runtime_binary.read_bytes()).hexdigest();assert source_hash==runtime_hash;(out/'runtime_binary.json').write_text(json.dumps({'source':str(out/'test.bin'),'runtime':str(runtime_binary),'sha256':source_hash,'purpose':'Identical binary copied to task-only Linux tmp to avoid mounted-drive executable loading latency. No test repeated; working directory/env/arguments unchanged except executable path.'},indent=2))
for case in job['cases']:
 records=json.loads((b/case['packets'][0]/'runs.json').read_text()) if case.get('resume') else []
 for n in [1,5,20]:
  if case.get('only_runs') and n not in [x[0] for x in case['only_runs']]:continue
  for rep in [1,2]:
   if case.get("only_runs") and [n,rep] not in case["only_runs"]:continue
   args=[str(runtime_binary),'-test.run=^'+case['test']+'$','-test.v','-test.count=1','-test.coverprofile='+str(out/(case['test']+f'_n{n}_r{rep}.cover'))];rr=subprocess.run(args,cwd=repo/job.get('module_dir','.'),env=env|{'RV_N':str(n)},capture_output=True,text=True);txt=rr.stdout+rr.stderr;records.append({'n':n,'rep':rep,'args':args,'exit':rr.returncode});print(case['packets'],n,rep,rr.returncode,flush=True)
   for pkt in case['packets']:
    o=b/pkt;(o/f'n{n}_r{rep}.log').write_text(txt);cp=out/(case['test']+f'_n{n}_r{rep}.cover');
    if cp.exists():shutil.copyfile(cp,o/f'n{n}_r{rep}.cover')
   if rr.returncode:print(txt[-2000:],flush=True);break
  if rr.returncode:break
 for pkt in case['packets']:(b/pkt/'runs.json').write_text(json.dumps(records,indent=2))


import pathlib,json,shutil,datetime,subprocess,os,sys,hashlib,re
B=pathlib.Path(__file__).resolve().parent;d=B/'RV-066';repo=B/'copies/knadh__listmonk';h=repo/'cmd/blind_rv066_test.go';a=d/'attempt1';a.mkdir(exist_ok=False);shutil.copy2(h,a/'executed_harness.go')
for p in list(d.iterdir()):
 if p.name in ('build.log','build_command.json','harness.test','orchestration.log') or p.name.startswith('n1_r1'):shutil.move(str(p),a/p.name)
name=f'rv066_bootstrap_{os.getpid()}'
cfg=(repo/'config.toml.sample').read_text()
for key,val in [('host','"127.0.0.1"'),('port','58432'),('user','"postgres"'),('password','"review-local-only"'),('database',f'"{name}"'),('ssl_mode','"disable"')]:
 cfg=re.sub(r'(?m)^'+key+r'\s*=.*$',key+' = '+val,cfg)
cfg=re.sub(r'(?m)^address\s*=.*$','address = "127.0.0.1:0"',cfg)
(repo/'config.toml').write_text(cfg)
asset=repo/'frontend/dist/index.html';asset.parent.mkdir(parents=True,exist_ok=True);asset.write_text('<!doctype html><title>Isolated build fixture</title>')
(d/'repair.json').write_text(json.dumps({'repair_number':1,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'initial_failure':'cmd/main.go package init exits before test because config.toml absent','repair':'provide isolated real config and fresh dedicated bootstrap PostgreSQL; run unchanged original --install --yes before test processes; normal init queries/schema check remain intact; requested test still uses its own per-process database','generated_ui_asset':{'path':str(asset),'sha256':hashlib.sha256(asset.read_bytes()).hexdigest(),'purpose':'initFS only; UI never served'},'bootstrap_db':name,'no_further_retry':True},indent=2))
env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(B/'gocache'),GOTMPDIR=str(B/'gotmp'),TMPDIR=str(B/'tmp'))
def run(label,cmd):
 with (d/(label+'.log')).open('w') as f:r=subprocess.run(cmd,cwd=repo,env=env,stdout=f,stderr=subprocess.STDOUT)
 (d/(label+'.command.json')).write_text(json.dumps({'cmd':cmd,'cwd':str(repo),'exit':r.returncode},indent=2));return r.returncode
created=False
try:
 if run('bootstrap_create',['/home/researcher/.local/go/bin/go','run',str(d/'bootstrap.go'),'CREATE',name]):sys.exit(1)
 created=True
 if run('bootstrap_install',[str(a/'harness.test'),'--install','--yes']):sys.exit(1)
 sys.exit(run('orchestration',[sys.executable,str(B/'run_harness.py'),'knadh__listmonk','./cmd','TestBlindRV066','RV-066']))
finally:
 if created:run('bootstrap_drop',['/home/researcher/.local/go/bin/go','run',str(d/'bootstrap.go'),'DROP',name])

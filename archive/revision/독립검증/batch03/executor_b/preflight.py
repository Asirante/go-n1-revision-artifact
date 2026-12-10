import pathlib,json,os,subprocess,concurrent.futures,hashlib,shutil,datetime
out=pathlib.Path(__file__).resolve().parent;old=out.parents[1]/'batch02/executor_b';asset=old/'copies/cloudreve__Cloudreve/application/statics/assets.zip';dest=out/'copies/cloudreve__Cloudreve/application/statics/assets.zip';shutil.copyfile(asset,dest)
(out/'initial_environment.json').write_text(json.dumps({'saved_before_build':True,'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'generated_asset':{'source':str(asset),'target':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'reason':'Prospective reuse of own prior documented missing-embed setup. Inert frontend ZIP; app targets do not serve frontend. No production Go edited.','members':['assets/build/index.html','assets/build/version.json']},'cache':'new batch03 GOCACHE and temp dirs','prior_exposure':'batch02 exposure_log.json new fixture-type disclosure only'},indent=2))
env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(out/'gocache'),GOTMPDIR=str(out/'gotmp'),TMPDIR=str(out/'tmp'))
for k in ('GOCACHE','GOTMPDIR','TMPDIR'):pathlib.Path(env[k]).mkdir(exist_ok=True)
jobs={}
for i in range(49,90):
 d=out/f'RV-{i:03}';p=json.loads((d/'packet.json').read_text());mod=p.get('module_dir','.');file=pathlib.PurePosixPath(p['file']);pkg=str(file.parent)
 if mod!='.' and pkg.startswith(mod+'/'):pkg=pkg[len(mod)+1:]
 key=(p['repository'],mod,pkg);jobs.setdefault(key,[]).append(d.name)
def run(item):
 (repo,mod,pkg),ids=item;d=out/ids[0];cwd=out/'copies'/repo.replace('/','__')/mod;cmd=['/home/researcher/.local/go/bin/go','test','-c','-p','1','-vet=off','-o',str(d/'preflight.test'),'./'+pkg]
 log={'cmd':cmd,'cwd':str(cwd),'env':{k:env[k] for k in ('GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOCACHE','GOTMPDIR','TMPDIR')},'shared_packets':ids}
 for id in ids:(out/id/'preflight_command.json').write_text(json.dumps(log,indent=2))
 with (d/'preflight.log').open('w') as f:r=subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
 for id in ids[1:]:shutil.copyfile(d/'preflight.log',out/id/'preflight.log')
 print(ids,'preflight',r.returncode,flush=True)
 return {'packets':ids,'exit':r.returncode}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:res=list(pool.map(run,jobs.items()))
(out/'preflight_status.json').write_text(json.dumps(res,indent=2))

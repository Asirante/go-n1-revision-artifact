import pathlib,os,subprocess,json,sys,time
out=pathlib.Path(__file__).resolve().parent
key=sys.argv[1];pkg=sys.argv[2];name=sys.argv[3];packet=sys.argv[4]
repo=out/'copies'/key;d=out/packet;env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(out/'gocache'),GOTMPDIR=str(out/'gotmp'),TMPDIR=str(out/'tmp'))
for k in ('GOCACHE','GOTMPDIR','TMPDIR'):pathlib.Path(env[k]).mkdir(exist_ok=True)
cmd=['/home/researcher/.local/go/bin/go','test','-c','-p','2','-vet=off','-covermode=count','-o',str(d/'harness.test'),pkg]
if len(sys.argv)>5:cmd[2:2]=['-coverpkg',sys.argv[5]]
(d/'build_command.json').write_text(json.dumps({'cmd':cmd,'cwd':str(repo),'env':{k:env[k] for k in ('GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOCACHE','GOTMPDIR','TMPDIR')}} ,indent=2))
with (d/'build.log').open('w') as f: result=subprocess.run(cmd,cwd=repo,env=env,stdout=f,stderr=subprocess.STDOUT)
print(packet,'build',result.returncode,flush=True)
if result.returncode:print((d/'build.log').read_text()[-5000:]);sys.exit(result.returncode)
for n in ((8,10,15) if packet=="RV-017" else (1,5,20)):
 for rep in (1,2):
  env['BLIND_N']=str(n);env['BLIND_PLATFORM']={8:'android',10:'pc',15:'web'}.get(n,'');cmd=[str(d/'harness.test'),'-test.run','^'+name+'$','-test.v','-test.timeout=90s','-test.coverprofile='+str(d/f'n{n}_r{rep}.cover')];started=time.time()
  with (d/f'n{n}_r{rep}.log').open('w') as f:r=subprocess.run(cmd,cwd=repo,env=env,stdout=f,stderr=subprocess.STDOUT)
  (d/f'n{n}_r{rep}.command.json').write_text(json.dumps({'cmd':cmd,'N':n,'rep':rep,'exit':r.returncode,'duration':time.time()-started},indent=2));print(packet,n,rep,r.returncode,flush=True)
  if r.returncode:print((d/f'n{n}_r{rep}.log').read_text()[-5000:]);sys.exit(r.returncode)

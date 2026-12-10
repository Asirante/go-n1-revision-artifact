import pathlib,os,subprocess,json,sys,time,hashlib
out=pathlib.Path(__file__).resolve().parent
key=sys.argv[1];pkg=sys.argv[2];name=sys.argv[3];packet=sys.argv[4]
repo=out/'copies'/key;d=out/packet;env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(out/'gocache'),GOTMPDIR=str(out/'gotmp'),TMPDIR=str(out/'tmp'))
for k in ('GOCACHE','GOTMPDIR','TMPDIR'):pathlib.Path(env[k]).mkdir(exist_ok=True)
cmd=['/home/researcher/.local/go/bin/go','test','-c','-p','2','-vet=off','-covermode=count','-o',str(d/'harness.test'),pkg]
if len(sys.argv)>5:cmd[2:2]=['-coverpkg',sys.argv[5]]
(d/'build_command.json').write_text(json.dumps({'cmd':cmd,'cwd':str(repo),'env':{k:env[k] for k in ('GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOCACHE','GOTMPDIR','TMPDIR')}} ,indent=2))
reuse=out/'RV-055'
if key=='casdoor__casdoor' and packet in ('RV-059','RV-083','RV-089') and (reuse/'executed_harness.go').exists() and (reuse/'executed_harness.go').read_bytes()==(repo/'object/blind_casdoor_test.go').read_bytes():
 if (d/'harness.test').exists():(d/'harness.test').unlink()
 os.link(reuse/'harness.test',d/'harness.test')
 meta=json.loads((d/'build_command.json').read_text());meta['command_executed']=False;meta['reuse']={'from':'RV-055/harness.test','source_harness_sha256':hashlib.sha256((reuse/'executed_harness.go').read_bytes()).hexdigest(),'binary_sha256':hashlib.sha256((reuse/'harness.test').read_bytes()).hexdigest(),'basis':'Same pinned production package and unchanged complete shared harness containing all four test functions; copied originals unchanged. Reuse is only compilation reuse, per-packet test process and coverage remain separate.'};(d/'build_command.json').write_text(json.dumps(meta,indent=2));(d/'build.log').write_text('Reused identical compiled shared harness via hard link; see build_command.json.\n');result=subprocess.CompletedProcess(cmd,0)
else:
 with (d/'build.log').open('w') as f: result=subprocess.run(cmd,cwd=repo,env=env,stdout=f,stderr=subprocess.STDOUT)
print(packet,'build',result.returncode,flush=True)
if result.returncode:print((d/'build.log').read_text()[-5000:]);sys.exit(result.returncode)
for n in ((8,10,15) if packet=="RV-017" else (1,5,20)):
 for rep in (1,2):
  env['BLIND_N']=str(n);env['BLIND_PLATFORM']={8:'android',10:'pc',15:'web'}.get(n,'');cmd=[str(d/'harness.test'),'-test.run','^'+name+'$','-test.v','-test.timeout=90s','-test.coverprofile='+str(d/f'n{n}_r{rep}.cover')];started=time.time()
  with (d/f'n{n}_r{rep}.log').open('w') as f:r=subprocess.run(cmd,cwd=repo,env=env,stdout=f,stderr=subprocess.STDOUT)
  (d/f'n{n}_r{rep}.command.json').write_text(json.dumps({'cmd':cmd,'N':n,'rep':rep,'exit':r.returncode,'duration':time.time()-started},indent=2));print(packet,n,rep,r.returncode,flush=True)
  if r.returncode:print((d/f'n{n}_r{rep}.log').read_text()[-5000:]);sys.exit(r.returncode)

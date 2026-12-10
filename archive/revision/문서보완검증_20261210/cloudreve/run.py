from pathlib import Path
import os,subprocess,json,time,sys,hashlib
OUT=Path(__file__).resolve().parent
H=OUT.parent.parent
env=os.environ.copy()
tmp=Path('/tmp/msdiq-document-rv022');tmp.mkdir(exist_ok=True)
env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',
           GOCACHE=str(H/'독립검증/batch02/executor_a/gocache'),TMPDIR=str(tmp),GOTMPDIR=str(tmp),GOMEMLIMIT='2GiB',GOMAXPROCS='2')
attempt=OUT/('attempt'+sys.argv[1]);attempt.mkdir(exist_ok=False)
cmd=['/home/researcher/.local/go/bin/go','test','-c','-p=1','-vet=off','-covermode=count',
     '-coverpkg=github.com/cloudreve/Cloudreve/v4/pkg/filemanager/manager,github.com/cloudreve/Cloudreve/v4/pkg/filemanager/fs/dbfs',
     '-o',str(attempt/'harness.test'),'./pkg/filemanager/manager']
(attempt/'build_command.json').write_text(json.dumps({'cmd':cmd,'cwd':str(OUT/'copy'),'env':{k:env[k] for k in ['GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOCACHE','TMPDIR','GOTMPDIR','GOMEMLIMIT','GOMAXPROCS']}},indent=2))
with (attempt/'build.log').open('w') as f: r=subprocess.run(cmd,cwd=OUT/'copy',env=env,stdout=f,stderr=subprocess.STDOUT,timeout=600)
print('build_exit',r.returncode,flush=True)
if r.returncode: print((attempt/'build.log').read_text()[-2500:]);sys.exit(r.returncode)
runs=[]
for n in [1,5,20]:
 for rep in [1,2]:
  name=f'n{n}_r{rep}';env['RV_N']=str(n)
  cmd=[str(attempt/'harness.test'),'-test.run=^TestDocumentedRV022$','-test.v','-test.timeout=90s','-test.coverprofile='+str(attempt/(name+'.cover'))]
  start=time.time()
  with (attempt/(name+'.log')).open('w') as f:r=subprocess.run(cmd,cwd=OUT/'copy',env=env,stdout=f,stderr=subprocess.STDOUT,timeout=100)
  record={'N':n,'rep':rep,'cmd':cmd,'exit':r.returncode,'seconds':time.time()-start,'log':name+'.log','coverage':name+'.cover'};runs.append(record)
  (attempt/'runs.json').write_text(json.dumps(runs,indent=2))
  print(name,r.returncode,flush=True)
  if r.returncode: print((attempt/(name+'.log')).read_text()[-3000:]);sys.exit(r.returncode)
manifest=json.loads((OUT/'pinned_source_manifest.json').read_text())
diff=[name for name,value in manifest['files'].items() if hashlib.sha256((OUT/'copy'/name).read_bytes()).hexdigest()!=value]
(attempt/'source_integrity.json').write_text(json.dumps({'commit':manifest['commit'],'changed_pinned_files':diff},indent=2))
assert not diff

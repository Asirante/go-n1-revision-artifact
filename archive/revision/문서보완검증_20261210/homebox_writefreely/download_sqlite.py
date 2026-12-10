from pathlib import Path
import subprocess,os,json,hashlib,datetime
B=Path(__file__).resolve().parent;H=B.parent.parent;D=B/'RV-012/dependency';D.mkdir(exist_ok=False)
pin=H/'후속검증_20261210/homebox/copies/writefreely__writefreely'
before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [pin/'go.mod',pin/'go.sum']}
mod='github.com/mattn/go-sqlite3';version='v1.14.28'
expected={line.split()[1]:line.split()[2] for line in (pin/'go.sum').read_text().splitlines() if line.startswith(mod+' '+version)}
assert version in expected and version+'/go.mod' in expected
env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='https://proxy.golang.org',GOSUMDB='sum.golang.org',GOMODCACHE=str(B/'cache/download_modules'),GOPRIVATE='',GONOSUMDB='',GONOPROXY='',GOTELEMETRY='off')
cmd=['/home/researcher/.local/go/bin/go','mod','download','-json',mod+'@'+version]
meta=dict(command=cmd,cwd=str(B),started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),environment={k:env[k] for k in ['GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOPRIVATE','GONOSUMDB','GONOPROXY','GOTELEMETRY']},expected_sums=expected)
(D/'command.json').write_text(json.dumps(meta,indent=2))
try:
 r=subprocess.run(cmd,cwd=B,env=env,capture_output=True,text=True,timeout=180)
 (D/'stdout.json').write_text(r.stdout);(D/'stderr.log').write_text(r.stderr)
 meta['exit_code']=r.returncode
 if r.returncode==0:
  got=json.loads(r.stdout);assert got['Sum']==expected[version] and got['GoModSum']==expected[version+'/go.mod']
  meta.update(exact_version=True,go_sum_matches=True,official_sumdb_enabled=True,zip_sha256=hashlib.sha256(Path(got['Zip']).read_bytes()).hexdigest())
except subprocess.TimeoutExpired:
 meta.update(exit_code='timeout',exact_version=False)
meta['pinned_mod_sum_unchanged']=all(hashlib.sha256((pin/k).read_bytes()).hexdigest()==v for k,v in before.items())
meta['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
(D/'command.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({k:meta.get(k) for k in ['exit_code','exact_version','go_sum_matches','official_sumdb_enabled','pinned_mod_sum_unchanged']}))

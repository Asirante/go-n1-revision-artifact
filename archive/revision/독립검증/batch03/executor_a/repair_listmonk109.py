import pathlib,json,shutil,subprocess,os
b=pathlib.Path(__file__).resolve().parent;r=b/'copies/knadh__listmonk';o=b/'RV-109';a=o/'attempt1';a.mkdir(exist_ok=True)
for name in ['harness.go.txt','n1_r1.log','runs.json']:
 p=o/name
 if p.exists():shutil.copy2(p,a/name)
(o/'repair.txt').write_text('Sole environment repair: cmd package init executes full normal config/DB/assets initialization before Go tests. First runtime exits missing config.toml before target. Provide own isolated bootstrap DB with original schema and current migration marker, local config and frontend placeholder (not rendered). Original init remains unmodified. Measured handler still uses separate per-process DB.\n')
helper=r/'rv_bootstrap';helper.mkdir(exist_ok=True)
(helper/'main.go').write_text('''package main
import("database/sql";"fmt";"os";_ "github.com/lib/pq")
func check(e error){if e!=nil{panic(e)}}
func main(){name:=os.Args[2];root:="host=127.0.0.1 port=58432 user=postgres password=review-local-only sslmode=disable ";a,e:=sql.Open("postgres",root+"dbname=postgres");check(e);defer a.Close();if os.Args[1]=="drop"{_,e=a.Exec("DROP DATABASE "+name);check(e);return};_,e=a.Exec("CREATE DATABASE "+name);check(e);d,e:=sql.Open("postgres",root+"dbname="+name);check(e);defer d.Close();s,e:=os.ReadFile("schema.sql");check(e);_,e=d.Exec(string(s));check(e);_,e=d.Exec(`INSERT INTO settings(key,value) VALUES('migrations','["v6.2.0"]') ON CONFLICT(key) DO UPDATE SET value=EXCLUDED.value`);check(e);fmt.Println("bootstrap schema ready",name)}
''')
(r/'frontend/dist').mkdir(parents=True,exist_ok=True);(r/'frontend/dist/index.html').write_text('<!doctype html><title>Unused validation asset</title>')
name='rv_a_109_bootstrap_'+str(os.getpid())
(r/'config.toml').write_text('[app]\naddress="127.0.0.1:0"\n[db]\nhost="127.0.0.1"\nport=58432\nuser="postgres"\npassword="REDACTED_cb25cac4607a"\ndatabase="'+name+'"\nssl_mode="disable"\nmax_open=5\nmax_idle=2\nmax_lifetime="300s"\n')
env=os.environ|{'GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','GOMODCACHE':'/home/researcher/go/pkg/mod','GOCACHE':str(b/'gocache'),'GOTMPDIR':str(b/'gotmp'),'GOMAXPROCS':'4'}
cmd=['/home/researcher/.local/go/bin/go','build','-p=4','-o',str(b/'listmonk109/bootstrap.bin'),'./rv_bootstrap'];log=[]
rr=subprocess.run(cmd,cwd=r,env=env,capture_output=True,text=True);log.append({'args':cmd,'exit':rr.returncode,'output':rr.stdout+rr.stderr});assert rr.returncode==0,rr.stderr
runtime=pathlib.Path('/tmp/rv_executor_a_batch03/listmonk109/bootstrap.bin');shutil.copyfile(b/'listmonk109/bootstrap.bin',runtime);runtime.chmod(0o700)
try:
 cmd=[str(runtime),'setup',name];rr=subprocess.run(cmd,cwd=r,env=env,capture_output=True,text=True);log.append({'args':cmd,'exit':rr.returncode,'output':rr.stdout+rr.stderr});assert rr.returncode==0,rr.stderr
 subprocess.run(['python3',str(b/'run_job.py'),'listmonk109'],check=True)
finally:
 cmd=[str(runtime),'drop',name];rr=subprocess.run(cmd,cwd=r,env=env,capture_output=True,text=True);log.append({'args':cmd,'exit':rr.returncode,'output':rr.stdout+rr.stderr});(o/'bootstrap_commands.json').write_text(json.dumps(log,indent=2))

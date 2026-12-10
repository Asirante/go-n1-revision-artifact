from pathlib import Path
import subprocess,json,datetime,hashlib,sqlite3,os
O=Path(__file__).resolve().parent;W='/mnt/d/'+str(O.relative_to(Path('D:/'))).replace('\\','/')
native=subprocess.check_output(['wsl','-e','mktemp','-d','/tmp/msdiq-answer-rv088-n1-XXXXXXXX']).decode().strip()
assert native.startswith('/tmp/msdiq-answer-rv088-n1-')
record={'recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'simple_repair_number':1,'applies_to':'RV088 N1 historical initialization only','initial_failure_log':'runs088/N1_repeat1/historical_init.log','initial_exit_code':2,'initial_timeout_seconds':90,'cause_observed':'SQLite Xfsync / fsync on /mnt/d during original historical Mentor.initDefaultBadges INSERT; no target Migrate was started','change':'Only initial SQLite database location moves from Windows mount to Linux-native temporary directory. Same historical binary, same InitDB inputs, same 90s timeout, same schema/data code. Fully closed resulting DB copied byte-for-byte to new run directory before original pinned target execution.','native_directory':native,'preserve_failed_directory':'runs088/N1_repeat1','further_repairs_allowed':False,'existing_N20_N5_reexecuted':False}
(O/'RV088_repair1_plan.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
env={'GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','GOMAXPROCS':'4'}
def run(args,name,extra):
 cmd=['wsl','-e','env']+[k+'='+v for k,v in (env|extra).items()]+args
 (O/(name+'.command.json')).write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':cmd},indent=2))
 with (O/(name+'.log')).open('wb') as f:r=subprocess.run(cmd,cwd=O/'copy088',stdout=f,stderr=subprocess.STDOUT)
 print(name,r.returncode,flush=True);return r.returncode
for rep in [1,2]:
 name=f'runs088/N1_repeat{rep}_repair1';d=O/name;d.mkdir(exist_ok=False);db=native+f'/repeat{rep}.sqlite'
 if run([W+'/historical_init_N1.test','-test.run=^TestHistoricalNormalInit$','-test.v','-test.timeout=90s'],name+'/historical_init',{'ANSWER_OLD_DB':db}):raise SystemExit(1)
 raw=subprocess.check_output(['wsl','-e','cat',db]);(d/'historical_fixture.sqlite').write_bytes(raw);(d/'fixture.sqlite').write_bytes(raw)
 nativehash=subprocess.check_output(['wsl','-e','sha256sum',db]).decode().split()[0];assert hashlib.sha256(raw).hexdigest()==nativehash
 with sqlite3.connect('file:'+str((d/'fixture.sqlite').resolve())+'?mode=ro',uri=True) as c:obs={'sha256':nativehash,'native_source_path':db,'byte_for_byte_copy':True,'version':c.execute('select * from version').fetchall(),'site_info_types':c.execute('select type from site_info order by id').fetchall()}
 (d/'historical_fixture.json').write_text(json.dumps(obs,indent=2))
 if run([W+'/rv088.test','-test.run=^TestDocumentRV088$','-test.v','-test.timeout=90s','-test.coverprofile='+W+'/'+name+'/coverage.out'],name+'/migration',{'ANSWER_OUT':W+'/'+name,'ANSWER_N':'1'}):raise SystemExit(1)

from pathlib import Path
import sys,json,shutil,hashlib,os,subprocess
from datetime import datetime,timezone,timedelta
F=Path(__file__).resolve().parent;H=F.parent;O=F/'memos';C=O/'copy'
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def setup():
 if (O/'plan.json').exists():raise SystemExit('preserved')
 old=H/'독립검증/batch03/executor_a/copies/usememos__memos'
 dump(O/'plan.json',{'time':datetime.now(timezone(timedelta(hours=9))).isoformat(),'case':'RV-127','blinded':False,'prior_results_seen':True,'change':'Exercise source-supported parent references outside archive, one distinct existing parent per imported memo; original ImportMemoExport and all original mutation code.','rationale':'Existing simple-create run only observed post-insert same-row reads. Need distinguish pre-existing parent lookup from post-create hydration.','sizes':[1,5,20],'repetitions':2,'observations':['exact original importMemo168 coverage','query,args,stack under resolveMemo','same target row vs newly created child writes','source equality','report.Created and database child/parent counts'],'acceptance':'No predetermined label; judge C1-C4 from actual query attribution and state dependencies. Unsupported input/failure remains unresolved.','retry_limit':1,'environment':'owned local isolated MySQL; no network service, new dependencies or production source modification'})
 shutil.copytree(old,C,ignore=shutil.ignore_patterns('.git','node_modules','*.test','*.bin','rv_*_test.go','blind*_test.go'))
 text=(old/'server/api/v1/rv_blind_test.go').read_text(encoding='utf-8').replace('rv_a_127_','rv_fu_127_')
 text=text.replace('for j:=0;j<n;j++{rvCheck(t,w.WriteMemo(', 'for j:=0;j<n;j++{_,e=st.CreateMemo(context.Background(),&store.Memo{UID:fmt.Sprintf("rvparent%04d",j),CreatorID:1,Content:"Existing parent",Visibility:store.Private,RowStatus:store.Normal});rvCheck(t,e);rvCheck(t,w.WriteMemo(')
 text=text.replace('UID:fmt.Sprintf("rvmemo%04d",j),Creator:', 'UID:fmt.Sprintf("rvmemo%04d",j),Parent:fmt.Sprintf("rvparent%04d",j),Creator:')
 text=text.replace('if count!=n{t.Fatal(count)}','if count!=2*n{t.Fatal(count)};var children int;rvCheck(t,conn.QueryRow("SELECT COUNT(*) FROM memo WHERE parent_id IS NOT NULL").Scan(&children));if children!=n{t.Fatal("children",children)}')
 (C/'server/api/v1/rv_followup_test.go').write_text(text,encoding='utf-8')
 diffs=[str(p.relative_to(old)) for p in old.rglob('*.go') if not p.name.endswith('_test.go') and sha(p)!=sha(C/p.relative_to(old))];assert not diffs
 dump(O/'source_integrity.json',{'differences':diffs,'target_sha256':sha(C/'server/api/v1/user_service_memo_import.go'),'source':str(old)})
 print('prepared')
def repair():
 backup=O/'attempt0';backup.mkdir(exist_ok=False)
 for n in ['n1_r1.log','n1_r1.cover','n1_r1.command.json','runs.json','build_command.json','build.log']:shutil.copy2(O/n,backup/n)
 p=C/'server/api/v1/rv_followup_test.go';shutil.copy2(p,backup/p.name)
 text=p.read_text(encoding='utf-8');assert 'SELECT COUNT(*) FROM memo WHERE parent_id IS NOT NULL' in text
 text=text.replace('SELECT COUNT(*) FROM memo WHERE parent_id IS NOT NULL',"SELECT COUNT(*) FROM memo_relation WHERE type='COMMENT'")
 p.write_text(text,encoding='utf-8')
 dump(O/'repair.json',{'number':1,'maximum':1,'reason':'Original schema represents parent links in memo_relation(COMMENT), not memo.parent_id. App import and target executed successfully but postcondition query used nonexistent column. Correct assertion against actual relation table.','old_harness':sha(backup/p.name),'new_harness':sha(p)})
def run():
 env=os.environ.copy();env.update(GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOCACHE=str(H/'독립검증/batch03/executor_a/gocache'),GOMAXPROCS='2',RV_REPO=str(C))
 tmp=O/'tmp';tmp.mkdir(exist_ok=True);env.update(TMPDIR=str(tmp),GOTMPDIR=str(tmp))
 args=['/home/researcher/.local/go/bin/go','test','-c','-vet=off','-p=2','-covermode=count','-o',str(O/'test.bin'),'./server/api/v1']
 dump(O/'build_command.json',{'args':args,'cwd':str(C)})
 with (O/'build.log').open('w') as f:r=subprocess.run(args,cwd=C,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=600)
 print('build',r.returncode,flush=True)
 if r.returncode:return
 records=[]
 for n in [1,5,20]:
  for rep in [1,2]:
   env['RV_N']=str(n);stem=f'n{n}_r{rep}';args=[str(O/'test.bin'),'-test.run=^TestRV127$','-test.v','-test.timeout=60s','-test.coverprofile='+str(O/(stem+'.cover'))]
   dump(O/(stem+'.command.json'),{'args':args,'N':n,'repetition':rep,'cwd':str(C)})
   with (O/(stem+'.log')).open('w') as f:r=subprocess.run(args,cwd=C,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=75)
   records.append({'N':n,'repetition':rep,'exit':r.returncode,'log':stem+'.log'});dump(O/'runs.json',records);print(n,rep,r.returncode,flush=True)
   if r.returncode:return
if __name__=='__main__':{'setup':setup,'run':run,'repair':repair}[sys.argv[1]]()

from pathlib import Path
import subprocess,tarfile,io,json,datetime,hashlib
O=Path(__file__).resolve().parent
repo='/home/researcher/projects/go-n1/repos/apache__answer'
def git(*a):return subprocess.check_output(['wsl','-e','git','-C',repo,*a])
refs={20:'v1.1.2',5:'ce5aadf30dba2d7a9d01362a4e39af07c51030a2^',1:'98329f3b05949246bddaa83dd5651f590e7afae7^'}
entries=[]
for n,ref in refs.items():
 commit=git('rev-parse',ref+'^{commit}').decode().strip()
 text=git('show',commit+':internal/migrations/migrations.go').decode()
 count=sum(1 for line in text.splitlines() if line.strip().startswith('NewMigration('))
 assert count==36-n,(n,count)
 entries.append({'N':n,'reference':ref,'commit':commit,'normal_expected_version':count})
(O/'RV088_historical_plan.json').write_text(json.dumps({'recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'historical_baselines':entries,'procedure':'Build original historical migrations package with its own go.mod and normal Mentor.InitDB. Start at N20 historical dependency compatibility gate. Only a successful genuine old initialization may become current Migrate input. No version/key rewriting. Original Description source remains untouched. Any missing gate stays uncertain.'},indent=2),encoding='utf-8')
entry=entries[0];dst=O/'historical_copies/N20'
if not dst.exists():
 dst.mkdir(parents=True)
 with tarfile.open(fileobj=io.BytesIO(git('archive',entry['commit']))) as t:t.extractall(dst,filter='data')
 (O/'historical_N20_manifest.json').write_text(json.dumps({'commit':entry['commit'],'files':[{'path':str(f.relative_to(dst)).replace('\\','/'),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in dst.rglob('*') if f.is_file()]},indent=2))
test=r'''package migrations
import("context";"os";"testing";"github.com/answerdev/answer/internal/base/data")
func TestHistoricalNormalInit(t *testing.T){
 db,err:=data.NewDB(false,&data.Database{Driver:"sqlite3",Connection:os.Getenv("ANSWER_OLD_DB")});if err!=nil{t.Fatal(err)};defer db.Close()
 m:=NewMentor(context.Background(),db,&InitNeedUserInputData{Language:"en_US",SiteName:"Local migration research",SiteURL:"http://localhost",ContactEmail:"anon-f8b7c724ca6e@example.invalid",AdminName:"localresearch",AdminPassword:"REDACTED_9ad95c668b87",AdminEmail:"anon-f8b7c724ca6e@example.invalid"})
 if err=m.InitDB();err!=nil{t.Fatal(err)}
 v,err:=GetCurrentDBVersion(db);if err!=nil||v!=16{t.Fatalf("normal version=%d error=%v",v,err)}
 t.Logf("original historical Mentor.InitDB version=%d",v)
}
'''
(dst/'internal/migrations/document_historical_test.go').write_text(test)
(dst/'ui/build').mkdir(exist_ok=True)
(dst/'ui/build/research-placeholder.txt').write_text('Compile-only asset; not exercised.\n')
print(json.dumps(entries),flush=True)

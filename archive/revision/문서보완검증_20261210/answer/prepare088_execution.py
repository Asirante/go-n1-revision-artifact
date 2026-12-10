from pathlib import Path
import subprocess,tarfile,io,json,hashlib
O=Path(__file__).resolve().parent; repo='/home/researcher/projects/go-n1/repos/apache__answer'
def archive(commit,dst):
 if dst.exists():return
 dst.mkdir(parents=True)
 raw=subprocess.check_output(['wsl','-e','git','-C',repo,'archive',commit])
 with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(dst,filter='data')
 manifest={'commit':commit,'files':[{'path':str(f.relative_to(dst)).replace('\\','/'),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in dst.rglob('*') if f.is_file()]}
 (O/(dst.name+'_original_manifest.json')).write_text(json.dumps(manifest,indent=2))
base=(O/'historical_copies/N20/internal/migrations/document_historical_test.go').read_text()
for e in json.loads((O/'RV088_historical_plan.json').read_text())['historical_baselines']:
 if e['N']==20:continue
 dst=O/'historical_copies'/('N'+str(e['N']));archive(e['commit'],dst)
 test=base.replace('github.com/answerdev/answer','github.com/apache/answer').replace('v!=16','v!='+str(e['normal_expected_version']))
 (dst/'internal/migrations/document_historical_test.go').write_text(test)
 (dst/'ui/build').mkdir(exist_ok=True);(dst/'ui/build/research-placeholder.txt').write_text('Compile-only asset; not exercised.\n')
dst=O/'copy088';archive('6744295fa888e0621fc9f9a8ace04f1a4daf8554',dst)
(dst/'ui/build').mkdir(exist_ok=True);(dst/'ui/build/research-placeholder.txt').write_text('Compile-only asset; not exercised.\n')
f=dst/'internal/base/data/data.go';text=f.read_text();assert text.count('\treturn engine, nil')==1
f.write_text(text.replace('\treturn engine, nil','\tif DocumentFollowupObserver != nil { DocumentFollowupObserver(engine) }\n\treturn engine, nil'))
(dst/'internal/base/data/document_observer.go').write_text('package data\nimport "xorm.io/xorm"\n// Observer only; production arguments, return values, and query behavior are unchanged.\nvar DocumentFollowupObserver func(*xorm.Engine)\n')
(dst/'internal/migrations/document_followup_test.go').write_bytes((O/'harness088.go.txt').read_bytes())
print('historical N1/N5 and pinned target copy prepared')

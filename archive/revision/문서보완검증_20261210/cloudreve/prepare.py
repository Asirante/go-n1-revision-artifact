from pathlib import Path
import subprocess, tarfile, io, json, hashlib, datetime, zipfile, ast

OUT=Path(__file__).resolve().parent
H=OUT.parent.parent
PIN='9f1e0b8333f5c7304a09e1dcb3f9c170dddd63f3'
repo=OUT/'copy'
assert not (OUT/'plan.json').exists(), 'Preserve the prior planned attempt'
if not repo.exists():
    raw=subprocess.check_output(['wsl.exe','--','git','-C','/home/researcher/projects/go-n1/repos/cloudreve__Cloudreve','archive',PIN])
    repo.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw)) as tf: tf.extractall(repo,filter='data')
    manifest={p.relative_to(repo).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in repo.rglob('*') if p.is_file()}
    (OUT/'pinned_source_manifest.json').write_text(json.dumps({'commit':PIN,'files':manifest},indent=2)+'\n')
else:
    manifest=json.loads((OUT/'pinned_source_manifest.json').read_text())['files']
    assert all(hashlib.sha256((repo/p).read_bytes()).hexdigest()==v for p,v in manifest.items())
    (OUT/'preparation_note.txt').write_text('First preparation stopped on UTF-8 BOM while parsing the old fixture generator, before creating a plan, test or execution. Read with utf-8-sig and resumed against the byte-identical fresh archive.\n')
# Reuse only the documented fixture setup, in a new test, not application code.
prior=H/'독립검증/batch02/executor_a/prepare_cloudreve.py'
tree=ast.parse(prior.read_text(encoding='utf-8-sig'))
template=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='s' for t in n.targets))
s=template.replace('"archive/zip";"bytes";','').replace('"runtime/debug";','"runtime/debug";"github.com/cloudreve/Cloudreve/v4/pkg/hashid";')
s=s.replace('TestRV040','TestDocumentedRV022').replace('file:rv040?', 'file:doc022?')
s=s.replace('dep:=dependency.NewDependency(', 'encoder,e:=hashid.New("local-document-review-rv022");rvCheck(t,e);dep:=dependency.NewDependency(dependency.WithHashIDEncoder(encoder),')
s=s.replace('SetSettings(&types.GroupSetting{})','SetSettings(&types.GroupSetting{RedirectedSource:true})')
start=s.index('var out bytes.Buffer;')
s=s[:start]+'''active=true;links,e:=fm.GetDirectLink(ctx,uris...);active=false;rvCheck(t,e);if len(links)!=n{t.Fatalf("links=%d want=%d",len(links),n)};for _,link:=range links{if link.Url==""{t.Fatal("empty link")}};t.Logf("OBS N=%d links=%d original_GetDirectLink=true",n,len(links))}
'''
(OUT/'executed_harness.go').write_text(s,encoding='utf-8')
(repo/'pkg/filemanager/manager/documented_rv022_test.go').write_text(s,encoding='utf-8')
assets=repo/'application/statics/assets.zip'
if not assets.exists():
    with zipfile.ZipFile(assets,'w') as z: z.writestr('assets/build/review-placeholder.txt','Local package compilation only. No frontend is served.')
plan={'packet_id':'RV-022','created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
      'blinded':False,'commit':PIN,'caller':'manager.GetDirectLink','target':'entity.go:74 dbfs.WithRequiredCapabilities',
      'fixture':'Official hashid.New + dependency.WithHashIDEncoder and NewFileManager. Real SQLite schema, persisted local policy/group/user/root/entities/files, supported RedirectedSource=true. Local temp files only; URLs are generated, never requested.',
      'scope':'Original successful caller and exact option construction. Neighboring FS/DirectLink SQL is measured separately; the option constructor itself only creates a closure and assigns capabilities, with no DB calls.',
      'acceptance':'N=1,5,20 each twice; app success, N output links, exact original callsite block count N, pinned production source integrity. Pure-option source closure must be reviewed separately; caller SQL is not attributed to option constructor.',
      'retry_policy':'first attempt + one justified repair, retain all logs','application_code_modified':False,
      'generated_asset':{'path':'application/statics/assets.zip','purpose':'go:embed build only, no UI served','sha256':hashlib.sha256(assets.read_bytes()).hexdigest()},
      'unchanged_holds':['RV-035: normal supported local policy does not reach designated error branch; no invented invalid-policy success','RV-050: one local provider cannot close all provider/configuration branches; existing scope remains'],
      'not_started':['RV-054','RV-076','RV-086','RV-113','RV-117']}
(OUT/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'source_files':len(manifest),'plan_saved':True,'application_code_modified':False}))

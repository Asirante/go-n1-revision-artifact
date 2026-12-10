import pathlib,json,datetime,hashlib,zipfile
b=pathlib.Path(__file__).resolve().parent;r=b/'copies/cloudreve__Cloudreve';old=b.parent.parent/'batch02/executor_a/RV-040/harness.go.txt';src=old.read_text()
header=src[:src.index('func TestRV040')]
setup=src[src.index('n,e:=strconv.Atoi'):src.index(' fm:=NewFileManager')]
setup=setup.replace('file:rv040','file:rv-cloud')
setup=setup.replace('uris:=[]*fs.URI{}','uris:=[]*fs.URI{};parent:=root;if kind==101{parent,e=client.File.Create().SetType(int(types.FileTypeFolder)).SetName("folder").SetOwnerID(u.ID).SetParent(root).Save(ctx);rvCheck(t,e)};if kind==113{group.Settings.RedirectedSource=true}')
setup=setup.replace('entity,e:=client.Entity.Create()', 'if kind==117{policy,e=client.StoragePolicy.Create().SetName(fmt.Sprintf("Policy%d",i)).SetType(types.PolicyTypeLocal).SetSettings(&types.PolicySetting{}).Save(ctx);rvCheck(t,e)};entity,e:=client.Entity.Create()')
setup=setup.replace('.SetParent(root).SetSize(6)','.SetParent(parent).SetSize(6)')
setup=setup.replace('uri,e:=fs.NewUriFromString("cloudreve://my/"+name)','prefix:="cloudreve://my/";if kind==101{prefix+="folder/"};if kind==115{prefix="cloudreve://shared_with_me/"};uri,e:=fs.NewUriFromString(prefix+name)')
s=header+'''func rvCloud(t *testing.T,kind int){'''+setup+'''
 fm:=NewFileManager(dep,u);defer fm.Recycle();if kind==101{uri,e:=fs.NewUriFromString("cloudreve://my/folder");rvCheck(t,e);var out bytes.Buffer;active=true;failed,e:=fm.CreateArchive(ctx,[]*fs.URI{uri},&out);active=false;rvCheck(t,e);if failed!=0{t.Fatal(failed)};zr,e:=zip.NewReader(bytes.NewReader(out.Bytes()),int64(out.Len()));rvCheck(t,e);if len(zr.File)!=n{t.Fatal(len(zr.File))};t.Logf("OBS N=%d archive_entries=%d",n,len(zr.File))}else if kind==115{active=true;_,_,e:=fm.(*manager).fs.Delete(ctx,uris);active=false;if e==nil{t.Fatal("expected unsupported shared-with-me delete")};t.Logf("OBS N=%d expected_capability_error=%v",n,e)}else{active=true;links,e:=fm.GetDirectLink(ctx,uris...);active=false;rvCheck(t,e);if len(links)!=n{t.Fatalf("links=%d",len(links))};for _,link:=range links{if link.Url==""{t.Fatal("empty URL")}};t.Logf("OBS N=%d returned_links=%d redirected=%t",n,len(links),kind==113)}}
func TestRV101(t *testing.T){rvCloud(t,101)}
func TestRV113(t *testing.T){rvCloud(t,113)}
func TestRV115(t *testing.T){rvCloud(t,115)}
func TestRV117(t *testing.T){rvCloud(t,117)}
'''
(r/'pkg/filemanager/manager/rv_blind_test.go').write_text(s);(b/'cloudreve_harness.go.txt').write_text(s)
fixtures={101:'Actual CreateArchive of one real folder containing N real file/entities and temporary files; original Walk callback203 receives each file. Assert N valid ZIP entries. No direct-file183 substitution.',113:'Actual GetDirectLink for N real owned files with group RedirectedSource=true, unique real entities; original CreateDirectLink read/reuse then INSERT branch, assert Nlinks. FullEntSQLite FK and DBFS.',115:'Actual DBFS.Delete on N syntactically valid shared_with_me URIs for realuser; this normal read-only navigator lacks delete capability, causing selected351 error-formatting branch. Assert aggregate permission error; no fake navigator and no successful deletion claimed.',117:'Actual GetDirectLink with RedirectedSource=false and N distinct real local storage policies/entities; getEntityPolicyDriver original115 resolves policy/driver, actual cold policy cache, valid generated local URLs. No external requests.'}
for i,f in fixtures.items():
 o=b/f'RV-{i:03d}';(o/'harness.go.txt').write_text(s);(o/'plan.json').write_text(json.dumps({'packet_id':o.name,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'call_identity':json.loads((o/'callsite.json').read_text()),'fixture':f,'reuse':{'source':str(old),'sha256':hashlib.sha256(src.encode()).hexdigest()},'instrumentation':'Original callsite count coverage; actual Ent SQL logs+stack with setup excluded. Pure Size/String targets source-subtree attribution, surrounding queries excluded.','runs':'N1,5,20 x2 independentprocess','retry_policy':'one justified repair maximum','model_identity':'unknown'},indent=2))
# Known archive environment requirement from own prior setup, applied prospectively.
asset=r/'application/statics/assets.zip';asset.parent.mkdir(exist_ok=True,parents=True)
with zipfile.ZipFile(asset,'w') as z:z.writestr('index.html','local validation placeholder; frontend never exercised')
(b/'cloudreve_environment.txt').write_text('Missing generated frontend assets.zip supplied as tiny isolated placeholder ZIP prospectively using own batch02 environment knowledge. No frontend route exercised; production Go unchanged.')
(b/'cloudreve.job.json').write_text(json.dumps({'name':'cloudreve','repo':'cloudreve__Cloudreve','pkg':'./pkg/filemanager/manager','coverpkg':'github.com/cloudreve/Cloudreve/v4/pkg/filemanager/manager,github.com/cloudreve/Cloudreve/v4/pkg/filemanager/fs/dbfs','cases':[{'test':f'TestRV{i:03d}','packets':[f'RV-{i:03d}']} for i in fixtures]}))

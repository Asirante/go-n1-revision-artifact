import pathlib,json,shutil,datetime
b=pathlib.Path(__file__).resolve().parent
o=b/'RV-093';a=o/'attempt1';a.mkdir(exist_ok=True)
shutil.copy2(o/'harness.go.txt',a/'harness.go.txt')
s=(o/'harness.go.txt').read_text().replace('model.TagDTO{{Name:fmt.Sprintf("tag%d",i)}}','model.TagDTO{{Tag:model.Tag{Name:fmt.Sprintf("tag%d",i)}}}')
(o/'harness.go.txt').write_text(s);(b/'copies/go-shiori__shiori/internal/database/rv_blind_test.go').write_text(s)
for p in (b/'shiori093').glob('build*'):shutil.copy2(p,a/p.name)
(o/'repair.txt').write_text('Sole repair: initial compiler rejects promoted Tag.Name composite literal at module Go1.25 language version. Initialize embedded model.Tag explicitly; production source, fixtures and execution unchanged. Initial build failure preserved.\n')
for ids,rel in [([91,94],'internal/services'),([121,123],'internal/handlers/admin')]:
 p=b/'copies/mlogclub__bbs-go'/rel/'rv_blind_test.go';s=p.read_text()
 s=s.replace('import(','import("bbs-go/internal/pkg/idcodec";')
 s=s.replace('sqls.SetDB(d);','sqls.SetDB(d);idcodec.Init(123456789);rvSave(t,d,&models.SysConfig{Key:constants.SysConfigBaseURL,Value:"https://review.invalid",Name:"Base URL"});')
 if 121 in ids:
  s=s.replace('import(','import("bbs-go/internal/pkg/common";')
  s=s.replace('gin.SetMode(gin.TestMode);','operator:=&models.User{Nickname:"Reviewer admin",Roles:constants.RoleOwner,Status:constants.StatusOk};rvSave(t,d,operator);gin.SetMode(gin.TestMode);')
  s=s.replace('*a=true;TopicList(ctx);','common.SetCurrentUser(ctx,operator);*a=true;TopicList(ctx);')
 for i in ids:
  o=b/f'RV-{i:03d}';shutil.copy2(o/'harness.go.txt',o/'harness.preflight.go.txt');(o/'harness.go.txt').write_text(s)
  j=json.loads((o/'plan.json').read_text());j['pre_execution_refinement']={'time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'details':'Original idcodec initialized with fixed valid key; persisted local site base URL; admin handler receives persisted owner-role operator via original common.SetCurrentUser. Upstream authentication transport remains outside direct handler scope.'};(o/'plan.json').write_text(json.dumps(j,indent=2))
 p.write_text(s)

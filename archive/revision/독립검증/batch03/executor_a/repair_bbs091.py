import pathlib,json,shutil,datetime
b=pathlib.Path(__file__).resolve().parent;o=b/'RV-091';a=o/'attempt1';a.mkdir(exist_ok=True)
for name in ['n1_r1.log','n1_r1.cover','runs.json']:
 p=o/name
 if p.exists():shutil.copy2(p,a/name)
shutil.copy2(o/'harness.preflight.go.txt',a/'harness.go.txt')
(o/'repair.txt').write_text('Sole repair: first compiled binary predates prospective site/codec refinement and failed on absent baseURL followed by uninitialized config.Instance in locales.Get. Seed normal baseURL, initialize actual codec and local config/locales. No production changes. This is the one retry.\n')
for ids,rel in [([91,94],'internal/services'),([121,123],'internal/handlers/admin')]:
 p=b/'copies/mlogclub__bbs-go'/rel/'rv_blind_test.go';s=p.read_text().replace('import(','import("bbs-go/internal/pkg/config";"bbs-go/internal/pkg/locales";')
 s=s.replace('idcodec.Init(123456789);','config.Instance=&config.Config{Language:config.LanguageEnUS,IDCodec:config.IDCodecConfig{Key:123456789}};if e:=locales.Init();e!=nil{t.Fatal(e)};idcodec.Init(config.Instance.IDCodec.Key);')
 p.write_text(s)
 for i in ids:
  o=b/f'RV-{i:03d}';(o/'harness.go.txt').write_text(s)
  j=json.loads((o/'plan.json').read_text());j['normal_locales_initialization_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(o/'plan.json').write_text(json.dumps(j,indent=2))
j=json.loads((b/'bbsservices.job.json').read_text());j['name']='bbs091_repaired';j['cases']=j['cases'][:1];(b/'bbs091_repaired.job.json').write_text(json.dumps(j))

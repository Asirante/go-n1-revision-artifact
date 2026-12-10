import pathlib,json,shutil
out=pathlib.Path(__file__).resolve().parent;d=out/'RV-021';a=d/'attempt1';a.mkdir(exist_ok=True)
for p in list(d.iterdir()):
 if p.is_file() and (p.suffix in ('.log','.cover') or p.name.endswith('.command.json') or p.name=='build_command.json'):shutil.move(str(p),str(a/p.name))
p=out/'copies/AlistGo__alist/drivers/wukong/blind_rv021_test.go';s=p.read_text();(a/'harness.go').write_text(s);s=s.replace('"github.com/alist-org/alist/v3/internal/model"','"github.com/alist-org/alist/v3/internal/model";"github.com/alist-org/alist/v3/internal/conf"').replace('d:=&Wukong{}','conf.Conf=&conf.Config{};d:=&Wukong{}');p.write_text(s);(d/'repair.json').write_text(json.dumps({'repair_number':1,'max':1,'reason':'Actual driver.Init uses base.NewRestyClient which requires application global conf.Conf; initialize source Config with defaults before driver.Init. No network host except loopback fixture.'},indent=2))

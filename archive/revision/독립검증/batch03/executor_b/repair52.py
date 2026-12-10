import pathlib,json,shutil,subprocess
out=pathlib.Path(__file__).resolve().parent;d=out/'RV-052';a=d/'attempt1';a.mkdir(exist_ok=True)
for p in list(d.iterdir()):
 if p.is_file() and (p.suffix in ('.log','.cover') or p.name.endswith('.command.json') or p.name=='build_command.json'):shutil.move(str(p),str(a/p.name))
p=out/'copies/apache__answer/internal/controller/template_render/blind_rv052_test.go';s=p.read_text(encoding='utf-8-sig');(a/'harness.go').write_text(s);s=s.replace('db.Sync2(&entity.Question{},&entity.Comment{})','db.Sync2(&entity.Question{},&entity.Comment{},&entity.User{})').replace('d:=&data.Data{DB:db};','if _,e=db.Insert(&entity.User{ID:"10020000000000001",Username:"blind",DisplayName:"Blind",Status:1});e!=nil{t.Fatal(e)};d:=&data.Data{DB:db};');p.write_text(s);(d/'repair.json').write_text(json.dumps({'repair_number':1,'reason':'Initial passing fixture lacked persisted owner user. Add actual User schema and owner record to satisfy normal question ownership invariant. Initial traces retained as auxiliary only.'},indent=2))
subprocess.run(['python3',str(out/'run_harness.py'),'apache__answer','./internal/controller/template_render','TestBlindRV052','RV-052'])

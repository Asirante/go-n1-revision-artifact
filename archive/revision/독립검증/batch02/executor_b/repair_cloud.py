import pathlib,json,zipfile,hashlib,subprocess
out=pathlib.Path(__file__).resolve().parent;p=out/'copies/Cloudreve__Cloudreve/application/statics/assets.zip'
with zipfile.ZipFile(p,'w') as z:
 z.writestr('assets/build/index.html','<html>isolated compile asset</html>')
 z.writestr('assets/build/version.json','{"name":"isolated-test","version":"0"}')
for id in ('RV-013','RV-022'):
 (out/id/'repair.json').write_text(json.dumps({'repair_number':1,'reason':'Missing generated embed assets.zip blocks package build. Add new inert ZIP only in isolated source copy; target migrator/manager does not call static serving. UI contents are not production distribution.','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'members':['assets/build/index.html','assets/build/version.json'],'production_go_modified':False},indent=2))
subprocess.run(['python3',str(out/'run_harness.py'),'Cloudreve__Cloudreve','./application/migrator','TestBlindRV013','RV-013','./application/migrator,./ent,./application/statics'])

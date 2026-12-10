import pathlib,json,shutil,datetime
B=pathlib.Path(__file__).resolve().parent;d=B/'RV-058';h=B/'copies/sysadminsmedia__homebox/backend/internal/core/services/blind_rv058_test.go';a=d/'attempt1';a.mkdir(exist_ok=False)
shutil.copyfile(h,a/'executed_harness.go')
for f in list(d.iterdir()):
 if f.is_file() and (f.name.startswith(('n1_','n5_','n20_','build')) or f.name in ('harness.test','orchestration.log')):f.rename(a/f.name)
s=h.read_text();needle='var csv strings.Builder;';assert needle in s
s=s.replace(needle,'lt,e:=cl.EntityType.Create().SetName("location").SetGroup(g).SetIsLocation(true).Save(ctx);if e!=nil{t.Fatal(e)};if _,e=cl.Entity.Create().SetEntityType(lt).SetGroup(g).SetName("Room").Save(ctx);e!=nil{t.Fatal(e)};'+needle).replace('HB.name,HB.import_ref,HB.quantity\\n','HB.name,HB.import_ref,HB.quantity,HB.location\\n').replace('after%d,%s,1\\n','after%d,%s,1,Room\\n');h.write_text(s)
(d/'repair.json').write_text(json.dumps({'repair_number':1,'saved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'initial_observation':'Initial n1_r1 failed before target390: failed to create location. Initial source/log/coverage/binary/commands retained under attempt1.','cause':'CSV omitted location; original csvImportRowLocation requires resolvable locationMap path.','repair':'Persist real location EntityType and Room entity in same group; include original HB.location CSV column with Room.','further_retries_allowed':False},indent=2))
print('RV058 sole location-fixture repair saved')

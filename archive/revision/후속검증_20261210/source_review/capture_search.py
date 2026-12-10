"""Record read-only searches on the pinned production tree; no application runs."""
import hashlib,json,subprocess
from pathlib import Path
out=Path(__file__).resolve().parent
cmd=['wsl','-e','git','-C','/home/researcher/projects/go-n1/repos/apache__answer','grep','-n','-E',r'GetMigrations\(|\bmigrations\b|NewMigration\(|func .*Description\(','6744295fa888e0621fc9f9a8ace04f1a4daf8554','--','*.go',':!**/*_test.go']
r=subprocess.run(cmd,check=True,stdout=subprocess.PIPE)
p=out/'RV-088_registry_search.txt'; p.write_bytes(r.stdout)
(out/'RV-088_registry_search.json').write_text(json.dumps({'command':cmd,'sha256':hashlib.sha256(r.stdout).hexdigest(),'production_only':True,'purpose':'등록집합 정의·변경·외부반환 소비 여부 및 Description 구현 전체 검색'},ensure_ascii=False,indent=2),encoding='utf-8')
print(r.stdout.decode())

from prepare import *
dest=HERE/'재현자료_제공후보';dest.mkdir(exist_ok=True)
def cp(source,target):target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
for p in SUP.rglob('*'):
 if p.is_file() and '__pycache__' not in p.parts:cp(p,dest/'original_statistics'/p.relative_to(SUP))
for name in ['기준통계_재현결과.json','실행로그_재채점.csv','실행로그_재채점결과.json','비교출력_재검증.csv','비교조건_대조결과.json','C3_전체단위_선별대장.csv','C3_전체선별_결과.json','신규실행_관측검증.json','검증표집_고정.json','고정분석기_목록.json']:
 cp(HERE/name,dest/'revision'/name)
for p in (HERE/'고정분석기').rglob('*'):
 if p.is_file():cp(p,dest/'implementation'/p.relative_to(HERE/'고정분석기'))
for folder in ['docs','scripts','eval/compare/wrap']:
 for p in (HERE/'원자료사본'/folder).rglob('*'):
  if p.is_file() and p.suffix in ['.py','.go','.mod','.sum','.sh','.md','.txt','.csv','.json']:cp(p,dest/'recorded_procedures'/p.relative_to(HERE/'원자료사본'))
for rel in ['repos.lock','eval/compare/tools.lock','eval/compare/MAPPING.md','eval/compare/TOOLS.md','eval/compare/out/status.tsv','eval/dyn/PROTOCOL.md','eval/dyn/DEVIATIONS.md','eval/dyn/structural.csv','eval/dyn/expansion/A_structural.csv','eval/dyn/expansion/B_structural.csv']:
 cp(HERE/'원자료사본'/rel,dest/'recorded_procedures'/rel)
for name in ['07_C3_공통기준과_추가검증_프로토콜_v1.txt','09_비교조건과_평가범위_보완근거.txt','10_C3_고정코드_검토요약.txt','비교도구_성공범위_가중점추정.csv','신규_실행준비점검_관측값.csv']:
 cp(R/name,dest/'revision'/name)
# Completed NEW engineering pilot only; retain raw measurements, no compiled binaries or caches.
for p in (HERE/'실행준비점검/runs').rglob('*'):
 if p.is_file() and 'gocov' not in p.parts:cp(p,dest/'pilot_observations'/p.relative_to(HERE/'실행준비점검'))
cp(HERE/'실행준비점검/eval/dyn/work/flipped-aurora__gin-vue-admin/server/service/system/revision_menu_dyn_test.go',dest/'pilot_observations/revision_menu_dyn_test.go')
for p in (HERE/'원자료사본/eval/dyn/dyninst').glob('*'):
 if p.is_file():cp(p,dest/'pilot_observations/dyninst'/p.name)
for script in ['pilot_menu.py','analyze_pilot.py','comparison_audit.py','screen_c3.py','loop_inventory.go','select_validation.py']:
 cp(HERE/script,dest/'revision_scripts'/script)
(dest/'읽어주세요.txt').write_text('''재현 자료 제공 후보 — 로컬 검토용 (2026-12-10)
공개되거나 최종 제출된 자료가 아니다. 실제 자료 URL과 접근 확인은 별도 완료해야 한다.

즉시 재현 가능한 범위
original_statistics/에서 python analysis/recompute_statistics.py를 실행하면 기존 A 4행·B 216행을 다시 계산한다.
Python 3와 numpy 필요. AI 모델 재호출이나 API 키가 필요 없다.
기존 최종 라벨과 도구 출력이 그대로이므로 라벨의 정확성 자체를 검증하는 실행은 아니다.

파일 구성
implementation/: 평가 당시 analyzer-v0.2의 실제 소스 커밋 07a2d548fff52c122c2ec60e82bbecd16dfcdc92.
recorded_procedures/: 당시 저장소/도구 잠금, 판정 지침, 규칙 변경, 구조 판정과 비교 실행 코드.
revision/: 이번 계산 재현·C3 선별·비교 보조 분석·검증 표집 기록.
pilot_observations/: 과거 라벨을 아는 세션의 신규 메뉴 경로 실행 준비 점검. 실제 SQL·커버리지와 하네스 포함.
revision_scripts/: 내부 작업 스크립트 사본. prepare.py와 workspace 구조에 의존하는 내부 경로가 있으므로
  이 폴더만으로 전체 실행 검증을 한 명령에 재현할 수 있다고 주장하지 않는다.

아직 포함하지 않은 범위
진행 중인 129개 가림 검증의 최종 결과/수정 라벨/수정 지표, 모든 원 저장소, 모든 원 모델 대화,
전체 의존성 캐시와 DB 이미지. 고정 저장소·버전은 repos.lock에 있으나 전체 앱 실행은 환경 구성이 필요하다.
원 모델 서비스 응답의 동일 재생성까지 보장하지 않는다.

최종 제공 전 작업
가림 검증 완료 산출물과 라벨 변경 이력을 추가하고, 새 환경에서 실행법을 점검한다.
익명 심사에 맞는 제공 방식·공개 권한/라이선스·실제 URL을 확정하고 심사자 접근을 확인한다.
이 ZIP 생성만으로 심사위원의 접근 경로 요구를 충족했다고 처리하지 않는다.
''',encoding='utf-8')
manifest={str(p.relative_to(dest)).replace('\\','/'):sha(p) for p in sorted(dest.rglob('*')) if p.is_file() and p.name!='manifest_sha256.json'}
dump(dest/'manifest_sha256.json',manifest)
zip_path=B/'재현자료_제공후보_20261210.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(dest.rglob('*')):
  if p.is_file():z.write(p,arcname='MSDIQ_revision_candidate/'+p.relative_to(dest).as_posix())
with zipfile.ZipFile(zip_path) as z:
 assert z.testzip() is None
 for rel,expected in manifest.items():assert hashlib.sha256(z.read('MSDIQ_revision_candidate/'+rel)).hexdigest()==expected
result={'time':stamp(),'zip':str(zip_path.relative_to(B)),'sha256':sha(zip_path),'files':len(manifest),'bytes':zip_path.stat().st_size,'zip_and_manifest_verified':True,'published':False,'full_execution_reproduction_claimed':False}
dump(HERE/'재현자료_후보묶음_검증.json',result);log('재현자료 제공 후보 ZIP 생성·내부 해시 검증',result);print(json.dumps(result,ensure_ascii=False))

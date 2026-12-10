"""Publish documentary findings without changing reference labels or scores."""
from pathlib import Path
import csv, json, hashlib, shutil
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parent
H = ROOT.parent
B = H.parent.parent
R = B/'심사의견_20261210'
D = B/'dashboard'
DEL = B/'재심보완_20261210/05_미확정_후속보완'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p, d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

# Priorities express readiness of the next investigation, not validated outcomes.
rows = [
('RV-012','WriteFreely',1,'writefreely_goploy','공식 SQLite/MySQL 지원과 build-no-sqlite 확인','정확한 SQLite 의존성 준비 가능성 확인; 대안 MySQL은 공식 스키마 초기화 후 별도 조건으로 검증','의존성 캐시 부재를 프로젝트 자체 실행 불가로 일반화하지 않음'),
('RV-020','Semaphore',1,'semaphore_listmonk','Sql().Db가 이미 *sql.DB임; 기존 .Db.Db는 계측 코드 오류','원 앱 코드 보존, 계측기 컴파일·바인딩 값 기록 점검 후 원 호출 검증','README 로그 수준 변경만으로 실제 바인딩 인자 수집이 해결되지는 않음'),
('RV-063','Goploy',1,'writefreely_goploy','원 오류 분기는 도달; Prepare 단계 오류 계측 누락','Prepare/Exec/Query 단계 기록을 단위 점검하고 기존 조건 6회 검증','앱 설치 실패가 아니라 검증 계측의 실패'),
('RV-015','Homebox',1,'homebox_cloudreve','고정 커밋에 DeleteByGroupWithAttachments 공식 테스트 존재','공식 로컬 파일·SQLite 준비 방식을 이용해 N별 삭제 호출 검증','공식 테스트 한 건은 N별 실험이나 모든 썸네일 분기를 대신하지 않음'),
('RV-022','Cloudreve',1,'homebox_cloudreve','고정 커밋의 hashid.New와 의존성 주입 경로 확인','원 FileManager의 encoder 전달을 반영한 로컬 테스트 환경 구성·호출 도달 확인','nil encoder는 테스트 준비 문제이며 최신 API를 가져와 대체하지 않음'),
('RV-002','Answer',2,'answer','activity type 생성·조회와 정상 캐시 경로 확인; 단일 timeline의 혼합 type20개 도달은 미해결','유효한 여러 type의 도달 조합을 먼저 확인하고 정상 캐시를 유지해 후속 조건 설계','고정 type 한 종류만 실행한 결과를 전체 경로 근거로 확대하거나 캐시를 매 반복 비우지 않음'),
('RV-035','Cloudreve',2,'homebox_cloudreve','지정 호출은 getEntityPolicyDriver 오류 분기에 위치','지원되는 로컬 정책 조건에서 원 오류 분기 도달을 확인할 입력을 별도 설계','정상 로컬 정책 성공만으로 지정 호출 검증이 되지 않음'),
('RV-050','Cloudreve',2,'homebox_cloudreve','저장소 정책과 로컬 provider 초기화 경로 확인','원 entity·policy·driver 분기별 조건과 커버리지를 먼저 연결','한 provider 실행을 모든 구현의 검증으로 취급하지 않음'),
('RV-088','Answer',2,'answer','공식 업그레이드와 마이그레이션 순서 확인','대상 마이그레이션 직전 스키마·버전 기록을 원 절차로 준비','최신 빈 DB에 전체 과거 migration을 임의 적용한 결과는 대체 근거가 아님'),
('RV-103','Listmonk',2,'semaphore_listmonk','고정 코드의 nextPipes 용량과 Run/scan 수명주기 확인','원 큐·scanner 수명주기를 유지하는 지정 분기 도달 실험 설계','공식 메일 개발 테스트가 큐 포화·Stop 분기 도달을 자동 보장하지 않음'),
('RV-119','Homebox',2,'homebox_cloudreve','공식 테스트 준비는 thumbnail 비활성','썸네일 활성·정상 이미지·파일 저장·후속 읽기 조건을 별도 구성','공식 삭제 테스트를 썸네일 실행 검증으로 재사용하지 않음'),
('RV-084','Answer',3,'answer','공식 answer-plugins에 UserConfig 구현 존재; 조사한 Slack 공급자는 닫힌 8/9개 필드','고정 코어 호환성·정상 등록·원 호출 경로와 닫힌 목록의 판정 절차를 확인','구현 부재를 정정하되 N20을 맞추기 위한 임의 필드 복제나 사용자 Fn 주입은 하지 않음'),
('RV-120','Answer',3,'answer','공식 vector-search-memory 구현 존재; probe/index/search는 embedding HTTP 요구','코어·플러그인 버전 호환성, embedding 서비스 조건 및 실제 결과 생성 경로 확인','외부 벡터 저장소가 필요 없다는 설명을 임베딩 서비스도 불필요하다고 해석하지 않음'),
('RV-098','Semaphore',4,'semaphore_listmonk','고정 OSS workflow 구현은 no-op, Pro 구현 분리','평가 빌드의 실제 범위를 설명하고 합법적으로 접근 가능한 동일 버전 구현 여부 확인','현재 배포 제품 라이선스 안내와 고정 OSS 소스를 혼동하지 않음'),
('RV-128','Semaphore',4,'semaphore_listmonk','고정 OSS workflow 구현은 no-op, Pro 구현 분리','평가 빌드의 실제 범위를 설명하고 합법적으로 접근 가능한 동일 버전 구현 여부 확인','실행을 위해 임의의 업무 구현을 만들어 원 프로그램 근거로 삼지 않음'),
]
for n in [54,76,86,113,117]:
    rows.append((f'RV-{n:03}', '기존 보류 대상',5,'', '이전 도구 제어 보류 기록 유지', '문서 조사 결과로 실행 승인을 대체하지 않음', '이번 조사에서 재실행·라벨 변경 없음'))
assert len(rows)==20 and len({r[0] for r in rows})==20
groups=['writefreely_goploy','semaphore_listmonk','homebox_cloudreve','answer']
reports={g:list((ROOT/g).glob('*.txt')) for g in groups}
assert all(reports.values()), 'Finish all project reports before integration'
now=datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
guard_paths=[D/'체크상태.json',H/'후속검증_20261210/통합/최종판정대장.csv',H/'후속검증_20261210/통합/원고용_재계산요약.json']
guard_paths+=list((DEL/'01_원고').glob('*.hwpx'))
before={str(p):sha(p) for p in guard_paths}
backup=ROOT/'변경전'
backup.mkdir(exist_ok=False)
progress=R/'실무진행현황.json'
shutil.copy2(progress,backup/progress.name)
shutil.copy2(D/'app.js',backup/'app.js')

out=DEL/'03_검토기록/문서기반_보완조사'
out.mkdir(exist_ok=False)
for g in groups:
    shutil.copytree(ROOT/g,out/g)
fieldnames=['대상','프로젝트','우선순위','조사그룹','확인한 근거','다음 조치','해석 범위']
for folder in [ROOT,out]:
    with (folder/'미확정20건_문서조사.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(fieldnames);w.writerows(sorted(rows))
lines=['미확정 20건: 공식 문서·고정 커밋 소스 조사 — 2026-12-10','',
       '결론: 15건의 다음 조치를 구체화했다. 새 실행은 없으며, 검증 분류109/129·미확정20/129·기존 통계는 그대로다.',
       '문서와 공식 테스트는 환경 구성 근거다. 대상 호출의 실행 성공 또는 참조 라벨의 정확성 증명은 아니다.',
       '', '진행 순서',
       '1. 계측·환경 보완 5건: RV012·020·063·015·022.',
       '2. 입력·수명주기·분기 보완 6건: RV002·035·050·088·103·119.',
       '3. 공식 플러그인 호환성·외부 조건 확인 2건: RV084·120.',
       '4. OSS/Pro 구현 범위 확인 2건: RV098·128.',
       '5. 이전 도구 제어 보류 5건: RV054·076·086·113·117. 이번 조사로 해제하지 않았다.',
       '', '설명 정정',
       '- WriteFreely: 현재 SQLite 의존성 준비 실패와 프로젝트 실행 불가능은 다르다. 공식 MySQL 경로도 있다.',
       '- Answer: 공식 별도 저장소에 구현이 있다. 기존 코어에 필요한 플러그인이 등록되지 않았다는 의미로 한정한다.',
       '- Semaphore RV020·Goploy RV063: 우리 계측 코드 문제와 원 애플리케이션 한계를 구별한다.',
       '- Homebox: 공식 삭제 테스트가 있다. 단, 썸네일 비활성·첨부1개 테스트이므로 그대로 모든 분기를 검증할 수는 없다.',
       '', '재검증 기록 원칙',
       '원 커밋·go.mod/go.sum·도구 출력·표집 가중치를 유지한다. 실행 전에 입력·환경·수용 기준을 기록한다.',
       '이전 실패와 재시도 제한은 보존한다. 새 환경·계측 보완을 기존 실패의 삭제나 자동 성공 처리로 사용하지 않는다.',
       '후속 검증은 기존 결과를 본 상태이므로 독립 블라인드 판정으로 기재하지 않는다.',
       '새 결과가 수용될 때 별도 버전으로 라벨·모든 도구 지표·답변서·원고를 함께 갱신한다.',
       '', '프로젝트별 상세 근거',
       '재심보완_20261210/05_미확정_후속보완/03_검토기록/문서기반_보완조사/',
       '각 폴더에 공식 URL·고정 커밋·파일 해시·구현 범위·남은 조건을 보존했다.', '', '사례별 요약']
for row in sorted(rows):
    lines.extend(['',f'{row[0]} | {row[1]} | 우선순위 {row[2]}',row[4],'다음: '+row[5],'범위: '+row[6]])
report='\n'.join(lines)+'\n'
name='24_문서기반_보완조사.txt'
(R/name).write_text(report,encoding='utf-8')
(out/name).write_text(report,encoding='utf-8')
p=json.loads(progress.read_text(encoding='utf-8-sig'))
p.update(updated_at=now,current_task='T05',headline='미확정 사례의 공식 문서·테스트 조사 완료',
    summary='15건의 보완 경로를 구체화했습니다. 새 실행은 아직 없으며 109건 분류·20건 미확정은 그대로입니다. 나머지 5건은 이전 도구 제어 보류를 유지합니다.',
    completed='고정 커밋 README·공식 테스트·플러그인 문서 대조 / 20건 다음 조치와 설명 정정 기록',
    next='계측·환경 보완 5건 → 입력·분기 보완 6건 → 플러그인 2건·OSS/Pro 2건 조건 확인',
    pending='추가 실행·품질검토 / 보류5건 / 공개URL / 한글 최종 출력·PDF·익명성·공식 제출요건',
    latest_report=name,latest_notice='공식 문서 조사로 15건의 다음 조치를 구체화했습니다. 검증 성공 수는 늘리지 않았습니다: 분류109·미확정20. 상세 조사표를 확인하세요.')
p['tasks']['T05']={'status':'문서 조사 완료·재실행 전','detail':'후속9건 수용 결과 보존. 잔여20건 중15건 문서 기반 조치 정리·5건 기존 보류. 새 실행 없음.'}
p['stage_position']={'index':5,'total':11,'current':'미확정 사례 보완 경로 확인 — 통합·답변 완료 이력은 유지'}
p['document_investigation']={'assessed':15,'held':5,'total':20,'new_execution_successes':0,'report':str((R/name).relative_to(B)).replace('\\','/')}
dump(progress,p)
js=(D/'app.js').read_text(encoding='utf-8')
js=js.replace("sourceButton('23_후속보완_완료와_남은작업.txt','최신 통합 결과 읽기 →')", "sourceButton(p.latest_report||'23_후속보완_완료와_남은작업.txt','최신 작업 기록 읽기 →')")
js=js.replace('sourceButton("23_후속보완_완료와_남은작업.txt","최신 결과와 남은 항목 보기 →")', 'sourceButton(progressData().latest_report||"23_후속보완_완료와_남은작업.txt","최신 결과와 남은 항목 보기 →")')
(D/'app.js').write_text(js,encoding='utf-8')
assert all(sha(Path(p))==v for p,v in before.items()),'Scientific outputs or personal state changed'
validation={'at':now,'scope':'documentation only','cases':20,'investigated':15,'held':5,'new_execution_successes':0,'scientific_outputs_and_personal_state_unchanged':True,'guard_hashes':before,
    'reports':[str(p.relative_to(ROOT)) for g in reports for p in reports[g]],'previous_statistics_package_unchanged':True,'new_docs_in_previous_zip':False}
dump(ROOT/'통합검증.json',validation)
dump(out/'통합검증.json',validation)
with (H/'실행기록.jsonl').open('a',encoding='utf-8') as f:
    f.write(json.dumps({'at':now,'event':'documentation_investigation_completed','cases':20,'assessed':15,'new_execution_successes':0,'report':str((R/name).relative_to(B))},ensure_ascii=False)+'\n')
print(json.dumps({'documentary_cases':15,'held':5,'labels_changed':False,'dashboard_updated':True}))

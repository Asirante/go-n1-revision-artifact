"""Record pinned documentation and follow-up options; does not run applications."""
from pathlib import Path
import subprocess, hashlib, json, datetime

OUT = Path(__file__).resolve().parent
H = OUT.parent.parent
SPECS = [
    ('writefreely__writefreely', '5d1bc057e86aafb6888bf301376b46ea5e0620e7',
     ['README.md', 'Makefile', 'app.go', 'database-no-sqlite.go', 'go.mod', 'go.sum']),
    ('zhenorzz__goploy', '436d5e3f34718eb53e123e58d46e35857709a9dd',
     ['README.md', 'internal/model/model.go', 'database/goploy.sql']),
]
manifest = []
for repo, commit, paths in SPECS:
    for name in paths:
        raw = subprocess.check_output(['wsl.exe', '--', 'git', '-C', '/home/researcher/projects/go-n1/repos/'+repo, 'show', commit+':'+name])
        dst = OUT/'pinned_sources'/repo/name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        manifest.append(dict(repository=repo.replace('__','/'),commit=commit,path=name,
            sha256=hashlib.sha256(raw).hexdigest(),local_file=dst.relative_to(OUT).as_posix(),
            url='https://github.com/'+repo.replace('__','/')+'/blob/'+commit+'/'+name))

cases = [dict(id='RV-012', project='WriteFreely', classification='documented_alternative',
    finding='고정 커밋 README는 SQLite 외에 MySQL/MariaDB를 지원한다고 명시한다. Makefile의 build-no-sqlite 및 app.go의 MySQL 접속·CreateSchema·Migrate 경로도 확인했다.',
    correction='현재 중단 이유는 고정 버전 SQLite 의존성이 오프라인 캐시에 없었다는 것이다. 프로젝트 자체가 빌드 불가능하거나 DB 구현이 없다는 뜻은 아니다.',
    next_action='먼저 원 go.mod/go.sum을 유지한 정확한 SQLite 의존성 준비 가능성을 확인한다. 대안은 SQLite 태그 없는 원 코드와 격리된 MySQL 테스트 DB이다. 공식 초기화·마이그레이션으로 스키마를 구성하고 addPost의 대상 호출 도달·인자·질의 수를 N=1,5,20 각 2회 기록한다. DB를 바꾼 결과는 기존 SQLite 측정과 합치지 않고 별도 조건으로 보고한다.',
    limitations=['의존성 준비·MySQL 대안 모두 아직 실행하지 않았다.', 'Makefile의 deps-no-sqlite는 go get을 포함하므로 그대로 실행해 의존성을 갱신하지 않는다.', '공식 Docker 예시의 latest 태그를 평가 커밋 대신 사용하지 않는다.'],
    evidence=['writefreely__writefreely/README.md:60','writefreely__writefreely/Makefile:24','writefreely__writefreely/app.go:766','writefreely__writefreely/app.go:993']),
    dict(id='RV-063',project='Goploy',classification='instrumentation_fix',
    finding='고정 커밋 README는 태그 소스 빌드와 설치 안내를 제공하고 internal/model/model.go는 DB 초기화를 구현한다. 기존 기록에서는 실제 MySQL 오류와 대상 분기까지 도달했다.',
    correction='미확정 원인은 설치 문서 부재가 아니라 계측기가 statement preparation 단계에서 반환된 오류를 누락한 것이다.',
    next_action='재실행 전 계측기 단위 점검으로 Prepare 단계 오류와 Exec/Query 단계 오류를 각각 기록하도록 검증한다. 원 앱 코드·대상 분기·DB 조건을 고정하고 동일 규칙으로 6회 실행을 완료한 경우에만 새 근거로 심사한다.',
    limitations=['문서 확인만으로 실행 성공 또는 음성 라벨로 변경하지 않는다.', '이전 2회 시도 실패와 재시도 제한 기록은 보존한다.'],
    evidence=['zhenorzz__goploy/README.md:78','zhenorzz__goploy/internal/model/model.go:58','후속검증_20261210/goploy/RV-063.json','후속검증_20261210/goploy/repair.json'])]
data=dict(checked_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),
    application_executed=False,labels_changed=False,statistics_changed=False,cases=cases,sources=manifest,
    official_current_docs=[
      'https://github.com/writefreely/writefreely',
      'https://github.com/writefreely/documentation/blob/main/admin/config.md',
      'https://github.com/writefreely/writefreely/releases/'],
    scope='공식 문서의 현재 안내는 고정 커밋 소스와 대조했다. 최신 버전 기능을 평가 버전에서 실행했다고 간주하지 않는다.')
(OUT/'조사결과.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
lines=['WriteFreely·Goploy 문서 기반 보완 조사 — 2026-12-10',data['scope'],
       '새 실행·라벨 변경·통계 변경 없음. 문서 기반 재검증 경로 확인만 완료.', '']
for c in cases:
    lines.extend([c['id']+' '+c['project'],c['finding'],'설명 정정: '+c['correction'],'다음 조치: '+c['next_action'],
                  '유의사항: '+' / '.join(c['limitations']),'근거: '+'; '.join(c['evidence']), ''])
lines.append('고정 커밋 원문과 SHA-256은 조사결과.json 및 pinned_sources에 보존했다.')
(OUT/'조사결과.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({'cases':len(cases),'pinned_sources':len(manifest),'application_executed':False}))

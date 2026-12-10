# 동적 실행 검증 규칙 적용 기록 (PROTOCOL v1.0, 태그 dyn-protocol-v1.0)

PROTOCOL 8절에 따라 실행 중 규칙이 애매하거나 맞지 않은 경우를 적는다. **규칙은 바꾸지 않았고**, 모든 결과는 현재 규칙으로 냈다.

## 시범 실행 (2026-10-12, 5단위)

### D1. V198-1: 반복문이 있는 함수를 직접 부를 수 없음 (2.1절, 2.4절)
- 상황: 반복문(internal/manager/manager.go:463)이 있는 `(*Manager).scanCampaigns`는 비공개 메서드다. 판정 대상 경로의 저장소 구현(newManagerStore, cmd/manager_store.go)은 main 패키지에 있어, manager 패키지의 테스트에서는 운영 저장소를 쓸 수 없고 main 패키지의 테스트에서는 scanCampaigns를 부를 수 없다.
- 적용: 운영 진입점 `(*Manager).Run()`을 불러, Run이 `go m.scanCampaigns(...)`로 반복문 함수를 띄우게 했다. scanCampaigns는 반환하지 않으므로 2.4절의 "함수가 반환하고 2초 동안 조용할 때까지"를 "첫 쿼리가 나온 뒤 2초 동안 조용할 때까지(최대 30초)"로 적용했다. 스캔 간격은 운영값 5초이고, 기록은 다음 스캔(10초) 전에 닫혔다(N=20에서 약 7.4초).
- 영향: I(N)=N, C(N)=N으로 반복문과 호출이 한 번의 스캔에서 N번 실행됐음을 확인했다.

### D2. V010-1: 반복 대상이 페이지인 반복문의 N (2.2절)
- 상황: 반복문(cmd/maintenance.go:137)은 `for { rows := next(); if len(rows)==0 break }` 형태의 페이지 반복이라 "반복 대상 항목 수 N"을 행 수로 볼지 반복 횟수로 볼지 규칙에 없다.
- 적용: N을 반복문이 도는 횟수로 보고(P1: I(N)=N), 페이지 크기 설정 app.batch_size를 1로 바꿔 클릭 행 N-1개(1행 페이지 N-1개 + 마지막 빈 페이지)로 맞췄다.
- 영향: 기준4는 사전 고정값 X(규칙 2, offset 페이지)라 최종 정답(아님)은 N의 해석과 무관하다.

### D3. V228-1, V228-2: 커버리지 계측 빌드 실패 (2.6절)
- 상황: 반복문 패키지(server/mcp)의 다른 파일 mcp/gva_analyze.go가 UTF-8 BOM으로 시작한다. `go test -cover`의 cover 도구가 파일 앞에 줄 지시문을 넣어 BOM이 파일 중간에 오게 되고, 빌드가 "invalid BOM in the middle of the file"로 실패한다. 운영 코드(BOM 제거)는 고칠 수 없다(2.8절).
- 적용: 2.6절은 I(N)·C(N)를 커버리지 계수로만 세므로 세 N 모두 빌드 실패 → 확인 불가(`BUILD`), 최종 정답 미확정.
- 참고: 커버리지 없이 같은 테스트를 N=5로 한 번 돌려 하네스(테스트 안 HTTP 서버, JWT·Casbin 인증, API 생성)가 동작함만 확인했다. 그 쿼리 기록은 판정에 쓰지 않았다.
- 규칙을 바꾼다면(8절, 연구자 결정): 커버리지 대신 쓸 반복·호출 횟수 측정 방법(예: 판정 대상 호출 프레임의 실행 수를 스택 기록으로 세기)이 필요하다.

### D4. 작업 사본 변경 범위 밖의 테스트 실행 설정 (2.2절, 2.8절)
2.8절이 허용한 변경(단위 테스트 파일, 공용 계측, go.mod)과 2.2절의 빌드 옵션(`-gcflags=all=-l`, 커버리지) 외에 다음을 썼다. 모두 운영 코드를 바꾸지 않는다.
- `go test -vet=off`: gin-vue-admin service/system 패키지의 기존 테스트 파일(auto_code_package_test.go)이 vet 오류로 빌드되지 않는다.
- `-ldflags=-s=false`: 2.5절의 조상 고루틴 스택(GODEBUG=tracebackancestors)의 줄 번호를 함수 시작+오프셋으로 다시 계산하려면 심볼 표가 필요하다.
- listmonk(V010-1, V198-1):
  - 테스트 하네스가 cmd(main) 패키지의 init()보다 먼저 os.Args를 `--config config.toml.sample`로 바꾸고 init() 뒤에 되돌린다. init()이 go test 플래그를 pflag로 파싱하다 종료하기 때문이다.
  - 빌드 플래그 `-X github.com/knadh/listmonk/cmd.frontendDir=frontend`: 프런트엔드 빌드 결과(frontend/dist)가 없으면 init()이 종료한다. frontendDir은 저장소가 빌드 플래그로 바꾸도록 둔 변수다.
  - DB 연결은 환경 변수 LISTMONK_db__*, 스키마는 운영 `--install` 경로로 N마다 새 데이터베이스에 설치한다.

### D5. V198-1: 양성 조건을 만족한 템플릿이 둘 (3.3절)
- 상황: 판정 대상 호출로 생긴 읽기 중 비례·인자 변화인 템플릿이 둘이다. 첨부 미디어 조회(internal/core/media.go:54, attachMedia → GetAttachment)와 캠페인 처리 뒤 정리 고루틴의 캠페인 재조회(cmd/manager_store.go:72, GetCampaign; labeling-guide 5.1 listmonk-07 형태)다. 3.3절은 어느 것을 대표로 고를지 정하지 않았다.
- 적용: 판정 스크립트는 처음 나온 템플릿(media.go:54)을 대표로 적는다. 사전 대표 쿼리 위치(structural.csv, media.go:54)와 같다. 최종 정답은 5.2절대로 사전 기준4(O)를 쓴다.

## 사전 대표 경로와 다른 경로에서 나온 대표 쿼리 (5.2절)
- 시범 5단위에서는 없다(V009-1, V010-1, V198-1 모두 대표 쿼리 위치가 사전 대표 쿼리 위치와 같다).
- 본 실행(v1.2, r1·r2 같음): 두 단위. 둘 다 사전 대표 읽기가 사전 읽기-수정-쓰기(O)로 표시되어 대표 후보에서 빠지고, 그다음 비례·인자 변화 읽기가 대표가 됐다. 최종 정답은 사전 기준4(O)를 그대로 쓴다.
  - V019-6(casdoor): 사전 경로 `addGroupMembers → getGroupMember → object.GetUserByUserIdOnly …`, 사전 위치 scim/group_handler.go:388. 실행 대표 object/user.go:451(`getUser`), 경로 scim/group_handler.go:283 → 408 → object/user.go:850(`UpdateUser` 안 `getUser`) → 451. 사전 위치(388)를 지나는 읽기는 object/user.go:623 템플릿이고 읽기-수정-쓰기로 표시됐다. 이 대표 읽기의 읽기-수정-쓰기 해당 여부는 D15.
  - V162-1(casdoor): 사전 경로 `processGroup → UpdateGroup → getGroup(owner,name) …`, 사전 위치 object/group.go:179. 실행 대표 object/group.go:305(`checkGroupName` 안 `Exist(&Organization{…})`, organization 테이블 조회), 경로 object/ldap_conn.go:774 → 742 → object/group.go:188 → 305. 사전 위치(179)를 지나는 읽기는 object/group.go:154 템플릿이고 읽기-수정-쓰기로 표시됐다. 305는 갱신 대상(group 행)이 아닌 다른 테이블 조회라 읽기-수정-쓰기 근거(group.go:179, 200)에 들지 않는다.

## v1.1 실행 기록 (태그 dyn-protocol-v1.1, 2026-10-12~)

- 저장 범위(규칙 판 변경 아님): 시범 결과를 runs/pilot-v1.0/으로 옮기면서 원시 쿼리 기록(out_N*.jsonl)이 무시 패턴(runs/*/*/)에서 벗어나 커밋됐다. 원시 기록은 판정 증거이므로 앞으로 모든 실행의 out_N*.jsonl을 커밋하도록 eval/dyn/.gitignore에서 그 줄을 지우고, 커버리지 계수는 `**/cover_N*.out`으로 깊이와 상관없이 무시한다. 본 실행(47단위 × 3 N × 2회)의 out_N*.jsonl 예상 크기는 약 30MB(시범 5단위 2회에서 약 1.9MB).

### D6. 판정 대상 경로의 DB 연결이 운영 코드 안에서 고정 드라이버 이름으로 열림 (2.4절, 부록 A) — **결정 대기, 준비 중단**
- 상황: 아래 단위는 판정 대상 경로가 쓰는 `*sql.DB`를 운영 코드가 직접 `sql.Open("<고정 이름>", …)`으로 열고 비공개 필드에 둔다. 테스트는 반복문 패키지에 있어야 해서(2.1절) 그 필드에 래퍼 연결을 넣을 수 없고, 드라이버 이름도 설정으로 바꿀 수 없다(이름이 SQL 방언 선택과 묶여 있음). 그래서 2.4절의 드라이버 래퍼를 끼울 방법이 부록 A 안에 없다.
  - V048-1, V242-1 (semaphore): db/sql/SqlDb.go:523 `sql.Open(dialect, …)`, dialect="sqlite"가 SQL 생성 방언과 같다. 반복문은 services/export 패키지(비공개 load 메서드).
  - V197-1 (memos): store/db/sqlite/sqlite.go:61 `sql.Open("sqlite", …)`, 연결은 sqlite.DB의 비공개 필드. 반복문은 server/api/v1 패키지.
- 같은 종류가 3단위에서 나와 지시대로 준비를 멈추고 보고한다(이 3단위는 아직 실행하지 않았다).
- 확인한 대안(저장소 밖 예제, go1.27.1): 테스트 파일에서 `//go:linkname`으로 `database/sql`의 드라이버 표(`drivers`)를 가져와, 이미 등록된 같은 이름의 드라이버를 dyninst 래퍼(원래 드라이버를 감싼 것)로 바꿀 수 있다. `-ldflags=-checklinkname=0` 없이 빌드·실행된다. 운영 코드는 바뀌지 않지만 부록 A 밖의 조정이다.
- 선택지: (가) 부록 A에 "드라이버 표 교체(linkname)"를 넣는다(규칙 개정, 8절), (나) 위 단위를 확인 불가(`DEP`)로 둔다(현재 규칙).
- **결정(연구자, 2026-10-12): (가).** PROTOCOL v1.2 부록 A.2에 넣었다. 공용 함수 `dyninst.ReplaceDriver`(자체 시험 TestReplaceDriver, `-checklinkname=0` 없이 빌드). 적용 단위: V048-1, V242-1, V197-1(unit.json `driver_replace`, `driver_replace_reason`).

### D7. 대표 쿼리 위치 비교가 공용 실행 도우미 때문에 늘 "다름"으로 나옴 (3.3절) — v1.2에 반영
- 상황: v1.1의 쿼리 위치는 "작업 사본 안 가장 안쪽 프레임"이다. 공용 실행 도우미를 거치는 쿼리(예: semaphore db/sql/SqlDb.go:306, casdoor 외부 어댑터)는 가장 안쪽이 도우미라 사전 대표 위치(예: db/sql/task.go:333)와 늘 달라, "대표 경로 다름" 기록이 대량으로 생기고 D5 대표 선택도 사실상 무력해진다. 라벨에는 영향이 없다(기준4는 사전값).
- 결정(연구자): v1.2 3.3절에 "호출 지점 프레임부터 가장 안쪽 프레임까지의 작업 사본 프레임 중 하나라도 사전 위치 범위에 들면 맞음"으로 넣었다. 분석기 시험 7a·7b.

### D8. 타이머 고루틴 쿼리와 귀속 불가 (2.5절) — v1.2에 반영
- 상황: V073-2(alist)는 판정 대상 호출 up 아래 영속화 쓰기가 tache의 기본 지연(3초) 때문에 time.AfterFunc 타이머 고루틴에서 실행된다. 이 고루틴은 생성 사슬이 끊겨(created by time.goFunc, 부모 기록 없음) 판정 대상 호출과 연결할 수 없다. 처음에는 "사슬이 끊긴 창 안 쿼리가 있으면 ATTRIB"으로 분석기에 넣었다.
- 결정(연구자): 판별을 좁힌다. ATTRIB은 창 안 쿼리 중 (a) 스택에 호출_대상_함수와 맞는 프레임이 있고 (b) 생성 사슬만 끊긴 쿼리가 있을 때만 준다. (a)가 아닌 쿼리는 "귀속 무관 백그라운드"로 로그에만 남긴다. 호출_대상_함수가 `*`인 단위는 (a)를 정할 수 없어 ATTRIB이 없다. v1.2 2.5절과 변경 이력(D8), 분석기 시험 5·6.
- 보완(연구자, 태그 전): 호출_대상_함수가 `*`인 단위는 (a)를 특정 함수로 가를 수 없으므로, 끊긴 사슬 쿼리의 스택에 작업 사본(대상 저장소 코드) 프레임이 있으면 ATTRIB, 라이브러리·런타임 프레임만 있으면 귀속 무관 백그라운드로 본다. v1.2 2.5절과 변경 이력(D8), 분석기 시험 8·9.
- 영향(N=1 기록만 확인, 새로 실행하지 않음): `*` 단위는 V073-2, V091-1 둘이다. V073-2의 창 안 끊긴 사슬 쓰기 1건(UPDATE x_task_items, 타이머 고루틴)은 작업 사본 프레임(internal/db/tasks.go:17·46)이 있어 ATTRIB 대상이다 → 판정 시 확인 불가(ATTRIB) 예상. V091-1은 쿼리가 0건이라 해당 없음.

### D9. 작업 사본의 go:embed placeholder (2.8절) — v1.2에 반영
- 상황: Cloudreve(application/statics/assets.zip)와 bbs-go(web/build/spa/index.html)는 go:embed 대상이 없으면 빌드되지 않는다. `repos/`에는 setup_repos.sh가 만든 빈 placeholder가 있지만(repos.lock `workaround`, CLAUDE.md의 유일한 예외) `git archive`로 만든 작업 사본에는 빠진다.
- 처리: run_dyn.sh가 작업 사본을 만들 때 repos.lock `workaround`의 placeholder를 `repos/`와 같게 만든다(작업 사본 판 v1.2, 목록은 work/<slug>.placeholder.txt와 diff). v1.2 2.8절과 변경 이력(D9). 운영 코드는 바뀌지 않는다.

### D10. 실행하면 프로세스가 대체되는 단위를 실행 전에 확인 불가로 둠 (3.3절)
- 단위: V263-1(listmonk). 반복문(cmd/init.go:1059 `for range sigChan`)의 몸체가 반복마다 respawn()을 무조건 부르고(1062-1069), respawn()은 `syscall.Exec(os.Args[0], …)`로 프로세스를 바꿔치우거나 lo.Fatalf로 끝낸다(1049-1054). 부록 A의 설정·플래그로 피할 수 없어 반복문이 두 번째 반복에 닿을 수 없다. 테스트로 실행하면 테스트 바이너리가 자기 자신으로 대체된다.
- 처리: 현재 규칙(3.3절 `UNREACHED`)을 실행 없이 적용한다. unit.json에 `unresolved: UNREACHED`와 이유를 실행 전에 적고, run_dyn.sh는 테스트를 실행하지 않고 그 원인 코드로 결과를 남긴다. 규칙 변경은 아니지만 "실행 없이 정한 확인 불가"라 기록한다.

### 참고(D 번호 없음): 준비 단계에서 정한 실행 조건
- V235-3, V235-6(Cloudreve): 반복문 함수 deleteFiles를 사용자 N명의 my navigator N개로 된 targets로 직접 부른다(2.1절 직접 호출). 처음에는 "운영 Delete 경로에서 삭제 가능한 navigator가 사용자당 최대 2개"라고 적었으나 정확하지 않았다(2026-10-12 정정): my navigator는 사용자당 1개로 묶이지만(my_navigator.go:81-87), trash navigator의 id는 경로의 id 부분을 확인 없이 쓰고(dbfs.go:781-782) trashNavigator.To는 그 id와 무관하게 현재 사용자의 휴지통을 찾으므로(trash_navigator.go:72-97), id 부분이 다른 휴지통 경로 N개로 운영 Delete 경로에서도 navigator가 N개 생길 수 있다. 반복 수는 코드로 2 이하로 묶이지 않으며, 이 제약은 테스트 데이터를 만드는 방식에만 걸린다. 그래서 D11로 올리지 않고 참고 기록으로 둔다.
- V091-1(Artalk): 2.6절 k·N(k=2). 스코프 함수가 안에서 Scopes를 다시 불러 반복문 함수가 항목마다 한 번 더 실행된다(scope_site.go:43, unit.json `iteration_factor`).
- V078-1, V078-2(tinode): N=1 시험에서 귀속 0건. 계측 문제가 아니라 rows.Next/Scan이 새 쿼리를 내지 않는다(PROGRESS.md에 근거).


## v1.2 본 실행 기록 (태그 dyn-protocol-v1.2, 2026-10-13)

- 실행: 연구자가 tmux에서 `scripts/run_dyn.sh --all`을 한 번 실행했다(r1 02:45:17 시작, r2 02:54:42 시작, 03:03:57 끝). 전체 출력은 run_all_v1.2.log. 52단위(실행 51 + 실행 전 UNREACHED 1) × r1·r2가 모두 끝까지 돌았고 끊긴 단위는 없다. 기준3 X(구조) 8단위는 실행하지 않고 structural.csv 값으로 결과 표에 들어갔다.
- 재현성(5.2절): r1과 r2의 단위별 동적 결과가 52단위 모두 같다. 범주뿐 아니라 I·C·읽기·쓰기 수, 대표 템플릿·위치, 인자 변화도 모두 같다. `NONDET` 없음.
- 아래 D12~D15는 현재 규칙으로 낸 결과를 그대로 두고 기록만 한다(8절). 테스트, unit.json, 분석기는 고치지 않았다. 규칙이나 테스트를 바꿀지는 연구자가 정한다.

### D12. 첫 시작 때 실행 두 개가 겹쳐 돌아 둘 다 중단 (7절, 5.2절)
- 상황(연구자 보고): 첫 시작 때 실수로 `run_dyn.sh --all` 두 개가 겹쳐 돌았다. 연구자가 둘 다 중단하고, 그 결과(runs/r1, 로그)를 저장소 밖 `~/dyn_aborted_20261013/`으로 옮겼다. 추적 파일이 바뀌지 않은 것을 확인한 뒤 tmux에서 한 번만 다시 시작했다.
- 옮긴 내용(목록과 시각만 확인, 내용은 판정에 쓰지 않음): `r1/`(PROTOCOL_VERSION과 V009-1~V073-2의 10단위 디렉터리, 마지막 수정 02:44:22), `run_all_v1.2.log`(47줄, 10단위째 V073-2 N=1에서 끝남, 02:44:24). r2 디렉터리는 없다.
- 처리: 중단분은 결과에 쓰지 않는다. 결과는 다시 시작한 한 번의 실행(r1·r2)뿐이다. 두 실행이 같은 작업 사본·DB 컨테이너를 함께 썼을 수 있지만, 다시 시작한 실행은 단위·N마다 데이터를 새로 만들고(테스트 설계), r1·r2 결과가 모두 같아 남은 영향은 보이지 않는다.

### D13. V078-1, V078-2(tinode): N=5·20에서 테스트 데이터 준비 실패 (3.1절) — 현재 규칙 결과 확인 불가(`UNREACHED`)
- 상황: 두 단위 모두 r1·r2에서 N=1은 통과하고 N=5·20은 테스트의 준비 단계 쓰기(`INSERT INTO users`, v078_1_dyn_test.go:31, V078-2도 같은 구조)에서 `Error 1062 (23000): Duplicate entry '0' for key 'users.PRIMARY'`로 실패했다. 기록 창(Begin) 전에 멈춰 판정 대상 호출까지 가지 못했다.
- 원인: 테스트가 사용자 id를 `store.DecodeUid(tt.Uid(1000+i))`로 만든다. 공용 하네스(tests/_tinode_mysql)가 UID 생성기를 초기화하지 않아 `store.DecodeUid`가 늘 0을 돌려준다(server/store/types/uidgen.go:82-83 `if ug == nil || ug.seq == nil { return 0 }`). 사용자가 1명인 N=1에서는 드러나지 않았고, N≥2에서 id 0이 겹친다. 계측·운영 코드 문제가 아니라 테스트 데이터 준비의 결함이다.
- 현재 규칙 결과: N=5·20의 I·C를 셀 수 없어 분석기가 P1·P2 불성립으로 확인 불가(`UNREACHED`), 최종 정답 미확정을 냈다. PROTOCOL의 원인 코드 중 "테스트 준비 실패"를 따로 나타내는 것은 없어 분석기 값(`UNREACHED`)을 그대로 둔다.
- 참고(판정에 쓰지 않음): N=1 기록에서는 두 단위 모두 판정 대상 호출로 생긴 쿼리가 0건이다(rows.Next/Scan은 새 문장을 내지 않음, 준비 단계 기록).
- 연구자 결정 사항: (가) 현재 결과(미확정 `UNREACHED`)를 유지, (나) 하네스의 id 생성만 고쳐(예: DecodeUid 대신 겹치지 않는 정수 id 사용) 두 단위를 다시 실행. (나)는 테스트 수정이라 7절의 "다시 시도하지 않는다"(시간 상한 규칙)와 8절 절차를 함께 따져야 한다.

### D14. V144-1(Cloudreve): 준비 단계의 운영 호출이 반복문 함수를 함께 실행해 I(N)=2N-1 (2.6절) — 현재 규칙 결과 확인 불가(`UNREACHED`)
- 상황: I(N)=1, 9, 39(N=1, 5, 20, r1·r2 같음), C(N)=1, 5, 20. I(N)=N도 I(N)=k·N도 아니어서 P1이 깨졌다. 쿼리는 세 N 모두 0건이다(DB 없는 메모리 잠금).
- 원인: 2.6절의 커버리지 계수는 테스트 전체(기록 창 밖 포함)를 센다. 테스트는 잠금 N개를 운영 `memLS.Create`로 만드는데, 운영 Create가 매번 반복문 함수 `collectExpiredNodes`(pkg/webdav/lock.go:138)를 먼저 부른다. 두 번째 잠금부터는 힙이 비어 있지 않아 반복문 몸체(140)가 한 번 실행되고 만료 전이라 break(141)한다. 그래서 준비 단계에서 N-1번, 판정 대상 호출 때 N번이 더해져 I(N)=2N-1이다. 커버리지 수치가 이를 뒷받침한다: N=5에서 함수 진입(139) 6회, break(141) 4회, 판정 대상 호출 블록(143) 5회. N=1 시험에서는 잠금이 1개라 드러나지 않았다.
- 현재 규칙 결과: P1 불성립 → 확인 불가(`UNREACHED`), 최종 정답 미확정.
- 참고(판정에 쓰지 않음): 판정 대상 호출 때의 반복 수만 보면 I(N)-(N-1)=N이고 C(N)=N이다. 이를 P1 성립으로 보면 쿼리 0건이라 동적 음성 → 최종 정답 아님(기준4 사전값 `-`)이다.
- 연구자 결정 사항: (가) 현재 결과 유지, (나) 2.6절에 "준비 단계에서 운영 함수가 반복문 함수를 함께 실행하면 그 실행 수를 커버리지로 확인해 빼고 근거를 적는다"를 넣는 규칙 개정(8절). 이 단위의 5.1절 대안 라벨은 `아님`이다.

### D15. V019-6(casdoor): 읽기-수정-쓰기로 볼 템플릿의 범위가 사전 위치 열과 근거 열에서 다름 (3.4절, 5.2절) — 현재 규칙 결과 동적 양성 → 가능성 높음
- 상황: structural.csv의 V019-6은 `읽기수정쓰기`=O이고, 근거 열에 "getGroupMember로 사용자를 읽고 … UpdateUser(scim/group_handler.go:402-408, object/user.go:850·959). UpdateUser 안 getUser도 갱신 전 조회"라고 적혀 있다. 하지만 `사전_대표_쿼리_위치` 열은 scim/group_handler.go:388 하나다. 분석기는 읽기-수정-쓰기 표시를 `사전_대표_쿼리_위치`로만 정한다(scripts/dyn_analyze.py `rmw_locs`).
- 실행 결과: 388을 지나는 읽기(object/user.go:623)는 읽기-수정-쓰기로 표시됐다. 근거 열이 갱신 전 조회로 적은 `UpdateUser` 안 `getUser`(object/user.go:850 → 451)는 사전 위치 범위 밖이라 일반 읽기로 셌다(비례 1·5·20, 인자 변화). 5.2절의 "사전에 보지 못한 템플릿은 읽기로 센다"를 적용한 결과다. 그래서 동적 양성(대표 user.go:451) → 기준4 O → 가능성 높음이다.
- 애매한 점: 이 템플릿은 근거 열에서는 사전에 본 것이다. 근거 열까지 사전 값으로 보면 451도 읽기-수정-쓰기다. 그러면 남는 일반 비례 읽기는 object/syncer.go:77(비례, 인자 동일)뿐이라 동적 동일 조회 → 아님이 된다.
- 같은 문제가 다른 단위에 있는지 확인: 읽기수정쓰기=O인 6단위(V019-6, V059-3, V162-1, V172-13, V228-1, V235-6) 중 읽기-수정-쓰기로 표시되지 않은 비례·인자 변화 읽기가 있는 단위는 V019-6과 V162-1뿐이다. V162-1의 그것(group.go:305)은 다른 테이블(organization) 조회라 근거 열에도 없다. 해당 단위는 V019-6 하나다.
- 연구자 결정 사항: (가) 현재 결과(가능성 높음) 유지, (나) 근거 열의 위치도 읽기-수정-쓰기 판별에 쓰도록 규칙을 고친다(8절, 분석기 변경, 모든 단위 재판정). 이 단위의 5.1절 대안 라벨은 `아님`이다.

### 참고(D 번호 없음)
- 단위 로그 머리글: logs/<unit_id>.txt 첫 줄이 "(PROTOCOL v1.0)"으로 찍힌다(scripts/dyn_analyze.py:712의 고정 문자열). 실제 판은 바로 아래 "프로토콜: v1.2 / 실행: r1(… git: dyn-protocol-v1.2 …)" 줄이 맞다. 판정에는 영향이 없고 분석기는 고치지 않았다.
- 대표 후보 여럿(3.3절, D5·D7): V130-3(ent/file_query.go:646, ent/entity_query.go:463)과 V235-3(두 템플릿 모두 가장 안쪽 위치 ent/tx.go:254)은 두 후보가 모두 사전 위치에 맞아 처음 기록된 후보를 대표로 적었다(메모 "대표 후보 여럿"). 사전 위치와 맞으므로 5.2절 경로 차이 기록 대상은 아니다.
- V073-2: D8 보완대로 창 안의 끊긴 사슬 쓰기 1건(세 N 모두 1건)으로 확인 불가(`ATTRIB`). 준비 단계의 예상과 같다.
- 창 밖 귀속 쿼리(2.4절)와 귀속 무관 백그라운드(D8)는 모든 단위에서 0건이다.
- 소요 시간(timing.csv)은 연구자가 실행 중 다른 작업을 했으므로 성능 지표로 쓰지 않는다.

## v1.3 개정 (연구자 결정 2026-10-13, dyn-results-v1.0을 본 뒤)

- 결정: D13은 테스트 버그로 고친다. D14는 2.6절을 고쳐 I(N)·C(N)을 기록 창 안에서만 센다(규칙 변경, 모든 단위). D15는 분석기 구현 버그로 고친다. 단위 로그 머리글의 판 고정 문자열도 고친다. 실행 대상 52단위 전체를 v1.3으로 다시 실행한다(r1·r2). v1.2 결과는 태그 `dyn-results-v1.0`으로 고정돼 있다.
- **D13 처리(테스트 버그 수정)**: 공용 하네스 tests/_tinode_mysql/tinode_harness_dyn_test.go에서 UID 생성기를 운영과 같은 방식으로 초기화한다. 운영 `store.Store.Open`은 `uGen.Init(workerId, store_config.uid_key)`을 부른다(server/store/store.go:71). 하네스는 같은 `types.UidGenerator.Init`을 부른다. 키는 기본 설정 server/tinode.conf의 `uid_key`, workerId는 독립 서버에서 `clusterInit`이 돌려주는 1(server/cluster.go:962)이다. 만든 생성기는 저장소의 `store.SetTestUidGenerator`로 넣는다. 단위 테스트(V078-1, V078-2)와 운영 코드는 바꾸지 않았다. `--build-only`만 확인했다(두 단위 rc=0). 고친 단위: V078-1, V078-2.
- **D14 처리(v1.3 2.6절)**: dyninst covwin.go, run_dyn.sh(`-covermode=atomic`, `DYN_COVWIN`, `-test.gocoverdir`, `covdata debugdump`), dyn_analyze.py(`parse_covmap`, `decode_raw_counters`, `window_blocks`)를 고쳤다. 구현 방법과 `runtime/coverage`를 쓰지 않는 이유는 PROTOCOL 2.6절에 적었다. 확인은 dyninst `TestCovWindow`와 분석기 시험 10(a~c)으로 했다.
- **D15 처리(분석기 구현 수정)**: dyn_analyze.py `rmw_locations`가 `사전_대표_쿼리_위치`와 `읽기수정쓰기_근거` 열의 위치를 함께 읽는다. 표기 해석은 PROTOCOL 5.2절과 분석기 시험 11(a~d)에 적었다. 읽기수정쓰기=O인 7단위의 해석 결과(structural.csv는 그대로):
  - V011-1: app/admin/service/sys_api.go:123-125 (기준3 X 구조, 실행하지 않음)
  - V019-6: scim/group_handler.go:388, 402-408 / object/user.go:850, 959
  - V059-3: object/user.go:850, 959
  - V162-1: object/group.go:179, 200
  - V172-13: backend/internal/data/repo/repo_entities.go:2808-2811, 2803-2833, 2855
  - V228-1: server/service/system/sys_api.go:26, 26-29
  - V235-6: inventory/file.go:556, 543-546, 570-573
  - 5.1절 대안 라벨: V019-6의 v1.0 결과(가능성 높음).
- **로그 머리글**: dyn_analyze.py가 단위 로그 첫 줄의 판을 실행 기록(runs/<run>/PROTOCOL_VERSION)에서 읽는다(분석기 시험 12).
- **계측 확인 보강(VALIDITY.md (a))**: dyninst가 `Begin` 전에 래퍼를 지난 문장 수를 `queries_before_begin`으로 남긴다(내용은 남기지 않음, 판정에 쓰지 않음). PROTOCOL 2.4절.
- **테스트 타당성 점검(VALIDITY.md)**: runs/r1 기록만 써서 (a)~(d)를 점검했다. 새로 나온 테스트 버그는 없다(D13만). 그래서 다른 단위의 테스트는 고치지 않았다.
- **이전 결과 사본(PROTOCOL 8절)**: v1.3 재실행이 runs/r1·r2, results.csv, logs/를 덮어쓰므로, v1.2 결과(dyn-results-v1.0)를 runs/results-v1.0/에 그대로 복사했다(cover_N*.out은 git 제외). v1.0·v1.1 결과 차이 보고에 쓴다.

## 독립 검토(REVIEW.md) 반영과 표본 확대 준비 (2026-10-13, v1.3 태그 전)

- 검토: 결과를 보지 않은 다른 세션이 52단위의 테스트를 읽기만 하고 검토했다(REVIEW.md, 커밋 e3374a1). 작성자 응답은 REVIEW.md의 각 "문제"·"확인 필요" 행과 H1·H2 아래에 코드 근거와 함께 적었다.
- **V235-3, V235-6 테스트 수정(REVIEW H2)**: 반복 대상을 운영에서 만들 수 있는 형태로 바꿨다. 이전에는 사용자 N명의 my navigator N개였는데, 운영 Delete는 다른 사용자 경로를 거부하므로(my_navigator.go:81-87) 운영 입력이 아니었다.
  - 새 형태: 사용자 1명의 폴더 N개를 운영 `DBFS.SoftDelete`로 휴지통에 옮기고, id 부분이 다른 휴지통 경로 `cloudreve://t<i>@trash/<이름>` N개를 운영 Delete와 같은 호출(getNavigator, getFileByPath)로 trash navigator N개에 묶는다(dbfs.go:781-782, trash_navigator.go:72-97, navigator.go:138-144).
  - 확인(결과에 쓰지 않음, 산출물은 저장소 밖): --build-only 통과, N=1·N=2 준비 성공, navigator 수 = N, 창 안 반복문 몸체 블록(manage.go:832) 실행 수 = N. N≥5와 r1/r2는 돌리지 않았다.
  - 판정 대상 호출(841 Walk, 852 fc.Delete)과 구조 판정은 바뀌지 않는다.
- **기준3 검토 응답(structural.csv는 아직 고치지 않음)**: V111-1, V205-1, V091-1은 운영 코드에서 반복 대상의 상한(1 또는 2)이 정해진다는 검토 지적에 동의했다(REVIEW.md 응답 행). labeling-guide v1.1 기준3("코드에서 찾은 작은 개수 상한")으로 X에 해당한다고 본다. 정정은 PROTOCOL 5.3절(구조 판정 정정 절차)대로 모든 단위의 구조 검토가 끝난 뒤 한꺼번에 하고, 원래 판정은 5.1절 대안 라벨로 남긴다.
- **V073-2(REVIEW 확인 필요)**: 준비 단계 `mgr.Add`가 켠 debounce 타이머가 창 안 쓰기와 합쳐진다는 지적에 동의했다. 지시에 따라 응답만 적고 테스트는 고치지 않았다(고친다면 `Begin` 전 3초 넘게 기다림, 연구자 결정). → 뒤에 연구자 결정으로 고쳤다(D17).

### D16. V084-7(bbs-go, 2차 표본 확대 단위): 운영 호출처가 없는 함수 값 호출을 실행 전에 확인 불가로 둠 (3.3절, D10과 같은 처리)
- 판정 대상 호출 `callback(list)`(internal/services/topic_service.go:495)는 반복문 함수 `topicService.Scan`(486)의 함수 값 인자다. 저장소 안에 `topicService.Scan` 호출처가 없다(ScanByUser·ScanDesc·ScanDescWithDate만 호출됨).
- 운영 callback이 없어 판정 대상 호출의 대상을 운영 코드로 정할 수 없고, 테스트가 callback을 지어내면 운영 경로가 아니다.
- 처리: 연구자 결정(2026-10-13)에 따라 tests/V084-7/unit.json에 `unresolved: UNREACHED`와 이유를 실행 전에 적었다. B_structural.csv 메모에도 적었다. 실행하지 않는다.

### 표본 확대 (A) 구조 판정 작성 (2026-10-13)
- eval/dyn/expansion/A_structural.csv: 개발 세트 30단위의 구조 판정을 A_units.csv(라벨 없음)와 repos/ 원본 코드만 보고 B_structural.csv와 같은 방식으로 채웠다. A_key.csv와 개발 세트 판정 파일(reviewed_v3 등)은 열지 않았다.
- 결과 분포(구조 판정만): 기준3 X(구조) 7(answer-12, bbs-go-12, chat-03, go-admin-02, go-admin-09, memos-12, wakapi-09), 기준4 O 21 / X 4 / `-` 5, 읽기-수정-쓰기 O 5.
- 실행 전 확인 불가 후보(연구자 결정 필요): server-05(gotify, 5분 ticker 채널 반복이라 N=20에 100분, 7절 시간 상한 초과). wakapi-09는 반복 범위가 코드 고정(지난 12개월, 약 365개)이라 기준3 X(구조)로 두었으나 반복 수가 커서 확인 필요로 메모했다.
- 가림 노출 기록: labeling-guide v1.1 본문(123행)이 chat-03을 "코드 상한이 있어 아님" 예로 들고 있어, 이 단위의 개발 세트 판정 방향이 판정 기준 문서에서 보였다. chat-03의 기준3 X는 코드 근거(normalizeTags(…, maxTagCount), 기본 16)로 정했다.

### D17. V073-2: 준비 단계 debounce 타이머가 창 안 쓰기와 합쳐지지 않게 Begin 전에 기다림 (REVIEW.md 지적, 테스트 수정)
- 지적(REVIEW.md V073-2 확인 필요): 준비 단계의 `mgr.Add`(tache@v0.1.5 manager.go:65-89)가 debouncePersist로 `time.AfterFunc` 타이머(utils.go:27-37)를 건다. 기다리지 않고 `Begin`하면 반복 안 `SetProgress`의 타이머 `Reset`과 합쳐져, 준비 단계 영속화와 반복이 만든 영속화가 창 안 쓰기 하나로 나온다.
- 수정(연구자 결정 2026-10-13): tests/V073-2/v073_2_dyn_test.go가 `Begin` 전에 `*tache.DefaultOptions().PersistDebounce + 2초`만큼 기다린다(`dynSetupPersistMargin`). 운영 기본 PersistDebounce는 3초(tache@v0.1.5 option.go:23)이고, 운영 관리자(internal/bootstrap/task.go:25)는 지연 옵션을 바꾸지 않는다. 그래서 5초를 기다린다. 여유 2초는 타이머 고루틴의 쓰기(SQLite 1건)가 끝날 시간이다.
- 기록: unit.json의 `setup_wait`, `setup_wait_reason`. 이 두 키는 부록 A 밖이라 run_dyn.sh가 경고를 내고, 이 항목이 그 기록이다. 판정 대상 호출, 창(fixed 30초), 설정 변경(task_persistant)은 바뀌지 않는다.
- 확인(--build-only, N=1·N=2 시험만, 결과에 쓰지 않음): 창 I=C=N, Begin 전 문장 165, 창 안 끊긴 사슬 쓰기 1건이 남는다(반복 안 SetProgress가 다시 건 타이머의 쓰기).
- **영향**: v1.0 결과(dyn-results-v1.0, v1.2 규칙)의 V073-2는 확인 불가(ATTRIB)였다. 고친 테스트로 v1.3을 다시 실행하면 창 안 쓰기 구성이 바뀌므로 결과가 바뀔 수 있다. 다만 남는 창 안 쓰기도 타이머 고루틴(사슬 끊김)이라 D8 보완 규칙으로는 여전히 ATTRIB가 될 수 있다. 결과는 v1.3 본 실행에서 정한다.

### D18. 부록 A.2 가짜 시계(testing/synctest) 추가와 server-05 (표본 확대 A)
- 상황: server-05(gotify)의 반복은 router.Create가 띄운 고루틴의 코드 상수 5분 ticker 반복(router/router.go:71-87)이다. 실제 시간으로는 N=20에 100분이 걸려 7절 시간 상한을 넘는다.
- 처리(연구자 지시 2026-10-13): Go 표준 `testing/synctest`로 ticker를 가짜 시계에서 돌릴 수 있는지 시도했다. 운영 코드는 고치지 않았다. 되었으므로 PROTOCOL 부록 A.2에 "가짜 시계(v1.3, testing/synctest)"를 사용 조건(코드 상수 주기의 시간 기반 반복이라 실제 시간으로 시간 상한을 넘는 단위만)과 함께 넣고 변경 이력에 적었다. run_dyn.sh가 unit.json의 `fake_clock`, `fake_clock_reason` 키를 알게 했다.
- 창: Begin부터 가짜 시간 N×주기+1초 뒤 `synctest.Wait`로 N번째 처리를 기다린 시점에 EndFixed. bubble을 닫을 때 끝나지 않는 운영 고루틴 때문에 나는 "main bubble goroutine has exited but blocked goroutines remain" 오류 하나만 기록을 마친 뒤 받아들인다. bubble 안에서는 실제 네트워크 소켓을 쓰지 않는다(SQLite 파일만).
- 확인(저장소 밖 임시 사본, N=1·N=2만, 결과에 쓰지 않음): DB 연결과 dyninst 래퍼가 bubble 안팎에서 문제없이 동작했다. 창 I=C=N, 판정 대상 호출 스택 귀속 N, 고루틴 사슬(router.Create → ticker 고루틴) 연결됨.
- **막힘(연구자 결정 필요)**: 작업 사본(work/gotify__server)에서는 router 패키지가 실행 중 UI 빌드 산출물 `ui/build/index.html`, `ui/build/manifest.json`을 읽는데 없어서 테스트가 실패한다. setup_repos.sh의 embed placeholder(repos.lock workaround `ui/build/placeholder`)는 빌드만 통과시킨다. 선택지: (1) D9와 같이 이 두 파일을 빈 placeholder로 작업 사본에 만든다(repos/ 원본은 그대로, 만든 경로 기록), (2) 실행 전 TIMEOUT으로 두고 이유를 적는다. 결정 전에는 실행하지 않는다.

### 표본 확대 준비 기록 (2026-10-13, 구조 검토 진행 중)
- 범위와 현황은 PROGRESS.md "표본 확대 준비". 기준3 X(구조) A 7·B 4단위는 구조 검토 결과를 기다리며 건너뛰었다. 구조 판정 파일은 고치지 않았다.
- **새 공용 하네스**(운영 초기화 순서를 따름, 각 파일 머리말에 근거): _bbsgo_services(외부 테스트 패키지 services_test, import 순환), _bbsgo_render(render_test), _alist_s3, _alist_handles, _alist_op_ext(op_test), _alist_common_ext(common_test), _answer_activity(activity_test), _goploy_tmpl과 그 인스턴스 _goploy_api_server·_goploy_deploy·_goploy_task. 외부 테스트 패키지는 부록 A.2 import 순환 항목에 따른다.
- **goploy 데이터**: server 테이블의 UNIQUE(namespace_id, ip)(uk_namespace_ip) 때문에 서버 N개에 서로 다른 IP 127.0.0.(i+1)을 준다(N=2에서 중복 키 오류로 확인). 반복 대상 수만 맞추는 데이터 선택이고 판정 경로는 같다.
- **writefreel-02**: 반복 안 `makeActivityPost`의 HTTP POST는 운영 연결 검사(safeDialContext, webfinger.go:130-155)가 루프백 inbox를 거부해 오류 로그만 남긴다. 가짜 inbox 서버를 띄우지 않았고 연결 검사를 우회하지 않았다. 반복 안 DB 호출 수와는 무관하다.
- **Cloudreve-02**: 이전한 사용자가 없는 상태라 폴더마다 운영의 소유자 없음 경로로 건너뛴다. 판정 대상 호출(페이지 조회)은 페이지마다 한 번이라 무관하다.
- **막힘·결정 필요(실행 전 처리 후보)**:
  - V086-2, V086-3(semaphore): 판정 대상 오류 분기에 닿을 수 없다. `Agent.Close`는 오류를 돌려주지 않고 두 번 닫으면 panic이 난다. 실행 전 UNREACHED 후보(D10·D16과 같은 처리).
  - V046-5(one-api): `render.ObjectData`의 직렬화 실패 분기에 운영 입력으로 닿을 수 없다. 실행 전 UNREACHED 후보.
  - V209-1, V209-2(memos): user_setting의 UNIQUE(user_id, key)와 열거형 키 7개 때문에 반복 수가 7 이하라 N=20을 만들 수 없다. 기준3 X 후보이므로 구조 검토 결과를 기다린다(B_structural.csv는 고치지 않음).
  - answer-14(apache/answer): 진입 경로가 깊고 내부 테스트는 import 순환이라 외부 테스트로 운영 경로를 다시 만들어야 한다. 이번 준비에서는 미뤘다.

### D19. 구조 판정 정정(PROTOCOL 5.3절)과 읽기-수정-쓰기 해석 (2026-10-13, v1.3 본 실행 전)
- 지적 출처: STRUCT_REVIEW.md(결과를 보지 않은 별도 세션, 130단위 양방향 검토, 커밋 e3ab95c) "제안 표". 작성자 응답은 같은 문서 "작성자 응답"에 코드 근거와 함께 적었다.
- 연구자 결정: 읽기-수정-쓰기 = 읽는 행 = 쓰는 행(PROTOCOL 3.4절, v1.3). 다른 행 확인 뒤 쓰기는 확인 후 쓰기, 그 읽기는 일반 읽기.
- 고친 단위(원래 값 → 새 값, 고친 파일). 각 행 메모 열에 "5.3절 정정"과 원래 값을 남겼다.
  - V091-1: 기준3_구조 해당없음(근거 `-`) → X(상한 2, 운영 호출처의 인자 수). structural.csv. STRUCT_REVIEW 제안 표 3행.
  - V111-1: 기준3_구조 해당없음(근거 "요청 입력") → X(상한 1). structural.csv. 제안 표 1행.
  - V205-1: 기준3_구조 해당없음(근거 "요청 입력(지울 별칭 목록), 코드 상한 없음") → X(상한 1). structural.csv. 제안 표 2행.
  - V172-13: 읽기수정쓰기 O(근거 "부모 위치의 존재를 확인하는 조회 … 갱신 대상(쓰기)을 위한 존재 확인") → X(읽는 행 ≠ 쓰는 행). 메모 "닿는 읽기가 모두 읽기-수정-쓰기(위치 미리 만들기)"는 원래 값으로 메모에 남김. structural.csv. 제안 표 4행.
  - wakapi-14(표본 확대 A): 읽기수정쓰기 X → O, 사전_대표_쿼리_위치 빈 칸 → repositories/leaderboard.go:29-32, 근거 열에 위치 보완. expansion/A_structural.csv. 제안 표 5·6행.
- 고치지 않은 지적: v2-04 기준4 O → X(제안 표 7행). 작성자 반대 — X가 데이터 조건(OPML 분류 이름이 DB에 없을 때)에서만 생겨 코드로 확인되지 않음. 연구자 지시("코드로 확인될 때만 동의")에 따라 원래 값 O를 둔다. 기준4 근거 열이 판정 대상 호출 안의 일반 읽기(CategoryIDExists, internal/validator/feed.go:29)를 다루지 않는 점은 검토자 지적이 맞다. 근거 열을 고칠지는 연구자가 정한다(값은 그대로).
- 130단위 읽기-수정-쓰기 재확인 결과: 위 해석으로 값이 바뀌는 단위는 V172-13(O → X)과 wakapi-14(X → O, 작성 오류)뿐이다. 단위별 확인은 STRUCT_REVIEW.md "작성자 응답" 아래 문단.
- 대안 라벨(PROTOCOL 5.1절): V091-1 `아님`, V111-1 `아님`, V205-1 `가능성 높음`(셋 다 원래 구조 판정으로 낸 dyn-results-v1.0의 최종 정답. v1.3에서는 기준3 X라 실행하지 않으므로 v1.2 규칙 결과를 쓴다). V172-13과 wakapi-14는 실행 단위라 본 실행 기록을 정정 전 구조 판정 파일(커밋 c497fae)로 다시 판정해 채운다(지금은 라벨 없음, score_test.py 파서가 읽지 않는 형식). 참고로 V172-13의 dyn-results-v1.0 값은 아님(동적 동일 조회).
- 작성자가 v1.0 결과를 본 상태에서 한 동의라는 점을 PROTOCOL 10절에 적었다. 결과판(dyn-results-v1.1)은 이 정정 뒤의 structural.csv(이 커밋)를 쓴다.
- 실행 대상 변화: structural.csv 기준3 X 8 → 11단위, run_dyn.sh 기본 목록 52 → 49(V263-1 실행 전 UNREACHED 포함). `--build-only` 전체: 48단위 build rc=0(산출물은 저장소 밖).
- 가림 노출 기록(표본 확대 A): labeling-guide v1.1 경계 사례 표(102·104행, 200행)가 Cloudreve-02(페이지 반복, 아님·기준4 X)와 wakapi-10(작업 단위 배치, 가능성 높음)을 예로 든다. 두 단위는 개발 세트(A)에 들어 있어, 판정 기준 문서에서 그 사례의 판정 방향이 보였다(chat-03과 같은 종류, 앞의 "표본 확대 (A) 구조 판정 작성" 항목). A_structural.csv의 두 단위 구조 판정(Cloudreve-02 기준4 X 규칙 2, wakapi-10 기준4 O)은 코드 근거로 정했고 이번에 바꾸지 않았다.

- (추가, 2026-10-13 태그 전) **v2-04 근거 보완, 값 변경 없음**: expansion/A_structural.csv의 v2-04 기준4_근거 열에 CategoryIDExists 읽기(internal/validator/feed.go:29) 설명을 덧붙였다 — 분류가 반복 전부터 있으면 이름 목록으로 미리 가져올 수 있고, 같은 반복(CreateCategory, opml/handler.go:116-118)이나 앞 반복에서 만들어지면 의존이 생긴다. 기준4 값 O는 그대로다(연구자 결정).
- (추가) **정정 전 구조로 다시 판정하는 방법**: 분석기에 `--structural <파일> --tag <이름>`을 더했다(scripts/dyn_analyze.py, 기본은 structural.csv). 결과는 analysis_<이름>.json, report_<이름>.txt, results_<이름>.csv로 따로 쓰고 기본 결과와 단위 로그는 건드리지 않는다. 기본이 아닌 파일에 --tag가 없으면 거부한다. 가짜 기록으로 분석기 시험 13(a~d)을 더했다. 정정 전 파일은 커밋 c497fae에서 그대로 꺼냈다: eval/dyn/structural_pre_v1.3.csv, eval/dyn/expansion/A_structural_pre_v1.3.csv(현재 파일과의 차이는 정정 5건 행뿐, v2-04 근거 보완은 정정 전 파일에 넣지 않음). PROTOCOL 5.1절 V172-13·wakapi-14 항목이 이 옵션을 쓴다.
- (추가) 읽기-수정-쓰기 "같은 행" 예시: 연구자가 FirstOrCreate형 해석(같은 키 행 존재 확인 뒤 INSERT = 같은 행)에 동의해 PROTOCOL 3.4절에 예를 적었다. 값이 바뀌는 단위는 없다.
- (추가) 방법 검증(A) 보고: SAMPLING_PLAN.md (A) "보고"에 일치도를 A 전체 30단위와 지침 예시로 판정 방향이 노출된 3단위(chat-03, Cloudreve-02, wakapi-10)를 뺀 27단위로 함께 낸다고 적었다(결과 전).
- (추가, 2026-10-13, dyn-results-v1.1 뒤) **V209-1, V209-2(표본 확대 B) 기준3 해당없음 → X.** 지적: 작성자가 준비 중 발견(DEVIATIONS "표본 확대 준비 기록"), 동의: 결과를 보지 않은 검토 세션(REVIEW_PROGRESS.md "구조 V209-1·2 기준3 X 동의"). 근거: 반복 대상은 `SELECT key FROM user_setting WHERE user_id = $1`(store/db/postgres/user_delete.go:239, 261-263)의 결과 행이고, user_setting은 UNIQUE(user_id, key)(store/migration/postgres/LATEST.sql:26-30), key는 운영 저장 경로(UpsertUserSetting, user_setting.go:13-)가 열거형 UserSetting_Key 이름(7개, proto/gen/store/user_setting.pb.go:29-41)으로만 쓴다. 상한 7 < 20. 정정 전 파일: expansion/B_structural_pre_v1.3.csv(정정 직전 커밋의 B_structural.csv 그대로, 차이는 두 행뿐). **두 단위는 실행한 적이 없어(준비 단계에서 건너뜀) 원래 구조 판정으로 낸 최종 정답이 없으므로 5.1절 대안 라벨은 없다.**

### D20. server-05: 실행 중 읽는 정적 빌드 산출물 placeholder (PROTOCOL 2.8절 v1.3, D18 막힘 해소)
- 연구자 결정(2026-10-13): D9 규칙을 "실행 중 읽는 정적 빌드 산출물"까지 넓힌다. gotify의 router.Create → ui.Register는 go:embed FS(ui/serve.go:15)에서 ui/build/index.html, manifest.json을 읽고(54-56, 68-72) 없으면 panic한다. 저장소에는 프론트엔드 빌드 결과물이 없다(repos.lock workaround는 빌드용 `ui/build/placeholder`뿐).
- 처리: tests/server-05/unit.json `static_placeholders`에 두 경로와 이유를 적고, run_dyn.sh가 작업 사본(work/gotify__server)에만 빈 파일을 만들어 작업 사본 diff에 "정적 빌드 산출물 placeholder"로 남긴다. `repos/`는 건드리지 않는다. 판정 경로(ticker 반복 → UpdateClientTokensLastUsedAndExpiresAt)는 이 파일 내용을 쓰지 않는다. 같은 작업 사본을 쓰는 다른 gotify 단위(V032-1, 기준3 X라 실행 안 함)에는 영향이 없다.
- 확인(--build-only, N=1·N=2만, 결과에 쓰지 않음): 창 I=C=N, 판정 대상 호출 스택 귀속 N, 귀속 불가 0, 가짜 시간 창 끝 +301초·+601초.

### answer-14 준비 (표본 확대 A, 지난 준비에서 미룬 단위)
- 연구자 지시로 60분 상한 안에서 다시 시도해 준비했다(21:23 시작, 약 10분). 내부 테스트는 repo/user → service/review import 순환이라 외부 테스트 패키지 review_test와 새 하네스 인스턴스 tests/_answer_review(템플릿 _answer_tmpl, 패키지 이름만 바꿈)를 썼다.
- 진입: 비공개 반복문 함수에 닿는 공개 메서드 ReviewService.UpdateReview(운영 관리자 검토 승인)를 상위 진입점으로 쓴다(PROTOCOL 2.1절, unit.json entry·entry_reason). 경로는 댓글 분기 → notificationCommentOnTheQuestion → 멘션 분기 → notificationMention.
- 경로 밖 의존 nil: ReviewService의 questionCommon(질문·답변 분기에서만 쓰임). 검토 행은 운영 callPluginToReview가 플러그인 NeedReview 때 넣는 값과 같게 repo로 넣었다.
- 확인(--build-only, N=1·N=2만): 창 I=C=N, 귀속 N+1(사용자 조회 N, 처음 한 번 site_info 설정 조회), 귀속 불가 0.

## v1.3 본 실행 (태그 dyn-protocol-v1.3, 결과 dyn-results-v1.1, 2026-10-13)

- 실행: 실행자가 시작 전 확인(git describe = dyn-protocol-v1.3, eval/dyn·scripts에 커밋 안 된 변경 없음, 다른 run_dyn.sh 없음) 뒤 `scripts/run_dyn.sh --all 2>&1 | tee eval/dyn/run_all_v1.3.log`를 한 번 실행했다. r1 22:25:52~, r2 22:34:06~, merge 22:42:06 끝. 끊긴 단위 없음, 모든 go test rc=0(288회), 실행 중 다른 테스트·빌드·컨테이너 조작 없음.
- 대상: 49단위(실행 48 + 실행 전 UNREACHED V263-1). 기준3 X(구조) 11단위는 structural.csv 값으로 결과 표에 들어갔다. 합계 60.
- **r1·r2는 49단위 모두 같다**(동적 결과·최종 정답과 I·C·읽기·쓰기 수치까지). NONDET 없음.
- 경고: V073-2의 `setup_wait`, `setup_wait_reason`(부록 A 밖 조정)뿐이다. D17에 적은 조정이다.
- 남은 v1.0 기록: runs/r1·r2의 V091-1, V111-1, V205-1 디렉터리는 v1.2 실행(02:4x) 기록 그대로다. 이번에는 기준3 X(구조, D19)라 실행하지 않았고 merge도 읽지 않는다(structural.csv 값으로 결과 표에 들어감). 지우지 않고 두었다(같은 기록이 runs/results-v1.0에도 있음). 대안 라벨(5.1절)은 이 v1.0 결과다.

### D21. 실행 기록 머리글의 `-dirty` (원인: 기록 방식, 판정 영향 없음)
- runs/r1/PROTOCOL_VERSION, runs/r2/PROTOCOL_VERSION의 `git:` 줄이 `dyn-protocol-v1.3-dirty`다.
- 원인: run_dyn.sh가 `{ …; echo "git: $(git describe --tags --always --dirty)"; … } > runs/$RUN/PROTOCOL_VERSION`으로 쓰는데, 셸이 추적 파일 PROTOCOL_VERSION을 먼저 비운 뒤 describe를 실행한다. runs/r1·r2가 git에 추적되므로(v1.0 결과 커밋) 실행 자신의 출력이 dirty로 잡힌다. r2 시작 때는 r1 기록도 이미 바뀌어 있다. v1.2 실행 때는 이 파일이 아직 추적되지 않아 드러나지 않았다.
- 실행 전 확인에서 eval/dyn·scripts에 커밋 안 된 변경은 없었고 describe는 `dyn-protocol-v1.3`이었다. 실행된 규칙·테스트·분석기는 태그 그대로다. run_dyn.sh는 고치지 않았다(지시). 다음 판에서 describe를 파일 쓰기 전에 하도록 고칠 것을 제안한다.
- **수정함(2026-10-13, dyn-results-v1.1 뒤, 연구자 지시)**: run_dyn.sh가 `git describe`를 먼저 불러 변수에 담은 뒤 PROTOCOL_VERSION을 쓴다. 실행 기록이 아닌 스크립트 수정이라 규칙 판(v1.3)은 올리지 않았다. 합치기(merge)는 기준3 X 단위의 실행 디렉터리를 읽지 않는 동작 그대로다(structural_only_row). 연구자가 runs/r1·r2의 V091-1·V111-1·V205-1 v1.0 기록을 git rm으로 정리했다(results-v1.0과 태그 dyn-results-v1.0에 보존).

### D22. V078-1: C(N) = 1 (원인: 커버리지 블록 단위, 판정 영향 없음)
- V078-1의 판정 대상 호출은 `for rows.Next()`의 조건(server/db/mysql/adapter.go:1470)이다. 커버리지는 문장 블록 단위라 for 조건은 반복문 앞 블록(1462-1470)에 들어가고, 그 블록은 함수 실행마다 한 번 센다. 그래서 C(N) = 1/1/1이고 I(N) = 1/5/20이다. 같은 반복의 몸체 호출 rows.Scan(1471, V078-2)은 C(N) = N이다.
- 3.1절 P2는 C(N) ≥ 1만 요구하므로 전제는 성립한다. 반복마다 rows.Next가 실행됨은 I(N) = N으로 보인다. 창 안 기록은 반복문 앞 집계 SELECT 1건(1462)뿐이고 rows.Next·Scan은 새 문장을 내지 않아(D13 앞 메모와 같음) 동적 음성이다. 표본 확대 B의 V067-1(for 조건 호출)도 같은 형태다(준비 시험 C=1).

### D23. V073-2: D17 수정 뒤에도 확인 불가(ATTRIB) (원인: ATTRIB)
- 창(고정 30초) 안 기록은 세 N 모두 1건이다: `UPDATE x_task_items SET persist_data=? WHERE key = ?`(internal/db/tasks.go:17), 생성 사슬이 끊긴 타이머 고루틴(created by time.goFunc)이고 호출 대상 프레임이 있다. D8 보완 규칙(호출_대상_함수 `*`, 작업 사본 프레임 있음)으로 ATTRIB다. Begin 전 래퍼 통과 문장은 165건(준비 단계 영속화가 창 전에 끝남, D17의 목적대로).
- v1.0(D17 전)과 범주·최종 정답이 같다(미확정 ATTRIB). D17에서 예상한 대로 남은 쓰기도 타이머 고루틴이라 귀속을 정할 수 없다. 테스트·분석기는 고치지 않았다.

### D24. V172-13: 구조 정정(D19) 뒤 동적 결과 변화 (원인: 5.3절 구조 정정, 최종 정답 같음)
- 읽기수정쓰기 X(D19)로 부모 위치 조회(repo_entities.go:2808-2811 경유, 기록 위치 ent/entity_query.go:728)가 일반 읽기로 세어져 동적 결과가 동적 동일 조회(v1.0) → 동적 양성이 됐다(읽기 4/20/80, 인자 변화). 대표 쿼리는 사전 위치와 맞는다(메모 없음). 기준4 X(규칙 4)라 최종 정답은 아님으로 v1.0과 같다.
- 5.1절 대안 라벨: 같은 r1·r2 기록을 정정 전 structural_pre_v1.3.csv로 다시 판정한 결과 동적 동일 조회 → `아님`(results_pre_v1.3.csv, runs/r*/V172-13/analysis_pre_v1.3.json). PROTOCOL 5.1절 목록에 채웠다. wakapi-14(A)는 표본 확대 A 실행 뒤에 같은 방법으로 채운다.

### v1.0 → v1.1 차이 (PROTOCOL 5.1절 결과판 비교, 원인별)
| 원인 | 단위 | 동적 결과 v1.0 → v1.1 | 최종 정답 v1.0 → v1.1 |
|---|---|---|---|
| 테스트 버그 수정(D13) | V078-1 | 확인 불가(UNREACHED, N=5·20 실패) → 동적 음성 | 미확정 → 아님 |
| 테스트 버그 수정(D13) | V078-2 | 확인 불가(UNREACHED, N=5·20 실패) → 동적 음성 | 미확정 → 아님 |
| 창 안 계수(D14) | V144-1 | 확인 불가(UNREACHED, I=1/9/39) → 동적 음성(I=1/5/20) | 미확정 → 아님 |
| 분석기 읽기-수정-쓰기 근거 열(D15) | V019-6 | 동적 양성 → 반복 쓰기(동적), 대표 위치 object/user.go:451 → 623 | 가능성 높음 → 반복 쓰기 (대안 라벨 가능성 높음) |
| 구조 정정 기준3 X(D19) | V205-1 | 동적 양성 → 기준3 X(구조, 실행 안 함) | 가능성 높음 → 아님 (대안 라벨 가능성 높음) |
| 구조 정정 기준3 X(D19) | V091-1 | 동적 음성 → 기준3 X(구조) | 아님 → 아님 (대안 라벨 아님) |
| 구조 정정 기준3 X(D19) | V111-1 | 동적 음성 → 기준3 X(구조) | 아님 → 아님 (대안 라벨 아님) |
| 구조 정정 읽기수정쓰기 X(D19) | V172-13 | 동적 동일 조회 → 동적 양성 | 아님 → 아님 (대안 라벨 아님) |
| 테스트 수정(D17) | V073-2 | 확인 불가(ATTRIB) → 같음 | 미확정 → 같음 |
- 나머지 51단위는 동적 결과·최종 정답이 같다. 최종 정답이 바뀐 단위는 5개(V078-1, V078-2, V144-1, V019-6, V205-1)다.
- 분포: v1.0 가능성 높음 20 · 아님 32 · 반복 쓰기 2 · 미확정 6 → v1.1 가능성 높음 18 · 아님 36 · 반복 쓰기 3 · 미확정 3(ATTRIB V073-2, CHAIN V130-3, UNREACHED V263-1).
- 5.1절 민감도(점수는 내지 않음, score_test.py 실행 안 함): ① 미확정 3단위를 모두 가능성 높음, ② 모두 아님. ③ 대안 라벨 5단위 중 주 결과와 다른 것은 V019-6(반복 쓰기 → 가능성 높음), V205-1(아님 → 가능성 높음) 2단위다. 반환 창 밖 귀속 쿼리가 있는 단위는 0(창 밖 포함 범주 변화 0).
- 대표 쿼리 위치가 사전 대표 경로와 다른 단위: V162-1(v1.0과 같음, 5.2절 기록). V019-6은 D15로 사전 위치와 맞게 되어 메모가 없어졌다.

### D25. 표본 확대 B: 실행 전 확인 불가(UNREACHED) 8단위 (D10, D16과 같은 처리, 연구자 결정 2026-10-13)
- V084-2, V084-3, V084-4, V084-5, V084-6(bbs-go): 반복문 함수 `topicService.Scan`(internal/services/topic_service.go:486)의 운영 호출처가 저장소에 없다(ScanByUser·ScanDesc·ScanDescWithDate만 쓰임). V084-7(D16)과 같은 이유. REVIEW_AB.md 확인 필요 행. 준비 때 만든 테스트 파일은 기록으로 남기고 실행하지 않는다.
- V086-2, V086-3(semaphore): 판정 대상 호출(local_executor_inventory.go:139)은 `vault.Destroy()` 오류 분기 안이다. vault 설치는 AnsiblePasswordVault 역할이라 Password만 채우고 SSHAgent가 없어(pkg/ssh/agent.go:257-263) `Destroy`는 항상 nil이다(237-242). 에이전트가 있어도 오류는 listener.Close뿐이고 두 번 닫으면 panic(127-135).
- V046-5(one-api): 판정 대상 호출(relay/adaptor/gemini/main.go:341)은 `render.ObjectData` 오류 분기 안이다. 오류는 json.Marshal 실패뿐이고(common/render/render.go:19-26) 넘기는 값은 문자열·정수 필드 구조체(main.go:279-290)라 실패할 수 없다.
- V086-2·V086-3·V046-5는 검토 세션이 작성자 주장에 동의했다(REVIEW_PROGRESS.md). 처리: unit.json에 `unresolved: UNREACHED`와 이유(코드 위치). run_dyn.sh 본 실행은 status.json만 쓰고 판정한다. V084-7과 합쳐 B의 실행 전 확인 불가는 9단위다.

### D26. 표본 확대 A 테스트 수정(REVIEW_AB.md 반영)과 A·B 실행 방법 (2026-10-13, A·B 본 실행 전)
- REVIEW_AB.md "문제" 2단위와 "확인 필요" 1단위의 테스트를 고쳤다(작성자 응답은 REVIEW_AB.md 끝). 확인은 --build-only와 N=1·N=2 시험뿐(결과에 쓰지 않음, 산출물은 저장소 밖).
  - gin-vue-ad-08: 관리자 역할 트리를 세 N에서 20개로 고정하고 요청 대상만 N개(2.3절 4번).
  - v2-04: 구독마다 반복 전부터 있던 서로 다른 분류(2.3절 1번).
  - answer-05: 활동 유형을 질문 객체에 실제 기록되는 config id 20개로(측정 영향은 없다고 판단, 운영 형태에 맞춤).
- A·B 실행 방법: run_dyn.sh에 `--set A|B`를 더했다. 구조 판정은 expansion/<A|B>_structural.csv에서 읽고(`dyn_analyze.py --structural … --tag <A|B>`), 실행 기록은 runs/<A|B>-r1·r2/<단위>/(판정 파일 analysis_<A|B>.json, report_<A|B>.txt), 합친 결과는 results_<A|B>.csv, 단위 로그는 logs_<A|B>/다. 60단위 결과(results.csv, runs/r1·r2, logs/)와 섞이지 않는다. 분석기의 --tag 합치기가 단위 로그를 logs_<이름>/에 쓰도록 바꿨다(이전에는 쓰지 않음, 분석기 시험 13e). 실행 전 확인 불가 단위와 기준3 X 단위 처리는 60단위와 같다.
- 실행 대상(2026-10-13, --build-only 전체 확인): A 30 = 실행 23 + 기준3 X 7 + 실행 전 확인 불가 0, build 23/23. B 40 = 실행 25 + 기준3 X 6(V093-2, V269-1, V096-1, V219-1, V209-1, V209-2) + 실행 전 확인 불가 9(V084-2~7, V086-2, V086-3, V046-5), build 25/25. B 추첨 단위 중 V235-3·V235-6은 60단위 결과를 쓴다(expansion/README.md).

## 표본 확대 A·B 본 실행 (결과 dyn-results-ab-v1.0 예정, 2026-10-13)

- 실행: 시작 전 확인(eval/dyn·scripts 커밋 안 된 변경 없음, 다른 run_dyn.sh 없음) 뒤 실행자가 A를 먼저, 끝난 뒤 B를 실행했다(동시 실행 없음).
  - A: `scripts/run_dyn.sh --set A --all` — A-r1 23:20:03, A-r2 23:26:15, 합치기 23:32:27. 로그 eval/dyn/run_all_A.log.
  - B: `scripts/run_dyn.sh --set B --all` — B-r1 23:33:26, B-r2 23:35:51, 합치기 23:38:26. 로그 eval/dyn/run_all_B.log.
- 끊긴 실행 없음. go test는 A 138회 중 136회 rc=0(wakapi-10 N=20 두 번 실패, D27), B 150회 모두 rc=0.
- **r1·r2 일치**: A 23단위, B 34단위(실행 25 + 실행 전 UNREACHED 9) 모두 동적 결과·최종 정답과 I·C·읽기·쓰기 수치까지 같다. NONDET 없음.
- 결과: A 30 = 가능성 높음 12 · 아님 12(기준3 X 7 포함) · 반복 쓰기 4 · 미확정 2(NOPATH gin-vue-ad-08, UNREACHED wakapi-10). B 40 = 아님 31(동적 음성 25, 기준3 X 6) · 미확정 9(실행 전 UNREACHED). B는 양성·반복 쓰기가 없다.

### D27. wakapi-10: N=20에서 운영 코드의 동시 맵 쓰기로 테스트 중단 (원인: UNREACHED, 운영 코드 경쟁)
- A-r1·A-r2 모두 N=20에서 `fatal error: concurrent map writes`로 테스트 프로세스가 끝났다(runs/A-r*/wakapi-10/test_N20.log). N=1·5는 정상(I=C=N).
- 위치: 운영 `DurationService.Regenerate`(services/duration.go:118-123)가 공유 집합 `srv.pending`(lancet `datastructure.Set`, 잠금 없는 맵, duration.go:46)에 `Add`한다. 판정 대상 호출(aggregation.go:181)은 운영 작업 큐 `wakapi.processing_2`(config/jobqueue.go:36, 워커 수 utils.HalfCPUs())의 워커 고루틴들에서 동시에 실행되므로, 사용자 수가 많으면 같은 맵에 동시에 쓴다. 테스트·래퍼 코드가 아니라 운영 코드의 경쟁이다(스택: worker.go:30 → aggregation.go:181 → duration.go:123 → set.go:31).
- 처리: 현재 규칙대로(2.6절, N=20 창 덤프 없음) 확인 불가(`UNREACHED`)이고 최종 정답은 미확정이다. 테스트·unit.json은 고치지 않았다.
- (연구자 결정 2026-10-14) UNREACHED로 그대로 둔다. **대상 코드의 동시성 결함(services/duration.go:118-123, 잠금 없는 map인 `srv.pending`)이라 피해 가지 않는다**: 워커 수를 줄이거나 사용자를 나눠 넣는 등으로 결함을 비켜 가는 테스트는 운영 동작이 아니다. 상위 프로젝트(muety/wakapi)에 알릴 후보로 PROGRESS.md에 메모했다. 참고: 운영에서도 사용자 수가 워커 수보다 많으면 같은 경쟁이 날 수 있는 코드다(관찰, 판정에 쓰지 않음).

### D28. gin-vue-ad-08: 인자 서명 수가 세 N에서 21로 같아 "인자 변화"와 "인자 동일"이 함께 성립 (원인: NOPATH, 3.2절 조건 겹침)
- D26에서 관리자 역할 트리를 세 N에서 20개(노드 21개)로 고정했다. 반복 한 번이 트리 전체(노드 21개)를 조회하므로 판정 대상 읽기 템플릿 두 개(sys_authority.go:221 `authority_id = ?`, 223 `parent_id = ?`)가 q=[21, 105, 420], d_t(1) = d_t(20) = 21이다.
- 3.2절 표의 "인자 변화"(d_t(20) ≥ 20)와 "인자 동일"(d_t(20) = d_t(1))이 둘 다 성립한다. 분석기는 인자 변화를 먼저 보므로 동적 양성이고, 기준4가 `-`(사전 대표 경로 없음, A_structural.csv)라 최종 정답은 미확정(`NOPATH`)이다.
- 원인: 인자는 반복 항목과 무관하고 반복마다 같은 트리 노드 집합이다(구조 기준4 `-`의 근거와 같음). 고정 트리 크기를 20으로 둔 테스트 데이터 선택(REVIEW_AB 권고 예와 같은 수)이 3.2절의 문턱(20)과 겹쳤다. 트리가 20보다 작았다면 d_t(20) = d_t(1) < 20이라 인자 동일 → 동적 동일 조회 → 아님이었을 것이다(추정, 실행하지 않음).
- 처리: 8절대로 현재 규칙의 결과(미확정 NOPATH)를 그대로 두고 기록한다. 테스트·분석기는 고치지 않았다. 3.2절에서 두 조건이 함께 성립할 때의 순서를 정할지, 테스트 데이터를 바꿔 다시 실행할지는 연구자가 정한다.
- **처리(연구자 결정 2026-10-14): 규칙 수정.** PROTOCOL v1.4 3.2절 인자 변화 = d_t(20) ≥ 20 그리고 d_t(20) − d_t(1) ≥ 19. 테스트는 고치지 않았다. 다시 판정한 결과와 바뀐 단위는 D32.

### D29. 대표 쿼리 위치가 사전 대표 경로와 다른 A 단위 (5.2절 기록)
- gin-vue-ad-08: 사전 `-`(경로 없음) / 실행 sys_authority.go:221(`authority_id = ?`). D28과 같다.
- go-admin-15: 사전 cmd/migrate/uninstall.go:257 / 실행 uninstall.go:259(같은 묶음 조회 체인의 다음 줄에서 기록됨). 사전 값(기준4 X 규칙 2)을 그대로 써서 최종 정답 아님.
- v2-04: 사전 internal/storage/feed.go:74(FeedURLExists, 읽기-수정-쓰기) / 실행 internal/storage/category.go:41(CategoryIDExists). 사전 위치 템플릿은 읽기-수정-쓰기라 대표에서 빠지고, 일반 읽기인 CategoryIDExists가 대표가 됐다(STRUCT_REVIEW·D19의 v2-04 논의와 같은 경로). 기준4 사전 값 O를 그대로 써서 가능성 높음.

### D30. 실행 기록 머리글의 -dirty, 대안 라벨 태그 이름, for 조건 호출 (판정 영향 없음)
- 머리글: A-r1은 `dyn-results-v1.1-1-g953285e`(깨끗)이고 A-r2·B-r1·B-r2는 `-dirty`다. 원인: A 실행 시작 직후(23:20:45~23:22:27) 실행자가 점수 준비 파일 eval/test/score_test.py, eval/test/disputed_sample.json, scripts/test_score_dyn.py를 고쳤다(새 파일 scripts/score_methodcheck.py, scripts/test_methodcheck.py는 추적 밖). 이 파일들은 run_dyn.sh·dyn_analyze.py·단위 테스트가 읽지 않는다. 실행 중 시험·빌드·컨테이너 조작은 하지 않았고 가짜 자료 시험은 B가 끝난 뒤 했다. eval/dyn·scripts/run_dyn.sh·dyn_analyze.py·테스트는 커밋 953285e 그대로다.
- wakapi-14 대안 라벨: 지시의 태그 `pre_v1.3`을 그대로 쓰면 합치기가 60단위 대안 결과 `eval/dyn/results_pre_v1.3.csv`를 덮어쓴다(결과 파일 이름이 태그로만 정해짐). 그래서 `--tag A_pre_v1.3`으로 했다(results_A_pre_v1.3.csv, logs_A_pre_v1.3/, runs/A-r*/wakapi-14/analysis_A_pre_v1.3.json). 결과 `아님`(PROTOCOL 5.1절).
- V067-1(B): 판정 대상 호출이 `for rows.Next()` 조건이라 C(N) = 1/1/1이다(D22와 같은 커버리지 블록 단위, P2 성립).

### D31. 점수 계산 준비 (2026-10-13, 진짜 자료로 실행하지 않음)
- score_test.py `--gold dyn`: `--dyn-results`가 파일 여럿을 받고 기본값을 60단위 results.csv와 표본 확대 B results_B.csv로 했다. 같은 단위가 겹치면 앞 파일(60단위) 값을 쓰고 겹친 단위를 알린다(V235-3, V235-6). 파일이 없으면 멈춘다. 가짜 자료 시험 10(scripts/test_score_dyn.py) 추가, 1~10 모두 통과.
- eval/test/disputed_sample.json에 `expanded` 기록(n 30, chosen = 추첨 순서 앞 30개, weight = 101/30)을 더했다. `--gold dyn`만 쓰고 연구자 정답은 원래 10사례 설계(PHASE2_CASES = 10)를 그대로 쓴다. README 3.4절에 적었다.
- 방법 검증 계산 scripts/score_methodcheck.py(SAMPLING_PLAN (A) "보고"): results_A.csv와 A_key.csv를 맞대어 A 전체 30과 노출 3단위(chat-03, Cloudreve-02, wakapi-10)를 뺀 27의 일치 수·일치율·κ·2×2 표·층별 확인율과 반박율, 미확정(원인별)·기준3 X(아님으로 포함, 따로 셈)·동적 반복 쓰기(2×2에서 빼고 따로 셈) 처리, wakapi-14 대안(results_A_pre_v1.3.csv) 민감도를 낸다. 반복 쓰기 처리는 A 결과가 나오기 전(스크립트 작성 23:22, results_A.csv 23:32)에 정했고 SAMPLING_PLAN에 적었다. 실행자는 A_key.csv를 열지 않았고 가짜 키로만 시험했다(scripts/test_methodcheck.py 0~11 통과).

## v1.4 개정과 다시 판정 (태그 dyn-protocol-v1.4, 결과 dyn-results-v1.2·dyn-results-ab-v1.1, 2026-10-14)

### D32. 3.2절 인자 변화 조건 변경(v1.4)과 기록 다시 판정 (원인: 규칙 변경, D28)
- 결정(연구자, 2026-10-14, dyn-results-ab-v1.0 뒤, 도구 점수와 A 키를 보기 전): 인자 변화 = d_t(20) ≥ 20 **그리고 d_t(20) − d_t(1) ≥ 19**. 쿼리 수 조건(q_t(20) − q_t(1) ≥ 19)과 같은 방식이다. 인자 동일(d_t(20) = d_t(1))이면 차가 0이라 두 조건은 함께 성립하지 않고, 세 표시(변화·동일·부분)는 서로 겹치지 않아 판정 순서를 따로 정할 필요가 없다(분석기 시험 14d가 0 ≤ d1 ≤ d20 < 60 전 범위에서 확인).
- 분석기: scripts/dyn_analyze.py `classify_args`만 바꿨다. 시험 14a(반복마다 같은 고정 인자 21개 → 인자 동일 → 동적 동일 조회), 14b(경계 d1 = 2, d20 = 21, 차 19 → 인자 변화 → 동적 양성), 14c(경계값 8쌍), 14d(겹침 없음)를 더했다. 분석기 시험 36개, 점수 시험(test_score_dyn, test_methodcheck) 모두 통과.
- **실행은 다시 하지 않았다.** v1.3 실행 기록을 고친 분석기로 다시 판정했다: 60단위 runs/r1·r2(49단위) → results.csv, logs/; A runs/A-r1·r2(23단위) → results_A.csv, logs_A/; B runs/B-r1·r2(34단위) → results_B.csv, logs_B/; 대안 라벨 results_pre_v1.3.csv(V172-13), results_A_pre_v1.3.csv(wakapi-14). 단위 로그 머리글의 판은 실행 기록의 판(v1.3)이고 "프로토콜:" 줄이 판정 판(v1.4)이다.
- **v1.3 대비 바뀐 단위(세 세트 전부, 결과 파일 모든 열과 단위별 analysis·report의 템플릿 표시를 git HEAD와 비교)**:
  - 60단위(results.csv): 없음. 동적 결과·최종 정답·수치 모두 같다(분포 가능성 높음 18 · 아님 36 · 반복 쓰기 3 · 미확정 3).
  - A(results_A.csv): **gin-vue-ad-08 하나**. 템플릿 sys_authority.go:221·223(q = 21/105/420, d1 = d20 = 21)이 인자 변화 → 인자 동일, 동적 결과 동적 양성 → 동적 동일 조회, 최종 정답 미확정(NOPATH) → 아님. "대표 쿼리 위치가 사전 대표 경로와 다름" 메모가 없어졌다(동일 조회는 사전 위치가 `-`이어도 대표 비교 대상 아님, D29 첫 항목 해당 없어짐). A 분포: 가능성 높음 12 · 아님 13 · 반복 쓰기 4 · 미확정 1(wakapi-10 UNREACHED).
  - B(results_B.csv): 없음(아님 31 · 미확정 9).
  - 대안 라벨 파일: results_pre_v1.3.csv, results_A_pre_v1.3.csv 모두 바뀐 값 없음(V172-13 아님, wakapi-14 아님).
  - 템플릿 수준: 모든 report*.txt의 "→ 비례, 인자 …" 줄을 비교해 바뀐 것은 gin-vue-ad-08(A-r1·A-r2)의 두 템플릿뿐이다. 표시가 바뀌는 템플릿은 d20 ≥ 20이면서 d20 − d1 < 19인 비례 템플릿뿐인데(v1.3 인자 변화 → v1.4 인자 동일·부분), 그런 템플릿은 gin-vue-ad-08의 둘뿐이었다.
- 5.1절 대안 라벨: gin-vue-ad-08의 v1.3 결과(미확정 NOPATH)를 남겼다. 값이 미확정이라 score_methodcheck.py의 민감도(나)에서는 그 단위를 빼고 낸다(가짜 자료 시험 12).

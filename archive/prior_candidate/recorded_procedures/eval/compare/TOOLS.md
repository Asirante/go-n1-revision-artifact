# 기존 도구 조사 (비교 준비, 점수 없음)

- 작성: 2026-10-14. 확인 방법: 웹 문서(pkg.go.dev, GitHub, golangci-lint 토론), **모듈 소스 직접 읽기**(`$GOMODCACHE`, 읽기만), 설치 시험, 합성 예제([fixture/](fixture/), 연구 대상 저장소와 무관) 실행. **연구 대상 저장소에는 아직 어떤 도구도 실행하지 않았다.**
- 환경: Go 1.27.1(linux/amd64, WSL2), `GOTOOLCHAIN=auto`. 바이너리는 `.tools/compare/`(git 제외), 버전·해시는 [tools.lock](tools.lock).
- 계획서의 비교 대상은 sqlguard와 n1detect다. 둘 다 실제로 있다. 그러나 sqlguard는 정적 N+1 탐지기가 아니다(1절). 대안 후보로 goone, goperf, Query Controller, AiBsCleaner를 조사했다.

## 1. 요약

| 도구 | 버전(공개일) | 종류 | Go DB N+1 정적 탐지? | 설치·실행 | 결정 |
|---|---|---|---|---|---|
| **sqlguard** (KARTIKrocks/sqlguard) | v0.5.0 (2026-09-25) | SQL 안티패턴 검사기 + `database/sql` 드라이버 래퍼 | **아니오.** N+1(`n-plus-one`)은 런타임 미들웨어(`middleware/n_plus_one.go`)에만 있다. 정적 `sqlguard scan`은 SQL 문자열 규칙(select-star, leading-wildcard 등)만 보고, 소스 전체에 `ast.ForStmt`/`ast.RangeStmt` 처리가 없다 | 해당 없음 | **제외**(정적 탐지기가 아님) |
| **n1detect** (renaldid/n1detect) | v1.0.1 (2026-05-11) | `go/analysis` 분석기, N+1 전용 | 예. 반복문 몸체의 **직접 호출만**(함수 경계를 넘지 않음) | `go install`은 되지만 Go 1.27에서 **내부 오류로 멈춤**(x/tools v0.33.0). x/tools만 v0.50.0으로 올려 빌드하면 동작 | **사용**(x/tools 올린 빌드) |
| **goone** (masibw/goone) | v1.4.1 | `go vet` 도구, "반복문 안 SQL 호출" | 예(단순 규칙). 일반 함수 호출은 따라간다 | Go 1.27에서 **내부 오류로 멈춤**(x/tools v0.1.11). x/tools만 올리면 동작 | **사용**(x/tools 올린 빌드) |
| **goperf** (cschuman/goperf) | v0.1.0 (2026-01-06) | 범용 성능 린터(규칙 중 `sql-in-loop`) | 예(이름 규칙). 타입 정보 없음 | `go install` 그대로 동작 | **사용** |
| **Query Controller** (kiarash8112/query-controller) | v0.0.1 (golangci-lint 토론 #6648, 2026-06-21) | `go/analysis` 분석기(IFDS 데이터 흐름), golangci-lint 플러그인 | 예. GORM 스타일 API, 함수 경계를 넘음 | 플러그인만 제공 → 같은 Analyzer를 `singlechecker`로 감싼 래퍼로 소스 빌드 | **사용**(래퍼 소스 빌드, 2026-10-14 연구자 결정) |
| **AiBsCleaner** (SergeiSkv/AiBsCleaner) | v0.11.2 (2025-10-12) | 범용 "성능·AI 코드" 분석기 | 부분적(변수 이름 규칙) | 문서의 설치 경로가 틀림(대소문자). 고친 경로로 설치되지만 Go 1.27에서 **내부 오류로 멈춤**(x/tools v0.37.0). 분석 대상 디렉터리에 `.abscleaner/`를 만든다 | **제외**(4.6절, 2026-10-14 연구자 결정) |

검색에서 함께 나왔지만 N+1 탐지기가 아닌 것(검색 결과 설명 기준, 설치하지 않음): sqlvet(SQL 문법 검사), safesql(SQL 주입), golangci-lint 기본 린터 rowserrcheck·sqlclosecheck(자원 닫기). Sentry·OpenTelemetry의 N+1 탐지는 실행 추적 기반(런타임)이라 이번 정적 비교 대상이 아니다.

## 2. Go 1.27 호환 문제와 처리

- n1detect, goone, AiBsCleaner는 원래 빌드로 실행하면 첫 패키지에서 `internal error: package "gorm.io/gorm" without types was imported from …`으로 멈춘다([fixture/out/](fixture/out/)의 `*-orig-*.txt`). 오래된 `golang.org/x/tools`가 Go 1.27이 만든 export data를 읽지 못해서다. 연구 대상 저장소는 Go 1.25~1.27을 요구하므로(repos.lock `go_version`) 툴체인을 낮출 수 없다.
- 처리(n1detect, goone): **도구 코드는 그대로 두고** `golang.org/x/tools`만 v0.50.0(analyzer-v0.2와 같은 버전)으로 올려 빌드한다. 래퍼 모듈 [wrap/n1detect](wrap/n1detect/), [wrap/goone](wrap/goone/)의 `main.go`는 각 도구의 `cmd/*/main.go`와 같은 한 줄이고, `go.mod`가 도구 버전과 x/tools 버전을 고정한다.
- 원래 빌드의 실행 실패도 결과로 남긴다. 논문에는 "기본 설치로는 Go 1.27 저장소에서 실행되지 않음, 의존성만 올려 비교함"을 적는다. x/tools를 올리면 `go/packages`·`inspector` 동작이 조금 달라질 수 있다는 점은 타당성 위협이다.
- AiBsCleaner는 주 패키지가 모듈 루트라 래퍼로 감쌀 수 없다. 같은 처리를 하려면 도구 사본의 `go.mod`를 고쳐야 한다(4.6절).

### 2.1 x/tools 올림이 탐지에 영향이 없는지 확인 (2026-10-14, 연구자 결정 1)

- 방법([equiv_check.sh](equiv_check.sh)): 원본을 그 도구의 x/tools가 지원하는 옛 Go로 `go install`한다(n1detect v1.0.1 → **go1.24.0**, x/tools v0.33.0 / goone v1.4.1 → **go1.18.10**, x/tools v0.1.11). 합성 예제 사본(소스 그대로, `go.mod`의 go 지시문만 1.18로 낮춤)에 원본(옛 Go)과 래퍼 빌드(Go 1.27.1, x/tools v0.50.0)를 같은 명령으로 돌려 보고 목록을 비교한다. goone은 분석 중에 PATH의 `go`로 `go list`를 부르므로 원본 실행 때 go1.18.10의 bin을 PATH 앞에 둔다(`GOTOOLCHAIN=local`).
- 결과: **n1detect 6개, goone 10개 보고가 원본과 래퍼에서 위치·메시지까지 같다**(경로 앞 `./` 표기만 정규화). 원문은 [fixture/out/equiv/](fixture/out/equiv/). 합성 예제 12경우 안에서는 x/tools 올림이 탐지를 바꾸지 않았다. 대상 저장소 전체에서 같은지는 원본이 Go 1.27 저장소를 읽지 못해 직접 확인할 수 없다(타당성 위협으로 남김).

## 3. 합성 예제 결과

[fixture/main.go](fixture/main.go)의 12개 경우(연구 대상 저장소와 무관한 예제)에 돌린 보고 위치다. 원문은 [fixture/out/](fixture/out/). "–"는 보고 없음. 마지막 열은 같은 예제에 돌린 analyzer-v0.2(태그 빌드, 깊이 3)의 읽기 탐지다(`fixture/out/analyzer-v0.2.txt`).

| 경우 | 줄 | n1detect | goone | goperf | Query Controller | analyzer-v0.2 깊이 3 (참고) |
|---|---:|---|---|---|---|---|
| C1 `db.QueryRow` 한 줄 (database/sql) | 27 | 27:3 | 27:3 | 27:3 `sql-in-loop` | 27:14 | 탐지 |
| C2 GORM 사슬 두 줄 `db.Where(…).\n First(&u)` | 35 | 35:3 | 35:3 | – | 35:11 | 탐지(깊이 0) |
| C3 같은 패키지 도우미(깊이 1) | 49 | – | 49:3 | 49:3 `indirect-sql-in-loop` | 49:11 | 탐지(깊이 1) |
| C4 다른 패키지 도우미(깊이 1, GORM) | 56 | – | 56:3 | – | 56:17 | 탐지(깊이 1) |
| C5 반복문 안 `go func(){ db.QueryRow }` | 63–64 | 64:4 | 64:4 | 64:4 | **63:3**(`go` 문) | 탐지(64) |
| C6 구조체 필드 수신자 `s.db.Query` | 72 | 72:3 | **–** | 72:3 | 72:13 | 탐지 |
| C7 sqlx `db.Get` | 80 | 80:3 | 80:3 | 80:3 | – | 탐지 |
| C8 인터페이스 메서드 `s.repo.Get` (구현 없음) | 87 | – | – | **87:3** | – | – |
| C9 DB와 무관한 `c.Get` (맵) | 94 | – | – | **94:3** | – | – |
| C10 `for` 초기화 문의 `db.Query` | 100 | – | **100:17** | – | – | – |
| C11 상수 인자 `Where("id = ?", 1)` | 109 | 109:3 | 109:3 | – | –(거름) | 1단계 탐지, 2단계 제외(`c2:invariant`) |
| C12 도우미의 도우미(깊이 2) | 118 | – | 118:3 + **114:52**(반복문 밖) | – | 118:12 | 탐지(깊이 2) |

## 4. 도구별 특성 (소스 확인)

### 4.1 n1detect v1.0.1

- `for`/`range` 문의 **몸체**를 `ast.Inspect`로 훑어, `call.Fun`이 선택자이고 수신자 타입(포인터 벗김)이 패턴 표의 (패키지, 타입)이며 메서드 이름이 표에 있으면 `call.Pos()`에 보고한다. 같은 위치는 한 번만 보고한다.
- 패턴 표: `database/sql` DB·Tx·Conn(Query, QueryRow, …Context, Exec, ExecContext, Prepare, PrepareContext), `gorm.io/gorm` DB(Find, First, Last, Take, Create, Save, Delete, Updates, Update, Scan, Row, Rows, Exec), pgx v5 Conn·pgxpool Pool, `sqlx` DB·Tx(Query…, Exec…, Select, SelectContext, Get, GetContext). **xorm, ent, squirrel, gorp, sqls, `database/sql`의 Stmt는 없다.**
- 함수 경계를 넘지 않는다(README "Only direct calls inside loop bodies are flagged"). 인터페이스 수신자는 보지 않는다. 반복문 안 함수 리터럴(고루틴 포함) 안은 본다. 범위 식·초기화 문은 보지 않는다.
- `singlechecker`라 `-test=false`, `-tags`, `-json`을 쓸 수 있다.

### 4.2 goone v1.4.1

- `for`/`range` 문 **전체**(초기화 문·범위 식 포함)를 훑어, 타입 문자열이 `*database/sql.DB`, `*gorm.io/gorm.DB`, gorp `*DbMap`(v1·v2·v3), `*github.com/jmoiron/sqlx.DB`인 **식별자**가 나오면 그 식별자 위치에 보고한다(호출인지, 어떤 메서드인지 보지 않는다). Tx 타입은 없다.
- 일반 함수 호출(`f()`, `pkg.F()`)은 그 함수 선언으로 들어가 같은 검사를 하고, 찾으면 반복문 안의 그 호출 위치에 보고한다. 메서드 호출·인터페이스 호출은 따라가지 않는다. 다른 패키지 함수는 분석 중에 `packages.Load`를 다시 부른다(빌드 태그 없이, 작업 디렉터리 기준).
- 구조체 필드(`s.db`)의 필드 이름 식별자는 `TypesInfo.Types`에 없어 놓친다(C6). 캐시 처리 때문에 반복문 밖 위치에 보고하는 경우가 있다(C12의 114:52).
- `unitchecker`라 `go vet -vettool=…`로만 돈다. **`go vet`은 테스트 파일을 늘 포함한다**(제외 옵션 없음). 설정 파일 `goone.yml`을 작업 디렉터리에서 루트까지 찾으므로 `-goone.configPath=/dev/null`로 기본 타입 표만 쓰게 고정한다(합성 예제에서 결과 같음).

### 4.3 goperf v0.1.0

- 파일마다 `go/parser`로만 읽는다(**타입 정보 없음**). 디렉터리를 걸으며 `.go` 파일을 모두 읽고 `_test.go`, `vendor/`, `testdata/`는 뺀다. **빌드 태그를 모른다**(빌드 제약으로 빠지는 파일도 읽음).
- `sql-in-loop`: 반복문 몸체 안 호출 중 메서드 이름이 Query, QueryRow, Exec, QueryRowContext, QueryContext, ExecContext, **Get, Select**이면 보고(`call.Pos()`). 수신자 이름이 같은 파일에서 `Prepare`로 만든 변수면 뺀다. DB와 무관한 `Get`도 보고한다(C8, C9). GORM의 Find·First 등은 이름 표에 없다.
- `indirect-sql-in-loop`: **같은 파일 안**에서 위 메서드를 부르는 함수를 반복문이 부르면 보고.
- `unbatched-insert`: 반복문 안 Create·Insert·Save(이름만). 메시지가 N+1이 아니라 "일괄 삽입 권고"다.
- `database` 범주의 나머지 두 규칙(연결 풀 설정)은 반복문과 무관하다.

### 4.4 Query Controller v0.0.1

- SSA 위에서 GORM 스타일 sink(Where, Raw, Not, Or, Select, Exec)의 인자를 거꾸로 추적해, 반복문에 따라 바뀌는 값이 쿼리에 들어가고 반복문 몸체에 실행 메서드(Scan, Find, First, Take, Last 또는 그것을 부르는 함수)가 있을 때 보고한다. 함수 요약을 패키지 사이 사실(fact)로 넘겨 함수 경계를 넘는다. 메서드 이름 기반이라 `database/sql`의 `Query`·`QueryRow`도 걸린다(C1, C6). sqlx `Get`은 놓친다(C7). 상수 인자는 거른다(C11).
- 보고 위치는 sink 프로그램 지점이다. 합성 예제에서는 반복문 안 호출의 여는 괄호 위치(27:14, 49:11 등)와, 고루틴의 경우 `go` 문 위치(63:3)였다.
- 배포는 golangci-lint 모듈 플러그인뿐이다. 같은 `Analyzer`를 `singlechecker.Main`으로 감싼 [wrap/qcontroller](wrap/qcontroller/)로 빌드한다(코드 수정 없음, `-test=false`, `-tags`, `-json` 사용 가능).
- 주의: 모듈 안에 48 MB 실행 파일 `logger`가 들어 있다. golangci-lint 유지보수자(ldez)가 토론 #6648(2026-06-21)에서 (1) 저장소에 실행 파일이 여럿 들어 있어 보안상 경고 신호이고, (2) 코드가 Go답지 않고 설계가 이상하며, (3) AI로 만든 글로 Go 커뮤니티에 홍보한다는 이유로 **사용을 권하지 않았다**. 토론은 그 뒤 잠겼다.
- 처리(2026-10-14 연구자 결정 3): 그 실행 파일은 쓰지 않고 **소스만 빌드해 포함한다**. 다른 비교 도구와 같이 `repos/`의 읽기 전용 사본에서만 실행하고, 실행 뒤 사본에 바뀐 파일이 없는지 확인한다(5절).

### 4.5 sqlguard v0.5.0 (제외)

- 정적 스캐너는 SQL 문자열(리터럴, 상수, `fmt.Sprintf` 형식)을 모아 21개 SQL 규칙을 적용한다. 반복문 문맥이 없다. N+1은 앱 실행 중 드라이버 래퍼가 요청 범위의 같은 쿼리 반복을 세는 런타임 기능이다. 정적 비교에 넣을 수 없다. 동적 탐지기로 쓰려면 앱을 실행해야 하며, 이는 우리 동적 검증(eval/dyn/)과 같은 범주라 이번 비교 범위 밖이다.

### 4.6 AiBsCleaner v0.11.2 (제외, 2026-10-14 연구자 결정)

- N+1 규칙(`database_analyzer.go`): 함수 안에서 수신자가 **이름이** db·conn·tx·stmt·rows·repository·store로 시작하는 식별자이거나 패키지 선택자(sql, sqlx, pgx, gorm, mongo, redis)이고, 메서드가 Query·QueryContext·QueryRow·QueryRowContext·Exec·ExecContext이며, 그 호출이 반복문 노드 안(헤더 포함)이면 보고. 같은 이슈 종류(`SQLNPlusOne`)에 SQL 주입·`SELECT *` 경고도 섞인다.
- 제외 이유(연구자 결정 2): (1) Go 1.27에서 실행되지 않고(x/tools v0.37.0), 주 패키지가 모듈 루트라 래퍼로 의존성만 올릴 수 없다(도구 `go.mod`를 고쳐야 함). (2) 분석 대상 디렉터리에 캐시 폴더 `.abscleaner/`를 만든다(합성 예제에서 확인). `repos/`에 그대로 돌리면 대상 소스 트리를 바꾼다. (3) 파일마다 `packages.Load`를 불러 큰 저장소에서 느리다. (4) 규칙이 변수 이름에 기대므로 goperf와 같은 범주의 이름 규칙 기준선이고, 비교에 새로 보태는 정보가 적다.
- (참고, 쓰지 않음) 넣었다면: 도구 소스 사본의 `go.mod`에서 x/tools만 올려 빌드하고, 각 저장소의 고정 커밋을 `git archive`로 임시 디렉터리에 풀어 그 사본에서 실행한다. 대응 규칙은 MAPPING.md 공통 규칙에 메시지 `Database query inside loop can trigger N+1 problems`만 쓰는 조건을 더한다.

## 5. 실행 환경과 사본 점검 (2026-10-14, 연구자 결정 3)

- 모든 비교 도구와 같은 순환의 analyzer는 `repos/`가 아니라 **읽기 전용 사본** `eval/compare/work/<owner>__<repo>/`(git 제외)에서 돈다. 사본은 `repos/`의 작업 트리를 `.git`만 빼고 `rsync -a`로 복사한 것이다(repos.lock `workaround`의 embed placeholder 포함, 복사 전 `HEAD`가 repos.lock 커밋과 같은지 확인). 복사 뒤 `chmod -R a-w`로 쓰기를 막고, 파일·디렉터리 목록과 파일마다 sha256을 `work/<slug>.manifest`에 남긴다([run_compare.py](run_compare.py) `copy`).
- 실행이 모두 끝난 뒤 `run_compare.py verify`가 manifest를 다시 계산해 비교한다. 결과는 [out/copy_check.txt](out/copy_check.txt).
- `go vet`은 같은 입력의 분석 결과를 빌드 캐시에 저장해 다시 쓴다(goone 두 번째 실행 0.15초). 채점 입력(출력 저장)은 MAPPING 명령 그대로(`-goone.configPath=/dev/null`) 한 번 돌린다. **시간 측정 반복에서만** 실행마다 다른 빈 설정 파일을 넘겨 이 캐시를 피한다(빈 파일은 `/dev/null`과 같은 기본 타입 표이며, 보고 목록 sha256이 같은지 확인함).
- **메모리 상한(2026-10-14 추가, MAPPING.md 7절)**: 모든 실행을 `systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0`로 감싼다(systemd 사용자 세션이 동작해 이 방법을 썼다. 대안이던 RSS 감시자는 쓰지 않았다. `ulimit -v`는 Go 런타임의 큰 가상 메모리 예약 때문에 쓰지 않는다). 스코프의 `memory.max`=8589934592, `memory.swap.max`=0을 확인했고, 200 MB 상한에 500 MB를 할당하는 시험에서 프로세스가 SIGKILL되는 것을 확인했다.
  - 이유: Query Controller가 casdoor에서 약 15 GB를 써서 WSL 전체가 두 번 종료됐다(커널 로그 14:47:32, 15:10:59, MAPPING.md 7절에 원문).
  - 판정: 비정상 종료이면서 실행 시작 뒤 커널 로그에 `Memory cgroup out of memory`가 있으면 **메모리 초과**. OOM 뒤 systemd가 스코프의 남은 프로세스를 SIGTERM으로 정리해 종료 코드가 -15일 수 있다. 이때 벽시계는 직접 잰 값이고 CPU·RSS는 없다.
  - 상한을 건 첫 실행(casdoor 하나, 다른 실행 없음)에서 Query Controller는 4.4초 만에 8 GiB에 닿아 메모리 초과로 끝났고 WSL은 그대로였다. 그 뒤 나머지를 한 번에 하나씩 돌렸다.
- **상한 전 출력 점검**: 두 번의 종료 전에 저장한 76개 출력(n1detect·goone·goperf 각 20, Query Controller 16)은 모두 파일이 있고, 다시 해석한 보고 수와 정규화 sha256이 status.tsv 기록과 같았다. 기록에 없는 쓰다 만 파일은 없었다. 그러나 상한을 건 시간 측정에서 Query Controller는 상한 전 성공 저장소 6개에서도 메모리 초과가 났다(상한 전 출력은 8 GiB를 넘겨 끝난 실행). 그래서 2026-10-15에 Query Controller 16개 저장소를 상한 아래에서 다시 돌려 채점 입력을 바꿨고, 상한 전 결과는 민감도 분석으로 보관했다(MAPPING.md 7절).
- **실행 결과 분류**: 성공 / 시간 초과(600초) / 메모리 초과(8 GiB) / 기타 실패. 테스트 파일이 컴파일되지 않아 `go vet`이 종료 코드 1을 내도 운영 패키지 출력을 해석했으면 성공으로 둔다(MAPPING.md 2절 6항, goone의 tinode·Cloudreve). 표는 out/RUNS.md.
- **시간 측정 표기 정정(2026-10-15)**: Query Controller의 gin-vue-admin, answer는 처음 시간 측정에서 상한 전 상태(시간 초과)를 근거로 반복을 건너뛰고 `>600`으로 적었다. 상한 아래 채점 입력에서는 둘 다 메모리 초과였으므로 같은 조건으로 5회 다시 쟀다. 10회 모두 메모리 초과였다(gin-vue-admin 6.5~34.3초, answer 58.8~331.0초에 8 GiB 도달). 표기를 고쳤고(out/RUNS.md), 처음 기록 out/raw_time.csv는 그대로 두고 out/raw_time_fix.csv에 새로 남겼다.


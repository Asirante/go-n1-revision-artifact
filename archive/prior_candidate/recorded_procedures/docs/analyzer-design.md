# N+1 탐지 분석기 설계 결정 (1단계: 기준1, 2단계: 기준2~4)

- 작성일: 2026-09-30 · 대상 코드: [analyzer/](../analyzer/)
- 범위: [판정 기준 v1](labeling-guide.md)의 **기준1(반복문 → 호출 경로 → DB 읽기 쿼리)** 을 1단계(1~6절)에서, **기준2~4(반복 변수 의존, 반복 대상 출처, 미리 가져올 수 없는 반복)** 를 2단계(7~8절)에서 판정한다. 2단계는 1단계 결과를 지우지 않고 판별 결과와 제외 이유를 덧붙인다.

## 1. 구조 선택: (A) go/analysis + Facts vs (B) 전체 프로그램 SSA + VTA

| 항목 | (A) go/analysis + Facts | (B) go/packages + SSA + VTA 독립 도구 |
|---|---|---|
| 분석 단위 | 패키지 하나씩, 의존 순서대로. 함수 요약("쿼리에 닿는다")을 Fact로 내보내 하위 패키지가 읽는다 | 주 모듈 전체를 한 번에 로드해 SSA 프로그램 하나로 만든다 |
| 정적 호출 | 잘 된다. Fact로 패키지 경계를 넘는다 | 잘 된다 |
| 인터페이스 호출 | **어렵다.** 호출 지점을 분석할 때 구현 타입이 아직 보이지 않을 수 있다(구현 패키지가 호출 패키지를 import하는 경우가 흔함: `store` 인터페이스 ← `store/mysql` 구현). 역방향 전파나 두 번 돌리기가 필요하다 | VTA가 프로그램 전체의 타입 흐름으로 인터페이스·함수 값 호출의 대상을 좁힌다. CHA보다 정밀하다 |
| 함수 값·클로저 | 패키지 안에서만 추적 가능 | VTA가 패키지를 넘어 추적한다 |
| 통합 | go vet, golangci-lint, gopls에 그대로 붙는다 | 따로 실행해야 한다 |
| 비용 | 패키지마다 증분 분석, 캐시 가능 | 프로그램 전체 메모리. 큰 저장소에서 수 GB 가능 |
| 재현성 | 같음 | 같음(로드 설정만 고정하면 결정적) |

**추천: (B).** 이유:

1. 연구 질문이 "함수 경계·인터페이스 너머"다. 파일럿 판정에서 가능성 높음 131건 중 114건(87%)이 1단계 이상 함수를 거쳤고([feasibility/REPORT.md](../feasibility/REPORT.md)), 대표 사례 chat-06(tinode `store.Topics.GetSubs` → 어댑터 인터페이스 → MySQL 구현), shiori-11(`model.DB` 인터페이스)은 **호출 지점에서 보이지 않는 패키지의 구현**으로 이어진다. (A)에서는 이 구조가 바로 약점(구현 패키지가 호출 패키지를 import)에 해당한다.
2. 반복문 안의 고루틴(`go s.worker(x)`, `eg.Go(func(){...})`)과 함수 값 인자는 호출 그래프가 있어야 따라갈 수 있다.
3. 평가 단계에서는 저장소 22개를 한 번씩 돌리면 되므로 증분 분석의 이점이 크지 않다.

**(A) 래퍼는 나중 과제로 둔다.** (B)의 탐지 로직(`n1.Detect`)을 입력(SSA 프로그램 + 호출 그래프)과 분리해 두었으므로, 나중에 `go/analysis` Analyzer로 감싸 주 모듈 전체를 한 번에 분석하는 형태(예: golangci-lint 모듈 플러그인에서 첫 패키지 실행 때 전체 로드)나, 인터페이스를 CHA로만 푸는 가벼운 버전을 만들 수 있다.

## 2. 로드와 SSA 구성

- `packages.Load`(`Tests: false`, `-tags=<repos.lock build_tags>`, 패턴 `./...`, 작업 디렉터리 = `repos.lock`의 `module_dir`). 환경은 `GOTOOLCHAIN=auto`, `GOFLAGS=-mod=readonly`.
- SSA 모드 `InstantiateGenerics`(제네릭 도우미 안의 쿼리를 인스턴스별로 본다).
- 의존성 처리(`-deps`):
  - `source`(요청한 원안): `LoadAllSyntax` + `ssautil.AllPackages`. 의존 라이브러리의 함수 몸체까지 SSA로 만들고 VTA를 프로그램 전체에 돌린다.
  - `export`(**기본값**): 주 모듈만 소스로 읽고 의존성은 export data(타입만)로 읽는다(`ssautil.Packages`). 라이브러리 함수는 몸체 없는 선언으로만 존재한다.
  - **기본값을 `export`로 정한 근거(실측, 2026-09-30)**: 22개 저장소 모두에서 두 방식을 돌렸다. `source`가 끝난 21개 저장소에서 탐지 결과는 한 건도 다르지 않았다(+0/−0). 반면 `source`는 시간이 약 10배(21개 합계 166초 vs 17초), 최대 메모리가 7~35배(1.3~7.4GB vs 36~856MB)였고, casdoor는 8GB를 넘어 중단됐다. 탐색이 라이브러리 몸체 안으로 들어가지 않으므로(4.3절) 라이브러리 몸체는 VTA의 타입 흐름에만 쓰이는데, 이 저장소들에서는 그 흐름이 결과를 바꾸지 않았다. 자세한 수치는 [eval/run1/REPORT.md](../eval/run1/REPORT.md) 3절.
- 분석 함수 집합: `ssautil.AllFunctions`(공개 함수·공개 타입 메서드에서 출발한 도달 가능 함수)에 **주 모듈 소스의 모든 함수 선언과 그 안의 익명 함수**를 더한다. 호출되지 않는 비공개 메서드(예: bbs-go `commentService.Scan`) 안의 반복문도 운영 코드이므로 보기 위해서다.
- 호출 그래프: `vta.CallGraph(위 함수 집합, cha.CallGraph(prog))`. CHA 그래프는 4.3절의 보완에도 쓴다.

## 3. 쿼리 지점(sink) 정의 — [analyzer/sinks](../analyzer/sinks/sinks.go)

호출된 함수(또는 인터페이스 메서드)의 패키지 경로, 수신자 타입 이름, 메서드 이름으로 판정한다. 결과는 `Read`(읽기 쿼리)와 `Write`(쓰기, 다음 단계의 "반복 쓰기" 집계용) 두 종류다. **조건만 쌓는 메서드(Where, Select 빌더, Joins, Preload, Limit 등)는 쿼리 지점이 아니다.** 쿼리 지점 호출은 경로의 끝이며 그 안으로 들어가지 않는다.

| 라이브러리 | 판별 | 읽기 | 쓰기 |
|---|---|---|---|
| GORM (`gorm.io/gorm`, `github.com/jinzhu/gorm`) | 수신자 `DB` | First, Take, Last, Find, FindInBatches, Scan, Count, Pluck, Row, Rows, FirstOrCreate, FirstOrInit, Related (ScanRows는 이미 받은 rows를 읽기만 하므로 제외: 판정 기준 기준1 X 예) | Create, CreateInBatches, Save, Update, Updates, UpdateColumn(s), Delete, Exec |
| GORM Association | 수신자 `Association` | Find, Count | Append, Replace, Delete, Clear |
| database/sql | 수신자 `DB`/`Tx`/`Conn`/`Stmt` | Query, QueryContext, QueryRow, QueryRowContext | Exec, ExecContext |
| sqlx (`github.com/jmoiron/sqlx`) | 패키지의 모든 타입·함수와 인터페이스(`Queryer`, `Ext` 등) | Get, Select, Queryx, QueryRowx, NamedQuery, Query, QueryRow (각 Context 판 포함) | Exec, MustExec, NamedExec (Context 판 포함) |
| xorm (`xorm.io/xorm`, `github.com/xorm-io/xorm`) | 메서드 | Get, Find, FindAndCount, Count, Exist, Iterate, Rows, Sum, Sums, SumInt, SumsInt, Query, QueryString, QueryInterface, QuerySliceString | Insert, InsertOne, InsertMulti, Update, Delete, Exec, Upsert |
| ent | **생성 코드 패키지**(`entgo.io/ent/dialect/sql/sqlgraph`를 import)의 구체 타입 중 이름이 `…Query`/`…Select`/`…GroupBy`인 것의 종결 메서드, `…Client`의 Get | All, Only, First, IDs, Count, Exist, Scan, Strings/Ints/…, Aggregate(각 X 판, ID 판 포함), `XxxClient.Get(X)` | `…Create`/`…Update`/`…Delete`/`…Upsert`(One/Bulk 포함)의 Save, Exec (X 판 포함) |
| squirrel (`github.com/Masterminds/squirrel`) | 메서드와 `QueryWith`/`QueryRowWith` | Query, QueryRow, Scan (Context 판 포함) | Exec, ExecContext, `ExecWith` |
| gorp (`github.com/go-gorp/gorp`, `/v3`, `gopkg.in/gorp.v1`) | 메서드(`DbMap`, `Transaction`, `SqlExecutor`) | Select, SelectOne, SelectInt/NullInt/Float/NullFloat/Str/NullStr, Get, Query, QueryRow | Insert, Update, Delete, Exec, UpdateColumns |
| (추가) pgx v4/v5 | 메서드 | Query, QueryRow, QueryFunc, SendBatch | Exec, CopyFrom |
| (추가) gorm/gen | `gorm.io/gen` 메서드, gen 생성 DAO(`…Do`) | GORM 읽기와 같음 | GORM 쓰기와 같음 |
| (추가) `github.com/mlogclub/simple/sqls` | 수신자 `Cnd` (bbs-go가 쓰는 GORM 래퍼) | Find, FindOne, Count | |

"추가" 세 줄은 요청 목록에는 없지만 파일럿 스캐너(quickscan)가 쓴 것과 같게 맞춰 재현율을 비교할 수 있도록 넣었다. pgx 사례는 reviewed_v2에 4건 있다.

## 4. 탐지 로직 — [analyzer/n1](../analyzer/n1/)

### 4.1 반복문 식별

- 함수마다 SSA 블록의 지배자 트리로 **back edge**(`latch → header`, header가 latch를 지배)를 찾는다. 같은 header의 back edge를 합쳐 자연 루프(natural loop) 몸체 = header ∪ (header를 지나지 않고 latch에 닿는 블록)를 만든다. for, range(slice/array/map/string/channel/int), `for { select { case <-ch } }`, goto 루프 모두 같은 방식으로 잡힌다.
- **range-over-func**(Go 1.23 반복자, `slices.Chunk`, `slices.Backward` 등): SSA가 반복문 몸체를 합성 yield 함수(`Synthetic == "range-over-func yield"`, `Syntax()`가 `*ast.RangeStmt`)로 만들어 back edge가 없다. yield 함수의 몸체(그 안의 자기 반복문 블록 제외)를 반복문 몸체로 본다. memos·miniflux의 판정 사례 5건이 이 형태였다.
- 루프 몸체 블록마다 가장 안쪽 루프 하나에만 속하게 한다. 즉 **호출은 그것을 감싼 가장 안쪽 반복문으로만 보고한다**(quickscan과 같음). 바깥 반복문 → 안쪽 반복문을 가진 함수 호출은 따로 보고된다(판정 기준 5.2 "안쪽 반복과 바깥 반복").
- **자연 루프의 의미상 차이**: 반복문을 빠져나가는 분기(`if … { q(); break }`, `return q()`)의 블록은 latch에 닿지 않으므로 몸체가 아니다. 이 분기는 반복문 한 번 실행에 최대 1회만 돈다. back edge가 전혀 없는 `for`(본문 끝에서 무조건 `return`)도 반복문으로 보지 않는다. quickscan(AST 범위)과 달라지는 지점이며, 판정 기준에서도 이런 사례(alist-13 "break로 1회")는 기준3 X로 아님이었다.
- 보고용 위치와 반복 대상 종류는 AST에서 가져온다. 루프 몸체 명령어 위치를 모두 포함하는 가장 작은 `for`/`range` 문을 찾아 그 `for` 키워드 줄을 `loop.line`으로 쓴다. 이때 **Phi와 DebugRef는 제외**한다. SSA가 Phi에 변수 선언 위치(`phi.pos = alloc.Pos()`)를 붙이므로, 바깥에서 선언한 변수를 안쪽 반복문에서 고치면 바깥 반복문이 잘못 골라지기 때문이다(semaphore, shiori, go-admin에서 실제로 발생).
- `iter_kind`는 range 대상 타입으로 slice, array, map, string, channel, int, func(range-over-func), 조건·세 절 `for`는 for, 몸체에서 채널을 받는(`<-ch`, `select`) `for`는 for-chan-recv로 적는다.
- 생성 코드 파일(`// Code generated … DO NOT EDIT.`)의 반복문은 보고하지 않는다. 경로 중간에 생성 코드(ent 등)를 지나가는 것은 허용한다.

### 4.2 루프 안의 호출(시작점)

- 루프 몸체 블록의 `Call`, `Go`, `Defer` 명령어.
- 루프 몸체에서 만든 클로저 중 **실행되는 것**의 몸체 안 호출도 루프 안 호출로 본다(중첩 클로저 포함, 그 클로저 자신의 반복문 안 호출은 제외). 실행되는 클로저란 직접 호출·`go`·`defer`되거나 호출 인자로 넘겨지는 것이다(`eg.Go(func(){…})`, `db.Transaction(func(tx){…})`, `withTx(func(){…})`). quickscan의 "본문 텍스트 안" 기준과 같은 줄 번호를 내기 위한 선택이다.
- **실행으로 보지 않는 것**: 필드·슬라이스·맵에 저장, 반환, 가변 인자로 포장(`r.GET(path, handlers...)`), 라이브러리가 선언한 이름 붙은 함수 타입으로 변환(`http.HandlerFunc(…)`, `gin.HandlerFunc`). 이런 값이 나중에 호출되는 경로는 VTA 간선이 맡는다. 이 규칙 전에는 ent 생성 코드의 "이전 값 지연 로더"(`withXID`가 `m.oldValue = func(){ client.Get(id) }`를 저장만 함)가 모든 `Create`/`Update` 호출을 조회로 만들어 거짓 경로가 약 45건 나왔다.
- `go` 문의 대상과 `go` 문에 넘긴 클로저 안의 호출은 `in_goroutine=true`로 표시한다. 2단계부터는 라이브러리가 새 고루틴에서 실행하는 클로저(`errgroup.Group.Go`/`TryGo`, `sync.WaitGroup.Go`, `conc`)도 `in_goroutine=true`다(1단계 결과에서 달라진 유일한 필드).

### 4.3 호출 경로 탐색

- 탐색 대상 함수: 주 모듈의 함수, 그 안의 익명 함수, 합성 함수(바운드 메서드, 인터페이스 thunk, 임베딩 wrapper). 라이브러리 함수 안으로는 들어가지 않는다(쿼리 지점은 라이브러리 경계에서 판정).
- 간선: VTA 호출 그래프의 간선 + 보조 간선 세 가지.
  - **클로저 간선**: 함수 F 안에서 만들어 실행하는(4.2절 기준) 익명 함수 G(F → G, 비용 0).
  - **함수 값 인자 간선**: 탐색하지 않는 함수(라이브러리)에 이름 있는 함수·메서드 값을 인자로 넘기면 호출된다고 본다(비용 1). 라이브러리의 이름 붙은 함수 타입으로 변환해 넘기면 등록으로 보고 뺀다.
  - **CHA 보완**: VTA가 대상을 **하나도** 찾지 못한 인터페이스 호출만 CHA(모듈 안 구현)로 푼다. 구체 값이 분석 범위 밖에서 들어오는 경우다(예: semaphore `Migrator.OldStore`에 값을 넣는 코드가 주 모듈에 없음). 이런 간선은 `edge`에 `-cha`를 붙여 표시한다. VTA가 대상을 하나라도 찾았으면 보완하지 않는다(bbs-go `strategies`에 등록되지 않은 `PostFrequencyStrategy`는 따라가지 않음).
- **깊이** = 루프 안 호출에서 쿼리 지점이 있는 함수까지 거친 모듈 함수 수. 루프 몸체에서 쿼리 API를 바로 부르면 0, `svc.Get(id)` 안에서 부르면 1. 같은 최상위 함수 안에 중첩된 익명 함수와 합성 함수로 가는 간선은 깊이에 더하지 않는다. reviewed_v2의 `depth`와 같은 의미다(맞은 229건 모두 깊이가 같았다). 최대 깊이는 `-depth`(기본 3).
- 계산:
  1. 쿼리 지점을 직접 부르는 함수에서 시작해 역방향 0-1 BFS로 모든 함수의 "쿼리까지 최소 깊이"를 구한다(읽기·쓰기 따로).
  2. 루프 안 호출마다 전방 0-1 BFS로 가장 얕은 경로를 찾는다. 이때 **그 반복문의 몸체에서 만든 클로저로는 어느 단계에서도 들어가지 않는다**(이미 시작점으로 펼쳤으므로, `withTx(closure)` 호출이 같은 쿼리를 한 번 더 보고하는 것을 막는다). 1의 거리는 이 제외를 무시한 하한이라 가지치기에 쓴다.
- 간선 라벨(`path[].edge`): call(정적), invoke(인터페이스 메서드), dynamic(함수 값), go·defer(앞에 붙음), closure, funcarg, 그리고 CHA 보완이면 `-cha`.
- 같은 깊이의 경로가 여럿이면(예: 인터페이스 구현이 mysql·sqlite·postgres 셋) 함수를 소스 위치(파일 이름, 오프셋) 순으로 정렬해 앞의 것을 대표로 쓴다. run1까지는 `token.Pos` 순이었는데, go/packages가 파일을 병렬로 읽어 `token.Pos`가 실행마다 달라지므로 대표 경로가 실행마다 바뀔 수 있었다(탐지 목록과 깊이는 같음). 2단계에서 고쳤고, 22개 저장소를 두 번 돌려 결과 JSON이 같음을 확인했다.

### 4.4 출력 — 결과 한 건 = (반복문, 루프 안 호출, 종류)

`kind`(read/write), `loop`(file, line, iter_kind, header, func), `call`(file, line, lparen_line, callee, expr, in_goroutine, in_closure), `sink`(file, line, api, access), `path`(루프 안 호출부터 쿼리 지점까지 거친 함수, 호출 줄, 간선 종류), `depth`, `via`(quickscan 형식 문자열), `n_sinks`(깊이 제한 안에서 닿는 서로 다른 쿼리 지점 수, 상한 200). 같은 루프 안 호출이 여러 쿼리에 닿으면 가장 얕은 경로 하나를 대표로 적는다. 파일 머리에 저장소, 커밋, 모듈, 빌드 태그, 깊이 제한, 의존성 모드, 단계별 시간과 최대 RSS를 적는다.

줄 번호 규칙: `call.line`은 호출식(`ast.CallExpr`)이 시작하는 줄이다. SSA의 `Call.Pos()`는 여는 괄호 위치라서 여러 줄에 걸친 체인(`db.Where(…).\n First(&x)`)에서는 줄이 달라진다. 그래서 여는 괄호 위치로 AST 호출식을 찾아 시작 줄을 쓰고, 여는 괄호 줄은 `lparen_line`에 따로 남긴다. quickscan·reviewed_v2의 `line`도 호출식 시작 줄이다.

## 5. 실제 저장소 실행과 평가 매칭 규칙

- 실행: [eval/run1/run_all.sh](../eval/run1/run_all.sh). 저장소마다 `timeout 600`, 분석기 내부 감시자가 RSS 8GB를 넘으면 종료 코드 3으로 중단한다. 최대 RSS(`getrusage`)와 단계별 시간을 JSON의 `stats`에 적는다.
- 정답: [feasibility/reviewed_v2.csv](../feasibility/reviewed_v2.csv)에서 기준1 = O인 행(232건). 보조로 판정 = 가능성 높음(131건)에 대한 재현율도 적는다.
- reviewed_v2에는 쿼리 지점 줄이 없고 루프 안 호출 줄(`line`)과 반복문 줄(`loop_line`), 경로 이름(`via`)만 있다. 그래서 (파일, 루프 줄, **루프 안 호출 줄**)로 맞춘다.
  1. **정확 일치**: 저장소·파일·`loop_line`·`line`이 모두 같고 읽기 결과.
  2. **근접 일치**: 저장소·파일이 같고 `loop_line` 차이 ≤ 2, `line` 차이 ≤ 2. (한 호출식이 여러 줄이거나 라벨 붙은 반복문 등으로 생기는 차이를 흡수)
  3. **호출 줄 일치**: 저장소·파일·`line`이 같고 반복문 줄은 다름(가장 안쪽 반복문을 다르게 잡은 경우). 찾은 것으로 세되 따로 표시한다.
  - 쓰기로만 잡힌 경우는 찾지 못한 것으로 센다.
  - 매칭된 결과의 쿼리 API 이름이 reviewed_v2 `via`의 마지막 요소와 같은지도 적는다(참고).
- quickscan 비교: [feasibility/raw/candidates.jsonl](../feasibility/raw/candidates.jsonl)과 (저장소, 파일, 루프 줄, 호출 줄, 종류)로 비교한다.

## 6. 알려진 한계 (1단계)

- 라이브러리가 모듈의 함수 값을 대신 호출하는 경로 가운데 "실행되는 클로저"·"함수 값 인자" 규칙에 걸리지 않는 것은 따라가지 않는다. 예: `text/template`이 리플렉션으로 부르는 `FuncMap` 함수(listmonk-01), `json.Marshal`이 부르는 `MarshalJSON`.
- 등록과 실행의 구분은 휴리스틱이다. 이름 없는 함수 타입을 받는 라이브러리 등록 함수(`http.HandleFunc`, `mux.HandleFunc`, `cron.AddFunc`)에 넘긴 클로저는 실행으로 본다.
- 데코레이터 체인(설정 어댑터 env → static → kv → db 등)처럼 실제 경로가 깊이 3보다 깊으면 놓친다. VTA가 실제 체인의 머리부터 따라가기 때문에, 아무 구현으로나 건너뛰는 CHA보다 경로가 길다(Cloudreve 2건, `-depth 6`이면 깊이 5로 잡힘).
- 쿼리 지점 표에 없는 사내 래퍼 라이브러리는 모른다(bbs-go의 `sqls.Cnd`만 등록).
- 기준2~4(반복 변수 의존, 페이지·채널 반복 등)는 1단계에서 거르지 않는다(2단계, 7절). 캐시 경유는 판정 기준 v1에서 판정 근거가 아니므로 2단계에서도 거르지 않는다.
- (A) go/analysis 래퍼는 아직 없다(1절).

## 7. 2단계: 기준2~4 판별 — [analyzer/n1](../analyzer/n1/) `criteria.go`, `dataflow.go`, `source.go`

읽기 결과(1단계의 `kind=read`)마다 기준2~4를 판별해 `criteria`에 적고, 제외 이유를 `excluded_reason`(쉼표 구분)에 적는다. **결과를 지우지 않는다.** `excluded_reason`이 비어 있는 결과가 가능성 높은 N+1(`likely=true`)이다. 판별은 모두 SSA 위에서 한다.

| 판별 | 결과 값 | 제외 이유 |
|---|---|---|
| 기준2 반복 변수 의존 | `c2` = dep(의존) / invariant(반복 불변 쿼리) / uncertain(추적 끊김) | invariant면 `c2:invariant`. uncertain은 빼지 않는다 |
| 기준3 반복 대상 출처 | `c3_source` = db / request / external / fixed / unknown | fixed면 `c3:fixed` |
| 기준4 미리 가져올 수 없는 반복 | `c4` = ok / channel / page / chain | ok가 아니면 `c4:<값>` |

### 7.1 기준2: 쿼리 인자의 데이터 흐름

**평가 대상(쿼리 인자).** 쿼리 지점 호출의 인자(수신자 제외)와, 수신자가 빌더 체인이면 체인 호출들의 인자다(`db.Where("id = ?", id).Order(…).First(&u)`의 `id`). 체인의 바탕(전역 `db`, 필드 `s.db`, 매개변수 `tx`)은 인자가 아니다. 바탕이 호출 경로의 매개변수면 호출 지점 인자로 이어 체인을 계속 따라간다. 수신자를 고치는 빌더(xorm 세션의 `session.Where(…)`처럼 반환값을 버리는 호출)는 같은 빌더 값에 부른 쿼리 라이브러리 메서드의 인자도 넣는다. `context.Context` 인자는 조회할 행을 정하지 않으므로 뺀다. 포인터·슬라이스·맵·클로저·인터페이스 인자는 담긴 내용까지 본다(GORM 구조체 조건 `Where(&User{ID: id})`, 가변 인자 `args...`, squirrel `sq.Eq{"id": id}`, `Scopes(func…)`).

**추상 값.** 값마다 I(반복 불변) < U(불확실) < V(반복마다 달라짐)를 매기고 합칠 때는 큰 쪽을 쓴다. V에는 달라지는 출처(`c2_src`)를 붙인다: elem(반복 대상의 원소·키), counter(산술로 갱신되는 반복 운반 값), query(앞 반복의 쿼리 결과로 갱신되는 값), chan(채널에서 받은 값), chunk(여러 원소를 묶은 조각), other(그 밖의 반복 운반 값).

**평가 문맥(프레임).** 판정하는 반복문을 가진 함수의 프레임에서 시작해 1단계 경로 탐색과 같은 0-1 BFS 트리(깊이 제한 안, 쿼리 지점 최대 200개)를 따라 피호출 함수 프레임을 만든다.

- 반복문 함수: 반복문 밖에서 정한 값·매개변수·상수는 I. 반복문 머리의 phi(반복 운반 변수)는 V이고 back edge로 들어오는 값의 모양으로 출처를 정한다(쿼리 결과가 섞이면 query, `phi ± 값`이면 counter, 그 밖은 other). range 인덱스(`phi+1`)로 꺼낸 원소는 elem, 맵 range(`Next`)와 반복문 안의 반복자 메서드(`rows.Next`, `it.Value` 등)는 elem, 채널 수신과 `select`는 chan.
- range-over-func: yield 함수 전체가 몸체이고 yield 매개변수가 V(슬라이스면 chunk)다. 바깥 함수의 값은 모두 반복 전에 정해진다.
- 피호출 함수: 매개변수는 호출 지점 인자로(인터페이스 호출은 수신자를 앞에), 자유 변수는 `MakeClosure` 바인딩으로 잇는다. 라이브러리에 넘긴 함수(funcarg)·호출 지점이 없는 클로저의 매개변수는 U다.
- 반복문 몸체의 클로저(`go func(){…}()`, `eg.Go(func(){…})`)는 그 클로저를 만든 프레임에 이어 자유 변수를 평가한다(Go 1.22의 반복마다 새 변수도 여기서 V가 된다).

**메모리(필드·원소).** 주소는 바탕 값과 접근 경로(`&xs[i].f` → xs, [원소, f])로 나눈다. 읽기는 같은 경로와 겹치는 쓰기만 모은다(필드 구분). 쓰기는 Store, 가변 인자 배열에 담아 넘긴 포인터, 클로저가 잡은 변수에 쓰는 것, 그리고 포인터를 받는 호출이다.

- 모듈 함수 호출: 피호출 함수(호출 그래프 대상 최대 3개) 안에서 그 매개변수 경로에 쓰는 값을 본다(`fill(&f, id)`에서 `f.ID = id`). 서비스 핸들을 수신자로 넘기는 호출은 핸들에 쓰지 않으면 쓰기가 아니다.
- 라이브러리 호출: 수신자를 고치는 빌더 메서드와 이름이 값을 채우는 함수(Unmarshal, Decode, Scan, Bind, Copy, Parse, Read, Fill, Load, Set, Get, Find, Select, Query 등)만 다른 인자의 값이 들어간다고 본다. `append`, 로그 함수처럼 읽기만 하는 호출은 쓰기가 아니다.
- 쿼리 결과: 읽기 쿼리의 결과 인자(`db.First(&u)`, sqlx `Get(&u, …)`)와 `rows.Scan(&x)`는 쿼리 결과를 쓴다. 수신자(핸들·빌더)와 database/sql·pgx의 인자(쿼리 입력)는 결과를 받지 않는다. 반복 전에 받은 rows를 반복문에서 `Scan`하면 elem이다.
- 반복 운반: 반복문 밖에 있는 변수에 반복문 안에서 쓴 값만 다음 반복으로 운반된다(query·counter 표시). 반복마다 달라지는 인덱스를 거친 쓰기(`events[i].Name = …`)는 반복마다 다른 원소에 쓰므로 운반되지 않는다.
- 전역 변수에서 읽은 값은 U(`global`)다.

**호출 결과.** 인자(수신자·담긴 내용 포함)가 정한다고 본다(결정적 가정). 예외로 반복문 안의 반복자 메서드는 elem, 시각·난수(`time.Now`, `math/rand`, uuid)는 U다.

**순환.** 반복 운반 값과 재귀는 순환을 만든다. 계산 중인 키를 다시 만나면 임시로 I를 돌려주고, 그 임시값에 기댄 결과는 순환의 시작 계산이 끝날 때까지만 잠정값으로 기억한다(SCC 방식). 순환에 걸린 결과를 기억하지 않던 첫 구현은 memos 한 건에서 1천만 단계를 넘었고, 이 방식으로 1,852단계가 되었다(판정은 같음). 루프 안 호출 하나에 평가 단계 상한 20만을 두고, 넘으면 U(`budget`)다(최종 실행에서 0건).

**결과 합치기.** 루프 안 호출이 닿는 읽기 쿼리 지점마다 판정해, 하나라도 V이고 기준4가 ok이면 dep, 그렇지 않고 U가 있으면 uncertain, 모두 V인데 기준4가 X면 dep과 그 기준4 값, 모두 I면 invariant다. `c2_sink`에 판정을 정한 쿼리 지점을 적는다. 판정 단위가 "대표 경로 하나"가 아니라 "루프 안 호출이 닿는 모든 쿼리"라는 점이 라벨과 다를 수 있다(eval/run2 REPORT 5절).

### 7.2 기준3: 반복 대상 출처 — `source.go`

**반복 대상 찾기(SSA).** range 인덱스(머리 phi 또는 `phi+1`)로 원소를 꺼내는 `IndexAddr`/`Index`의 대상, 머리의 `Next` → `Range.X`(맵·문자열), 머리의 `x.Next()` 수신자(`for rows.Next()`), 머리 phi와 비교하는 상한(`for i := 0; i < n; i++`, `range n`), range-over-func이면 yield를 넘겨 부르는 반복자 함수 값.

**출처 추적(거꾸로).** none(빈 값) < fixed < unknown < external < request < db 순으로 합쳐 큰 쪽을 쓴다. 늘어날 수 있는 출처가 하나라도 섞이면 고정 목록이 아니다.

- fixed: 복합 리터럴(`[]T{…}`, `slicelit`), 상수, 값을 나열한 가변 인자(`f(a, b)`), 모듈 안의 모든 쓰기가 fixed인 패키지 변수(초기화의 리터럴, 초기화 함수의 `M[k] = v`), 리터럴을 돌려주는 모듈 함수.
- db: 읽기 쿼리 결과(반환값 또는 결과 인자), 읽기 쿼리에 닿는 모듈 함수의 결과.
- request: 타입으로 판별한다. `net/http.Request`, `mime/multipart`, gin·echo·fiber Context, beego Controller·Context(임베딩 포함), connect Request.
- external: `net/http` 클라이언트 호출과 응답, LDAP 검색 결과, gofeed. 파일에서 읽은 데이터는 unknown이다.
- `append(xs, v)`는 목록이 자라므로 덧붙인 원소의 출처를 본다. 원소에 쓰는 값(`xs[i].f = …`)은 개수와 상관없어 보지 않는다.
- 매개변수는 호출 그래프의 호출자 인자로 올라간다(최대 3단계, 호출 지점 12곳). VTA에 호출자가 없으면 CHA의 호출자를 쓴다. 모듈 함수 결과는 반환값을 따라 들어간다(최대 2단계).
- 기준3 X는 fixed일 때만이다. **작은 상한 검사(`break`로 1회, `maxTagCount`)와 설정 파일의 목록은 판별하지 않고 unknown으로 둔다**(판정 기준에서는 X지만 이번 단계 범위 밖).

### 7.3 기준4: 미리 가져올 수 없는 반복

- channel: 반복 대상 종류가 channel·for-chan-recv인 반복문(채널 range, `for { select { case <-c: } }`), 또는 쿼리 인자가 채널에서 받은 값에 의존.
- page: 쿼리 인자가 청크(카운터로 자른 `xs[i:j]`, `slices.Chunk`의 yield 매개변수, 이름에 Chunk·Batch가 든 함수가 만든 조각 목록의 원소)에 의존하거나, 조건·세 절 `for` 문에서 원소 의존 없이 카운터(offset, `i*size`)나 앞 반복의 쿼리 결과(여러 행 조회: cursor, lastID)에 의존. **페이지 안에서 행마다 하는 조회는 안쪽 반복문의 결과라 영향을 받지 않는다.** `[][]string`(CSV 행)처럼 타입만 슬라이스의 슬라이스인 것은 청크가 아니다.
- chain: 앞 반복의 쿼리 결과에 의존하는데 page가 아닌 것(range 반복문의 부모 → 자식 연쇄, 한 행 조회 커서).
- "처리 후 최신 상태를 다시 읽는 조회"(listmonk-07)는 판별하지 않는다.

### 7.4 실행 옵션과 출력

- `-depth N`(기본 3). `-depth 0`은 함수 안만 본다: 호출 경로 탐색을 하지 않고, 기준3의 호출자·반환값 추적도 하지 않는다(평가의 "함수 간 추적 제거" 비교용).
- `-no-goroutines`: `go` 문과 `errgroup`/`WaitGroup.Go`로 실행되는 호출을 루프 안 호출·경로 간선에서 뺀다(제거 실험).
- 결과 한 건(읽기)에 `criteria`(`c2`, `c2_src`, `c2_why`, `c2_sink`, `c2_sinks`, `c3_source`, `c3_why`, `c4`), `excluded_reason`, `likely`가 붙는다. 파일 머리의 `stats`에 `likely`(2단계에서 남은 수), `criteria_sec`(판별에 쓴 시간)가 추가됐다.

## 8. 알려진 한계 (2단계)

- 판별 규칙은 검토 267건(reviewed_v2)을 보며 다듬었다. 같은 267건으로 잰 정밀도·재현율은 조정 집합 기준이라 낙관적이다(eval/run2 REPORT 6절). 새 표본으로 확인해야 한다.
- 결정적 가정: 호출 결과를 인자 전체에서 온다고 보므로, 반복 원소를 넘겼지만 결과가 원소와 무관한 경우(같은 조직 조회, casdoor-09)를 dep으로 본다.
- 흐름 무시: 같은 변수에 쓰기 전·후를 구분하지 않는다(쿼리 전에 꺼낸 필드를 쿼리 결과로 봄, gin-vue-ad-02).
- 기준3: 설정 파일·플러그인 목록, 작은 상한, 조건으로 1회만 실행되는 경우를 판별하지 않는다. 호출자가 로드 범위 밖(별도 모듈)이면 unknown이다.
- 기준4: 처리 후 최신 상태 재조회를 판별하지 않는다. 청크는 이름(Chunk·Batch)과 슬라이스 경계로만 알아본다.
- Preload처럼 필드가 이미 채워져 추가 조회가 없는 경우(Artalk-13, 기준1 X)는 판별하지 않는다.

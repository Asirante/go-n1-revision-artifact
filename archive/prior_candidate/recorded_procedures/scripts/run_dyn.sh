#!/usr/bin/env bash
# 동적 실행 검증(eval/dyn/PROTOCOL.md v1.3)을 다시 돌린다.
#
#   scripts/run_dyn.sh --all                      # 본 실행: 전체 단위를 r1, r2로 두 번 돌리고 합친다(PROTOCOL 7절)
#   scripts/run_dyn.sh [--run r1] [unit_id ...]   # 단위를 N=1,5,20으로 실행하고 판정
#   scripts/run_dyn.sh --merge r1 r2              # results.csv, logs/<unit_id>.txt 만들기(첫 실행이 주 결과)
#   scripts/run_dyn.sh --prepare-work unit_id ... # 작업 사본만 준비(BOM 제거 목록 포함). 테스트는 돌리지 않는다
#   scripts/run_dyn.sh --build-only unit_id ...   # 작업 사본 준비 + 커버리지 계측 테스트 바이너리 빌드만(go test -c)
#
# 표본 확대(A·B, SAMPLING_PLAN.md): 맨 앞에 --set A 또는 --set B를 붙인다. 구조 판정은 expansion/<A|B>_structural.csv,
# 실행 기록은 runs/<A|B>-r1·r2/, 판정 파일은 analysis_<A|B>.json, 합친 결과는 results_<A|B>.csv, 단위 로그는 logs_<A|B>/다.
# 60단위 결과(results.csv, runs/r1·r2, logs/)와 섞이지 않는다.
#   scripts/run_dyn.sh --set A --all              # A만 A-r1 → A-r2 → 합치기
#   scripts/run_dyn.sh --set B --build-only       # B 전체 빌드 확인
#
# 단위 목록을 주지 않으면 eval/dyn/tests/*/unit.json이 있는 단위 전부를 structural.csv(--set이면 그 집합의 구조 판정 파일) 순서로 돈다.
# 단위마다 하는 일:
#   1. 작업 사본 eval/dyn/work/<slug>/ (repos.lock 커밋의 git archive, 한 번만) + godyn/dyninst replace
#      + .go 파일 맨 앞 UTF-8 BOM 제거(PROTOCOL 2.8절, 목록은 work/<slug>.bom.txt)
#   2. eval/dyn/tests/<unit_id>/*_dyn_test.go를 반복문 패키지에 복사
#   3. N마다 새 프로세스로 go test (부록 A의 플래그만, 기록 창은 unit.json의 window)
#      -covermode=atomic. dyninst가 창 시작·끝에 원시 커버리지 카운터를 covwin_N<n>/에 뜨고(2.6절, v1.3),
#      -test.gocoverdir에 남은 메타로 `go tool covdata debugdump` 대응표(covmap_N<n>.txt)를 만든다.
#   4. scripts/dyn_analyze.py unit으로 판정 → eval/dyn/runs/<run>/<unit_id>/
# repos/ 원본은 고치지 않는다.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DYN="$ROOT/eval/dyn"
RUN=r1
MODE=run
UNITS=()
WORK_VERSION=v1.2   # 작업 사본 만들기 규칙의 판(BOM 제거, embed placeholder). 바뀌면 작업 사본을 다시 만든다.
FIXED_SEC=30        # 고정 창 길이(PROTOCOL 2.4절). 모든 고정 창 단위에 같다.
PROTOCOL_LINE=$(head -1 "$DYN/PROTOCOL.md")
SET=""                                  # 표본 확대 집합(A|B). 비어 있으면 60단위(structural.csv)
STRUCT_FILE="$DYN/structural.csv"
AN_OPTS=()                              # dyn_analyze.py에 넘기는 구조 판정 파일 옵션
RUN_PREFIX=""
if [[ "${1:-}" == "--set" ]]; then
  SET="${2:?--set A|B}"; shift 2
  [[ "$SET" == A || "$SET" == B ]] || { echo "--set은 A 또는 B" >&2; exit 2; }
  STRUCT_FILE="$DYN/expansion/${SET}_structural.csv"
  AN_OPTS=(--structural "$STRUCT_FILE" --tag "$SET")
  RUN_PREFIX="$SET-"; RUN="${SET}-r1"
fi

if [[ "${1:-}" == "--merge" ]]; then
  shift
  exec python3 "$ROOT/scripts/dyn_analyze.py" merge --runs "$@" "${AN_OPTS[@]}"
fi
if [[ "${1:-}" == "--all" ]]; then
  shift
  SETARG=(); [[ -n "$SET" ]] && SETARG=(--set "$SET")
  "$0" "${SETARG[@]}" --run "${RUN_PREFIX}r1" "$@"
  "$0" "${SETARG[@]}" --run "${RUN_PREFIX}r2" "$@"
  exec python3 "$ROOT/scripts/dyn_analyze.py" merge --runs "${RUN_PREFIX}r1" "${RUN_PREFIX}r2" "${AN_OPTS[@]}"
fi
while [[ $# -gt 0 ]]; do
  case "$1" in
    --run) RUN="$2"; shift 2 ;;
    --prepare-work) MODE=prepare; shift ;;
    --build-only) MODE=build; shift ;;
    *) UNITS+=("$1"); shift ;;
  esac
done
if [[ ${#UNITS[@]} -eq 0 ]]; then
  mapfile -t UNITS < <(python3 - "$DYN" "$STRUCT_FILE" <<'EOF'
import csv, os, sys
d = sys.argv[1]
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
    if r["기준3_구조"] == "X":
        continue  # 3.4절: 실행하지 않는다(merge가 structural.csv 값으로 넣는다)
    if os.path.exists(os.path.join(d, "tests", r["unit_id"], "unit.json")):
        print(r["unit_id"])
    else:
        print("   WARNING: %s의 unit.json이 없어 건너뛴다" % r["unit_id"], file=sys.stderr)
EOF
)
fi

export GOTOOLCHAIN=auto
PG_NAME=godyn-pg
PG_PORT=55432

conf() { python3 -c "import json,sys; c=json.load(open(sys.argv[1])); v=c.get(sys.argv[2],''); print(' '.join(v) if isinstance(v,list) else v)" "$DYN/tests/$1/unit.json" "$2"; }

# unit.json 점검: 기록 창(2.4절)이 첫 실행 전에 적혀 있어야 하고, 부록 A 밖의 조정은 경고한다.
check_unit() { # $1=unit. 창이 없으면 1
  python3 - "$DYN/tests/$1/unit.json" <<'EOF'
import json, sys
c = json.load(open(sys.argv[1], encoding="utf-8"))
known = {"unit_id", "repo", "slug", "module_dir", "module_path", "pkg_dir", "test_name", "coverpkg",
         "needs", "shared", "prepare", "method", "build_tags", "window", "window_reason",
         "entry", "entry_reason", "ldflags_x", "ldflags_x_reason",
         "driver_replace", "driver_replace_reason", "config_changes",  # 부록 A(v1.2)
         "iteration_factor", "iteration_factor_reason",  # 2.6절 k·N의 근거 기록
         "fake_clock", "fake_clock_reason",  # 부록 A.2 가짜 시계(testing/synctest, v1.3)
         "static_placeholders", "static_placeholders_reason",  # 2.8절 실행 중 읽는 정적 빌드 산출물 빈 placeholder(v1.3, D20)
         "unresolved", "unresolved_reason"}  # 실행 전에 확인 불가로 정한 단위(실행하면 안전하지 않은 경우, DEVIATIONS D10)
ok = True
if c.get("unresolved"):
    if not c.get("unresolved_reason"):
        print("   ERROR: unresolved의 이유(unresolved_reason)가 없다")
        ok = False
elif c.get("window") not in ("return", "fixed") or not c.get("window_reason"):
    print("   ERROR: unit.json에 window(return|fixed)와 window_reason이 없다(PROTOCOL 2.4절). 실행하지 않는다")
    ok = False
if c.get("ldflags_x") and not c.get("ldflags_x_reason"):
    print("   WARNING: ldflags_x의 근거(ldflags_x_reason)가 없다(부록 A.1)")
if c.get("entry") and not c.get("entry_reason"):
    print("   WARNING: 상위 진입점(entry)의 이유(entry_reason)가 없다(PROTOCOL 2.1절)")
if c.get("driver_replace") and not c.get("driver_replace_reason"):
    print("   WARNING: 드라이버 표 교체(driver_replace)의 이유(driver_replace_reason)가 없다(부록 A.2)")
for k in sorted(set(c) - known):
    print("   WARNING: 부록 A 밖 조정 '%s' — DEVIATIONS.md에 적을 것" % k)
sys.exit(0 if ok else 1)
EOF
}

lock_field() { # $1=repo name, $2=column
  python3 - "$ROOT/repos.lock" "$1" "$2" <<'EOF'
import csv, sys
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"), delimiter="\t"):
    if r["name"] == sys.argv[2]:
        print(r[sys.argv[3]])
EOF
}

ensure_postgres() {
  if ! docker ps --format '{{.Names}}' | grep -qx "$PG_NAME"; then
    docker rm -f "$PG_NAME" >/dev/null 2>&1 || true
    docker run -d --name "$PG_NAME" -e POSTGRES_PASSWORD=dyn -p "127.0.0.1:$PG_PORT:5432" postgres:16-alpine >/dev/null
  fi
  for _ in $(seq 1 60); do
    docker exec "$PG_NAME" pg_isready -U postgres >/dev/null 2>&1 && break
    sleep 1
  done
  export DYN_PG_DSN="host=127.0.0.1 port=$PG_PORT user=postgres password=dyn sslmode=disable"
}

MY_NAME=godyn-mysql
MY_PORT=53306
ensure_mysql() {
  if ! docker ps --format '{{.Names}}' | grep -qx "$MY_NAME"; then
    docker rm -f "$MY_NAME" >/dev/null 2>&1 || true
    docker run -d --name "$MY_NAME" -e MYSQL_ROOT_PASSWORD=dyn -p "127.0.0.1:$MY_PORT:3306" mysql:8.4 >/dev/null
  fi
  for _ in $(seq 1 120); do
    docker exec "$MY_NAME" mysql -uroot -pdyn -e "SELECT 1" >/dev/null 2>&1 && break
    sleep 1
  done
}

ensure_work() { # $1=unit
  local slug repo commit mdir work
  slug=$(conf "$1" slug); repo=$(conf "$1" repo); mdir=$(conf "$1" module_dir)
  commit=$(lock_field "$repo" commit)
  work="$DYN/work/${slug:?}"
  if [[ "$(cat "$work/.dyn_ready" 2>/dev/null)" != "$WORK_VERSION $commit" ]]; then
    [[ "$(git -C "$ROOT/repos/$slug" rev-parse HEAD)" == "$commit" ]] || { echo "repos/$slug is not at $commit" >&2; exit 1; }
    rm -rf "${work:?}"; mkdir -p "$work"
    git -C "$ROOT/repos/$slug" archive "$commit" | tar -x -C "$work"
    cp "$work/$mdir/go.mod" "$work/.go.mod.orig"
    local rel
    rel=$(python3 -c "import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))" "$DYN/dyninst" "$work/$mdir")
    (cd "$work/$mdir" && go mod edit -require=godyn/dyninst@v0.0.0 -replace=godyn/dyninst="$rel")
    # PROTOCOL 2.8절(v1.1, D3): .go 파일 맨 앞의 UTF-8 BOM을 지우고 목록을 남긴다.
    python3 - "$work" > "$DYN/work/$slug.bom.txt" <<'EOF'
import os, sys
root = sys.argv[1]
for d, _, files in sorted(os.walk(root)):
    for f in sorted(files):
        if not f.endswith(".go"):
            continue
        p = os.path.join(d, f)
        with open(p, "rb") as fh:
            b = fh.read()
        if b.startswith(b"\xef\xbb\xbf"):
            with open(p, "wb") as fh:
                fh.write(b[3:])
            print(os.path.relpath(p, root))
EOF
    # PROTOCOL 2.8절(v1.2, D9): repos.lock의 workaround(go:embed 대상 빈 placeholder)를 repos/와 같게 만든다.
    : > "$DYN/work/$slug.placeholder.txt"
    for ph in $(lock_field "$repo" workaround | sed -n 's/^embed-placeholder: *//p' | tr ';' ' '); do
      mkdir -p "$work/$(dirname "$ph")"; cp "$ROOT/repos/$slug/$ph" "$work/$ph"; echo "$ph" >> "$DYN/work/$slug.placeholder.txt"
    done
    echo "$WORK_VERSION $commit" > "$work/.dyn_ready"
  fi
  # 작업 사본에서 원본과 달라진 것(go.mod, BOM 제거, 추가한 테스트 파일)을 기록한다.
  {
    diff -u "$work/.go.mod.orig" "$work/$mdir/go.mod" --label "repos/$slug/$mdir/go.mod" --label "work/$slug/$mdir/go.mod" || true
    sed 's/^/BOM 제거: /' "$DYN/work/$slug.bom.txt"
    sed 's/^/embed placeholder(repos.lock workaround): /' "$DYN/work/$slug.placeholder.txt" 2>/dev/null || true
    (cd "$work" && find . -name '*_dyn_test.go' | sort | sed 's/^/추가한 테스트: /')
  } > "$DYN/work/$slug.diff"
}

if [[ "$MODE" == run ]]; then
  mkdir -p "$DYN/runs/$RUN"
  # D21: 기록 파일을 쓰기 전에 describe를 부른다(추적 파일을 먼저 비우면 실행 자신이 -dirty로 잡힌다).
  GIT_DESC=$(git -C "$ROOT" describe --tags --always --dirty)
  { echo "$PROTOCOL_LINE"; echo "git: $GIT_DESC"; [[ -n "$SET" ]] && echo "set: $SET ($STRUCT_FILE)"; echo "date: $(date '+%Y-%m-%dT%H:%M:%S%z')"; } \
    > "$DYN/runs/$RUN/PROTOCOL_VERSION"
fi

for U in "${UNITS[@]}"; do
  slug=$(conf "$U" slug); mdir=$(conf "$U" module_dir); pkg=$(conf "$U" pkg_dir)
  test=$(conf "$U" test_name); coverpkg=$(conf "$U" coverpkg); needs=$(conf "$U" needs)
  tags=$(conf "$U" build_tags); shared=$(conf "$U" shared); prepare=$(conf "$U" prepare); ldx=$(conf "$U" ldflags_x)
  window=$(conf "$U" window)
  echo "== $U ($slug) run=$RUN mode=$MODE window=$window"
  if ! check_unit "$U"; then continue; fi
  if [[ -n "$(conf "$U" unresolved)" && "$MODE" != run ]]; then
    echo "   실행 전 확인 불가($(conf "$U" unresolved)): 테스트 없음, 건너뜀"; continue
  fi
  if [[ -n "$(conf "$U" unresolved)" && "$MODE" == run ]]; then
    # 실행 전에 확인 불가로 정한 단위: 테스트를 실행하지 않고 원인 코드와 이유를 그대로 기록한다(DEVIATIONS D10).
    out="$DYN/runs/${RUN:?}/${U:?}"; rm -rf "${out:?}"; mkdir -p "$out"
    python3 - "$DYN/tests/$U/unit.json" "$out" <<'EOF2'
import json, os, sys
c = json.load(open(sys.argv[1], encoding="utf-8"))
json.dump({"unresolved": c["unresolved"], "note": "실행 전에 정함: " + c["unresolved_reason"]},
          open(os.path.join(sys.argv[2], "status.json"), "w"), ensure_ascii=False)
EOF2
    python3 "$ROOT/scripts/dyn_analyze.py" unit --run "$RUN" "${AN_OPTS[@]}" "$U"
    continue
  fi
  ensure_work "$U"
  if [[ "$MODE" == prepare ]]; then
    echo "   BOM 제거 $(wc -l < "$DYN/work/$slug.bom.txt")개 파일: work/$slug.bom.txt"
    continue
  fi
  pkgdir="$DYN/work/$slug/$mdir/${pkg:?}"
  rm -f "${pkgdir:?}"/*_dyn_test.go   # 다른 단위의 테스트 파일을 지운다
  cp "$DYN/tests/$U/"*_dyn_test.go "$pkgdir/"
  # PROTOCOL 2.8절(v1.3, D20): 실행 중 읽는 정적 빌드 산출물이 없으면 작업 사본에만 빈 파일로 만들고 작업 사본 diff에 남긴다.
  for ph in $(conf "$U" static_placeholders); do
    if [[ ! -e "$DYN/work/$slug/$ph" ]]; then
      mkdir -p "$DYN/work/$slug/$(dirname "$ph")"; : > "$DYN/work/$slug/$ph"
    fi
    grep -qxF "정적 빌드 산출물 placeholder($U, D20): $ph" "$DYN/work/$slug.diff" 2>/dev/null || \
      echo "정적 빌드 산출물 placeholder($U, D20): $ph" >> "$DYN/work/$slug.diff"
  done
  for sd in $shared; do cp "$DYN/tests/$sd/"*_dyn_test.go "$pkgdir/"; done
  if [[ "$MODE" == build ]]; then
    set +e
    (cd "$DYN/work/$slug/$mdir" && GOFLAGS=-mod=mod go test -c -o /dev/null -vet=off ${tags:+-tags "$tags"} \
      -gcflags=all=-l -ldflags="-s=false${ldx:+ -X $ldx}" -covermode=atomic -coverpkg="${coverpkg// /,}" "./$pkg")
    echo "   build rc=$?"
    set -e
    continue
  fi
  [[ " $needs " == *" postgres "* ]] && ensure_postgres
  [[ " $needs " == *" mysql "* ]] && ensure_mysql
  out="$DYN/runs/${RUN:?}/${U:?}"; rm -rf "${out:?}"; mkdir -p "$out"
  for N in 1 5 20; do
    covwin="$out/covwin_N$N"; gocov="$out/gocov_N$N"; mkdir -p "$covwin" "$gocov"
    export DYN_N=$N DYN_COVWIN="$covwin" DYN_OUT="$out/out_N$N.jsonl" DYN_WORK="$DYN/work/$slug" DYN_FIXTURES="$DYN/tests/$U" \
      DYN_RUN_DIR="$out" DYN_PG_PORT=$PG_PORT DYN_MY_PORT=$MY_PORT DYN_DB="dyn_$(echo "${U}_${RUN}_n$N" | tr 'A-Z-' 'a-z_')" DYN_LDX="$ldx" \
      DYN_WINDOW="$window" DYN_FIXED_SEC=$FIXED_SEC
    set +e
    if [[ -n "$prepare" ]]; then
      "$DYN/tests/$prepare" "$DYN/work/$slug/$mdir" > "$out/prepare_N$N.log" 2>&1 || echo "   N=$N prepare failed"
    fi
    (cd "$DYN/work/$slug/$mdir" && \
      GODEBUG=tracebackancestors=100 GOFLAGS=-mod=mod \
      timeout 600 go test -count=1 -vet=off -timeout 5m ${tags:+-tags "$tags"} -run "^${test}\$" \
        -gcflags=all=-l -ldflags="-s=false${ldx:+ -X $ldx}" -covermode=atomic -coverpkg="${coverpkg// /,}" \
        -coverprofile="$out/cover_N$N.out" "./$pkg" -v -args -test.gocoverdir="$gocov") > "$out/test_N$N.log" 2>&1
    rc=$?
    # 카운터 → 블록 위치 대응표(메타는 바이너리마다 같고, 테스트가 끝날 때 gocov에 남는다)
    (cd "$DYN/work/$slug/$mdir" && go tool covdata debugdump -i="$gocov") > "$out/covmap_N$N.txt" 2>"$out/covmap_N$N.err" \
      || echo "   N=$N covdata debugdump failed: $(head -c 300 "$out/covmap_N$N.err")"
    set -e
    echo "   N=$N rc=$rc $(grep -E '^(--- |ok|FAIL)' "$out/test_N$N.log" | tr '\n' ' ')"
  done
  # 세 N 모두 빌드에 실패했으면 확인 불가(BUILD)로 기록한다(PROTOCOL 3.3절).
  if grep -l '\[build failed\]' "$out"/test_N*.log 2>/dev/null | wc -l | grep -qx 3; then
    python3 - "$out" <<'EOF2'
import json, os, re, sys
out = sys.argv[1]
log = open(os.path.join(out, "test_N1.log"), encoding="utf-8").read()
errs = [l.strip() for l in log.splitlines() if re.match(r"^\S+\.go:\d+", l.strip())]
json.dump({"unresolved": "BUILD", "note": "커버리지 계측 빌드 실패: " + "; ".join(dict.fromkeys(errs))},
          open(os.path.join(out, "status.json"), "w"), ensure_ascii=False)
EOF2
  fi
  python3 "$ROOT/scripts/dyn_analyze.py" unit --run "$RUN" "${AN_OPTS[@]}" "$U"
done

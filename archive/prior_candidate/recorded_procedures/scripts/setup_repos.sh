#!/usr/bin/env bash
# setup_repos.sh — 연구 대상 저장소 클론 + 커밋 고정 + 빌드/분석 로드 확인
#
# 사용법:
#   scripts/setup_repos.sh [-j N] [--update] [--only owner/repo[,owner/repo...]]
#
#   -j N       동시에 처리할 저장소 수 (기본 4)
#   --update   repos.lock 의 커밋을 무시하고 기본 브랜치 HEAD 로 새로 클론한다
#              (이미 클론된 저장소에는 영향 없음. 갱신하려면 repos/<slug> 를 지운 뒤 실행)
#   --only     지정한 저장소만 처리한다. repos.lock 의 나머지 행은 그대로 둔다
#
# 동작:
#   1. data/candidates.csv 에서 선정이 "연구 대상" 또는 "도구 검증용"인 행을 읽는다.
#   2. repos/<owner>__<repo> 로 전체 히스토리를 클론한다(--filter=blob:none).
#      이미 있으면 다시 클론하지 않고, shallow 저장소면 unshallow 한다.
#      repos.lock 에 커밋이 있으면 그 커밋을 받아 온다(재현).
#   3. go.mod 를 모두 찾고, DB 접근 코드가 가장 많은 모듈을 주 모듈로 고른다.
#   4. 주 모듈에서 go build ./... 를 실행하고, go/analysis 로드 확인(vet_load)을 한다.
#      vet_load 는 x/tools 의 nilness singlechecker 를 -test=false -json 으로 돌려 판정한다.
#      (분석 대상은 운영 코드이므로 _test.go 를 제외한다. go vet 은 테스트 제외 옵션이 없다.
#       nilness 는 go/packages + buildssa 경로라 우리 분석기와 로드 경로가 같다.
#       -json 이면 진단이 있어도 0, 패키지 로드/타입 검사 실패일 때만 1 로 끝난다.)
#      go:embed 대상이 없어 실패하면 빈 placeholder 를 만들고 다시 시도한다.
#   5. 결과를 logs/<slug>/ 에 남기고 repos.lock (TSV) 을 다시 쓴다.
#
# 저장소 소스는 수정하지 않는다. 예외는 go:embed placeholder 뿐이며,
# 만든 파일은 repos.lock 의 workaround 열과 repos/.state/<slug>.placeholders 에 기록된다.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CSV="$ROOT/data/candidates.csv"
REPOS="$ROOT/repos"
LOGS="$ROOT/logs"
LOCK="$ROOT/repos.lock"
STATE="$REPOS/.state"
PER_REPO_TIMEOUT=600   # 저장소당 10분
MAX_EMBED_ROUNDS=8
# vet_load 판정에 쓰는 singlechecker (재현을 위해 버전 고정)
XTOOLS_VERSION=v0.50.0
LOADCHECK="$ROOT/.tools/bin/nilness"

JOBS=4
UPDATE=0
ONLY=""
while [ $# -gt 0 ]; do
  case "$1" in
    -j) JOBS="$2"; shift 2 ;;
    --update) UPDATE=1; shift ;;
    --only) ONLY="$2"; shift 2 ;;
    -h|--help) sed -n '2,25p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

# Go: PATH 에 없으면 사용자 영역 설치본(~/.local/go)을 쓴다.
if ! command -v go >/dev/null 2>&1 && [ -x "$HOME/.local/go/bin/go" ]; then
  export PATH="$HOME/.local/go/bin:$PATH"
fi
command -v go >/dev/null 2>&1 || { echo "go not found (README 참고)" >&2; exit 1; }
export GOTOOLCHAIN=auto
export GOFLAGS=-mod=readonly   # go.mod/go.sum 을 절대 고치지 않는다
export CGO_ENABLED=1

mkdir -p "$REPOS" "$LOGS" "$STATE"

if [ ! -x "$LOADCHECK" ] || ! go version -m "$LOADCHECK" | grep -q "golang.org/x/tools\s*$XTOOLS_VERSION"; then
  echo "installing nilness (x/tools $XTOOLS_VERSION) -> $LOADCHECK"
  GOBIN="$ROOT/.tools/bin" go install "golang.org/x/tools/go/analysis/passes/nilness/cmd/nilness@$XTOOLS_VERSION" || exit 1
fi

# ---------------------------------------------------------------------------
# 대상 목록: name \t group \t url \t locked_commit \t build_tags
# build_tags 는 repos.lock 의 값을 이어받는다(--update 여도 유지). 새로 필요하면 repos.lock 을 직접 고친다.
targets() {
  python3 - "$CSV" "$LOCK" "$UPDATE" <<'PY'
import csv, sys, os
csv_path, lock_path, update = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
locked, tags = {}, {}
if os.path.exists(lock_path):
    with open(lock_path, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if not update:
                locked[row["name"]] = row.get("commit", "")
            tags[row["name"]] = row.get("build_tags", "") or ""
groups = {"GORM": "GORM", "SQL 직접·sqlx": "SQL·sqlx", "xorm·ent·squirrel": "xorm·ent·squirrel"}
with open(csv_path, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        sel = row["선정"].strip()
        if sel not in ("연구 대상", "도구 검증용"):
            continue
        name = row["저장소"].strip()
        group = "검증용" if sel == "도구 검증용" else groups[row["DB 접근 방식"].strip()]
        print("\t".join([name, group, row["GitHub 주소"].strip(), locked.get(name, ""), tags.get(name, "")]))
PY
}

# 주 모듈 선택: 각 .go 파일을 가장 가까운 go.mod 에 배정하고 DB import 가 있는 파일 수를 센다.
# 출력: 1행 = 주 모듈(상대경로, 루트는 "."), 2행 = 전체 모듈 목록(모듈:파일수, 쉼표 구분)
pick_module() {
  python3 - "$1" <<'PY'
import os, re, sys
root = sys.argv[1]
skip = {"vendor", "node_modules", ".git", "testdata"}
DB = re.compile(r'"(database/sql|gorm\.io/gorm|github\.com/jinzhu/gorm|github\.com/jmoiron/sqlx|'
                r'xorm\.io/xorm|github\.com/xorm-io/xorm|entgo\.io/ent|github\.com/Masterminds/squirrel)"')
mods, gofiles = [], []
for d, dirs, files in os.walk(root):
    dirs[:] = [x for x in dirs if x not in skip and not x.startswith(".")]
    rel = os.path.relpath(d, root)
    if "go.mod" in files:
        mods.append(rel)
    gofiles += [os.path.join(rel, f) for f in files if f.endswith(".go")]
if not mods:
    print(""); print(""); sys.exit()
def owner(path):
    d = os.path.dirname(path) or "."
    while True:
        if d in mods: return d
        if d == ".": return None
        d = os.path.dirname(d) or "."
count = {m: 0 for m in mods}
for g in gofiles:
    m = owner(g)
    if m is None: continue
    try:
        with open(os.path.join(root, g), encoding="utf-8", errors="ignore") as f:
            if DB.search(f.read()): count[m] += 1
    except OSError:
        pass
# 동점이면 얕은 경로(루트에 가까운 쪽) 우선
best = sorted(mods, key=lambda m: (-count[m], m.count("/") if m != "." else -1, m))[0]
print(best)
print(",".join(f"{m}:{count[m]}" for m in sorted(mods)))
PY
}

# go build/vet 출력에서 embed 실패를 찾아 placeholder 를 만든다. 만든 경로를 stdout 으로 출력.
make_embed_placeholders() {
  local repo_dir="$1" mod_dir="$2" log="$3"
  python3 - "$repo_dir" "$mod_dir" "$log" <<'PY'
import os, re, sys
repo, mod, log = map(os.path.realpath, sys.argv[1:4])
pat = re.compile(r'^(\S+?\.go):\d+:\d+: pattern (\S+): '
                 r'(no matching files found|cannot embed directory \S+: contains no embeddable files)')
made = []
for line in open(log, encoding="utf-8", errors="ignore"):
    m = pat.match(line.strip())
    if not m: continue
    gofile, pattern = m.group(1), m.group(2)
    if pattern.startswith("all:"): pattern = pattern[4:]
    base = os.path.dirname(gofile if os.path.isabs(gofile) else os.path.join(mod, gofile))
    parts = pattern.split("/")
    # glob 요소는 그 glob 에 맞는 이름으로 바꾼다 (dist/*.html -> dist/placeholder.html)
    concrete = [p.replace("*", "placeholder").replace("?", "x") for p in parts]
    last = concrete[-1]
    globbed = any(c in pattern for c in "*?[")
    if globbed or "." in last:
        target = os.path.join(base, *concrete)          # 파일 하나
    else:
        target = os.path.join(base, *concrete, "index.html")  # 디렉터리 + 빈 파일
    target = os.path.realpath(target)
    if not target.startswith(repo + os.sep) or os.path.exists(target):
        continue
    os.makedirs(os.path.dirname(target), exist_ok=True)
    open(target, "w").close()
    made.append(os.path.relpath(target, repo))
for p in sorted(set(made)):
    print(p)
PY
}

first_errors() {  # 로그에서 의미 있는 첫 에러 몇 줄을 한 줄로
  grep -v -e '^#' -e '^\s*$' -e '^go: downloading' -e '^go: finding' -e '^[[:space:]{}]' "$1" 2>/dev/null \
    | head -n "${2:-3}" | sed -e "s#$REPOS/##g" -e "s#$(go env GOMODCACHE)/#\$GOMODCACHE/#g" -e 's/\t/ /g' | tr '\n' '|' | sed 's/|$//; s/|/ | /g' | cut -c1-400
}

# 실패 원인 분류(로그 기반 휴리스틱). 여러 개면 모두 출력한다.
classify_failure() {
  local logs=("$@") c=()
  local all; all=$(cat "${logs[@]}" 2>/dev/null | grep -v -e '^go: downloading' -e '^[[:space:]{}]')
  local hdr; hdr=$(grep -oE 'fatal error: [^:]+\.h: No such file' <<<"$all" | awk '{print $3}' | sort -u | tr -d ':' | paste -sd, -)
  [ -n "$hdr" ] && c+=("cgo-missing-header($hdr)")
  grep -qE 'pattern .*: (no matching files found|cannot embed)' <<<"$all" && c+=("embed")
  grep -qE 'build constraints exclude all Go files' <<<"$all" && c+=("build-tags")
  grep -qE '(dial tcp|i/o timeout|verifying module|410 Gone|404 Not Found|reading https?://)' <<<"$all" && c+=("dependency-download")
  grep -q 'TIMEOUT\|signal: killed' <<<"$all" && c+=("timeout")
  # 타입 오류(파일:줄:열: 메시지). 모두 _test.go 에만 있으면 테스트 쪽 문제로 분류한다
  local tlines; tlines=$(grep -E '^(vet: )?\S+\.go:[0-9]+:[0-9]+: ' <<<"$all" | grep -vE 'fatal error|pattern .*: ')
  if [ -n "$tlines" ]; then
    if grep -qvE '^(vet: )?\S+_test\.go:' <<<"$tlines"; then c+=("type-errors"); else c+=("type-errors-in-tests-only"); fi
  fi
  [ ${#c[@]} -eq 0 ] && c+=("other")
  local IFS=,; echo "${c[*]}"
}

# ---------------------------------------------------------------------------
process_one() {
  local name="$1" group="$2" url="$3" locked="$4" tags="$5"
  local slug="${name/\//__}"
  local dir="$REPOS/$slug" out="$LOGS/$slug"
  local start=$SECONDS note=() workaround=()
  mkdir -p "$out"
  : > "$out/run.log"
  log() { echo "[$(date +%T)] $*" >> "$out/run.log"; }
  remaining() { echo $(( PER_REPO_TIMEOUT - (SECONDS - start) )); }

  local commit="" cdate="" moddir="" gover="" build="skip" vet="skip"

  # 1. clone — 커밋 기록 검색(git log --grep)을 위해 전체 히스토리를 받는다.
  #    blob 은 필요할 때만 받는 partial clone(--filter=blob:none)으로 용량을 줄인다.
  if [ -d "$dir/.git" ]; then
    log "already cloned"
    if [ "$(git -C "$dir" rev-parse --is-shallow-repository)" = true ]; then
      local before; before=$(git -C "$dir" rev-parse HEAD)
      log "shallow repository -> unshallow"
      timeout "$(remaining)" git -C "$dir" fetch -q --unshallow --filter=blob:none >> "$out/run.log" 2>&1 \
        || { log "unshallow with filter failed, retrying without filter"
             timeout "$(remaining)" git -C "$dir" fetch -q --unshallow >> "$out/run.log" 2>&1 \
               || note+=("unshallow failed"); }
      [ "$(git -C "$dir" rev-parse HEAD)" != "$before" ] && note+=("WARNING: HEAD changed during unshallow")
    fi
  elif [ -n "$locked" ]; then
    log "cloning $url at locked commit $locked"
    { timeout "$(remaining)" git clone -q --filter=blob:none --no-checkout "$url" "$dir" &&
      { git -C "$dir" -c advice.detachedHead=false checkout -q --detach "$locked" 2>/dev/null ||
        { timeout "$(remaining)" git -C "$dir" fetch -q --filter=blob:none origin "$locked" &&
          git -C "$dir" -c advice.detachedHead=false checkout -q --detach FETCH_HEAD; }; }; } >> "$out/run.log" 2>&1 \
      || { note+=("clone failed"); rm -rf "$dir"; }
  else
    log "cloning $url"
    timeout "$(remaining)" git clone -q --filter=blob:none "$url" "$dir" >> "$out/run.log" 2>&1 \
      || { note+=("clone failed"); rm -rf "$dir"; }
  fi
  if [ -d "$dir/.git" ] && [ -n "$locked" ] && [ "$(git -C "$dir" rev-parse HEAD)" != "$locked" ]; then
    note+=("WARNING: HEAD != repos.lock commit $locked")
  fi

  if [ -d "$dir/.git" ]; then
    commit=$(git -C "$dir" log -1 --format=%H)
    cdate=$(git -C "$dir" log -1 --format=%cI)

    # 2. modules
    local picked; picked=$(pick_module "$dir")
    moddir=$(sed -n 1p <<<"$picked")
    local allmods; allmods=$(sed -n 2p <<<"$picked")
    [ "$(tr ',' '\n' <<<"$allmods" | grep -c .)" -gt 1 ] && note+=("modules(db files): $allmods")
  fi

  if [ -n "$moddir" ]; then
    local mpath="$dir/$moddir"
    gover=$(awk '$1=="go"{print $2; exit}' "$mpath/go.mod")
    local tc; tc=$(awk '$1=="toolchain"{print $2; exit}' "$mpath/go.mod")
    [ -n "$tc" ] && note+=("toolchain $tc")

    # 이전 실행에서 만든 placeholder 복원 (새로 클론한 경우)
    local statef="$STATE/$slug.placeholders"
    if [ -f "$statef" ]; then
      while IFS= read -r p; do
        [ -z "$p" ] && continue
        [ -e "$dir/$p" ] || { mkdir -p "$(dirname "$dir/$p")"; : > "$dir/$p"; }
      done < "$statef"
    fi

    # 3. build (embed placeholder 자동 재시도)
    local round rc
    for (( round=0; round<MAX_EMBED_ROUNDS; round++ )); do
      log "go build ${tags:+-tags $tags }./... (round $round)"
      (cd "$mpath" && timeout "$(remaining)" go build ${tags:+-tags "$tags"} ./...) > "$out/build.log" 2>&1; rc=$?
      [ $rc -eq 0 ] && { build=ok; break; }
      [ $rc -eq 124 ] && { build=fail; note+=("TIMEOUT during build"); break; }
      build=fail
      local made; made=$(make_embed_placeholders "$dir" "$mpath" "$out/build.log")
      [ -z "$made" ] && break
      log "embed placeholders: $made"
      printf '%s\n' "$made" >> "$statef"
    done

    # 4. vet_load: go/analysis 경로 로드 확인 (-test=false). embed 실패면 placeholder 후 재시도
    if [ "$(remaining)" -gt 0 ]; then
      for (( round=0; round<MAX_EMBED_ROUNDS; round++ )); do
        log "nilness ${tags:+-tags $tags }-test=false -json ./... (round $round)"
        (cd "$mpath" && timeout "$(remaining)" "$LOADCHECK" ${tags:+-tags "$tags"} -test=false -json ./...) > "$out/load.log" 2>&1; rc=$?
        [ $rc -eq 0 ] && { vet=ok; break; }
        [ $rc -eq 124 ] && { vet=fail; note+=("TIMEOUT during load check"); break; }
        vet=fail
        local made; made=$(make_embed_placeholders "$dir" "$mpath" "$out/load.log")
        [ -z "$made" ] && break
        printf '%s\n' "$made" >> "$statef"
      done
    else
      vet=fail; note+=("TIMEOUT before load check")
    fi

    if [ -f "$statef" ]; then
      sort -u "$statef" -o "$statef"
      workaround+=("embed-placeholder: $(paste -sd';' "$statef" | sed 's/;/; /g')")
    fi

    [ "$build" = fail ] || [ "$vet" = fail ] && note+=("cause: $(classify_failure "$out/build.log" "$out/load.log")")
    [ "$build" = fail ] && note+=("build: $(first_errors "$out/build.log")")
    [ "$vet" = fail ] && note+=("load: $(first_errors "$out/load.log")")

    # 추적 파일이 바뀌지 않았는지 확인 (go.sum 등).
    # .gitattributes 의 줄바꿈 정규화 때문에 체크아웃 직후부터 수정된 것으로 보이는 파일은 따로 표시한다.
    local dirty; dirty=$(git -C "$dir" status --porcelain --untracked-files=no)
    if [ -n "$dirty" ]; then
      if [ -z "$(git -C "$dir" diff --ignore-cr-at-eol 2>/dev/null)" ]; then
        note+=("EOL-only diff from .gitattributes normalization (not a source change): $(git -C "$dir" diff --name-only 2>/dev/null | tr '\n' ' ')")
      else
        note+=("DIRTY: $(tr '\n' ' ' <<<"$dirty")")
      fi
    fi
  elif [ -d "$dir/.git" ]; then
    note+=("no go.mod found")
  fi

  local IFS=';'
  local notes="${note[*]}" wa="${workaround[*]}"
  unset IFS
  log "done in $((SECONDS-start))s build=$build vet=$vet"
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$name" "$group" "$url" "$commit" "$cdate" "${moddir:-}" "$tags" "${gover:-}" "$build" "$vet" \
    "${wa//	/ }" "${notes//	/ }" > "$out/result.tsv"
  echo "$name: build=$build vet_load=$vet ($((SECONDS-start))s)"
}

# ---------------------------------------------------------------------------
echo "go: $(go version)  GOTOOLCHAIN=$GOTOOLCHAIN  jobs=$JOBS"
mapfile -t ROWS < <(targets)
echo "targets: ${#ROWS[@]}"

for row in "${ROWS[@]}"; do
  IFS=$'\t' read -r name group url locked tags <<<"$row"
  if [ -n "$ONLY" ] && [[ ",$ONLY," != *",$name,"* ]]; then continue; fi
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do wait -n; done
  process_one "$name" "$group" "$url" "$locked" "$tags" &
done
wait

# repos.lock 재작성 (CSV 순서 유지; 이번에 처리하지 않은 행은 기존 lock 값을 유지)
python3 - "$LOCK" "$LOGS" "${ROWS[@]}" <<'PY'
import csv, os, sys
lock, logs, rows = sys.argv[1], sys.argv[2], sys.argv[3:]
cols = ["name","group","url","commit","commit_date","module_dir","build_tags","go_version","build","vet_load","workaround","note"]
old = {}
if os.path.exists(lock):
    with open(lock, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            old[r["name"]] = [r.get(c, "") for c in cols]
out = []
for row in rows:
    name = row.split("\t")[0]
    res = os.path.join(logs, name.replace("/", "__"), "result.tsv")
    vals = None
    if os.path.exists(res):
        vals = open(res, encoding="utf-8").read().rstrip("\n").split("\t")
        if len(vals) != len(cols):  # 예전 형식의 결과 파일이면 lock 값을 쓴다
            vals = None
    if vals is None:
        vals = old.get(name)
    if vals:
        out.append(vals)
with open(lock, "w", encoding="utf-8") as f:
    f.write("\t".join(cols) + "\n")
    for v in out:
        f.write("\t".join(v) + "\n")
bi, vi = cols.index("build"), cols.index("vet_load")
ok = sum(1 for v in out if v[bi] == "ok"); vok = sum(1 for v in out if v[vi] == "ok")
print(f"repos.lock: {len(out)} rows, build ok {ok}, vet_load ok {vok}")
PY

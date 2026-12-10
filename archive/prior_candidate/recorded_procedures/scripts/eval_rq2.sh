#!/usr/bin/env bash
# RQ2 평가(eval/run2)를 처음부터 다시 돌린다.
#   1. analyzer를 빌드한다(.tools/nplusone).
#   2. repos.lock의 22개 저장소에 설정별로 nplusone을 돌린다 → eval/run2/runs/<설정>/<owner>__<repo>.json, status.tsv
#        d3    : 기본(깊이 3, 기준1~4). 1단계(기준1만)와 2단계(기준1~4)를 이 결과 하나에서 채점한다
#        d0    : 깊이 0(함수 안만, 함수 간 추적 제거)
#        nogo  : 깊이 3, 고루틴 탐색 끄기(제거 실험)
#        d1 d2 d4 d5 : 깊이 설정 실험
#   3. eval/run2/score.py로 채점한다 → eval/run2/metrics.json, cases.csv, errors.csv, depth.csv, tables.md
#      (reviewed_v2 기준. reviewed_v3 기준은 같은 이름에 _v3을 붙인 파일)
#
# usage: scripts/eval_rq2.sh [-configs "d3 d0 ..."] [-score-only] [저장소 이름 ...]
# 저장소마다 10분(timeout 600), RSS 8GB(nplusone -mem-limit-gb 8, 종료 코드 3)를 넘으면 중단하고 status.tsv에 기록한다.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIGS="d3 d0 nogo d1 d2 d4 d5"
SCORE_ONLY=0
while [[ $# -gt 0 && $1 == -* ]]; do
  case $1 in
    -configs) CONFIGS=$2; shift 2 ;;
    -score-only) SCORE_ONLY=1; shift ;;
    *) echo "unknown flag $1" >&2; exit 2 ;;
  esac
done
ONLY=("$@")
export GOTOOLCHAIN=auto GOFLAGS=-mod=readonly
BIN="$ROOT/.tools/nplusone"
OUT="$ROOT/eval/run2/runs"

flags_for() {
  case $1 in
    d0) echo "-depth 0" ;;
    d1) echo "-depth 1" ;;
    d2) echo "-depth 2" ;;
    d3) echo "-depth 3" ;;
    d4) echo "-depth 4" ;;
    d5) echo "-depth 5" ;;
    nogo) echo "-depth 3 -no-goroutines" ;;
    *) echo "unknown config $1" >&2; return 1 ;;
  esac
}

if [[ $SCORE_ONLY == 0 ]]; then
  mkdir -p "$ROOT/.tools"
  (cd "$ROOT/analyzer" && GOFLAGS= go build -o "$BIN" ./cmd/nplusone) || exit 1
  for cfg in $CONFIGS; do
    flags=$(flags_for "$cfg") || exit 2
    dir="$OUT/$cfg"
    mkdir -p "$dir"
    status="$dir/status.tsv"
    printf 'repo\tcommit\tconfig\texit\twall_sec\tmax_rss_mb\treads\tlikely\twrites\tnote\n' > "$status"
    tail -n +2 "$ROOT/repos.lock" | while IFS=$'\t' read -r name group url commit cdate moddir tags rest; do
      if [[ ${#ONLY[@]} -gt 0 && ! " ${ONLY[*]} " == *" $name "* ]]; then continue; fi
      slug="${name/\//__}"
      repo="$ROOT/repos/$slug"
      mkdir -p "$ROOT/logs/$slug"
      log="$ROOT/logs/$slug/nplusone-run2-$cfg.log"
      start=$(date +%s.%N)
      # shellcheck disable=SC2086
      timeout 600 "$BIN" -repo "$name" -commit "$commit" -tags "$tags" -root "$repo" -dir "$repo/$moddir" \
        $flags -deps export -mem-limit-gb 8 -o "$dir/$slug.json" 2> "$log"
      code=$?
      wall=$(echo "$(date +%s.%N) - $start" | bc)
      note=""
      case $code in
        0) ;;
        124) note="timeout 600s"; rm -f "$dir/$slug.json" ;;
        3) note="RSS > 8GB"; rm -f "$dir/$slug.json" ;;
        *) note="error: $(tail -1 "$log")"; rm -f "$dir/$slug.json" ;;
      esac
      rss=""; reads=""; likely=""; writes=""
      if [[ -f $dir/$slug.json ]]; then
        read -r rss reads likely writes < <(python3 -c "import json,sys;d=json.load(open(sys.argv[1]));s=d['stats'];print(d['max_rss_mb'],s['reads'],s['likely'],s['writes'])" "$dir/$slug.json")
      fi
      printf '%s\t%s\t%s\t%s\t%.1f\t%s\t%s\t%s\t%s\t%s\n' "$name" "$commit" "$cfg" "$code" "$wall" "$rss" "$reads" "$likely" "$writes" "$note" >> "$status"
      echo "[$cfg] $name: exit=$code wall=${wall}s rss=${rss}MB reads=$reads likely=$likely writes=$writes $note"
    done
  done
fi

python3 "$ROOT/eval/run2/score.py"
# 판정 기준 v1.1(판정 단위 통일)로 다시 판정한 정답(reviewed_v3)으로도 채점한다 → *_v3.* 파일
python3 "$ROOT/eval/run2/score.py" --truth feasibility/reviewed_v3.csv --tag _v3

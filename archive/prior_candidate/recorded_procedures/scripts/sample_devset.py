#!/usr/bin/env python3
"""동적 검증 방법 검증용 개발 세트 표본(eval/dyn/SAMPLING_PLAN.md (A)). 연구자가 실행한다.

  python3 scripts/sample_devset.py            # 뽑아서 eval/dyn/expansion/에 쓴다(이미 있으면 멈춤)
  python3 scripts/sample_devset.py --dry-run  # 헤더 확인과 층 크기만 보인다(단위·판정은 출력하지 않음)

- 모집단: feasibility/reviewed_v3.csv(판정 기준 v1.1)에서 verdict가 "가능성 높음" 또는 "아님"인 행. 반복 쓰기·보류는 뺀다.
- 추출: 층마다 id로 정렬한 목록에서 random.Random(20261013) 하나로 가능성 높음 층 15건, 이어서 아님 층 15건을
  rng.sample로 뽑는다(층별 단순 무작위, 저장소 상한 없음). 대체 추출은 하지 않는다.
- 출력(실행자 가림, SAMPLING_PLAN.md):
  - eval/dyn/expansion/A_units.csv: 실행자용. 단위 정보만(id, repo, file, line, loop_line, func, access, in_goroutine,
    permalink). 판정·기준·이유·via·도구 단계(stage, depth)·이전 판정 열은 넣지 않는다. 행은 id 순서(층이 드러나지 않게).
  - eval/dyn/expansion/A_key.csv: id, verdict(층). 실행자는 동적 결과를 태그로 고정하기 전에는 열지 않는다.
  - eval/dyn/expansion/A_meta.json: 시드, 층 크기, 뽑은 수, 입력 파일 sha256(단위·판정 없음).
  - eval/dyn/expansion/A_structural.csv: 구조 판정 빈 틀(structural.csv와 같은 열, unit_id·저장소만 채움). 실행자가 실행 전에 채운다.
- 화면에는 단위 id나 판정을 출력하지 않는다(건수만).
"""
import argparse
import csv
import hashlib
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "feasibility", "reviewed_v3.csv")
OUT = os.path.join(ROOT, "eval", "dyn", "expansion")
SEED = 20261013
PER_STRATUM = 15
STRATA = ["가능성 높음", "아님"]  # 이 순서로 같은 rng에서 뽑는다
UNIT_COLS = ["id", "repo", "file", "line", "loop_line", "func", "access", "in_goroutine", "permalink"]
STRUCT_COLS = ["unit_id", "저장소", "반복문_위치", "호출_위치", "호출_줄_범위", "호출_대상_함수", "반복_대상", "사전_대표_경로",
               "사전_대표_쿼리_위치", "기준3_구조", "기준3_근거", "읽기수정쓰기", "읽기수정쓰기_근거", "기준4", "기준4_규칙",
               "기준4_근거", "메모"]  # eval/dyn/structural.csv와 같은 열


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    raw = open(SRC, "rb").read()
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    missing = [c for c in UNIT_COLS + ["verdict"] if c not in (rows[0].keys() if rows else [])]
    if missing:
        sys.exit(f"{SRC}에 열이 없다: {missing}")
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        sys.exit("id가 겹친다")
    pools = {s: sorted((r for r in rows if r["verdict"].strip() == s), key=lambda r: r["id"]) for s in STRATA}
    for s in STRATA:
        if len(pools[s]) < PER_STRATUM:
            sys.exit(f"층 {s}의 크기 {len(pools[s])} < {PER_STRATUM}")
    print("층 크기:", {s: len(p) for s, p in pools.items()}, "· 층마다 뽑을 수:", PER_STRATUM)
    if a.dry_run:
        return
    names = ["A_units.csv", "A_key.csv", "A_meta.json", "A_structural.csv"]
    exist = [n for n in names if os.path.exists(os.path.join(OUT, n))]
    if exist:
        sys.exit(f"이미 있다(다시 뽑지 않는다): {exist}")
    rng = random.Random(SEED)
    drawn = {s: rng.sample(pools[s], PER_STRATUM) for s in STRATA}
    picked = sorted((r for s in STRATA for r in drawn[s]), key=lambda r: r["id"])
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "A_units.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(UNIT_COLS)
        for r in picked:
            w.writerow([r[c] for c in UNIT_COLS])
    with open(os.path.join(OUT, "A_key.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "verdict"])
        for r in picked:
            w.writerow([r["id"], r["verdict"].strip()])
    with open(os.path.join(OUT, "A_structural.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(STRUCT_COLS)
        for r in picked:
            w.writerow([r["id"], r["repo"]] + [""] * (len(STRUCT_COLS) - 2))
    json.dump({"source": os.path.relpath(SRC, ROOT), "source_sha256": hashlib.sha256(raw).hexdigest(), "seed": SEED,
               "strata_order": STRATA, "strata_sizes": {s: len(pools[s]) for s in STRATA}, "per_stratum": PER_STRATUM,
               "method": "층마다 id 정렬 목록에 random.Random(seed) 하나로 rng.sample(층, 15)를 가능성 높음, 아님 순서로",
               "excluded_verdicts": "반복 쓰기, 보류", "outputs": names},
              open(os.path.join(OUT, "A_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(picked)}단위를 {os.path.relpath(OUT, ROOT)}/에 썼다: A_units.csv(라벨 없음), A_key.csv(라벨), A_meta.json, A_structural.csv(빈 틀)")


if __name__ == "__main__":
    main()

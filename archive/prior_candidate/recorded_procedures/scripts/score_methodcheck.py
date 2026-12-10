#!/usr/bin/env python3
"""방법 검증(표본 확대 A, eval/dyn/SAMPLING_PLAN.md (A) "보고") 계산.

동적 최종 정답(eval/dyn/results_A.csv, PROTOCOL 5절)과 연구자 판정(eval/dyn/expansion/A_key.csv, 개발 세트 판정 기준 v1.1)을
단위마다 맞대어 일치도를 낸다. 키 파일은 A의 동적 결과를 태그로 고정한 뒤에만 연다(SAMPLING_PLAN (A) "가림").

  python3 scripts/score_methodcheck.py                      # 기본 입력, 출력 eval/dyn/methodcheck/
  python3 scripts/score_methodcheck.py --results R --key K --alt-results R2 --out DIR

처리(결과 전에 정함, SAMPLING_PLAN.md (A) "보고"):
  - 범위 두 개: (1) A 전체 30단위, (2) 판정 기준 문서 예시로 판정 방향이 노출된 3단위(chat-03, Cloudreve-02, wakapi-10)를 뺀 27단위.
  - 동적 미확정 단위는 일치도에서 빼고 원인별 건수를 낸다.
  - 기준3 X(구조) 단위는 최종 정답 `아님`으로 넣고, 실행으로 정한 단위와 나눈 건수를 낸다.
  - 동적 `반복 쓰기`는 연구자 키의 범주(가능성 높음/아님)에 없으므로 2×2 표와 κ에서 빼고 건수와 단위를 따로 낸다.
  - 일치 수, 일치율, Cohen's κ(두 범주), 2×2 표(행 동적, 열 연구자), 층별 동적 확인율(연구자 가능성 높음 중 동적 가능성 높음)과
    동적 반박율(연구자 아님 중 동적 가능성 높음).
  - 민감도(PROTOCOL 5.1절 대안 라벨): (가) 5.3절로 구조 판정을 고친 A 단위(wakapi-14)를 정정 전 구조로 다시 판정한 결과
    (--alt-results, dyn_analyze.py --structural expansion/A_structural_pre_v1.3.csv --tag A_pre_v1.3)로 바꿨을 때,
    (나) v1.4에서 3.2절 인자 변화 조건이 바뀐 A 단위(gin-vue-ad-08)를 v1.3 규칙 결과(미확정 NOPATH, dyn-results-ab-v1.0)로
    바꿨을 때의 같은 표.
"""
import argparse
import csv
import json
import os
import sys
from collections import Counter

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DYN = os.path.join(ROOT, "eval", "dyn")
POS, NEG, WRITE, PENDING = "가능성 높음", "아님", "반복 쓰기", "미확정"
EXPOSED = ("chat-03", "Cloudreve-02", "wakapi-10")  # labeling-guide v1.1 예시로 판정 방향 노출(DEVIATIONS D19, SAMPLING_PLAN (A))
ALT_UNITS = ("wakapi-14",)  # 5.3절 정정 A 단위(D19)
# v1.4 규칙 변경(3.2절 인자 변화, D28)으로 결과가 바뀐 A 단위의 v1.3 결과(PROTOCOL 5.1절 대안 라벨, dyn-results-ab-v1.0 results_A.csv)
RULE_V13 = {"gin-vue-ad-08": {"final": PENDING, "cause": "NOPATH", "dyn": "동적 양성"}}


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_dyn(path):
    out = {}
    for r in read_csv(path):
        v = (r.get("최종_정답") or "").strip()
        if v not in (POS, NEG, WRITE, PENDING):
            raise SystemExit(f"{path}: {r.get('unit_id')}의 최종_정답 {v!r}가 PROTOCOL 5절 값이 아니다")
        out[r["unit_id"]] = {"final": v, "cause": (r.get("확인불가_원인") or "").strip(), "dyn": (r.get("동적_결과") or "").strip()}
    return out


def load_key(path):
    out = {}
    for r in read_csv(path):
        v = (r.get("verdict") or "").strip()
        if v not in (POS, NEG):
            raise SystemExit(f"{path}: {r.get('id')}의 verdict {v!r}가 가능성 높음/아님이 아니다")
        out[r["id"]] = v
    return out


def cohen_kappa(pairs):
    n = len(pairs)
    if not n:
        return None
    po = sum(1 for a, b in pairs if a == b) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in (POS, NEG)) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def evaluate(units, dyn, key):
    pending = {u: dyn[u]["cause"] or "?" for u in units if dyn[u]["final"] == PENDING}
    writes = [u for u in units if dyn[u]["final"] == WRITE]
    pairs = [(u, dyn[u]["final"], key[u]) for u in units if dyn[u]["final"] in (POS, NEG)]
    table = {f"동적 {d} / 연구자 {k}": sum(1 for _, a, b in pairs if (a, b) == (d, k)) for d in (POS, NEG) for k in (POS, NEG)}
    agree = sum(1 for _, a, b in pairs if a == b)
    kpos = [p for p in pairs if p[2] == POS]
    kneg = [p for p in pairs if p[2] == NEG]
    struct = [u for u, a, _ in pairs if dyn[u]["dyn"] == "기준3 X(구조)"]
    return {
        "units": len(units), "compared": len(pairs), "agree": agree,
        "agree_rate": agree / len(pairs) if pairs else None,
        "kappa": cohen_kappa([(a, b) for _, a, b in pairs]),
        "table_2x2": table,
        "confirm_rate_pos_stratum": (sum(1 for _, a, _ in kpos if a == POS) / len(kpos)) if kpos else None,
        "refute_rate_neg_stratum": (sum(1 for _, a, _ in kneg if a == POS) / len(kneg)) if kneg else None,
        "n_pos_stratum": len(kpos), "n_neg_stratum": len(kneg),
        "compared_structural_x": len(struct), "compared_executed": len(pairs) - len(struct),
        "structural_x_units": sorted(struct),
        "pending": len(pending), "pending_by_cause": dict(Counter(pending.values())), "pending_units": pending,
        "write": len(writes), "write_units": sorted(writes),
        "disagree_units": sorted(u for u, a, b in pairs if a != b),
    }


def fmt(x):
    return "-" if x is None else f"{x:.3f}"


def render(res):
    L = ["# 방법 검증(표본 확대 A) 일치도", "",
         f"- 동적 결과: {res['inputs']['results']}, 연구자 키: {res['inputs']['key']}, 대안: {res['inputs']['alt_results'] or '없음'}",
         "- 처리: 미확정 제외(원인별 건수), 기준3 X(구조)는 아님으로 포함, 동적 반복 쓰기는 2×2·κ에서 빼고 따로 셈", ""]
    for name, block in res["scopes"].items():
        for variant, r in block.items():
            L += [f"## {name} — {variant}", "",
                  f"- 단위 {r['units']} · 비교 {r['compared']}(실행 {r['compared_executed']}, 기준3 X {r['compared_structural_x']}) · "
                  f"일치 {r['agree']} · 일치율 {fmt(r['agree_rate'])} · κ {fmt(r['kappa'])}",
                  f"- 미확정 {r['pending']} {r['pending_by_cause']} · 동적 반복 쓰기 {r['write']} {r['write_units']}",
                  f"- 연구자 가능성 높음 층 동적 확인율 {fmt(r['confirm_rate_pos_stratum'])} (n={r['n_pos_stratum']}) · "
                  f"연구자 아님 층 동적 반박율 {fmt(r['refute_rate_neg_stratum'])} (n={r['n_neg_stratum']})", "",
                  "| | 연구자 가능성 높음 | 연구자 아님 |", "|---|---:|---:|",
                  f"| 동적 가능성 높음 | {r['table_2x2'][f'동적 {POS} / 연구자 {POS}']} | {r['table_2x2'][f'동적 {POS} / 연구자 {NEG}']} |",
                  f"| 동적 아님 | {r['table_2x2'][f'동적 {NEG} / 연구자 {POS}']} | {r['table_2x2'][f'동적 {NEG} / 연구자 {NEG}']} |", "",
                  f"- 불일치 단위: {', '.join(r['disagree_units']) or '없음'}", ""]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default=os.path.join(DYN, "results_A.csv"))
    ap.add_argument("--key", default=os.path.join(DYN, "expansion", "A_key.csv"))
    ap.add_argument("--units", default=os.path.join(DYN, "expansion", "A_units.csv"))
    ap.add_argument("--alt-results", default=os.path.join(DYN, "results_A_pre_v1.3.csv"),
                    help="정정 전 구조로 다시 판정한 결과(없으면 민감도를 내지 않는다)")
    ap.add_argument("--out", default=os.path.join(DYN, "methodcheck"))
    a = ap.parse_args()
    units = [r["id"] for r in read_csv(a.units)]
    dyn, key = load_dyn(a.results), load_key(a.key)
    miss = [u for u in units if u not in dyn or u not in key]
    if miss:
        raise SystemExit(f"동적 결과나 키에 없는 A 단위: {miss}")
    alt = None
    if a.alt_results and os.path.exists(a.alt_results):
        adyn = load_dyn(a.alt_results)
        alt = dict(dyn)
        for u in ALT_UNITS:
            if u not in adyn:
                raise SystemExit(f"{a.alt_results}에 {u}가 없다")
            alt[u] = adyn[u]
    scopes = {"전체 30": units, "노출 3단위 제외 27": [u for u in units if u not in EXPOSED]}
    res = {"inputs": {"results": os.path.relpath(a.results, ROOT), "key": os.path.relpath(a.key, ROOT),
                      "alt_results": os.path.relpath(a.alt_results, ROOT) if alt else None},
           "exposed_units": list(EXPOSED), "alt_units": list(ALT_UNITS), "scopes": {}}
    for name, us in scopes.items():
        block = {"주 결과": evaluate(us, dyn, key)}
        if alt:
            block["민감도: " + ", ".join(ALT_UNITS) + " 정정 전 구조"] = evaluate(us, alt, key)
        block["민감도: " + ", ".join(RULE_V13) + " v1.3 규칙 결과"] = evaluate(us, {**dyn, **{u: v for u, v in RULE_V13.items() if u in dyn}}, key)
        res["scopes"][name] = block
    os.makedirs(a.out, exist_ok=True)
    json.dump(res, open(os.path.join(a.out, "methodcheck.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(a.out, "methodcheck.md"), "w", encoding="utf-8").write(render(res))
    print(f"{os.path.relpath(a.out, ROOT)}/methodcheck.md, methodcheck.json에 썼다")


if __name__ == "__main__":
    main()

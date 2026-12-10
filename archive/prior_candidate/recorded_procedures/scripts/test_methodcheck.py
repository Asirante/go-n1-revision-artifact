#!/usr/bin/env python3
"""scripts/score_methodcheck.py 시험(가짜 자료만). 진짜 A_key.csv, results_A.csv는 읽지 않는다.

가짜 A 6단위(노출 단위 이름 하나 포함)와 가짜 키·동적 결과·대안 결과를 임시 디렉터리에 만들고 기대값을 손으로 계산해 맞춘다.
  python3 scripts/test_methodcheck.py
"""
import json
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "score_methodcheck.py")
POS, NEG = "가능성 높음", "아님"

UNITS = ["u1", "u2", "u3", "u4", "chat-03", "wakapi-14", "u5", "gin-vue-ad-08"]
KEY = {"u1": POS, "u2": POS, "u3": NEG, "u4": NEG, "chat-03": NEG, "wakapi-14": NEG, "u5": POS, "gin-vue-ad-08": NEG}
DYN = {  # (최종_정답, 동적_결과, 확인불가_원인)
    "u1": (POS, "동적 양성", ""),            # 일치
    "u2": (NEG, "동적 음성", ""),            # 불일치(연구자 POS)
    "u3": (NEG, "기준3 X(구조)", ""),        # 일치, 기준3 X
    "u4": ("미확정", "확인 불가", "ATTRIB"),   # 제외
    "chat-03": (POS, "동적 양성", ""),       # 불일치, 노출 단위
    "wakapi-14": ("반복 쓰기", "반복 쓰기(동적)", ""),  # 2×2에서 뺌
    "u5": (POS, "동적 양성", ""),            # 일치
    "gin-vue-ad-08": (NEG, "동적 동일 조회", ""),  # 일치(v1.4 주 결과)
}
ALT = {"wakapi-14": (NEG, "동적 양성", "")}  # 정정 전 구조: 아님(연구자와 일치)


def wcsv(path, header, rows):
    import csv
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pe = sum(sum(a == k for a, _ in pairs) * sum(b == k for _, b in pairs) for k in (POS, NEG)) / n / n
    return (po - pe) / (1 - pe)


def main():
    fails = []

    def check(name, cond, detail=""):
        print(("ok  " if cond else "FAIL"), name, "" if cond else detail)
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory(prefix="methodcheck_test_") as d:
        wcsv(os.path.join(d, "units.csv"), ["id", "repo"], [[u, "o/r"] for u in UNITS])
        wcsv(os.path.join(d, "key.csv"), ["id", "verdict"], [[u, KEY[u]] for u in UNITS])
        wcsv(os.path.join(d, "res.csv"), ["unit_id", "동적_결과", "최종_정답", "확인불가_원인"], [[u, DYN[u][1], DYN[u][0], DYN[u][2]] for u in UNITS])
        wcsv(os.path.join(d, "alt.csv"), ["unit_id", "동적_결과", "최종_정답", "확인불가_원인"], [[u, v[1], v[0], v[2]] for u, v in ALT.items()])
        out = os.path.join(d, "out")
        p = subprocess.run([sys.executable, SCRIPT, "--units", os.path.join(d, "units.csv"), "--key", os.path.join(d, "key.csv"),
                            "--results", os.path.join(d, "res.csv"), "--alt-results", os.path.join(d, "alt.csv"), "--out", out],
                           capture_output=True, text=True)
        check("0 실행", p.returncode == 0, p.stderr[-500:])
        if p.returncode == 0:
            r = json.load(open(os.path.join(out, "methodcheck.json"), encoding="utf-8"))
            m = r["scopes"]["전체 30"]["주 결과"]
            # 비교: u1(P,P) u2(N,P) u3(N,N) chat-03(P,N) u5(P,P) → 일치 3/5
            pairs = [(POS, POS), (NEG, POS), (NEG, NEG), (POS, NEG), (POS, POS), (NEG, NEG)]
            check("1 전체: 비교 6, 일치 4", (m["compared"], m["agree"]) == (6, 4), m)
            check("1 전체: κ 손계산과 같음", abs(m["kappa"] - kappa(pairs)) < 1e-9, (m["kappa"], kappa(pairs)))
            check("2 미확정 제외·원인별(ATTRIB 1)", (m["pending"], m["pending_by_cause"]) == (1, {"ATTRIB": 1}), m)
            check("3 반복 쓰기는 2×2에서 빼고 따로(wakapi-14)", (m["write"], m["write_units"]) == (1, ["wakapi-14"]), m)
            check("4 기준3 X는 아님으로 포함(u3), 실행 5", (m["compared_structural_x"], m["compared_executed"], m["structural_x_units"]) == (1, 5, ["u3"]), m)
            t = m["table_2x2"]
            check("5 2×2 표", (t[f"동적 {POS} / 연구자 {POS}"], t[f"동적 {POS} / 연구자 {NEG}"], t[f"동적 {NEG} / 연구자 {POS}"], t[f"동적 {NEG} / 연구자 {NEG}"]) == (2, 1, 1, 2), t)
            check("6 층별: 가능성 높음 층 확인율 2/3, 아님 층 반박율 1/3",
                  abs(m["confirm_rate_pos_stratum"] - 2 / 3) < 1e-9 and abs(m["refute_rate_neg_stratum"] - 1 / 3) < 1e-9, m)
            e = r["scopes"]["노출 3단위 제외 27"]["주 결과"]
            check("7 노출 단위(chat-03) 뺀 범위: 비교 5, 일치 4", (e["units"], e["compared"], e["agree"]) == (7, 5, 4), e)
            s = r["scopes"]["전체 30"]["민감도: wakapi-14 정정 전 구조"]
            check("8 민감도: wakapi-14 정정 전(아님) → 비교 7, 일치 5, 반복 쓰기 0", (s["compared"], s["agree"], s["write"]) == (7, 5, 0), s)
            g = r["scopes"]["전체 30"]["민감도: gin-vue-ad-08 v1.3 규칙 결과"]
            check("12 민감도: gin-vue-ad-08 v1.3(미확정 NOPATH) → 비교 5, 일치 3, 미확정 2(NOPATH 1)",
                  (g["compared"], g["agree"], g["pending"], g["pending_by_cause"].get("NOPATH")) == (5, 3, 2, 1), g)
            md = open(os.path.join(out, "methodcheck.md"), encoding="utf-8").read()
            check("9 methodcheck.md 두 범위·민감도 절", "## 전체 30 — 주 결과" in md and "## 노출 3단위 제외 27" in md and "민감도" in md, "")
        # 잘못된 입력
        wcsv(os.path.join(d, "key_bad.csv"), ["id", "verdict"], [[u, "보류" if u == "u1" else KEY[u]] for u in UNITS])
        p = subprocess.run([sys.executable, SCRIPT, "--units", os.path.join(d, "units.csv"), "--key", os.path.join(d, "key_bad.csv"),
                            "--results", os.path.join(d, "res.csv"), "--alt-results", "", "--out", out], capture_output=True, text=True)
        check("10 키가 가능성 높음/아님 밖이면 멈춤", p.returncode != 0 and "verdict" in (p.stderr + p.stdout), p.stderr[-300:])
        wcsv(os.path.join(d, "units_more.csv"), ["id", "repo"], [[u, "o/r"] for u in UNITS + ["u9"]])
        p = subprocess.run([sys.executable, SCRIPT, "--units", os.path.join(d, "units_more.csv"), "--key", os.path.join(d, "key.csv"),
                            "--results", os.path.join(d, "res.csv"), "--alt-results", "", "--out", out], capture_output=True, text=True)
        check("11 동적 결과·키에 없는 A 단위가 있으면 멈춤", p.returncode != 0 and "u9" in (p.stderr + p.stdout), p.stderr[-300:])
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

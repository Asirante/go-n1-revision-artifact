#!/usr/bin/env python3
"""eval/test/score_test.py --gold dyn 시험(가짜 자료만).

저장소 밖 임시 디렉터리에 가짜 단위 표, 가짜 AI·연구자 판정, 가짜 2단계 표본 파일, 가짜 동적 결과와 규칙 문서를 만들고,
score_test의 경로와 도구 탐지 함수를 그 자료로 바꿔 끼운 뒤 main()을 부른다. 진짜 판정 원본, key, 도구 출력은 읽지 않는다
(score_test.KEY, PHASE2_FILE, HERE, check_sources, tool_flags, build.read_cases를 모두 바꿔 끼움).

  python3 scripts/test_score_dyn.py

확인하는 것(기대값은 아래 자료로 손으로 계산):
  1. 주 결과: 미확정·반복 쓰기는 정밀도·재현율에서 빠진다. 정밀도 2/3, 가중 재현율(analyzer) 2/6
  2. 미확정 건수: 묶음별(표본 A 1, 표본 B 필수 1), 원인별(UNREACHED 1, CHAIN 1)
  3. 민감도 ① 미확정 → 가능성 높음: 정밀도 3/4, 재현율 2/7. ② → 아님: 정밀도 2/4, 재현율 2/6. ③ 대안 라벨(V202-1 → 아님): 재현율 2/5
  4. 동적 정답-AI 일치도: 확인할 단위 중 미확정이 아닌 9개, AI "A"와 일치 3, AI 보류 4. 연구자 파일은 쓰지 않음
  5. expanded 기록: --gold dyn이면 n=8, 가중치 1.5, 가중 재현율 3.5/6. 연구자 정답(기본)이면 원래 n=4 그대로
  6. 연구자 정답(기본)은 바뀌지 않음: 연구자 파일의 판정을 쓰고 동적 결과는 읽지 않음
  7. 잘못된 입력에서 멈춤: 최종_정답이 네 값 밖, expanded 가중치가 모집단/n과 다름, expanded chosen이 추첨 순서와 다름
  8. --check-sources는 판정 경로 확인 뒤 key·동적 결과를 읽지 않고 끝난다
  9. --out을 주지 않으면 --gold dyn은 results_dyn/에, 기본은 results/에 쓴다
 10. 동적 결과 두 파일(60단위 + 표본 확대 B): 겹치는 단위는 앞 파일 값, 뒤 파일에만 있는 단위도 읽음 → 1번과 같은 결과.
     뒤 파일이 없으면 멈춤
"""
import csv
import io
import json
import os
import sys
import tempfile
import contextlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TEST_DIR = os.path.join(os.path.dirname(HERE), "eval", "test")
sys.path.insert(0, TEST_DIR)
import build  # noqa: E402
import score_test as S  # noqa: E402

POS, NEG, HOLD, WRITE = "가능성 높음", "아님", "보류", "반복 쓰기"
AIS = ["A", "B", "C"]

# 단위: (unit_id, a_stratum, in_B, AI 판정 A·B·C, analyzer 탐지)
UNITS = [
    ("V001-1", "likely", "0", [POS, POS, POS], 1),   # AI 확정 가능성 높음
    ("V100-1", "likely", "0", [POS, POS, NEG], 1),   # 확인(필수) → 동적 가능성 높음
    ("V101-1", "likely", "0", [POS, NEG, NEG], 1),   # 확인 → 동적 아님
    ("V102-1", "likely", "0", [POS, HOLD, POS], 1),  # 확인 → 동적 미확정(UNREACHED)
    ("V103-1", "likely", "0", [POS, NEG, POS], 1),   # 확인 → 동적 반복 쓰기
    ("V005-1", "", "1", [POS, POS, POS], 1),         # B, AI 확정 가능성 높음
    ("V200-1", "", "1", [POS, NEG, NEG], 1),         # B 필수 → 동적 가능성 높음
    ("V201-1", "", "1", [POS, HOLD, NEG], 0),        # B 필수 → 동적 미확정(CHAIN)
    ("V202-1", "", "1", [POS, POS, HOLD], 0),        # B 필수 → 동적 가능성 높음, 대안 라벨 아님
    ("V400-1", "", "0", [POS, NEG, NEG], 0),         # 지표 밖(확인 안 함)
] + [("V3%02d-1" % i, "", "1", [HOLD, NEG, NEG], 1 if i == 2 else 0) for i in range(12)]  # 저확률 B 12사례
LOW = ["V3%02d" % i for i in range(12)]
DRAW = ["V305", "V301", "V310", "V300", "V302", "V308", "V311", "V303", "V304", "V306", "V307", "V309"]
DYN = {"V100-1": (POS, ""), "V101-1": (NEG, ""), "V102-1": ("미확정", "UNREACHED"), "V103-1": (WRITE, ""),
       "V200-1": (POS, ""), "V201-1": ("미확정", "CHAIN"), "V202-1": (POS, ""), "V400-1": (NEG, ""),
       "V300-1": (POS, ""), "V302-1": (POS, "")}
DYN.update({"V3%02d-1" % i: (NEG, "") for i in range(12) if "V3%02d-1" % i not in DYN})
PROTOCOL = """# 가짜 규칙 문서
### 5.1 미확정 처리
- **(v1.3) 대안 라벨**: 민감도 분석에 다음 대안 라벨을 함께 낸다.
  - V202-1: 가짜 결과(`아님`, 시험용)
- **창 밖 쿼리**: 시험과 무관한 줄
"""


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def setup(root, expanded=None, dyn_override=None):
    key = os.path.join(root, "key")
    write_csv(os.path.join(key, "units.csv"),
              ["unit_id", "case_id", "repo", "file", "loop_line", "call_line", "auto_x", "a_stratum", "in_B"],
              [[u, u.rsplit("-", 1)[0], "o/r", "f.go", i + 1, 1, "0", a, b] for i, (u, a, b, _, _) in enumerate(UNITS)])
    json.dump({"A": {"strata_sizes": {"likely": {"o/r": 40}}}}, open(os.path.join(key, "sample_meta.json"), "w"))
    vd = os.path.join(root, "verdicts")
    for k, j in enumerate(AIS):
        write_csv(os.path.join(vd, "test_01", j + ".csv"), ["case_id", "판정"], [[u, v[k]] for u, _, _, v, _ in UNITS])
    # 연구자 파일: 동적 결과와 일부러 다르게(동적 정답에서는 쓰이면 안 됨)
    write_csv(os.path.join(vd, "disputed", "my_r.csv"), ["case_id", "판정"],
              [[u, NEG if DYN.get(u, (NEG,))[0] == POS else POS] for u, _, _, _, _ in UNITS])
    d = {"seed": 1, "n": 4, "population_size": 12, "weight": 3.0, "draw_order_30": DRAW,
         "chosen": sorted(DRAW[:4]), "population": LOW}
    if expanded:
        d["expanded"] = expanded
    json.dump(d, open(os.path.join(root, "disputed_sample.json"), "w"))
    dyn = dict(DYN, **(dyn_override or {}))
    write_csv(os.path.join(root, "results.csv"), ["unit_id", "동적_결과", "최종_정답", "확인불가_원인"],
              [[u, "-", v, c] for u, (v, c) in dyn.items()])
    open(os.path.join(root, "PROTOCOL.md"), "w", encoding="utf-8").write(PROTOCOL)


def run(root, *args):
    """score_test를 가짜 자료에 붙여 main()을 부른다. (scores.json 또는 None, 종료 메시지, 표준 출력)"""
    det = {u: d for u, _, _, _, d in UNITS}
    S.KEY = os.path.join(root, "key")
    S.PHASE2_FILE = os.path.join(root, "disputed_sample.json")
    S.HERE = root
    S.check_sources = lambda vdir, ais: (["가짜 판정 경로(시험)"], True)
    S.tool_flags = lambda: (lambda u: {"analyzer": bool(det[u["unit_id"]]), "analyzer_s1": bool(det[u["unit_id"]]),
                                       "quickscan": False, "depth0": False})
    build.read_cases = lambda: [{"case_id": u.rsplit("-", 1)[0], "packet": "test_01"} for u, *_ in UNITS]
    S.BOOT = 200
    argv = ["score_test.py", "--verdicts", os.path.join(root, "verdicts"), "--ai", ",".join(AIS),
            "--dyn-results", os.path.join(root, "results.csv"), "--dyn-protocol", os.path.join(root, "PROTOCOL.md")] + list(args)
    old, sys.argv = sys.argv, argv
    out, err = io.StringIO(), io.StringIO()
    msg = None
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            S.main()
    except SystemExit as e:
        msg = str(e)
    finally:
        sys.argv = old
    o = [x for x in args if x.startswith("--out=")]
    outdir = o[0].split("=", 1)[1] if o else None
    res = None
    if outdir and os.path.exists(os.path.join(outdir, "scores.json")):
        res = json.load(open(os.path.join(outdir, "scores.json"), encoding="utf-8"))
    return res, msg, out.getvalue() + err.getvalue()


def main():
    fails = []

    def check(name, cond, detail=""):
        print(("ok  " if cond else "FAIL"), name, "" if cond else detail)
        if not cond:
            fails.append(name)

    r3 = lambda x: None if x is None else round(x, 4)  # noqa: E731
    with tempfile.TemporaryDirectory(prefix="score_dyn_test_") as root:
        # ── 원래 설계(expanded 없음), 동적 정답
        setup(root)
        out = os.path.join(root, "o1")
        r, msg, log = run(root, "--gold", "dyn", "--out=" + out)
        check("0 --gold dyn 실행", r is not None and msg is None, (msg, log[-800:]))
        if r:
            p = r["precision"]
            check("1 주 결과 정밀도 2/3(미확정·반복 쓰기 제외)", (p["positives"], p["n_scored"]) == (2, 3), p)
            rc = r["recall"]["tools"]["analyzer"]
            check("1 주 결과 가중 재현율 2/6", r3(rc["recall_weighted"]) == r3(2 / 6), rc)
            d = r["dyn"]
            check("2 미확정 묶음별(표본 A 1, 표본 B 필수 1)", d["pending_by_bundle"] == {"표본 A": 1, "표본 B 필수": 1}, d["pending_by_bundle"])
            check("2 미확정 원인별(UNREACHED 1, CHAIN 1)", d["pending_by_cause"] == {"UNREACHED": 1, "CHAIN": 1}, d["pending_by_cause"])
            v = d["variants"]
            p1, p2_ = v["1_pending_as_positive"]["precision"], v["2_pending_as_negative"]["precision"]
            check("3 ① 정밀도 3/4", (p1["positives"], p1["n_scored"]) == (3, 4), p1)
            check("3 ② 정밀도 2/4", (p2_["positives"], p2_["n_scored"]) == (2, 4), p2_)
            check("3 ① 재현율 2/7", r3(v["1_pending_as_positive"]["recall"]["tools"]["analyzer"]["recall_weighted"]) == r3(2 / 7), v["1_pending_as_positive"]["recall"]["tools"]["analyzer"])
            check("3 ② 재현율 2/6", r3(v["2_pending_as_negative"]["recall"]["tools"]["analyzer"]["recall_weighted"]) == r3(2 / 6), "")
            check("3 ③ 대안 라벨 읽음(V202-1 → 아님)", d["alt_labels_used"] == {"V202-1": NEG}, d["alt_labels"])
            check("3 ③ 재현율 2/5", r3(v["3_alternative_labels"]["recall"]["tools"]["analyzer"]["recall_weighted"]) == r3(2 / 5), v["3_alternative_labels"]["recall"]["tools"]["analyzer"])
            a = {x["ai"]: x for x in r["agreement"]["researcher_vs_ai"]}["A"]
            check("4 동적-AI 일치도: 단위 9, 일치 3, AI 보류 4", (a["units"], a["agree"], a["ai_hold"]) == (9, 3, 4), a)
            check("4 연구자 판정 지표 해당 없음", "해당 없음" in r["researcher"].get("note", ""), r["researcher"])
            check("5 expanded 없으면 원래 설계(n=4, 가중치 3)", (r["phase2"]["n"], r["phase2"]["weight"], r["phase2"]["design"]) == (4, 3.0, "original"), r["phase2"])
            ft = list(csv.DictReader(open(os.path.join(out, "final_truth.csv"), encoding="utf-8")))
            how = {x["unit_id"]: (x["final"], x["how"]) for x in ft}
            check("1 final_truth: 미확정은 정답 없음 + 원인", how["V102-1"] == ("", "동적 미확정(UNREACHED)") and how["V100-1"] == (POS, "동적"), how)
            check("6 동적 정답은 연구자 파일을 쓰지 않음(V101-1 = 아님)", how["V101-1"][0] == NEG, how["V101-1"])
            md = open(os.path.join(out, "scores.md"), encoding="utf-8").read()
            check("1 scores.md에 동적 정답·민감도 절", "## 동적 정답 (--gold dyn" in md and "③ 대안 라벨" in md, "")
        # ── expanded 기록
        setup(root, expanded={"n": 8, "chosen": sorted(DRAW[:8]), "weight": 1.5, "date": "x", "reason": "시험"})
        out = os.path.join(root, "o2")
        r, msg, log = run(root, "--gold", "dyn", "--out=" + out)
        check("5 expanded: n=8, 가중치 1.5", r is not None and (r["phase2"]["n"], r["phase2"]["weight"], r["phase2"]["design"]) == (8, 1.5, "expanded"), (msg, r and r["phase2"]))
        if r:
            check("5 expanded: 가중 재현율 3.5/6", r3(r["recall"]["tools"]["analyzer"]["recall_weighted"]) == r3(3.5 / 6), r["recall"]["tools"]["analyzer"])
        out = os.path.join(root, "o3")
        r, msg, log = run(root, "--out=" + out)
        check("5·6 연구자 정답은 expanded를 쓰지 않음(n=4)", r is not None and r["phase2"]["n"] == 4 and r["phase2"]["design"] == "original", (msg, r and r["phase2"]))
        if r:
            ft = {x["unit_id"]: x for x in csv.DictReader(open(os.path.join(out, "final_truth.csv"), encoding="utf-8"))}
            check("6 연구자 정답: 연구자 파일 값(V100-1 = 아님, 출처 연구자)", (ft["V100-1"]["final"], ft["V100-1"]["how"]) == (NEG, "연구자"), ft["V100-1"])
            check("6 연구자 정답: 동적 절 없음", "dyn" not in r, list(r))
        # ── 잘못된 입력
        setup(root, dyn_override={"V100-1": (HOLD, "")})
        r, msg, _ = run(root, "--gold", "dyn", "--out=" + os.path.join(root, "o4"))
        check("7 최종_정답이 보류면 멈춤", msg and "PROTOCOL 5절" in msg, msg)
        setup(root, expanded={"n": 8, "chosen": sorted(DRAW[:8]), "weight": 3.0})
        r, msg, _ = run(root, "--gold", "dyn", "--out=" + os.path.join(root, "o5"))
        check("7 expanded 가중치가 모집단/n과 다르면 멈춤", msg and "expanded.weight" in msg, msg)
        setup(root, expanded={"n": 8, "chosen": sorted(DRAW[1:9]), "weight": 1.5})
        r, msg, _ = run(root, "--gold", "dyn", "--out=" + os.path.join(root, "o6"))
        check("7 expanded chosen이 추첨 순서 앞 n개가 아니면 멈춤", msg and "expanded.chosen" in msg, msg)
        # ── --check-sources: key와 동적 결과를 읽지 않음
        setup(root)
        os.rename(os.path.join(root, "key"), os.path.join(root, "key_hidden"))
        os.remove(os.path.join(root, "results.csv"))
        r, msg, log = run(root, "--gold", "dyn", "--check-sources")
        check("8 --check-sources: key·동적 결과 없이 통과", msg is None and "가짜 판정 경로" in log, (msg, log[-300:]))
        os.rename(os.path.join(root, "key_hidden"), os.path.join(root, "key"))
        # ── 동적 결과 두 파일: 앞(60단위)에는 저확률 B 단위가 없고, 뒤(표본 확대 B)에는 저확률 B 단위와 겹치는 V100-1(다른 값)이 있다
        setup(root)
        front = {u: v for u, v in DYN.items() if not u.startswith("V3")}
        back = {u: v for u, v in DYN.items() if u.startswith("V3")}
        back["V100-1"] = (NEG, "")  # 겹침: 앞 파일 값(가능성 높음)을 써야 한다
        write_csv(os.path.join(root, "results.csv"), ["unit_id", "동적_결과", "최종_정답", "확인불가_원인"], [[u, "-", v, c] for u, (v, c) in front.items()])
        write_csv(os.path.join(root, "results_B.csv"), ["unit_id", "동적_결과", "최종_정답", "확인불가_원인"], [[u, "-", v, c] for u, (v, c) in back.items()])
        out = os.path.join(root, "o10")
        r, msg, log = run(root, "--gold", "dyn", "--out=" + out, "--dyn-results", os.path.join(root, "results.csv"), os.path.join(root, "results_B.csv"))
        check("10 두 파일: 실행", r is not None and msg is None, (msg, log[-500:]))
        if r:
            p = r["precision"]
            check("10 두 파일: 정밀도 2/3(겹친 V100-1은 앞 파일 가능성 높음)", (p["positives"], p["n_scored"]) == (2, 3), p)
            check("10 두 파일: 가중 재현율 2/6(뒤 파일의 저확률 B 단위 읽음)",
                  r3(r["recall"]["tools"]["analyzer"]["recall_weighted"]) == r3(2 / 6), r["recall"]["tools"]["analyzer"])
            check("10 두 파일: 겹침 경고와 파일 목록", "겹침 1단위" in log and len(r["dyn"]["results_files"]) == 2, (log[-300:], r["dyn"].get("results_files")))
        os.remove(os.path.join(root, "results_B.csv"))
        r, msg, _ = run(root, "--gold", "dyn", "--out=" + os.path.join(root, "o11"), "--dyn-results", os.path.join(root, "results.csv"), os.path.join(root, "results_B.csv"))
        check("10 뒤 파일이 없으면 멈춤", msg and "동적 결과 파일이 없다" in msg, msg)
        # ── 기본 출력 위치
        setup(root)
        run(root, "--gold", "dyn")
        run(root)
        check("9 기본 출력: results_dyn/(동적), results/(연구자)",
              os.path.exists(os.path.join(root, "results_dyn", "scores.json")) and os.path.exists(os.path.join(root, "results", "scores.json")), os.listdir(root))
    print("임시 디렉터리 삭제함")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

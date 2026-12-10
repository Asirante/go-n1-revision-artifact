#!/usr/bin/env python3
"""시험 세트(논문 수치용)를 만든다. 설계와 절차는 eval/test/README.md.

단계(순서대로, 각 단계는 앞 단계의 결과를 읽는다):
  tool     analyzer-v0.2(.tools/nplusone)를 20개 연구 대상 저장소에 돌린다 → eval/test/tool/{d3,d0}/  (이미 했음. 다시 돌리지 않는다)
  pop      표본 B 모집단(반복문)을 뽑는다(testset pop, 도구와 무관) → eval/test/population/
  sample   표본 A는 key/sample_A.csv를 그대로 쓰고, 표본 B(300)를 시드로 뽑아 사례 번호를 매긴다 → eval/test/key/
  ctx      사례 반복문의 판정 단위(자동 기준1 X 포함)와 발췌 위치를 만든다(testset ctx) → eval/test/work/ctx/, key/units.csv
  packets  판정 자료와 빈 입력표를 만든다 → feasibility/verify/packet_test_NN.md, feasibility/verify/verdicts_test/test_NN/blank.csv
  chat     채팅 한 번에 넣을 분량으로 나눈 폴더를 만든다 → eval/test/chat/session_NN/
  all      pop → sample → ctx → packets → chat
  verify-tool  태그 analyzer-v0.2의 코드로 다시 빌드해 돌린 탐지 결과가 tool/과 같은지 확인한다(git archive, 읽기만 함)

이미 있는 표본(key/)·입력표·채팅 폴더의 원문 파일은 덮어쓰지 않는다(--force로만 표본 B를 다시 뽑는다).
1차 표본 B(반복문 100개)와 그 판정 자료는 eval/test/sample_b_v1/, eval/test/packets_v1/에 보존했다.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEST = os.path.join(ROOT, "eval", "test")
VERIFY = os.path.join(ROOT, "feasibility", "verify")
TOOL_TAG = "analyzer-v0.2"
SEED = 20261001        # 표본 A(1차에 뽑음, 그대로 씀)
SEED_B = 20261003      # 표본 B 2차
N_A_LIKELY, N_A_EXCLUDED, N_B = 40, 20, 300
PACKET_SIZE = 20
CONTEXT_DEPTH = 4
CASE_PREFIX = "V"      # 2차 사례 번호(1차 T001~과 섞이지 않게)
SESSION_PACKETS = 3    # 채팅 한 번에 넣을 packet 수(기본)
SESSION_MAX_UNITS = 200  # 이보다 판정 단위가 많으면 2개로 줄인다(단위당 출력 약 70토큰 → 약 1만 4천 토큰, 답이 잘릴 위험)
AI_JUDGES = ["gem3-8flash", "gpt5-6luna", "opus5-5medium"]  # 채점하는 AI 평가자 3개(1~3차와 같은 이름)
CHAT_JUDGES = ["gem3-8flash", "opus5-5medium"]  # 채팅으로 받는 평가자(chat/session_NN/raw_<평가자>.txt)
# CLI로 받는 평가자(scripts/run_ai_judges.py → verdicts_test/test_NN/<평가자>.csv). 채팅 원문 파일에는 CLI_MARK 한 줄만 적고,
# 그 전에 채팅으로 받은 원문은 raw_<평가자>_chat.txt로 옮겨 보관한다(채점에 쓰지 않음, eval/test/README.md 3.3절)
CLI_JUDGES = {"gpt5-6luna": "Codex CLI 0.159.2(무료 등급) · gpt-5.6-luna · reasoning_effort=high · scripts/run_ai_judges.py"}
CLI_MARK = "Codex CLI로 받음"
# 제외한 평가자: 원문은 지우지 않고 남긴다(eval/test/README.md 3.1절). 빈 원문 파일에는 "제외됨" 한 줄을 적는다
EXCLUDED_JUDGES = {"gem3-1pro": "session_01에서 packet에 없는 판정 단위 id 5개(V059-5~V059-9)를 지어내 출력한 형식 오류. 채점 전, 도구 결과를 보지 않은 상태에서 연구자가 제외 결정(2026-09-30)"}
DEV_SET = os.path.join(ROOT, "feasibility", "reviewed_v3.csv")
ENV = dict(os.environ, GOTOOLCHAIN="auto", GOFLAGS="-mod=readonly")
BLANK_COLS = ["순서", "case_id", "기준1_쿼리실행", "기준2_반복변수의존", "기준3_반복증가", "기준4_미리일괄조회가능", "출처", "판정", "메모"]


def repos(research_only=True):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "repos.lock")), delimiter="\t"))
    return [r for r in rows if not research_only or r["group"] != "검증용"]


def slug(name):
    return name.replace("/", "__")


def run(cmd, **kw):
    subprocess.run(cmd, check=True, env=ENV, **kw)


def build_bins(names=("nplusone", "testset")):
    os.makedirs(os.path.join(ROOT, ".tools"), exist_ok=True)
    env = dict(ENV, GOFLAGS="")
    for name in names:
        subprocess.run(["go", "build", "-o", os.path.join(ROOT, ".tools", name), "./cmd/" + name], check=True,
                       cwd=os.path.join(ROOT, "analyzer"), env=env)


# ───────────────────────── tool ─────────────────────────

def tree_hash_files(files):
    """(상대 경로, 내용) 목록의 해시. 경로 순으로 이어 붙인다."""
    h = hashlib.sha256()
    for path, data in sorted(files):
        h.update(path.encode() + b"\0" + hashlib.sha256(data).hexdigest().encode() + b"\n")
    return h.hexdigest()


def analyzer_files_from_disk():
    base = os.path.join(ROOT, "analyzer")
    out = []
    for d, _, fs in os.walk(base):
        for f in fs:
            p = os.path.join(d, f)
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if "/bin/" in rel or rel.endswith(".test"):
                continue
            out.append((rel, open(p, "rb").read()))
    return out


def run_tool(binary, outdir):
    for cfg, depth in (("d3", "3"), ("d0", "0")):
        d = os.path.join(outdir, cfg)
        os.makedirs(d, exist_ok=True)
        for r in repos():
            s = slug(r["name"])
            repo = os.path.join(ROOT, "repos", s)
            run([binary, "-repo", r["name"], "-commit", r["commit"], "-tags", r["build_tags"],
                 "-root", repo, "-dir", os.path.join(repo, r["module_dir"]), "-depth", depth, "-deps", "export",
                 "-o", os.path.join(d, s + ".json")], stderr=subprocess.DEVNULL)


def step_tool():
    if os.path.exists(os.path.join(TEST, "tool", "tool_version.json")):
        print("tool/ 이미 있음: 도구 결과는 고정이라 다시 돌리지 않는다")
        return
    build_bins(("nplusone",))
    run_tool(os.path.join(ROOT, ".tools", "nplusone"), os.path.join(TEST, "tool"))


def step_verify_tool():
    """태그 코드를 스크래치에 풀어 빌드하고 다시 돌려, 탐지 결과(findings)가 tool/과 같은지 본다."""
    tag_commit = subprocess.run(["git", "rev-parse", TOOL_TAG + "^{commit}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    tmp = tempfile.mkdtemp(prefix="tagcheck-")
    try:
        data = subprocess.run(["git", "archive", "--format=tar", TOOL_TAG, "analyzer"], cwd=ROOT, capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as tf:
            tf.extractall(tmp)
        binary = os.path.join(tmp, "nplusone")
        subprocess.run(["go", "build", "-o", binary, "./cmd/nplusone"], cwd=os.path.join(tmp, "analyzer"), check=True, env=dict(ENV, GOFLAGS=""))
        out = os.path.join(tmp, "out")
        run_tool(binary, out)
        diff, n = [], 0
        for cfg in ("d3", "d0"):
            for r in repos():
                s = slug(r["name"])
                a = json.load(open(os.path.join(out, cfg, s + ".json")))["findings"]
                b = json.load(open(os.path.join(TEST, "tool", cfg, s + ".json")))["findings"]
                n += 1
                if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True):
                    diff.append(f"{cfg}/{s}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rec = {"tag": TOOL_TAG, "tag_commit": tag_commit, "runs_compared": n, "runs_differing": diff,
           "method": "git archive로 태그의 analyzer/를 풀어 nplusone을 빌드하고 20개 저장소 × (d3, d0)를 다시 돌려 findings를 비교"}
    json.dump(rec, open(os.path.join(TEST, "tool", "verify_tag.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False))
    sys.exit(0 if not diff else 1)


# ───────────────────────── pop ─────────────────────────

POP_COLS = ["loops_all", "loops_generated", "loops_not_db_pkg", "loops_no_calls", "population", "packages", "calls", "auto_x", "units",
            "loops_all_auto"]


def step_pop():
    build_bins(("testset",))
    d = os.path.join(TEST, "population")
    os.makedirs(d, exist_ok=True)
    rows = []
    for r in repos():
        s = slug(r["name"])
        repo = os.path.join(ROOT, "repos", s)
        out = os.path.join(d, s + ".jsonl")
        run([os.path.join(ROOT, ".tools", "testset"), "pop", "-repo", r["name"], "-tags", r["build_tags"], "-root", repo,
             "-dir", os.path.join(repo, r["module_dir"]), "-o", out])
        L = [json.loads(x) for x in open(out)]
        pop = [x for x in L if x["in_population"]]
        rows.append({"repo": r["name"], "commit": r["commit"][:12], "loops_all": len(L),
                     "loops_generated": sum(x["generated"] for x in L),
                     "loops_not_db_pkg": sum(1 for x in L if not x["generated"] and not x["db_package"]),
                     "loops_no_calls": sum(1 for x in L if not x["generated"] and x["db_package"] and x["calls"] == 0),
                     "population": len(pop), "packages": len({x["pkg"] for x in pop}),
                     "calls": sum(x["calls"] for x in pop), "auto_x": sum(x["auto_x"] for x in pop), "units": sum(x["units"] for x in pop),
                     "loops_all_auto": sum(1 for x in pop if x["units"] == 0)})
    with open(os.path.join(d, "summary.tsv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["repo", "commit"] + POP_COLS, delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    tot = {k: sum(r[k] for r in rows) for k in POP_COLS}
    print("population:", json.dumps(tot))


def load_population():
    out = []
    for r in repos():
        for x in open(os.path.join(TEST, "population", slug(r["name"]) + ".jsonl")):
            x = json.loads(x)
            if x["in_population"]:
                out.append(x)
    return out


# ───────────────────────── sample ─────────────────────────

def match(reads, file, loop_line, line):
    """eval/run2/score.py와 같은 매칭(정확 → 근접 ±2 → 호출 줄)."""
    cands = [f for f in reads if f["call"]["file"] == file]
    for f in cands:
        if f["loop"]["line"] == loop_line and f["call"]["line"] == line:
            return f
    near = [f for f in cands if abs(f["loop"]["line"] - loop_line) <= 2 and abs(f["call"]["line"] - line) <= 2]
    if near:
        near.sort(key=lambda f: abs(f["loop"]["line"] - loop_line) + abs(f["call"]["line"] - line))
        return near[0]
    for f in cands:
        if f["call"]["line"] == line:
            return f
    return None


def tool_reads(cfg="d3"):
    out = {}
    for r in repos():
        d = json.load(open(os.path.join(TEST, "tool", cfg, slug(r["name"]) + ".json")))
        assert d.get("tool_version") == TOOL_TAG, d.get("tool_version")
        out[r["name"]] = [f for f in d["findings"] if f["kind"] == "read"]
    return out


def balanced(pools, k, rng):
    """저장소별로 고르게: 저장소 순서를 섞은 뒤 한 바퀴에 저장소마다 하나씩(저장소 안에서는 무작위) 뽑는다."""
    order = sorted(pools)
    rng.shuffle(order)
    pools = {r: rng.sample(pools[r], len(pools[r])) for r in order}
    out = []
    while len(out) < k and any(pools.values()):
        for r in order:
            if pools[r] and len(out) < k:
                out.append((r, pools[r].pop()))
    return out


def fkey(repo, f):
    return (repo, f["call"]["file"], f["loop"]["line"], f["call"]["line"])


def draw_a():
    """표본 A(1차와 같은 방법·시드). key/sample_A.csv가 있으면 그것을 쓴다."""
    path = os.path.join(TEST, "key", "sample_A.csv")
    if os.path.exists(path):
        return list(csv.DictReader(open(path, encoding="utf-8")))
    raise SystemExit("key/sample_A.csv가 없다: 표본 A는 1차에서 뽑은 것을 그대로 쓴다(eval/test/sample_b_v1/key/sample_A.csv)")


def step_sample(force=False):
    kd = os.path.join(TEST, "key")
    if os.path.exists(os.path.join(kd, "cases.csv")) and not force:
        print("key/cases.csv 이미 있음: 표본을 다시 뽑지 않는다(--force)")
        return
    os.makedirs(kd, exist_ok=True)
    a = draw_a()
    pop = load_population()
    pop.sort(key=lambda x: (x["repo"], x["file"], x["line"]))
    rng = random.Random(SEED_B)
    b = rng.sample(pop, N_B)
    units_of = {(x["repo"], x["file"], x["line"]): x["units"] for x in pop}

    # 사례 = 반복문. A와 B가 같은 반복문이면 한 사례
    cases = {}
    for x in a:
        k = (x["repo"], x["file"], int(x["loop_line"]))
        c = cases.setdefault(k, {"a": 0, "b": False})
        c["a"] += 1
    for x in b:
        k = (x["repo"], x["file"], x["line"])
        cases.setdefault(k, {"a": 0, "b": False})["b"] = True
    # 판정할 단위가 없는 반복문(모든 호출이 자동 기준1 X)은 판정 자료에 넣지 않는다. 표본 A는 언제나 넣는다
    judged = [k for k in cases if cases[k]["a"] or units_of.get(k, 1) > 0]
    auto_only = sorted(k for k in cases if k not in judged)
    judged.sort()
    rng.shuffle(judged)
    with open(os.path.join(kd, "cases.csv"), "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["case_id", "packet", "repo", "file", "loop_line", "in_A", "in_B"])
        for n, k in enumerate(judged, 1):
            w.writerow([f"{CASE_PREFIX}{n:03d}", f"test_{(n - 1) // PACKET_SIZE + 1:02d}", *k, cases[k]["a"], int(cases[k]["b"])])
        for n, k in enumerate(auto_only, 1):
            w.writerow([f"{CASE_PREFIX}X{n:03d}", "", *k, cases[k]["a"], int(cases[k]["b"])])
    with open(os.path.join(kd, "sample_B.csv"), "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["repo", "file", "loop_line", "func", "pkg", "kind", "calls", "auto_x", "units"])
        for x in b:
            w.writerow([x["repo"], x["file"], x["line"], x["func"], x["pkg"], x["kind"], x["calls"], x["auto_x"], x["units"]])
    v1 = json.load(open(os.path.join(TEST, "sample_b_v1", "key", "sample_meta.json")))
    json.dump({"seed_A": SEED, "seed_B": SEED_B, "tool": TOOL_TAG, "dev_set": os.path.relpath(DEV_SET, ROOT),
               "A": v1["A"] | {"note": "1차(sample_b_v1)에서 뽑은 60건을 그대로 쓴다"},
               "B": {"n": N_B, "population": len(pop), "method": "모집단 반복문에서 단순 무작위 추출(random.Random(seed_B).sample)",
                     "population_rule": "DB 라이브러리를 직접·간접 import하는 패키지, 생성 코드 제외, 호출(내장 함수·형 변환 제외)이 하나 이상"},
               "draw_order": "random.Random(seed_B): B → 판정 자료 사례 순서 섞기",
               "cases_judged": len(judged), "cases_auto_only": len(auto_only)},
              open(os.path.join(kd, "sample_meta.json"), "w"), ensure_ascii=False, indent=1)
    print("sample: A", len(a), "B", len(b), "cases judged", len(judged), "auto-only", len(auto_only))


def read_cases():
    return list(csv.DictReader(open(os.path.join(TEST, "key", "cases.csv"), encoding="utf-8")))


# ───────────────────────── ctx ─────────────────────────

def step_ctx():
    build_bins(("testset",))
    cases = read_cases()
    a = draw_a()
    targets = defaultdict(set)
    for x in a:
        targets[(x["repo"], x["file"], x["loop_line"])].add(x["call_line"])
    d = os.path.join(TEST, "work", "ctx")
    os.makedirs(d, exist_ok=True)
    lock = {r["name"]: r for r in repos()}
    by_repo = defaultdict(list)
    for c in cases:
        by_repo[c["repo"]].append(c)
    for repo, cs in sorted(by_repo.items()):
        r = lock[repo]
        s = slug(repo)
        tsv = os.path.join(d, s + ".loops.tsv")
        with open(tsv, "w") as fp:
            for c in sorted(cs, key=lambda c: (c["file"], int(c["loop_line"]))):
                t = ",".join(sorted(targets.get((repo, c["file"], c["loop_line"]), [])))
                fp.write(f"{c['file']}\t{c['loop_line']}\t{t}\n")
        rp = os.path.join(ROOT, "repos", s)
        run([os.path.join(ROOT, ".tools", "testset"), "ctx", "-repo", repo, "-tags", r["build_tags"], "-root", rp,
             "-dir", os.path.join(rp, r["module_dir"]), "-loops", tsv, "-depth", str(CONTEXT_DEPTH), "-o", os.path.join(d, s + ".json")])
    # 판정 단위 목록(열쇠): 판정할 단위와 자동 기준1 X 단위, 표본 A의 호출이 어느 단위인지
    ctx = load_ctx()
    with open(os.path.join(TEST, "key", "units.csv"), "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["unit_id", "case_id", "repo", "file", "loop_line", "call_line", "col", "kind", "callee", "expr", "auto_x", "auto_why",
                    "a_stratum", "in_B"])
        for c in cases:
            lc = ctx[(c["repo"], c["file"], int(c["loop_line"]))]
            mine = [x for x in a if (x["repo"], x["file"], x["loop_line"]) == (c["repo"], c["file"], c["loop_line"])]
            strata = {x["call_line"]: x["stratum"] for x in mine}
            if c["packet"] == "":
                assert not lc["units"], c  # 판정할 단위가 없는 사례
            # 표본 A의 대상 단위: 그 줄의 판정 단위 중 호출 대상이 도구 경로의 첫 함수(via의 첫 요소)와 같은 것, 없으면 그 줄의 첫 단위
            target = {}
            for x in mine:
                on_line = [u for u in lc["units"] if str(u["line"]) == x["call_line"]]
                first = x["via"].split(" -> ")[0].strip()
                pick = next((u for u in on_line if u["callee"] == first), on_line[0] if on_line else None)
                if pick:
                    target[pick["idx"]] = x["stratum"]
            for u in lc["units"]:
                st = target.get(u["idx"], "")
                w.writerow([f"{c['case_id']}-{u['idx']}", c["case_id"], c["repo"], c["file"], c["loop_line"], u["line"], u["col"], u["kind"],
                            u["callee"], u["expr"], 0, "", st, c["in_B"]])
            for k, u in enumerate(lc["auto_x"], 1):
                w.writerow([f"{c['case_id']}-a{k}", c["case_id"], c["repo"], c["file"], c["loop_line"], u["line"], u["col"], u["kind"],
                            u["callee"], u["expr"], 1, u["why"], "", c["in_B"]])
            missing = set(strata) - {str(u["line"]) for u in lc["units"]}
            assert not missing, (c, missing)
    print("ctx: units written")


def load_ctx():
    out = {}
    for f in os.listdir(os.path.join(TEST, "work", "ctx")):
        if f.endswith(".json"):
            for lc in json.load(open(os.path.join(TEST, "work", "ctx", f))):
                lc["units"] = lc.get("units") or []
                lc["auto_x"] = lc.get("auto_x") or []
                lc["blocks"] = lc.get("blocks") or []
                for b in lc["blocks"]:
                    b["marks"] = b.get("marks") or {}
                out[(lc["repo"], lc["file"], lc["line"])] = lc
    return out


# ───────────────────────── packets ─────────────────────────

GUIDE_SUMMARY = """## 판정 기준 v1.1 요약 ([docs/labeling-guide.md](../../docs/labeling-guide.md))

- **판정 단위는 반복문 안의 호출 지점 하나**다(호출을 감싼 가장 안쪽 반복문의 호출). 사례마다 판정할 호출에 ①②… 번호가 있고, 입력표의 `case_id`는 `사례-번호`(예: `V012-2`)다.
- 그 호출이 직접 또는 함수를 거쳐 닿는 쿼리 중 **하나라도 기준 1~4를 모두 만족하면 가능성 높음**이다. 그 쿼리까지의 대표 경로 하나를 메모에 적는다. 모두 만족하는 경로가 없으면 ?가 있는 경로가 있을 때 보류, 아니면 아님이다.
- 기준1 반복문 안 쿼리 실행: 반복문이 돌 때 DB 읽기 쿼리가 실행되는가(조건문 안이어도 경로가 있으면 O). 쿼리에 닿지 않는 호출은 X.
- **자동 발췌가 쿼리 호출에 닿기 전에 끝나면(`발췌 끝: 이후 경로 미확인` 표시) 기준1은 X가 아니라 ?로 둔다.**
- 기준2 인자가 반복 변수에 의존: 반복마다 다른 행을 조회하는가. 반복마다 같은 조회면 X.
- 기준3 반복 횟수가 커질 수 있음: DB 행·요청 입력·외부 데이터를 도는 반복은 O. 코드·설정에 정해진 목록, 코드에서 찾은 작은 상한(`break`로 1회 등)은 X. "상한이 있을지도 모른다"는 ?의 이유가 아니다.
- 기준4 미리 일괄 조회할 수 있음: 반복문 시작 전에 모든 반복의 조회를 한 번(IN, JOIN, Preload)에 가져올 수 있는가. 페이지 반복(offset·cursor), 채널·큐에서 하나씩 받는 반복, 처리 후 최신 상태를 다시 읽는 조회, 앞 반복의 결과가 다음 조회의 입력인 반복은 X.
- 닿는 쿼리가 쓰기(INSERT·UPDATE·DELETE)뿐이면 판정은 **반복 쓰기**(기준 칸은 비워도 된다). 운영 코드가 아닌 것(테스트 도우미 등)은 판정을 **아님**으로 하고 메모에 "분석 범위 밖"이라고 적는다.
- 실행 빈도·규모·캐시 같은 영향 추측으로 판정하지 않는다. 확인할 수 없으면 ?로 두고 메모에 무엇이 불확실한지 적는다.
- 출처: DB 행 / 요청 입력 / 외부 / 고정 목록(코드) 중 하나.
"""

HOWTO = """이 자료는 자동으로 만들었다. 사례 순서는 무작위이고 사례가 어떻게 뽑혔는지는 적지 않는다.
각 코드 블록의 `▶`와 `◀` 표시는 위치 안내일 뿐이다(반복문, 판정 단위 호출 ①②…, 쿼리 API, 반복 대상이 만들어지는 줄, 개수 검증 후보, 발췌 끝).
**경로 발췌는 참고 자료다.** 호출에서 모듈 함수로 들어가며(인터페이스 호출은 모듈 안의 모든 구현) 깊이 4 안에서 쿼리 API를 부르는 함수까지의 짧은 경로를 최대 두 개 보인다. 경로를 찾지 못하면 호출 대상의 구현만 보이고, 더 따라가지 않은 호출에 `◀ 발췌 끝: 이후 경로 미확인`을 표시한다. 함수 값 호출, 모듈 밖 함수, 생략한 인터페이스 구현도 발췌 끝이다. **발췌가 쿼리 호출에 닿기 전에 끝났으면 기준1은 X가 아니라 ?로 둔다.**
반복문 안의 호출 가운데 DB 라이브러리에 닿을 수 없는 호출(표준 라이브러리, DB 라이브러리를 import하지 않는 패키지의 함수만 부르는 호출)은 자동으로 기준1 X로 처리해 판정 단위에서 뺐다. 인터페이스 호출과 함수 값 호출은 자동 처리하지 않았다.
코드는 `repos.lock`에 고정한 커밋 기준이다. 기준 값은 O / X / ?, 앞 기준이 X면 뒤 기준은 `-`로 둬도 된다.
"""


def lock():
    return {r["name"]: r for r in repos(research_only=False)}


def gh(repo, file, a, b=None):
    c = lock()[repo]["commit"]
    return f"https://github.com/{repo}/blob/{c}/{file}#L{a}" + (f"-L{b}" if b and b != a else "")


_src_cache = {}


def src_lines(repo, file):
    k = (repo, file)
    if k not in _src_cache:
        _src_cache[k] = open(os.path.join(ROOT, "repos", slug(repo), file), encoding="utf-8").read().split("\n")
    return _src_cache[k]


def render_block(repo, b, shown):
    if not b.get("file"):
        out = [f"**{b['title']}**" if b.get("title") else ""]
        if b.get("note"):
            out.append(f"> {b['note']}")
        return out + [""]
    key = (b["file"], json.dumps(b["ranges"]), json.dumps(b["marks"], sort_keys=True))
    rs = b["ranges"]
    head = f"**{b['title']}** — `{b['file']}:{rs[0][0]}-{rs[-1][1]}` ([GitHub]({gh(repo, b['file'], rs[0][0], rs[-1][1])}))"
    if key in shown:
        return [head + " — 위에 같은 발췌가 있다", ""]
    shown.add(key)
    lines = src_lines(repo, b["file"])
    out = [head, "", "```go"]
    for k, (a, e) in enumerate(rs):
        if k:
            out.append("        ⋮")
        for n in range(a, min(e, len(lines)) + 1):
            m = b["marks"].get(str(n), "")
            out.append(f"{'▶' if m else ' '}{n:5d} │ {lines[n - 1].replace(chr(9), '    ')}" + (f"    {m}" if m else ""))
    out += ["```", ""]
    if b.get("note"):
        out += [f"> {b['note']}", ""]
    return out


def unit_label(i):
    circ = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
    return circ[i - 1] if i <= len(circ) else f"({i})"


def render_case(n, case, lc, units_filter=None):
    """사례 하나. units_filter가 있으면 판정 칸은 그 단위만 만든다(갈림 사례 자료)."""
    repo = case["repo"]
    c = lock()[repo]["commit"]
    L = [f"## 사례 {n} · `{case['case_id']}`", "", f"- 저장소: {repo} (커밋 `{c[:12]}`)",
         f"- 반복문: [{lc['file']}:{lc['line']}]({gh(repo, lc['file'], lc['line'])}) `{lc['header']}` (함수 `{lc['func']}`)",
         f"- 판정 단위 {len(lc['units'])}개" + (f" (그 밖의 호출 {len(lc['auto_x'])}개는 DB 라이브러리에 닿을 수 없어 자동 기준1 X)" if lc["auto_x"] else ""), ""]
    shown = set()
    L += ["### 1) 반복문이 있는 함수", ""]
    for b in lc["blocks"]:
        if b["section"] == "loop":
            L += render_block(repo, b, shown)
    L += ["### 2) 판정 단위(반복문 안의 호출)와 쿼리까지의 경로 (자동 발췌)", "",
          "| 단위 | case_id | 줄 | 호출 |", "|---|---|---:|---|"]
    for u in lc["units"]:
        L.append(f"| {unit_label(u['idx'])} | `{case['case_id']}-{u['idx']}` | {u['line']} | `{u['expr'].replace('|', '¦')}` → {u['callee']} |")
    L.append("")
    for u in lc["units"]:
        bs = [b for b in lc["blocks"] if b["section"] == "unit" and b.get("unit") == u["idx"]]
        for b in bs:
            L += render_block(repo, b, shown)
    L += ["### 3) 반복 대상의 출처", ""]
    src = [b for b in lc["blocks"] if b["section"] in ("source", "caller")]
    if src:
        for b in src:
            L += render_block(repo, b, shown)
    else:
        L += ["자동 발췌에서 반복 대상을 만드는 다른 코드를 찾지 못했다. 1)의 `◀ 반복 대상` 표시와 링크로 확인한다.", ""]
    L += ["### 판정", ""]
    ids = [f"{case['case_id']}-{u['idx']}" for u in lc["units"]]
    for uid in ids:
        if units_filter is not None and uid not in units_filter:
            continue
        L += [f"- `{uid}`: 기준1 [ ] · 기준2 [ ] · 기준3 [ ] · 기준4 [ ] · 출처: · 판정: · 메모(대표 경로):"]
    L += ["", "---", ""]
    return L, ids


def write_blank(path, ids):
    if os.path.exists(path):
        print(path, "이미 있음 (덮어쓰지 않음)")
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(BLANK_COLS)
        for n, cid in enumerate(ids, 1):
            w.writerow([n, cid, "", "", "", "", "", "", ""])
    print(path, "생성")


def packet_groups():
    by_packet = defaultdict(list)
    for c in read_cases():
        if c["packet"]:
            by_packet[c["packet"]].append(c)
    return dict(sorted(by_packet.items()))


def step_packets():
    ctx = load_ctx()
    groups = packet_groups()
    total = len(groups)
    for p, cs in groups.items():
        num = p.split("_")[1]
        L = [f"# 시험 세트 판정 자료 {num} / {total:02d} (판정 기준 v1.1)", "", HOWTO, GUIDE_SUMMARY]
        ids = []
        for n, c in enumerate(cs, 1):
            lc = ctx[(c["repo"], c["file"], int(c["loop_line"]))]
            part, uids = render_case(n, c, lc)
            L += part
            ids += uids
        out = os.path.join(VERIFY, f"packet_{p}.md")
        open(out, "w", encoding="utf-8").write("\n".join(L))
        write_blank(os.path.join(VERIFY, "verdicts_test", p, "blank.csv"), ids)
        print(out, len(cs), "cases", len(ids), "units")


# ───────────────────────── chat ─────────────────────────

CHAT_OUTPUT = """## 이번 대화의 첨부와 출력 (위 "출력 형식"보다 이 절이 우선한다)

- 이 대화에는 판정 자료 {n}개를 첨부했다: {names}. 빈 입력표는 첨부하지 않았다. 아래 "packet별 판정 단위"가 입력표의 행이다.
- **첨부한 packet마다 `### packet_NN` 줄 다음에 CSV 코드 블록(```csv … ```) 하나씩, packet 번호 순서대로 출력한다.** 코드 블록 밖에는 아무것도 쓰지 않는다.
- CSV 첫 줄은 머리행 `{header}`이고, 그다음 줄부터 아래 목록의 판정 단위를 **목록 순서대로 빠짐없이** 한 줄씩 적는다. `순서`는 packet 안에서 1부터 센다.
- **답이 길어 끊기면, 다음 답에서 끊긴 줄(그 줄 전체)부터 이어서 출력한다.** 이미 출력한 packet을 다시 출력하지 않는다. 이어서 출력할 때 packet이 바뀌는 곳에는 `### packet_NN` 줄을 쓴다.

### packet별 판정 단위

{lists}
"""


def prompt_body():
    """ai_prompt_v1_1.md의 프롬프트 절. 채팅은 빈 입력표를 첨부하지 않으므로 첫 문장만 채팅용으로 바꾼다."""
    p = open(os.path.join(VERIFY, "ai_prompt_v1_1.md"), encoding="utf-8").read()
    body = p.split("## 프롬프트", 1)[1].strip()
    first = "첨부한 판정 자료(`packet_test_NN.md`)의 사례를 모두 판정해, 첨부한 빈 입력표(`blank.csv`)와 같은 열·같은 행 순서의 CSV 하나만 출력한다."
    assert first in body
    return body.replace(first, "첨부한 판정 자료(`packet_NN.md`)의 사례를 모두 판정해, 맨 끝의 \"이번 대화의 첨부와 출력\" 절대로 CSV를 출력한다.")


def step_chat():
    groups = packet_groups()
    units = {}
    for p in groups:
        rows = list(csv.reader(io.StringIO(open(os.path.join(VERIFY, "verdicts_test", p, "blank.csv"), "rb").read().decode("utf-8-sig"))))
        units[p] = [r[1] for r in rows[1:]]
    # packet 3개씩 묶되, 판정 단위가 SESSION_MAX_UNITS를 넘으면 2개로 줄인다
    names = list(groups)
    sessions, i = [], 0
    while i < len(names):
        take = SESSION_PACKETS
        if sum(len(units[p]) for p in names[i:i + take]) > SESSION_MAX_UNITS:
            take = 2
        sessions.append(names[i:i + take])
        i += take
    base = os.path.join(TEST, "chat")
    os.makedirs(base, exist_ok=True)
    manifest = []
    for k, ps in enumerate(sessions, 1):
        d = os.path.join(base, f"session_{k:02d}")
        os.makedirs(d, exist_ok=True)
        for p in ps:
            shutil.copyfile(os.path.join(VERIFY, f"packet_{p}.md"), os.path.join(d, f"packet_{p.split('_')[1]}.md"))
        lists = []
        for p in ps:
            num = p.split("_")[1]
            lists.append(f"- `packet_{num}` ({len(units[p])}개): " + ", ".join(units[p]))
        text = prompt_body() + "\n\n" + CHAT_OUTPUT.format(
            n=len(ps), names=", ".join(f"packet_{p.split('_')[1]}.md" for p in ps), header=",".join(BLANK_COLS), lists="\n".join(lists))
        head = (f"(이 대화: session_{k:02d} · 첨부 {', '.join(f'packet_{p.split(chr(95))[1]}.md' for p in ps)} · 사례 {sum(len(groups[p]) for p in ps)}개 · "
                f"판정 단위 {sum(len(units[p]) for p in ps)}개)\n\n")
        open(os.path.join(d, "PROMPT.txt"), "w", encoding="utf-8").write(head + text + "\n")
        for j in CHAT_JUDGES:
            rp = os.path.join(d, f"raw_{j}.txt")
            if not os.path.exists(rp):
                open(rp, "w", encoding="utf-8").close()
        for j in CLI_JUDGES:
            rp = os.path.join(d, f"raw_{j}.txt")
            if os.path.exists(rp) and open(rp, encoding="utf-8", errors="replace").read().strip() not in ("", CLI_MARK):
                keep = os.path.join(d, f"raw_{j}_chat.txt")
                if os.path.exists(keep):
                    raise SystemExit(f"{keep}가 이미 있어 {rp}를 옮길 수 없다")
                os.replace(rp, keep)  # 채팅으로 받은 원문은 보관만 한다
            if not os.path.exists(rp) or os.path.getsize(rp) == 0 or os.path.exists(os.path.join(d, f"raw_{j}_chat.txt")):
                open(rp, "w", encoding="utf-8").write(CLI_MARK + "\n")
        for j in EXCLUDED_JUDGES:
            rp = os.path.join(d, f"raw_{j}.txt")
            if os.path.exists(rp) and os.path.getsize(rp) == 0:
                open(rp, "w", encoding="utf-8").write("제외됨\n")
        manifest.append({"session": f"session_{k:02d}", "packets": ps, "cases": sum(len(groups[p]) for p in ps),
                         "units": sum(len(units[p]) for p in ps)})
        json.dump(manifest[-1], open(os.path.join(d, "session.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({"judges": CHAT_JUDGES, "cli_judges": CLI_JUDGES, "excluded": EXCLUDED_JUDGES, "session_packets": SESSION_PACKETS, "session_max_units": SESSION_MAX_UNITS, "sessions": manifest},
              open(os.path.join(base, "sessions.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(base, "README.md"), "w", encoding="utf-8").write(chat_readme(manifest))
    for m in manifest:
        print(m["session"], m["packets"], m["cases"], "cases", m["units"], "units")


CHAT_README = """# 채팅으로 AI 판정 받기 (시험 세트 2차)

<!-- eval/test/build.py chat이 만든 파일. 세션 표는 다시 만들 때 바뀐다. -->

시험 세트 판정 자료(`feasibility/verify/packet_test_NN.md`)를 채팅 한 번(새 대화 하나)에 넣을 분량으로 나눈 폴더다. 채점하는 AI 평가자는 **gem3-8flash, gpt5-6luna, opus5-5medium** 세 개다. 이 중 **채팅으로 받는 평가자는 gem3-8flash, opus5-5medium 두 개**이고, 폴더마다 평가자별로 대화를 한 번씩 연다. **gpt5-6luna는 Codex CLI로 받는다**(아래 판정 경로 표).

**gem3-1pro는 판정자에서 제외했다**: session_01에서 packet에 없는 판정 단위 id 5개(`V059-5`~`V059-9`)를 지어내 출력했다. 채점 전, 도구 결과를 보지 않은 상태에서 정한 결정이다(근거: [eval/test/README.md](../README.md) 3.1절). session_01의 `raw_gem3-1pro.txt` 원문은 그대로 남겼고, session_02~06의 `raw_gem3-1pro.txt`에는 "제외됨"만 적었다. 이 파일은 채우지 않는다.

- 폴더(세션) **{n}개** × 채팅 평가자 {nj} = **대화 {conv}번**
- 한 폴더에 packet 3개(약 60사례)가 기본이고, 판정 단위가 {maxu}개를 넘어 답이 잘릴 것 같은 폴더는 2개로 줄였다(단위당 출력 약 70토큰 가정).

| 폴더 | packet | 사례 | 판정 단위 |
|---|---|---:|---:|
{rows}

## 판정 경로

| 평가자 | 방식 | 모델 | 사고 설정 | 사전 검증 | 판정이 있는 곳 |
|---|---|---|---|---|---|
| gem3-8flash | 채팅(Gemini 앱) | Gemini 3.8 Flash | 확장된 사고 켬 | 자동 검증 없음. 대화 시작 때 화면의 모델 이름·사고 설정 확인(앱은 모델 ID·사고 수준을 기록하지 않음) | `session_NN/raw_gem3-8flash.txt` → 파서 |
| gpt5-6luna | **Codex CLI** 0.159.2(ChatGPT 로그인, 무료 등급), `codex exec`, packet 하나당 새 세션 | `gpt-5.6-luna` | `reasoning_effort=high` | `--calibrate`(packet3.md 20건): 확정 판정 18/20, 3차 연구자 결정 4/4, 추론 토큰 6,732, 형식 오류 없음, 도구 호출 0. 같은 설정의 사전 테스트 세션 기록에서 `model: gpt-5.6-luna`, `effort: high` 확인 | `feasibility/verify/verdicts_test/raw/gpt5-6luna/` → `test_NN/gpt5-6luna.csv` |
| opus5-5medium | 채팅(claude.ai, 프로젝트 밖 새 대화) | Claude Opus 5.5 | 사고 수준 medium | 자동 검증 없음. 화면 확인(위와 같음) | `session_NN/raw_opus5-5medium.txt` → 파서 |

채팅 평가자는 1~3차 채팅 판정과 같은 설정이다. gpt5-6luna의 근거와 "실제 모델 이름을 응답에서 확인할 수 없음" 경고의 원인은 [eval/test/README.md](../README.md) 3.3절에 있다.

**gpt5-6luna 원문 파일**: 폴더의 `raw_gpt5-6luna.txt`에는 "Codex CLI로 받음" 한 줄만 있다. 채우지 않는다. CLI로 바꾸기 전에 채팅으로 받은 원문은 `raw_gpt5-6luna_chat.txt`(session_01)로 옮겨 보관했고, 파서와 채점은 이 파일을 읽지 않는다.

**Claude(opus5-5medium)는 이 프로젝트의 맥락이 없는 상태에서 판정한다.** claude.ai의 **새 대화**를 프로젝트(Projects) 밖에서 연다. 이 연구와 관련된 프로젝트 지식, 이전 대화, 메모리가 대화에 들어가지 않게 한다(메모리 기능이 켜져 있으면 끄거나, 기억을 쓰지 않는 대화로 연다). 분석기를 만든 에이전트(Claude Code)와 같은 계열 모델이지만, 판정 대화에는 개발 과정의 어떤 내용도 넣지 않는다. 다른 평가자도 이 연구와 관련된 이전 대화가 없는 새 대화에서 판정한다. 앱은 모델 ID와 사고 수준을 기록하지 않으므로, 대화를 시작할 때 화면의 모델 이름과 사고 설정을 확인한다. 설정이 다르게 된 대화가 있으면 그 폴더의 `raw_<평가자>.txt` 맨 위에 한 줄로 적어 둔다(파서는 판정 행만 읽으므로 설명 줄이 있어도 된다).

## 순서 (폴더마다, 평가자마다)

1. **새 대화를 연다.** 이전 폴더의 대화를 이어 쓰지 않는다(이전 판정이 다음 판정에 섞이지 않게).
2. 모델 설정을 확인한다(위 표).
3. 폴더의 **`packet_NN.md` 파일을 모두 첨부**한다.
4. **`PROMPT.txt` 내용 전체를 복사해 붙여 넣고** 보낸다. 첫 줄에 이 대화에 넣을 packet 번호와 판정 단위 수가 있다.
5. 답이 오면 **답 원문 전체를 그 평가자의 `raw_<평가자>.txt`에 그대로 붙여 넣는다**(위 표의 원문 파일). 고치거나 줄이지 않는다.
6. **답이 끊기면** 같은 대화에서 `이어서`라고 보내고, 새 답을 같은 raw 파일의 **맨 아래에 이어 붙인다.** 끊긴 줄이 두 번 나와도 파서가 완전한 줄을 쓴다.
7. 폴더 하나를 마칠 때마다 파서를 돌려 빠진 판정 단위가 없는지 본다:

```bash
python3 scripts/parse_ai_logs.py --chat --session session_01
```

결과는 화면과 `session_NN/parse_report.md`에 나온다. 모든 판정 단위가 있고 값이 맞는 packet만 `feasibility/verify/verdicts_test/test_NN/<평가자>.csv`로 저장된다(채점 스크립트가 읽는 위치).

8. **형식 오류가 있으면**(빠진 단위, 지어낸 id, 잘못된 값, 칸 밀림) 같은 대화에서 고쳐 받지 않는다. 판정자 오류 처리 규칙([eval/test/README.md](../README.md) 3.2절, 채점 전에 정함)을 따른다. 파서가 packet마다 상태를 표시하고, 규칙에 해당하는 packet을 `judge_errors.md`에 모은다.
   - **다시 받기 대기(규칙 1)**: 그 packet만 **새 대화**에서 한 번 다시 받는다. 같은 `PROMPT.txt`를 붙이되 첨부는 그 `packet_NN.md` 하나만 한다. 답 원문을 같은 폴더의 `retry_<평가자>_packet_NN.txt`(예: `retry_gem3-8flash_packet_02.txt`)에 넣는다. 처음 답 `raw_<평가자>.txt`는 고치지 않는다.
   - **쓰지 않음(규칙 2)**: 다시 받은 답에도 오류가 있거나, 같은 평가자가 두 개 이상의 폴더에서 오류를 냈다. 더 받지 않는다. 그 packet의 판정 단위는 연구자 확인으로 간다.
   - 답이 끊겨 `이어서`로 받는 것(6번)은 형식 오류가 아니다. 파서는 이어 붙인 원문 전체를 검사한다.

## 파일

| 파일 | 내용 |
|---|---|
| `session_NN/packet_NN.md` | 첨부할 판정 자료(`feasibility/verify/packet_test_NN.md` 사본) |
| `session_NN/PROMPT.txt` | 붙여 넣을 프롬프트: `ai_prompt_v1_1.md`의 프롬프트 + 이 대화의 출력 지시(packet마다 `### packet_NN` 줄 다음 CSV 코드 블록 하나, packet 번호 순서, 끊기면 끊긴 줄부터 이어서) + packet별 판정 단위 목록 |
| `session_NN/raw_<평가자>.txt` (채팅 평가자 2개) | 답 원문을 붙여 넣는 빈 파일. UTF-8이나 CP949(Windows 메모장 기본)로 저장해도 된다 |
| `session_NN/raw_gpt5-6luna.txt` | "Codex CLI로 받음" 한 줄(CLI로 받는 평가자) |
| `session_01/raw_gpt5-6luna_chat.txt` | CLI로 바꾸기 전에 채팅으로 받은 gpt5-6luna 원문. 보관만 하고 채점에 쓰지 않는다 |
| `session_NN/raw_<평가자>_orig.txt` | 폴더 전체를 새 대화에서 다시 받았을 때 보관한 처음 답(session_04의 gem3-8flash). 파서는 이것을 처음 답, `raw_<평가자>.txt`를 재요청본으로 본다(README 3.2.1절) |
| `session_NN/raw_gem3-1pro.txt` | 제외한 평가자. session_01은 원문, 나머지는 "제외됨" |
| `session_NN/session.json` | 이 폴더의 packet 목록(파서가 읽음) |
| `session_NN/parse_report.md` | 파서 결과(파서를 돌리면 생김) |
| `session_NN/retry_<평가자>_packet_NN.txt` | 규칙 1로 새 대화에서 다시 받은 packet 하나의 답 원문(필요할 때만 만듦) |
| `judge_errors.md` | 판정자 오류 처리 규칙에 해당하는 packet 목록(파서를 돌리면 생김) |
| `sessions.json` | 폴더 구성 전체 |

다 받은 뒤의 채점 절차는 [eval/test/README.md](../README.md) 3절(갈린 판정 → 연구자 판정 → 채점)을 따른다. gpt5-6luna는 `python3 scripts/run_ai_judges.py --judges gpt5-6luna`로 받는다(README 9절). 파서(`--chat`)는 CLI 평가자의 호출 기록(`calls.jsonl`)도 읽어 판정자 오류 처리 규칙을 똑같이 적용하고, 결과를 `judge_errors.md`에 함께 적는다.
"""


def chat_readme(manifest):
    rows = "\n".join(f"| `{m['session']}` | {', '.join('packet_' + p.split('_')[1] for p in m['packets'])} | {m['cases']} | {m['units']} |" for m in manifest)
    tot = f"| **합계** | {sum(len(m['packets']) for m in manifest)}개 | {sum(m['cases'] for m in manifest)} | {sum(m['units'] for m in manifest)} |"
    return CHAT_README.format(n=len(manifest), nj=len(CHAT_JUDGES), conv=len(manifest) * len(CHAT_JUDGES), maxu=SESSION_MAX_UNITS, rows=rows + "\n" + tot)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["tool", "pop", "sample", "ctx", "packets", "chat", "all", "verify-tool"])
    ap.add_argument("--force", action="store_true", help="sample: 이미 있는 표본 B를 다시 뽑는다")
    a = ap.parse_args()
    steps = ["pop", "sample", "ctx", "packets", "chat"] if a.step == "all" else [a.step]
    for s in steps:
        {"tool": step_tool, "pop": step_pop, "sample": lambda: step_sample(a.force), "ctx": step_ctx, "packets": step_packets,
         "chat": step_chat, "verify-tool": step_verify_tool}[s]()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""동적 실행 검증(eval/dyn/PROTOCOL.md v1.4)의 판정.

scripts/run_dyn.sh가 단위마다 N=1,5,20으로 테스트를 돌려 남긴
  eval/dyn/runs/<run>/<unit_id>/out_N<n>.jsonl   (dyninst 쿼리 기록)
  eval/dyn/runs/<run>/<unit_id>/covwin_N<n>/     (창 시작·끝의 원시 커버리지 카운터, v1.3)
  eval/dyn/runs/<run>/<unit_id>/covmap_N<n>.txt  (go tool covdata debugdump: 카운터 → 블록 위치)
  eval/dyn/runs/<run>/<unit_id>/cover_N<n>.out   (테스트 전체 커버리지, 로그용)
을 읽어 PROTOCOL 2.4~3.3절(창, 귀속, 템플릿, 비례, 동적 결과, 대표 쿼리)과 5절(최종 정답)을 적용한다.
창 밖(in_window=false) 쿼리는 세지 않고, 반환 창 단위의 창 밖 귀속 쿼리는 5.1절 민감도 분석용으로만 따로 낸다.
구조 판정(기준3, 읽기-수정-쓰기, 기준4)은 eval/dyn/structural.csv에서만 읽는다(5.2절).
--structural <파일> --tag <이름>은 다른 구조 판정 파일로 같은 기록을 다시 판정한다(5.1절 대안 라벨: 5.3절 정정 전 구조로 다시 판정).
이때 결과는 analysis_<이름>.json, report_<이름>.txt, results_<이름>.csv, logs_<이름>/로 따로 쓰고 기본 결과와 단위 로그는 건드리지 않는다.
표본 확대 A·B도 이 옵션으로 판정한다(scripts/run_dyn.sh --set A|B).

  python3 scripts/dyn_analyze.py unit --run r1 V009-1     # 단위 판정 → runs/r1/V009-1/analysis.json, report.txt
  python3 scripts/dyn_analyze.py merge --runs r1 r2       # results.csv, logs/<unit_id>.txt (기준3 X 단위 포함, 안내_순서)
  python3 scripts/dyn_analyze.py unit --run r1 --structural eval/dyn/structural_pre_v1.3.csv --tag pre_v1.3 V172-13
  python3 scripts/dyn_analyze.py merge --runs r1 r2 --structural eval/dyn/structural_pre_v1.3.csv --tag pre_v1.3  # results_pre_v1.3.csv
"""
import argparse
import csv
import json
import os
import re
import struct
import sys
from collections import OrderedDict, defaultdict
from datetime import datetime

# DYN_ROOT: 저장소 루트를 바꾼다(scripts/test_dyn_analyze.py가 저장소 밖 가짜 기록으로 시험할 때).
ROOT = os.environ.get("DYN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DYN = os.path.join(ROOT, "eval", "dyn")
NS = (1, 5, 20)
STRUCTURAL = os.path.join(DYN, "structural.csv")  # --structural로 바꾼다(기본: 5.2절의 고정 파일)
SUFFIX = ""  # --tag <이름>이면 "_<이름>": 다른 구조 판정으로 낸 결과 파일 이름

# ---------------------------------------------------------------- 입력


def load_structural():
    with open(STRUCTURAL, encoding="utf-8") as f:
        return {r["unit_id"]: r for r in csv.DictReader(f)}


def load_unit_conf(uid):
    with open(os.path.join(DYN, "tests", uid, "unit.json"), encoding="utf-8") as f:
        return json.load(f)


def load_lock():
    out = {}
    with open(os.path.join(ROOT, "repos.lock"), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out[r["name"]] = r
    return out


def read_jsonl(path):
    meta, qs = {}, []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            if "meta" in o:
                meta = o["meta"]
            else:
                qs.append(o)
    return meta, qs


# ---------------------------------------------------------------- SQL 분류(2.4절)

RE_COMMENT = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)
READ_KW = {"SELECT"}
WRITE_KW = {"INSERT", "UPDATE", "DELETE", "REPLACE", "UPSERT", "MERGE"}
CONTROL_KW = {"BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE", "PRAGMA", "SET", "SHOW",
              "CREATE", "DROP", "ALTER", "TRUNCATE", "START", "END", "VACUUM", "ANALYZE", "GRANT"}


def classify(sql):
    s = RE_COMMENT.sub(" ", sql).strip().lstrip("(").strip()
    kw = s.split(None, 1)[0].upper() if s else ""
    if kw in READ_KW:
        return "read"
    if kw == "WITH":
        # CTE: 본문 어디에든 쓰기 키워드가 있으면 쓰기로 본다(로그에 표시).
        if re.search(r"\b(INSERT|UPDATE|DELETE)\b", s, re.I):
            return "write"
        return "read"
    if kw in WRITE_KW:
        return "write"
    if kw in CONTROL_KW:
        return "control"
    return "control"


RE_STR = re.compile(r"'(?:[^']|'')*'")
RE_NUM = re.compile(r"(?<![\w$.?])\d+(?:\.\d+)?(?![\w])")


def template(sql):
    """공백 정규화 + SQL 안 리터럴을 ?로. 바꾼 리터럴을 함께 돌려준다."""
    s = RE_COMMENT.sub(" ", sql)
    lits = []

    def keep(m):
        lits.append(m.group(0))
        return "?"

    s = RE_STR.sub(keep, s)
    s = RE_NUM.sub(keep, s)
    s = " ".join(s.split())
    return s, lits


def arg_signature(q, start_ns):
    """바인딩 인자 + SQL 리터럴. 현재 시각에서 온 값(time.Time, 기록 시작 ±1시간)은 뺀다."""
    _, lits = template(q["sql"])
    sig, dropped = [], []
    for a in q.get("args") or []:
        if a["type"] == "time.Time":
            try:
                t = datetime.fromisoformat(a["value"].replace("Z", "+00:00"))
                if abs(t.timestamp() * 1e9 - start_ns) < 3600e9:
                    dropped.append(a)
                    continue
            except ValueError:
                pass
        sig.append(a["type"] + ":" + a["value"])
    return tuple(sig + ["lit:" + x for x in lits]), dropped


# ---------------------------------------------------------------- 귀속(2.5절)

RE_TYPEPARAM = re.compile(r"\[[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\]")
RE_FUNCN = re.compile(r"\.func\d+(?:\.\d+)*$")
RE_GOWRAP = re.compile(r"\.gowrap\d+$")


def norm_func(name):
    n = name.strip()
    if n.endswith("-fm"):
        n = n[:-3]
    prev = None
    while prev != n:
        prev, n = n, RE_TYPEPARAM.sub("", n)
    n = RE_FUNCN.sub(".func*", n)
    return n


def is_wrapper(fr):
    return fr["file"] == "<autogenerated>" or RE_GOWRAP.search(fr["func"]) is not None or fr["func"] == "runtime.goexit"


def callee_patterns(s):
    s = s.strip()
    if s.startswith("서버:"):
        s = s[len("서버:"):].strip()
    return [norm_func(p) for p in s.split("|") if p.strip()]


def func_matches(name, pats):
    if pats == ["*"]:
        return True
    return norm_func(name) in pats


def start_function(g):
    for fr in reversed(g["frames"]):
        if not is_wrapper(fr):
            return fr
    return None


_SPAN = r"\d+(?:-\d+)?"
_RE_FILE_REF = re.compile(r"([\w./-]+\.go):(%s(?:\s*[·,→]\s*%s)*)" % (_SPAN, _SPAN))
_RE_BARE_REF = re.compile(r"\((%s)\)" % _SPAN)


def _spans(text):
    out = []
    for part in re.findall(_SPAN, text):
        x, y = (part.split("-") + [part])[:2] if "-" in part else (part, part)
        out.append((int(x), int(y)))
    return out


def rmw_locations(st):
    """읽기-수정-쓰기로 볼 위치 [(파일, 시작줄, 끝줄)] (v1.3, D15).

    - 사전_대표_쿼리_위치("file:line" 또는 "file:a-b").
    - 읽기수정쓰기_근거 열의 "파일.go:줄" 표기. 줄 뒤에 ·, 쉼표, →로 이어지는 줄·범위는 같은 파일이다
      (예: "object/user.go:850·959", "object/user.go:850, 959", "repo_entities.go:2803-2833 → 2855").
    - 근거 열에 파일 표기가 하나도 없으면 괄호 안의 줄·범위("(543-546)")를 사전_대표_쿼리_위치의 파일로 본다.
    짧은 파일 이름(예: "sys_api.go")은 사전 위치 파일의 끝과 같으면 그 경로로 바꾸고, 아니면 경로 끝이 같은
    작업 사본 파일과 맞춘다(Site.in_work)."""
    locs = []
    pre = st["사전_대표_쿼리_위치"].strip()
    pre_file = None
    if pre and pre != "-":
        pre_file, lr = pre.rsplit(":", 1)
        locs += [(pre_file, x, y) for x, y in _spans(lr)]
    text = st.get("읽기수정쓰기_근거", "")
    refs = _RE_FILE_REF.findall(text)
    for f, spans in refs:
        if pre_file and pre_file != f and pre_file.endswith("/" + f):
            f = pre_file  # 짧은 이름이 사전 위치 파일을 가리키면 그 경로로(같은 이름의 다른 파일과 섞이지 않게)
        locs += [(f, x, y) for x, y in _spans(spans)]
    if not refs and pre_file:
        for sp in _RE_BARE_REF.findall(text):
            locs += [(pre_file, x, y) for x, y in _spans(sp)]
    return list(dict.fromkeys(locs))


class Site:
    def __init__(self, st, conf):
        f, line = st["호출_위치"].rsplit(":", 1)
        self.rel_file = f
        a, b = st["호출_줄_범위"].split("-")
        self.lo, self.hi = int(a), int(b)
        self.slug = conf["slug"]
        raw = st["호출_대상_함수"].strip()
        self.handler = raw.startswith("서버:")
        self.pats = callee_patterns(raw)
        # 읽기-수정-쓰기 판별 위치(3.4절, 5.2절): 사전 대표 쿼리 위치와 읽기수정쓰기_근거 열의 위치(v1.3, D15)
        self.rmw_locs = rmw_locations(st) if st["읽기수정쓰기"] == "O" else []

    def in_work(self, path, rel):
        return ("/eval/dyn/work/" + self.slug + "/") in path and path.endswith("/" + rel)

    def at_site(self, fr):
        return self.in_work(fr["file"], self.rel_file) and self.lo <= fr["line"] <= self.hi

    def rel(self, path):
        mark = "/eval/dyn/work/" + self.slug + "/"
        return path.split(mark, 1)[1] if mark in path else None

    def path_locs(self, stacks, k, upto):
        """D7: 호출 지점(또는 핸들러 프레임) 프레임부터 가장 안쪽까지의 작업 사본 프레임 (파일, 줄) 목록.
        k번째 고루틴 블록은 frames[0..upto], 그보다 안쪽 블록(0..k-1)은 전체를 본다."""
        out = []
        for kk in range(k + 1):
            frames = stacks[kk]["frames"]
            sel = frames[:upto + 1] if kk == k else frames
            for fr in sel:
                r = self.rel(fr["file"])
                if r and not r.endswith("_dyn_test.go"):
                    out.append((r, fr["line"]))
        return out

    def attribute(self, q):
        """귀속되면 (방식, 설명, 귀속 경로 프레임 목록), 아니면 None."""
        stacks = q["stacks"]
        if self.handler:
            for k, g in enumerate(stacks):
                for i, fr in enumerate(g["frames"]):
                    if func_matches(fr["func"], self.pats):
                        return ("핸들러", fr["func"], self.path_locs(stacks, k, i))
            return None
        for k, g in enumerate(stacks):
            frames = g["frames"]
            # 1) 이 고루틴 안에서 호출 위치 프레임과 바로 아래 프레임
            for i, fr in enumerate(frames):
                if not self.at_site(fr):
                    continue
                j = i - 1
                while j >= 0 and is_wrapper(frames[j]):
                    j -= 1
                if j >= 0:
                    if func_matches(frames[j]["func"], self.pats):
                        return ("스택" if k == 0 else "고루틴", "%s:%d → %s" % (os.path.basename(fr["file"]), fr["line"], frames[j]["func"]),
                                self.path_locs(stacks, k, i))
                    continue
                # 조상 블록의 맨 위 프레임(go 문 위치): 아래 프레임은 자식 고루틴의 시작 함수
                if k >= 1:
                    sf = start_function(stacks[k - 1])
                    if sf and func_matches(sf["func"], self.pats):
                        return ("고루틴", "go %s:%d → %s" % (os.path.basename(fr["file"]), fr["line"], sf["func"]),
                                self.path_locs(stacks, k, i))
            # 2) go 문 자체가 판정 대상 호출: 생성 위치가 줄 범위 안, 시작 함수가 호출 대상
            cb = g.get("created_by")
            if cb and cb.get("file") and self.in_work(cb["file"], self.rel_site()) and self.lo <= cb["line"] <= self.hi:
                sf = start_function(g)
                if sf and func_matches(sf["func"], self.pats):
                    return ("고루틴", "created by %s:%d → %s" % (os.path.basename(cb["file"]), cb["line"], sf["func"]),
                            self.path_locs(stacks, k, len(frames) - 1))
        return None

    def rel_site(self):
        return self.rel_file

    def has_callee_frame(self, q):
        """D8 (a): 스택 어딘가에 호출_대상_함수와 맞는 프레임이 있는가.
        `*` 단위는 특정 함수로 가를 수 없어, 작업 사본(대상 저장소 코드, 테스트 파일 제외) 프레임이 하나라도 있는지로 본다(D8 보완)."""
        if self.pats == ["*"]:
            return any((r := self.rel(fr["file"])) and not r.endswith("_dyn_test.go")
                       for g in q["stacks"] for fr in g["frames"])
        return any(func_matches(fr["func"], self.pats) and not is_wrapper(fr)
                   for g in q["stacks"] for fr in g["frames"])

    def is_rmw(self, q):
        for g in q["stacks"]:
            for fr in g["frames"]:
                for lf, x, y in self.rmw_locs:
                    if self.in_work(fr["file"], lf) and x <= fr["line"] <= y:
                        return True
        return False


def query_location(q, slug):
    """쿼리를 낸 작업 사본 안 가장 안쪽 프레임(파일:줄)."""
    for fr in q["stacks"][0]["frames"]:
        p = fr["file"]
        mark = "/eval/dyn/work/" + slug + "/"
        if mark in p and not p.endswith("_dyn_test.go"):
            return p.split(mark, 1)[1] + ":" + str(fr["line"])
    return "?"


# ---------------------------------------------------------------- 커버리지(2.6절)


def parse_cover(path):
    blocks = defaultdict(int)
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("mode:"):
                continue
            m = re.match(r"^(.*):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)$", line.strip())
            if not m:
                continue
            fn, sl, sc, el, ec, _, cnt = m.groups()
            blocks[(fn, int(sl), int(sc), int(el), int(ec))] += int(cnt)
    return blocks


def parse_covmap(text):
    """`go tool covdata debugdump` 출력 → [패키지][함수] = [(파일, 시작줄, 시작열, 끝줄, 끝열), ...].

    패키지는 메타 목록 순서(원시 카운터의 패키지 id = 순서+1, runtime rtcov.AddMeta), 함수는 함수 id 순서다.
    debugdump 형식은 Go 판마다 바뀔 수 있다(출력 머리의 경고). go1.27.1에서 확인했다(분석기 시험 10)."""
    pkgs, cur_fn, src = [], None, None
    for line in text.splitlines():
        if line.startswith("Package path:"):
            pkgs.append([])
        elif line.startswith("Func:"):
            cur_fn = []
            pkgs[-1].append(cur_fn)
        elif line.startswith("Srcfile:"):
            src = line.split(":", 1)[1].strip()
        else:
            m = re.match(r"^(\d+): L(\d+):C(\d+) -- L(\d+):C(\d+) ", line)
            if m and cur_fn is not None:
                if int(m.group(1)) != len(cur_fn):
                    raise ValueError("covmap: unit index out of order: %r" % line)
                cur_fn.append((src, int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))))
    return pkgs


def decode_raw_counters(data):
    """dyninst covwin.go가 뜬 카운터 영역 → {(패키지 id, 함수 id): (카운터, ...)}."""
    a = struct.unpack("<%dI" % (len(data) // 4), data[:len(data) // 4 * 4])
    out, i = {}, 0
    while i < len(a):
        if a[i] == 0:
            i += 1
            continue
        n = a[i]
        out[(a[i + 1], a[i + 2])] = a[i + 3:i + 3 + n]
        i += 3 + n
    return out


def window_blocks(covmap, begin, end):
    """창 안 실행 수(2.6절, v1.3): 블록마다 end - begin. parse_cover와 같은 키를 쓴다."""
    blocks = defaultdict(int)
    for pi, funcs in enumerate(covmap):
        for fi, units in enumerate(funcs):
            e = end.get((pi + 1, fi), ())
            b = begin.get((pi + 1, fi), ())
            for k, u in enumerate(units):
                d = (e[k] if k < len(e) else 0) - (b[k] if k < len(b) else 0)
                if d < 0:
                    raise ValueError("covwin: counter decreased at %s" % (u,))
                blocks[u] += d
    return blocks


def load_window_cover(rdir, n):
    """창 안 커버리지 블록 또는 (None, 이유)."""
    mp = os.path.join(rdir, "covmap_N%d.txt" % n)
    cw = os.path.join(rdir, "covwin_N%d" % n)
    for p in (mp, os.path.join(cw, "begin.raw"), os.path.join(cw, "end.raw")):
        if not os.path.exists(p):
            return None, "%s 없음" % os.path.relpath(p, rdir)
    covmap = parse_covmap(open(mp, encoding="utf-8").read())
    begin = decode_raw_counters(open(os.path.join(cw, "begin.raw"), "rb").read())
    end = decode_raw_counters(open(os.path.join(cw, "end.raw"), "rb").read())
    return window_blocks(covmap, begin, end), ""


def write_window_profile(path, blocks):
    """창 안 커버리지를 커버리지 프로파일 형식(0이 아닌 블록만)으로 남긴다. 커밋하는 증거 파일이다."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("mode: window(end-begin)\n")
        for (fn, sl, sc, el, ec), c in sorted(blocks.items()):
            if c:
                f.write("%s:%d.%d,%d.%d %d\n" % (fn, sl, sc, el, ec, c))


def import_file(conf, rel):
    """저장소 기준 경로 → 커버리지 프로파일의 파일 이름(모듈 경로/…)."""
    md = conf["module_dir"].strip("./")
    r = rel
    if md and r.startswith(md + "/"):
        r = r[len(md) + 1:]
    return conf["module_path"] + "/" + r


def loop_body_count(blocks, conf, loop_loc):
    rel, line = loop_loc.rsplit(":", 1)
    line = int(line)
    src = os.path.join(DYN, "work", conf["slug"], rel)
    with open(src, encoding="utf-8") as f:
        text = f.read().split("\n")[line - 1]
    brace = text.rfind("{") + 1  # 1부터 세는 열
    fn = import_file(conf, rel)
    cands = [k for k in blocks if k[0] == fn and (k[1], k[2]) > (line, brace)]
    if not cands:
        return None, None
    k = min(cands, key=lambda k: (k[1], k[2]))
    return blocks[k], k


def call_count(blocks, conf, call_loc):
    rel, line = call_loc.rsplit(":", 1)
    line = int(line)
    src = os.path.join(DYN, "work", conf["slug"], rel)
    with open(src, encoding="utf-8") as f:
        text = f.read().split("\n")[line - 1]
    col = len(text) - len(text.lstrip()) + 1
    fn = import_file(conf, rel)
    cands = [k for k in blocks if k[0] == fn and (k[1], k[2]) <= (line, col) <= (k[3], k[4])]
    if not cands:
        return None, None
    k = min(cands, key=lambda k: ((k[3] - k[1]) * 10000 + (k[4] - k[2])))
    return blocks[k], k


# ---------------------------------------------------------------- 판정(3절, 5절)


def classify_template(qs):
    q1, q5, q20 = (qs.get(n, 0) for n in NS)
    if q20 >= 20 and q20 - q1 >= 19 and q5 - q1 >= 4:
        return "비례"
    if q1 == q5 == q20:
        return "일정"
    return "부분 증가"


def classify_args(d1, d20):
    # PROTOCOL 3.2절(v1.4, D28): 인자 변화 = d(20) ≥ 20 그리고 d(20) − d(1) ≥ 19(쿼리 수 조건 q(20) − q(1) ≥ 19와 같은 방식).
    # 인자 동일(d(20) = d(1))이면 d(20) − d(1) = 0이라 두 조건이 함께 성립할 수 없다(v1.3까지는 d(1) ≥ 20이면 함께 성립했다).
    if d20 >= 20 and d20 - d1 >= 19:
        return "변화"
    if d20 == d1:
        return "동일"
    return "부분"


def analyze_unit(uid, run):
    st = load_structural()[uid]
    conf = load_unit_conf(uid)
    lock = load_lock()[st["저장소"]]
    rdir = os.path.join(DYN, "runs", run, uid)
    site = Site(st, conf)
    res = OrderedDict(unit_id=uid, 저장소=st["저장소"], 커밋=lock["commit"], 방식=conf.get("method", ""))
    log = []

    status_path = os.path.join(rdir, "status.json")
    status = json.load(open(status_path)) if os.path.exists(status_path) else {}
    if status.get("unresolved"):
        res.update(동적_결과="확인 불가", 확인불가_원인=status["unresolved"], 최종_정답="미확정", 메모=status.get("note", ""))
        return res, ["확인 불가: %s %s" % (status["unresolved"], status.get("note", ""))]

    per_n = {}
    for n in NS:
        out = os.path.join(rdir, "out_N%d.jsonl" % n)
        cov = os.path.join(rdir, "cover_N%d.out" % n)
        if not (os.path.exists(out) and os.path.exists(cov)):
            res.update(동적_결과="확인 불가", 확인불가_원인="UNREACHED", 최종_정답="미확정", 메모="N=%d 실행 결과 없음(테스트 실패, test_N%d.log)" % (n, n))
            return res, ["N=%d 결과 파일 없음" % n]
        meta, qs = read_jsonl(out)
        # 2.6절(v1.3, D14): I(N), C(N)은 기록 창 안(Begin~End)의 실행 수다. 테스트 전체 수는 로그에만 남긴다.
        blocks_all = parse_cover(cov)
        blocks, why = load_window_cover(rdir, n)
        if blocks is None:
            why = meta.get("covwin_error") or why
            res.update(동적_결과="확인 불가", 확인불가_원인="UNREACHED", 최종_정답="미확정",
                       메모="N=%d 창 안 커버리지 기록 없음(%s)" % (n, why))
            return res, ["N=%d 창 안 커버리지 없음: %s" % (n, why)]
        write_window_profile(os.path.join(rdir, "coverwin_N%d.txt" % n), blocks)
        I, ik = loop_body_count(blocks, conf, st["반복문_위치"])
        C, ck = call_count(blocks, conf, st["호출_위치"])
        I_all, _ = loop_body_count(blocks_all, conf, st["반복문_위치"])
        C_all, _ = call_count(blocks_all, conf, st["호출_위치"])
        per_n[n] = dict(meta=meta, qs=qs, I=I, C=C, ik=ik, ck=ck, I_all=I_all, C_all=C_all)

    # 귀속, 분류, 템플릿. 창 밖(in_window=false) 쿼리는 세지 않고 따로 모은다(2.4절, v1.1).
    attrib_modes = set()
    tstats = OrderedDict()   # 창 안: tpl -> {kind, rmw, q:{n:count}, sig:{n:set}, sample, loc, first}
    tstats_all = OrderedDict()  # 창 밖 귀속 쿼리까지 포함(5.1절 민감도 분석)
    out_attrib = {n: 0 for n in NS}
    unlinked = {n: 0 for n in NS}  # 2.5절 "귀속 불가": 고루틴 사슬이 테스트 시작 고루틴까지 이어지지 않는 창 안 쿼리
    window = conf.get("window", "")
    for n in NS:
        d = per_n[n]
        start_ns = d["meta"].get("record_start_unix_ns", 0)
        log.append("")
        log.append("=== N=%d: I=%s C=%s 기록 쿼리 %d건 (창: %s)" % (n, d["I"], d["C"], len(d["qs"]), d["meta"].get("window_end", "")))
        log.append("    테스트 전체(창 밖 포함, 판정에 쓰지 않음): I=%s C=%s, Begin 전 래퍼 통과 문장 %s건" % (
            d["I_all"], d["C_all"], d["meta"].get("queries_before_begin", "?")))
        if d["meta"].get("window") and d["meta"].get("window") != window:
            log.append("    경고: 테스트가 닫은 창(%s)과 unit.json window(%s)가 다르다" % (d["meta"].get("window"), window))
        log.append("    반복문 몸체 블록 %s, 호출 블록 %s" % (d["ik"], d["ck"]))
        for q in d["qs"]:
            kind = classify(q["sql"])
            a = site.attribute(q)
            inw = q.get("in_window", True)
            tpl, _ = template(q["sql"])
            sig, dropped = arg_signature(q, start_ns)
            loc = query_location(q, conf["slug"])
            if a:
                tag = "귀속(%s: %s)" % (a[0], a[1])
            elif not linked(q):
                tag = "귀속 불가(고루틴 사슬 끊김, 호출 대상 프레임 있음)" if site.has_callee_frame(q) else "귀속 무관 백그라운드(고루틴 사슬 끊김)"
            else:
                tag = "-"
            log.append("  #%d [%s]%s %s | %s | args=%s%s | %s" % (
                q["seq"], kind, "" if inw else " [창 밖]", " ".join(q["sql"].split())[:160], loc,
                [x["value"] for x in (q.get("args") or [])][:8],
                (" 뺀 인자=%s" % [x["value"] for x in dropped]) if dropped else "", tag))
            if not a and kind != "control" and inw and not linked(q) and site.has_callee_frame(q):
                unlinked[n] += 1  # D8: (a) 호출 대상 프레임이 있고 (b) 생성 사슬만 끊긴 창 안 쿼리
            if not a or kind == "control":
                continue
            rmw = kind == "read" and site.is_rmw(q)
            targets = [tstats_all] + ([tstats] if inw else [])
            if inw:
                attrib_modes.add(a[0])
            else:
                out_attrib[n] += 1
            for ts in targets:
                t = ts.setdefault(tpl, dict(kind=kind, rmw=False, q=defaultdict(int), sig=defaultdict(set),
                                            sample=q["sql"], loc=loc, first=(n, q["seq"]), path=set()))
                t["path"].update(a[2])
                t["rmw"] = t["rmw"] or rmw
                t["q"][n] += 1
                t["sig"][n].add(sig)

    I = {n: per_n[n]["I"] for n in NS}
    C = {n: per_n[n]["C"] for n in NS}
    reads = {n: sum(t["q"][n] for t in tstats.values() if t["kind"] == "read") for n in NS}
    writes = {n: sum(t["q"][n] for t in tstats.values() if t["kind"] == "write") for n in NS}
    res.update(귀속="/".join(sorted(attrib_modes)) or "-")
    for n in NS:
        res["I_%d" % n] = I[n]
    for n in NS:
        res["C_%d" % n] = C[n]
    res["_whole_test"] = {"I": [per_n[n]["I_all"] for n in NS], "C": [per_n[n]["C_all"] for n in NS],
                          "queries_before_begin": [per_n[n]["meta"].get("queries_before_begin") for n in NS]}
    for n in NS:
        res["읽기_%d" % n] = reads[n]
    for n in NS:
        res["쓰기_%d" % n] = writes[n]

    for ts in (tstats, tstats_all):
        for t in ts.values():
            t["class"] = classify_template(t["q"])
            t["args"] = classify_args(len(t["sig"][1]), len(t["sig"][20])) if t["class"] == "비례" else "-"
    log.append("")
    log.append("=== 템플릿별(판정 대상 호출로 생긴 쿼리, 창 안)")
    for tpl, t in tstats.items():
        log.append("  [%s%s] q=%s d1=%d d20=%d → %s, 인자 %s | %s | %s" % (
            t["kind"], ",읽기-수정-쓰기" if t["rmw"] else "", [t["q"][n] for n in NS],
            len(t["sig"][1]), len(t["sig"][20]), t["class"], t["args"], t["loc"], tpl[:200]))
    log.append("창 밖 귀속 쿼리: %s (N=1,5,20)" % [out_attrib[n] for n in NS])

    # P1, P2
    def p1():
        if any(I[n] is None for n in NS):
            return False, None
        if all(I[n] == n for n in NS):
            return True, 1
        k = I[1]
        if k and k >= 1 and all(I[n] == k * n for n in NS):
            return True, k
        return False, None

    ok1, k = p1()
    ok2 = all((C[n] or 0) >= 1 for n in NS)
    log.append("")
    log.append("P1(I(N)=N 또는 k·N): %s%s, P2(C(N)≥1): %s" % (ok1, " k=%d" % k if k and k != 1 else "", ok2))

    dyn, cause, cands = categorize(tstats, ok1 and ok2)
    if any(unlinked.values()) and dyn != "확인 불가":
        # 2.5절: 귀속할 수 없는 쿼리 때문에 판정 대상 호출로 생긴 쿼리를 셀 수 없다.
        log.append("귀속 불가 쿼리(창 안): %s (N=1,5,20) → 확인 불가(ATTRIB)" % [unlinked[n] for n in NS])
        dyn, cause, cands = "확인 불가", "ATTRIB", []
    pre = st["사전_대표_쿼리_위치"]
    rep, rep_note = choose_rep(cands, pre)
    if rep_note:
        log.append(rep_note)

    # 5.1절 민감도: 반환 창 단위의 창 밖 귀속 쿼리를 넣으면 범주가 바뀌는가
    sens = ""
    if window == "return" and any(out_attrib.values()):
        dyn_all, _, _ = categorize(tstats_all, ok1 and ok2)
        sens = "창 밖 귀속 %s건 포함 시 범주: %s(%s)" % ([out_attrib[n] for n in NS], dyn_all,
                                                  "바뀜" if dyn_all != dyn else "같음")
        res["_window_sensitivity"] = dict(out_attrib=[out_attrib[n] for n in NS], with_out=dyn_all, changed=dyn_all != dyn)
        log.append(sens + " — 5.1절 민감도 분석용, 본 결과에는 쓰지 않음")

    # 최종 정답(5절)
    c4 = st["기준4"]
    final = "미확정"
    if dyn == "동적 양성":
        if c4 == "O":
            final = "가능성 높음"
        elif c4 == "X":
            final = "아님"
        elif c4 == "반복안연쇄":
            cause = "CHAIN"
        else:
            cause = "NOPATH"
    elif dyn in ("동적 동일 조회", "동적 음성"):
        final = "아님"
    elif dyn == "반복 쓰기(동적)":
        final = "반복 쓰기"
    memo = [m for m in (rep_note, sens) if m]
    res.update(
        대표_템플릿=(rep and " ".join(template(rep["sample"])[0].split())[:300]) or "",
        대표_SQL=(rep and " ".join(rep["sample"].split())[:300]) or "",
        대표_쿼리_위치=(rep and rep["loc"]) or "",
        인자변화=(rep and rep["args"]) or "-",
        동적_결과=dyn,
        기준3_구조=st["기준3_구조"],
        기준4=c4 if dyn == "동적 양성" else "-",
        기준4_근거=st["기준4_근거"] if dyn == "동적 양성" else "",
        최종_정답=final,
        확인불가_원인=cause,
        메모=" / ".join(memo),
    )
    if rep and dyn == "동적 양성":
        res["_rep_matches_pre"] = path_matches(rep, pre)
    log.append("동적 결과: %s / 기준4(사전): %s / 최종 정답: %s %s" % (dyn, c4, final, cause))
    return res, log


def linked(q):
    """쿼리를 실행한 고루틴의 생성 사슬이 시작 고루틴(created_by 없음)까지 이어지면 참.

    tracebackancestors로 기록한 조상 블록 중 가장 오래된 블록에도 created_by가 있으면, 그 위의 생성 맥락을
    알 수 없다(예: time.AfterFunc 타이머 고루틴은 created by time.goFunc이고 부모가 없다). 2.5절 "연결할 수 없으면 귀속 불가".
    """
    stacks = q.get("stacks") or []
    if not stacks:
        return False
    last = stacks[-1]
    return not (last.get("created_by") and last["created_by"].get("func"))


def categorize(tstats, prereq_ok):
    """3.3절 범주. (동적 결과, 원인, 대표 후보 템플릿 목록)을 돌려준다. 후보는 처음 기록된 순서."""
    if not prereq_ok:
        return "확인 불가", "UNREACHED", []
    ordered = sorted(tstats.values(), key=lambda t: t["first"])
    plain_reads = [t for t in ordered if t["kind"] == "read" and not t["rmw"]]
    rmw_or_write = [t for t in ordered if t["kind"] == "write" or t["rmw"]]
    pos = [t for t in plain_reads if t["class"] == "비례" and t["args"] == "변화"]
    prop_reads = [t for t in plain_reads if t["class"] == "비례"]
    prop_rw = [t for t in rmw_or_write if t["class"] == "비례"]
    if pos:
        return "동적 양성", "", pos
    if prop_reads and all(t["args"] == "동일" for t in prop_reads):
        return "동적 동일 조회", "", prop_reads
    if not prop_reads and prop_rw:
        return "반복 쓰기(동적)", "", prop_rw
    if all(t["class"] == "일정" for t in plain_reads) and not any(t["class"] == "비례" for t in rmw_or_write if t["kind"] == "write"):
        return "동적 음성", "", []
    return "판정 불가", "PARTIAL", []


def choose_rep(cands, pre):
    """3.3절 대표 쿼리 고르기(v1.1, D5). (대표, 메모)를 돌려준다.

    후보가 하나면 그것. 여럿이면 사전_대표_쿼리_위치와 맞는(D7: 귀속 경로 프레임 중 하나라도 범위 안) 후보가 하나일 때 그것,
    없거나 여럿이면 처음 기록된 후보 + 메모 "대표 후보 여럿: …".
    """
    if not cands:
        return None, ""
    if len(cands) == 1:
        return cands[0], ""
    hits = [t for t in cands if path_matches(t, pre)]
    if len(hits) == 1:
        return hits[0], ""
    return cands[0], "대표 후보 여럿: " + ", ".join(t["loc"] for t in cands)


def path_matches(t, pre):
    """D7: 템플릿 쿼리의 귀속 경로 프레임(호출 지점부터 가장 안쪽까지) 중 하나라도 사전 위치 범위에 들면 참."""
    return any(loc_matches("%s:%d" % (f, l), pre) for f, l in sorted(t.get("path") or []))


def loc_matches(loc, pre):
    if loc == "?" or not pre or pre == "-":
        return False
    lf, ll = loc.rsplit(":", 1)
    for part in pre.split(","):
        part = part.strip()
        if ":" not in part:
            continue
        pf, pr = part.rsplit(":", 1)
        x, y = (pr.split("-") + [pr])[:2] if "-" in pr else (pr, pr)
        if lf.endswith(pf) or pf.endswith(lf):
            try:
                if int(x) <= int(ll) <= int(y):
                    return True
            except ValueError:
                pass
    return False


# ---------------------------------------------------------------- 결과 합치기(5.2절, 6절)

COLUMNS = ["unit_id", "저장소", "커밋", "방식", "귀속", "I_1", "I_5", "I_20", "C_1", "C_5", "C_20",
           "읽기_1", "읽기_5", "읽기_20", "쓰기_1", "쓰기_5", "쓰기_20", "대표_템플릿", "대표_SQL",
           "대표_쿼리_위치", "인자변화", "동적_결과", "기준3_구조", "기준4", "기준4_근거", "최종_정답",
           "확인불가_원인", "소요_분", "메모"]


def protocol_version():
    """PROTOCOL.md 첫 줄의 판(예: v1.1)."""
    with open(os.path.join(DYN, "PROTOCOL.md"), encoding="utf-8") as f:
        m = re.search(r"PROTOCOL (v[\d.]+)", f.readline())
    return m.group(1) if m else ""


def run_protocol_version(run):
    """실행이 쓴 판: runs/<run>/PROTOCOL_VERSION 첫 줄(run_dyn.sh가 실행 시작 때 PROTOCOL.md 첫 줄을 적음). 없으면 현재 PROTOCOL.md."""
    p = os.path.join(DYN, "runs", run, "PROTOCOL_VERSION")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            m = re.search(r"PROTOCOL (v[\d.]+)", f.readline())
        if m:
            return m.group(1)
    return protocol_version()


def load_timing(version=None):
    """timing.csv에서 현재 프로토콜 판(protocol 열)의 행만 읽는다. 같은 키가 여럿이면 마지막 행."""
    version = version or protocol_version()
    p = os.path.join(DYN, "timing.csv")
    out = {}
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("protocol", "v1.0") == version:
                    out[(r["kind"], r["id"])] = r
    return out


def unit_ids_all():
    st = load_structural()
    return [u for u in st if os.path.exists(os.path.join(DYN, "tests", u, "unit.json"))]


def structural_only_row(uid, st):
    lock = load_lock()[st["저장소"]]
    return OrderedDict(unit_id=uid, 저장소=st["저장소"], 커밋=lock["commit"], 방식="-", 귀속="-",
                       동적_결과="기준3 X(구조)", 기준3_구조="X", 기준4="-", 최종_정답="아님",
                       메모="3.4절: 실행하지 않음")


def cmd_unit(args):
    for uid in args.units:
        res, log = analyze_unit(uid, args.run)
        rdir = os.path.join(DYN, "runs", args.run, uid)
        os.makedirs(rdir, exist_ok=True)
        with open(os.path.join(rdir, "analysis%s.json" % SUFFIX), "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
        with open(os.path.join(rdir, "report%s.txt" % SUFFIX), "w", encoding="utf-8") as f:
            f.write("\n".join(log) + "\n")
        print("%s [%s] %s → %s %s" % (uid, args.run, res.get("동적_결과"), res.get("최종_정답"), res.get("확인불가_원인", "")))


def cmd_merge(args):
    st_all = load_structural()
    timing = load_timing()
    rows = []
    primary, others = args.runs[0], args.runs[1:]
    units = [u for u in st_all if os.path.exists(os.path.join(DYN, "runs", primary, u, "analysis%s.json" % SUFFIX))]
    units += [u for u, s in st_all.items() if s["기준3_구조"] == "X" and u not in units and not args.no_structural]
    for uid in st_all:  # structural.csv 순서
        if uid not in units:
            continue
        st = st_all[uid]
        if st["기준3_구조"] == "X":
            row = structural_only_row(uid, st)
        else:
            row = json.load(open(os.path.join(DYN, "runs", primary, uid, "analysis%s.json" % SUFFIX), encoding="utf-8"))
            same = []
            for r2 in others:
                p2 = os.path.join(DYN, "runs", r2, uid, "analysis%s.json" % SUFFIX)
                if not os.path.exists(p2):
                    continue
                o = json.load(open(p2, encoding="utf-8"))
                same.append((r2, o.get("동적_결과") == row.get("동적_결과"), o.get("동적_결과")))
            if any(not s for _, s, _ in same):
                row["동적_결과_재실행"] = "; ".join("%s=%s" % (r, d) for r, _, d in same)
                row["확인불가_원인"] = "NONDET"
                row["최종_정답"] = "미확정"
            notes = [row.get("메모", "")] if row.get("메모") else []
            if same and all(s for _, s, _ in same):
                notes.append("재실행(%s) 동적 결과 같음" % ",".join(r for r, _, _ in same))
            if row.get("_rep_matches_pre") is False:
                notes.append("대표 쿼리 위치가 사전 대표 경로와 다름(DEVIATIONS.md)")
            ws = row.get("_window_sensitivity")
            if ws and ws.get("changed"):
                notes.append("반환 창 밖 귀속 쿼리 있음(DEVIATIONS.md, 5.1절 민감도)")
            extra = os.path.join(DYN, "tests", uid, "memo.txt")
            if os.path.exists(extra):
                notes.append(open(extra, encoding="utf-8").read().strip())
            row["메모"] = " / ".join(n for n in notes if n)
        t = timing.get(("unit", uid))
        row["소요_분"] = t["minutes"] if t else ""
        rows.append(row)
    with open(os.path.join(DYN, "results%s.csv" % SUFFIX), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLUMNS})
    # 단위 로그(6절). --tag이면 logs_<이름>/에 따로 쓴다(기본 logs/를 덮어쓰지 않음: 5.1절 대안 라벨, 표본 확대 A·B)
    logs_dir = os.path.join(DYN, "logs" + SUFFIX)
    os.makedirs(logs_dir, exist_ok=True)
    for r in rows:
        uid = r["unit_id"]
        if st_all[uid]["기준3_구조"] == "X":
            continue
        parts = []
        t = timing.get(("unit", uid))
        parts.append("# %s 동적 실행 로그 (PROTOCOL %s)" % (uid, run_protocol_version(primary)))
        parts.append("저장소: %s @ %s" % (r["저장소"], r["커밋"]))
        if t:
            parts.append("시작: %s / 끝: %s / 소요: %s분 / %s" % (t["start"], t["end"], t["minutes"], t.get("note", "")))
        conf = load_unit_conf(uid)
        parts.append("테스트: eval/dyn/tests/%s/ → work/%s/%s/%s" % (uid, conf["slug"], conf["module_dir"], conf["pkg_dir"]))
        parts.append("방식: %s" % conf.get("method"))
        parts.append("프로토콜: %s / 실행: %s" % (protocol_version(), ", ".join(
            "%s(%s)" % (run, open(os.path.join(DYN, "runs", run, "PROTOCOL_VERSION"), encoding="utf-8").read().strip().replace("\n", "; "))
            if os.path.exists(os.path.join(DYN, "runs", run, "PROTOCOL_VERSION")) else run for run in args.runs)))
        parts.append("기록 창: %s — %s" % (conf.get("window", "?"), conf.get("window_reason", "")))
        if conf.get("entry"):
            parts.append("상위 진입점: %s — %s" % (conf["entry"], conf.get("entry_reason", "")))
        if conf.get("ldflags_x"):
            parts.append("-X 주입: %s — %s" % (conf["ldflags_x"], conf.get("ldflags_x_reason", "")))
        if conf.get("driver_replace"):
            parts.append("드라이버 표 교체: %s — %s" % (conf["driver_replace"], conf.get("driver_replace_reason", "")))
        for cc in conf.get("config_changes") or []:
            parts.append("설정 변경: %s" % cc)
        notes = os.path.join(DYN, "tests", uid, "NOTES.md")
        if os.path.exists(notes):
            parts.append("")
            parts.append(open(notes, encoding="utf-8").read().strip())
        diff = os.path.join(DYN, "work", conf["slug"] + ".diff")
        if os.path.exists(diff):
            parts.append("")
            parts.append("## 작업 사본 변경(운영 코드 외)")
            parts.append(open(diff, encoding="utf-8").read().strip())
        for run in args.runs:
            rep = os.path.join(DYN, "runs", run, uid, "report%s.txt" % SUFFIX)
            if os.path.exists(rep):
                parts.append("")
                parts.append("## 실행 %s" % run)
                parts.append(open(rep, encoding="utf-8").read().strip())
        with open(os.path.join(logs_dir, uid + ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(parts) + "\n")
    for r in rows:
        print("%-8s %-14s %-6s %s" % (r["unit_id"], r.get("동적_결과"), r.get("최종_정답"), r.get("확인불가_원인", "")))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("unit")
    a.add_argument("--run", required=True)
    a.add_argument("units", nargs="+")
    a.set_defaults(fn=cmd_unit)
    b = sub.add_parser("merge")
    b.add_argument("--runs", nargs="+", required=True)
    b.add_argument("--no-structural", action="store_true", help="기준3 X(구조) 단위를 results.csv에서 뺀다(기본은 넣는다)")
    b.set_defaults(fn=cmd_merge)
    for p in (a, b):
        p.add_argument("--structural", help="구조 판정 파일(기본: eval/dyn/structural.csv). 기본이 아니면 --tag가 있어야 한다")
        p.add_argument("--tag", help="다른 구조 판정으로 낸 결과의 이름(파일 이름 뒤에 _<이름>). 예: pre_v1.3")
    args = ap.parse_args()
    global STRUCTURAL, SUFFIX
    if args.structural and os.path.abspath(args.structural) != os.path.abspath(STRUCTURAL):
        if not args.tag or not re.fullmatch(r"[A-Za-z0-9._-]+", args.tag):
            ap.error("--structural로 기본이 아닌 파일을 쓰면 --tag <이름>(영문·숫자·._-)이 있어야 한다(기본 결과를 덮어쓰지 않게)")
        STRUCTURAL, SUFFIX = os.path.abspath(args.structural), "_" + args.tag
    elif args.tag:
        ap.error("--tag는 기본이 아닌 --structural과 함께만 쓴다")
    args.fn(args)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""scripts/dyn_analyze.py 단위 시험(PROTOCOL v1.3). 저장소 밖 임시 디렉터리에 가짜 기록을 만들어 판정만 확인한다.

  python3 scripts/test_dyn_analyze.py

실제 단위, 키, 도구 결과, AI 판정은 쓰지 않는다. 확인하는 것:
  1. 반환 창: 창 안 쿼리만 세고, 창 밖 귀속 쿼리는 5.1절 민감도로만 낸다(범주 같음)
  2. 고정 창: 창 밖 쿼리를 세지 않고, 민감도는 내지 않는다(반환 창 단위만 대상)
  3. 창 밖 쿼리 때문에 범주가 바뀌는 반환 창 단위: 본 결과는 창 안 기준(음성), 민감도는 "바뀜"
  4. 대표 선택(D5): (a) 사전 위치와 맞는 후보 하나, (b) 맞는 후보 없음, (c) 맞는 후보 여럿
  5. 귀속 불가(2.5절, D8): 호출 대상 프레임이 있고 고루틴 생성 사슬만 끊긴 창 안 쿼리 → 확인 불가(ATTRIB)
  6. D8: 호출 대상 프레임이 없는 백그라운드 고루틴 쿼리(사슬 끊김)는 ATTRIB을 일으키지 않고 세지도 않음
  8. D8 보완: 호출_대상_함수 `*` 단위 + 작업 사본 프레임이 있는 끊긴 사슬 쿼리 → ATTRIB
  9. D8 보완: 호출_대상_함수 `*` 단위 + 라이브러리·런타임 프레임만 있는 끊긴 사슬 쿼리 → 귀속 무관 백그라운드
  7. D7: 공용 도우미를 거친 쿼리(가장 안쪽 프레임이 도우미)도 호출 지점~가장 안쪽 사이 프레임이 사전 위치면 맞음.
     호출 지점보다 바깥 프레임(테스트 함수)이 사전 위치여도 맞지 않음
 10. D14(v1.3): I(N), C(N)은 창 안(창 끝 - 창 시작 카운터)만 센다. (a) 준비 단계에서 반복문이 N-1번 더 돈 단위도
     창 안 I(N)=N이라 P1 성립, 테스트 전체 수는 로그용으로만 남음 (b) 창 커버리지 파일이 없으면 확인 불가
     (c) 실제 go test(dyninst TestCovWindow, exe·PIE 빌드): 창 밖 3회·창 안 5회·창 뒤 7회 → 창 안 5, 전체 15
 11. D15(v1.3): 읽기수정쓰기_근거 열의 위치도 읽기-수정-쓰기 판별에 쓴다. (a) 근거의 "파일:줄"에 있는 읽기
     (b) 근거에 파일 표기가 없을 때 괄호 줄 번호 (c) 표기 해석(·, 쉼표, →, 짧은 파일 이름)
 12. 단위 로그 머리글의 판은 실행 기록(runs/<run>/PROTOCOL_VERSION)에서 읽는다
"""
import csv
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # dyn_analyze를 import해도 scripts/__pycache__를 만들지 않는다
ANALYZE = os.path.join(HERE, "dyn_analyze.py")
MOD = "example.com/m"
SLUG = "o__m"

LOOP_GO = """package pkg

func Loop(xs []int) {
	for _, x := range xs {
		_ = x
		Get(x)
	}
}
"""
STORE_GO = "package pkg\n" + "\n" * 30
DYNINST = os.path.join(os.path.dirname(HERE), "eval", "dyn", "dyninst")

# go tool covdata debugdump 형식(go1.27.1). 패키지 1개, 함수 Loop의 블록 2개(반복문 몸체 첫 블록, 호출 블록).
COVMAP = """Cover mode: atomic

Package path: example.com/m/pkg
Package name: pkg
Module path: example.com/m

Func: Loop
Srcfile: example.com/m/pkg/loop.go
Literal: false
0: L4:C23 -- L5:C8 NS=1 = 0
1: L6:C3 -- L6:C9 NS=1 = 0
"""


def raw_counters(i, c):
    """dyninst covwin.go가 뜨는 카운터 영역: [카운터 수, 패키지 id(1부터), 함수 id, 카운터...] + 0 채움."""
    words = [0, 0] + ([2, 1, 0, i, c] if (i or c) else [0, 0, 0, 0, 0]) + [0, 0, 0]
    return struct.pack("<%dI" % len(words), *words)


def frame(func, root, rel, line):
    return {"func": func, "file": os.path.join(root, "eval/dyn/work", SLUG, rel), "line": line}


def query(root, seq, sql, args, store_line, in_window=True, callee="example.com/m/pkg.Get"):
    frames = [
        frame(callee, root, "pkg/store.go", store_line),
        frame("example.com/m/pkg.Loop", root, "pkg/loop.go", 6),
        frame("example.com/m/pkg.TestDyn", root, "pkg/x_dyn_test.go", 9),
    ]
    return {"seq": seq, "t": 0, "in_window": in_window, "sql": sql,
            "args": [{"type": "int64", "value": str(a)} for a in args],
            "stacks": [{"id": 1, "frames": frames}]}


def timer_query(root, with_callee):
    frames = [frame("example.com/m/pkg.persist", root, "pkg/store.go", 25)]
    if with_callee:  # 호출 대상 함수(pkg.Get)가 타이머 고루틴 안에서 실행된 경우
        frames.append(frame("example.com/m/pkg.Get", root, "pkg/store.go", 26))
    return {"seq": 777, "t": 0, "in_window": True, "sql": "UPDATE t SET x = ?", "args": [{"type": "int64", "value": "1"}],
            "stacks": [{"id": 40, "frames": frames,
                        "created_by": {"func": "time.goFunc", "file": "/usr/lib/go/src/time/sleep.go", "line": 215}}]}


def helper_query(root, seq, i):
    """가장 안쪽 작업 사본 프레임이 공용 도우미(pkg/helper.go:5)이고, 그 바깥이 Get(store.go:10)인 쿼리."""
    frames = [
        frame("example.com/m/pkg.exec", root, "pkg/helper.go", 5),
        frame("example.com/m/pkg.Get", root, "pkg/store.go", 10),
        frame("example.com/m/pkg.Loop", root, "pkg/loop.go", 6),
        frame("example.com/m/pkg.TestDyn", root, "pkg/x_dyn_test.go", 9),
        frame("example.com/m/pkg.caller", root, "pkg/outer.go", 3),
    ]
    return {"seq": seq, "t": 0, "in_window": True, "sql": "SELECT * FROM h WHERE id = ?",
            "args": [{"type": "int64", "value": str(i)}], "stacks": [{"id": 1, "frames": frames}]}


def runtime_only_timer_query(root):
    return {"seq": 778, "t": 0, "in_window": True, "sql": "UPDATE t SET x = ?", "args": [{"type": "int64", "value": "1"}],
            "stacks": [{"id": 41, "frames": [{"func": "database/sql.(*DB).ExecContext", "file": "/usr/lib/go/src/database/sql/sql.go", "line": 1700},
                                             {"func": "gorm.io/gorm.(*DB).Exec", "file": "/home/researcher/go/pkg/mod/gorm.io/gorm@v1/finisher_api.go", "line": 700}],
                        "created_by": {"func": "time.goFunc", "file": "/usr/lib/go/src/time/sleep.go", "line": 215}}]}


def write_unit(root, uid, window, pre_loc, gen, callee="example.com/m/pkg.Get", setup=lambda n: 0, covwin=True,
               rmw="X", rmw_reason=""):
    """gen(n) -> 쿼리 목록. 창 안 커버리지는 I(N)=C(N)=N. setup(n)은 창 전 준비 단계에서 반복문 몸체·호출 블록이
    더 실행된 수(테스트 전체 수에만 들어감). 창 뒤에도 한 번씩 더 실행된 것으로 둔다."""
    dyn = os.path.join(root, "eval", "dyn")
    for d in ("tests/" + uid, "runs/t/" + uid, "work/%s/pkg" % SLUG):
        os.makedirs(os.path.join(dyn, d), exist_ok=True)
    open(os.path.join(dyn, "work", SLUG, "pkg/loop.go"), "w").write(LOOP_GO)
    open(os.path.join(dyn, "work", SLUG, "pkg/store.go"), "w").write(STORE_GO)
    json.dump({"unit_id": uid, "repo": "o/m", "slug": SLUG, "module_dir": ".", "module_path": MOD,
               "pkg_dir": "pkg", "window": window, "window_reason": "test", "method": "M1"},
              open(os.path.join(dyn, "tests", uid, "unit.json"), "w"))
    for n in (1, 5, 20):
        rd = os.path.join(dyn, "runs/t", uid)
        with open(os.path.join(rd, "out_N%d.jsonl" % n), "w") as f:
            f.write(json.dumps({"meta": {"record_start_unix_ns": 0, "window": window, "window_end": "test"}}) + "\n")
            for q in gen(root, n):
                f.write(json.dumps(q) + "\n")
        whole = setup(n) + n + 1
        with open(os.path.join(rd, "cover_N%d.out" % n), "w") as f:
            f.write("mode: atomic\n")
            f.write("%s/pkg/loop.go:4.23,5.8 1 %d\n" % (MOD, whole))   # 반복문 몸체 첫 블록
            f.write("%s/pkg/loop.go:6.3,6.9 1 %d\n" % (MOD, whole))    # 판정 대상 호출 블록
        if covwin:
            open(os.path.join(rd, "covmap_N%d.txt" % n), "w").write(COVMAP)
            os.makedirs(os.path.join(rd, "covwin_N%d" % n), exist_ok=True)
            open(os.path.join(rd, "covwin_N%d" % n, "begin.raw"), "wb").write(raw_counters(setup(n), setup(n)))
            open(os.path.join(rd, "covwin_N%d" % n, "end.raw"), "wb").write(raw_counters(setup(n) + n, setup(n) + n))
    return {"unit_id": uid, "저장소": "o/m", "반복문_위치": "pkg/loop.go:4", "호출_위치": "pkg/loop.go:6",
            "호출_줄_범위": "6-6", "호출_대상_함수": callee, "반복_대상": "", "사전_대표_경로": "",
            "사전_대표_쿼리_위치": pre_loc, "기준3_구조": "해당없음", "기준3_근거": "", "읽기수정쓰기": rmw,
            "읽기수정쓰기_근거": rmw_reason, "기준4": "O", "기준4_규칙": "해당없음", "기준4_근거": "test", "메모": ""}


def per_item(sql, store_line, in_window=True, start=0):
    def gen(root, n):
        return [query(root, start + i, sql, [i], store_line, in_window) for i in range(n)]
    return gen


def combine(*gens):
    def gen(root, n):
        out = []
        for k, g in enumerate(gens):
            for q in g(root, n):
                q["seq"] += 1000 * k
                out.append(q)
        return out
    return gen


def go_covwin_check(root):
    """dyninst TestCovWindow를 커버리지 빌드(exe, PIE)로 돌려 창 안·전체 Count 블록 수를 낸다(시험 10c)."""
    sys.path.insert(0, HERE)
    import dyn_analyze
    out = {}
    for bm in ("exe", "pie"):
        d = os.path.join(root, "covwin_go_" + bm)
        cw, gc = os.path.join(d, "covwin"), os.path.join(d, "gocov")
        os.makedirs(cw)
        os.makedirs(gc)
        env = dict(os.environ, DYN_COVWIN=cw, GOFLAGS="-mod=mod")
        p = subprocess.run(["go", "test", "-count=1", "-run", "^TestCovWindow$", "-buildmode=" + bm, "-ldflags=-s=false",
                            "-covermode=atomic", "-coverpkg=godyn/dyninst", "-coverprofile=" + os.path.join(d, "whole.out"),
                            ".", "-args", "-test.gocoverdir=" + gc], cwd=DYNINST, env=env, capture_output=True, text=True)
        if p.returncode != 0:
            out[bm] = "go test failed: " + (p.stdout + p.stderr)[-500:]
            continue
        cm = subprocess.run(["go", "tool", "covdata", "debugdump", "-i=" + gc], cwd=DYNINST, capture_output=True, text=True, check=True).stdout
        covmap = dyn_analyze.parse_covmap(cm)
        win = dyn_analyze.window_blocks(covmap, dyn_analyze.decode_raw_counters(open(os.path.join(cw, "begin.raw"), "rb").read()),
                                        dyn_analyze.decode_raw_counters(open(os.path.join(cw, "end.raw"), "rb").read()))
        whole = dyn_analyze.parse_cover(os.path.join(d, "whole.out"))
        # Count 함수 몸체 블록: record.go에서 "func Count() int {" 다음 줄부터 시작하는 블록
        src = open(os.path.join(DYNINST, "record.go"), encoding="utf-8").read().split("\n")
        line = next(i + 1 for i, l in enumerate(src) if l.startswith("func Count() int {")) + 1
        key = [k for k in win if k[0].endswith("dyninst/record.go") and k[1] == line]
        wkey = [k for k in whole if k[0].endswith("dyninst/record.go") and k[1] == line]
        out[bm] = (win[key[0]] if len(key) == 1 else key, whole[wkey[0]] if len(wkey) == 1 else wkey)
        shutil.rmtree(d)
    return out


def main():
    with tempfile.TemporaryDirectory(prefix="dyn_analyze_test_") as root:
        dyn = os.path.join(root, "eval", "dyn")
        os.makedirs(dyn)
        open(os.path.join(dyn, "PROTOCOL.md"), "w").write("# 동적 실행 검증 규칙 (PROTOCOL v1.1)\n")
        open(os.path.join(root, "repos.lock"), "w").write("name\tcommit\no/m\tdeadbeef\n")
        A = "SELECT * FROM a WHERE id = ?"
        B = "SELECT * FROM b WHERE id = ?"
        units = [
            # 1. 반환 창: 창 안 A는 비례·인자 변화, 창 밖 A 1건씩(범주 같음)
            write_unit(root, "T1", "return", "pkg/store.go:10",
                       combine(per_item(A, 10), lambda r, n: [query(r, 900, A, [99], 10, in_window=False)])),
            # 2. 고정 창: 창 밖 B가 비례지만 세지 않음, 민감도 없음
            write_unit(root, "T2", "fixed", "pkg/store.go:10",
                       combine(per_item(A, 10), per_item(B, 20, in_window=False))),
            # 3. 반환 창: 창 안 읽기 없음 → 음성, 창 밖 A 비례 → 민감도 "바뀜"
            write_unit(root, "T3", "return", "pkg/store.go:10", per_item(A, 10, in_window=False)),
            # 4a. 후보 A(10), B(20), 사전 위치 20 → B 하나와 맞음
            write_unit(root, "T4a", "return", "pkg/store.go:20", combine(per_item(A, 10), per_item(B, 20))),
            # 4b. 사전 위치 30 → 맞는 후보 없음 → 처음 기록(A) + 메모
            write_unit(root, "T4b", "return", "pkg/store.go:30", combine(per_item(A, 10), per_item(B, 20))),
            # 5. 창 안에 타이머 고루틴(created by time.goFunc, 부모 없음)의 쿼리 → ATTRIB
            write_unit(root, "T5", "fixed", "pkg/store.go:10", combine(per_item(A, 10), lambda r, n: [timer_query(r, True)])),
            # 6. 창 안에 호출 대상 프레임 없는 타이머 고루틴 쿼리 → 무관 백그라운드, 범주는 그대로(동적 양성)
            write_unit(root, "T6", "fixed", "pkg/store.go:10", combine(per_item(A, 10), lambda r, n: [timer_query(r, False)])),
            # 8. `*` 단위 + 작업 사본 프레임(pkg/store.go)이 있는 타이머 고루틴 쿼리 → ATTRIB
            write_unit(root, "T8", "fixed", "pkg/store.go:10", combine(per_item(A, 10), lambda r, n: [timer_query(r, False)]), callee="*"),
            # 9. `*` 단위 + 라이브러리·런타임 프레임만 있는 타이머 고루틴 쿼리 → 귀속 무관 백그라운드(범주 그대로)
            write_unit(root, "T9", "fixed", "pkg/store.go:10", combine(per_item(A, 10), lambda r, n: [runtime_only_timer_query(r)]), callee="*"),
            # 7a. 가장 안쪽이 도우미(helper.go:5)인 쿼리. 사전 위치는 그 바깥 Get 프레임(store.go:10) → 맞음
            write_unit(root, "T7a", "return", "pkg/store.go:10", lambda r, n: [helper_query(r, i, i) for i in range(n)]),
            # 7b. 사전 위치가 호출 지점보다 바깥 프레임(pkg/outer.go:3)이면 맞지 않음
            write_unit(root, "T7b", "return", "pkg/outer.go:3", lambda r, n: [helper_query(r, i, i) for i in range(n)]),
            # 4c. 사전 위치 10-20 → 둘 다 맞음 → 처음 기록(A) + 메모
            write_unit(root, "T4c", "return", "pkg/store.go:10-20", combine(per_item(A, 10), per_item(B, 20))),
            # 10a. 준비 단계에서 반복문 몸체·호출 블록이 N-1번 더 돈 단위(V144-1 형태): 창 안 I(N)=N
            write_unit(root, "T10a", "return", "pkg/store.go:10", per_item(A, 10), setup=lambda n: n - 1),
            # 10b. 창 커버리지 파일 없음 → 확인 불가
            write_unit(root, "T10b", "return", "pkg/store.go:10", per_item(A, 10), covwin=False),
            # 11a. 읽기-수정-쓰기 O, 사전 위치 store.go:10(A), 근거 열에 store.go:20(B) → A·B 모두 읽기-수정-쓰기
            write_unit(root, "T11a", "return", "pkg/store.go:10", combine(per_item(A, 10), per_item(B, 20)),
                       rmw="O", rmw_reason="A로 읽고 같은 행을 갱신(pkg/store.go:20·25). B도 갱신 전 조회"),
            # 11b. 근거 열에 파일 표기 없음: 괄호 줄 번호(20)를 사전 위치 파일로 본다
            write_unit(root, "T11b", "return", "pkg/store.go:10", combine(per_item(A, 10), per_item(B, 20)),
                       rmw="O", rmw_reason="같은 행을 읽어(20) 갱신(25)"),
            # 11c. 대조: 근거 열이 다른 줄(store.go:25)만 가리키면 B는 일반 읽기 → 동적 양성
            write_unit(root, "T11c", "return", "pkg/store.go:10", combine(per_item(A, 10), per_item(B, 20)),
                       rmw="O", rmw_reason="A로 읽고 갱신(pkg/store.go:25)"),
            # 14a. (v1.4, D28) 반복마다 같은 21개 인자(고정 트리)를 조회: d(1) = d(20) = 21 → v1.3에서는 인자 변화·동일이 함께 성립했다.
            #      v1.4: d(20) − d(1) = 0 < 19라 인자 동일 → 동적 동일 조회
            write_unit(root, "T14a", "return", "pkg/store.go:10",
                       lambda r, n: [query(r, i * 21 + k, A, [1000 + k], 10) for i in range(n) for k in range(21)]),
            # 14b. 경계: 반복마다 항목 인자 1개 + 고정 인자 1개 → d(1) = 2, d(20) = 21, d(20) − d(1) = 19 → 인자 변화 → 동적 양성
            write_unit(root, "T14b", "return", "pkg/store.go:10",
                       lambda r, n: [q for i in range(n) for q in (query(r, 2 * i, A, [i], 10), query(r, 2 * i + 1, A, [999], 10))]),
        ]
        with open(os.path.join(dyn, "structural.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(units[0]))
            w.writeheader()
            w.writerows(units)
        env = dict(os.environ, DYN_ROOT=root)
        subprocess.run([sys.executable, ANALYZE, "unit", "--run", "t"] + [u["unit_id"] for u in units],
                       env=env, check=True, stdout=subprocess.DEVNULL)
        res = {u["unit_id"]: json.load(open(os.path.join(dyn, "runs/t", u["unit_id"], "analysis.json"), encoding="utf-8"))
               for u in units}

        fails = []

        def check(name, cond, detail):
            print("%-4s %-52s %s" % ("ok" if cond else "FAIL", name, "" if cond else detail))
            if not cond:
                fails.append(name)

        r = res["T1"]
        check("1 반환 창: 창 안만 셈(읽기 1/5/20)", [r["읽기_1"], r["읽기_5"], r["읽기_20"]] == [1, 5, 20], r)
        check("1 반환 창: 동적 양성 → 가능성 높음", (r["동적_결과"], r["최종_정답"]) == ("동적 양성", "가능성 높음"), r)
        ws = r.get("_window_sensitivity") or {}
        check("1 반환 창: 창 밖 귀속 [1,1,1], 범주 같음", ws.get("out_attrib") == [1, 1, 1] and ws.get("changed") is False, ws)
        r = res["T2"]
        check("2 고정 창: 창 밖 B 세지 않음(읽기 1/5/20)", [r["읽기_1"], r["읽기_5"], r["읽기_20"]] == [1, 5, 20], r)
        check("2 고정 창: 민감도 없음", "_window_sensitivity" not in r, r)
        r = res["T3"]
        check("3 창 밖만 비례: 본 결과 동적 음성 → 아님", (r["동적_결과"], r["최종_정답"]) == ("동적 음성", "아님"), r)
        ws = r.get("_window_sensitivity") or {}
        check("3 민감도: 창 밖 포함 시 동적 양성(바뀜)", ws.get("with_out") == "동적 양성" and ws.get("changed") is True, ws)
        r = res["T4a"]
        check("4a 사전 위치와 맞는 후보 하나 → B, 메모 없음", r["대표_쿼리_위치"] == "pkg/store.go:20" and "대표 후보 여럿" not in r["메모"], r)
        r = res["T4b"]
        check("4b 맞는 후보 없음 → 처음 기록(A) + 메모", r["대표_쿼리_위치"] == "pkg/store.go:10" and "대표 후보 여럿" in r["메모"], r)
        r = res["T4c"]
        check("4c 맞는 후보 여럿 → 처음 기록(A) + 메모", r["대표_쿼리_위치"] == "pkg/store.go:10" and "대표 후보 여럿" in r["메모"], r)
        r = res["T6"]
        check("6 무관 백그라운드 쿼리는 ATTRIB 아님(동적 양성 그대로)", (r["동적_결과"], r["확인불가_원인"]) == ("동적 양성", ""), r)
        r = res["T7a"]
        check("7a 도우미 경유 쿼리: 바깥 Get 프레임이 사전 위치 → 맞음", r.get("_rep_matches_pre") is True and r["대표_쿼리_위치"] == "pkg/helper.go:5", r)
        r = res["T7b"]
        check("7b 호출 지점 바깥 프레임만 사전 위치 → 맞지 않음", r.get("_rep_matches_pre") is False, r)
        r = res["T8"]
        check("8 `*` 단위 + 앱 프레임 끊긴 사슬 → ATTRIB", (r["동적_결과"], r["확인불가_원인"]) == ("확인 불가", "ATTRIB"), r)
        r = res["T9"]
        check("9 `*` 단위 + 런타임 프레임만 → 백그라운드(동적 양성 그대로)", (r["동적_결과"], r["확인불가_원인"]) == ("동적 양성", ""), r)
        r = res["T5"]
        check("5 귀속 불가 쿼리 → 확인 불가(ATTRIB)", (r["동적_결과"], r["확인불가_원인"], r["최종_정답"]) == ("확인 불가", "ATTRIB", "미확정"), r)
        check("4 대표 선택은 범주를 바꾸지 않음", all(res[u]["동적_결과"] == "동적 양성" for u in ("T4a", "T4b", "T4c")), res)
        r = res["T10a"]
        check("10a 준비 단계 N-1회: 창 안 I=C=1/5/20, P1 성립(동적 양성)",
              [r["I_1"], r["I_5"], r["I_20"], r["C_20"], r["동적_결과"]] == [1, 5, 20, 20, "동적 양성"], r)
        check("10a 테스트 전체 수(준비 N-1 + 창 N + 창 뒤 1)는 로그용(_whole_test I=2/10/40)", r.get("_whole_test", {}).get("I") == [2, 10, 40], r)
        check("10a 창 안 블록 파일(coverwin_N20.txt)", "loop.go:4.23,5.8 20" in open(os.path.join(dyn, "runs/t/T10a/coverwin_N20.txt")).read(), "")
        r = res["T10b"]
        check("10b 창 커버리지 없음 → 확인 불가", (r["동적_결과"], r["최종_정답"]) == ("확인 불가", "미확정") and "창 안 커버리지" in r["메모"], r)
        r10c = go_covwin_check(root)
        check("10c 실제 go test 창 안 커버리지(exe, PIE): Count 창 안 5, 전체 15", r10c == {"exe": (5, 15), "pie": (5, 15)}, r10c)
        r = res["T11a"]
        check("11a 근거 열 위치의 읽기(B)도 읽기-수정-쓰기 → 반복 쓰기(동적)", r["동적_결과"] == "반복 쓰기(동적)", r)
        r = res["T11b"]
        check("11b 근거 괄호 줄 번호(사전 위치 파일) → 반복 쓰기(동적)", r["동적_결과"] == "반복 쓰기(동적)", r)
        r = res["T11c"]
        check("11c 근거가 B 위치를 가리키지 않으면 B는 일반 읽기 → 동적 양성", (r["동적_결과"], r["대표_쿼리_위치"]) == ("동적 양성", "pkg/store.go:20"), r)
        sys.path.insert(0, HERE)
        import dyn_analyze
        got = dyn_analyze.rmw_locations({"사전_대표_쿼리_위치": "server/service/system/sys_api.go:26",
                                         "읽기수정쓰기_근거": "조회(sys_api.go:26-29), 갱신(object/user.go:850·959, 970 → 980). 쓰기(214)"})
        check("11d 표기 해석: ·, 쉼표, →, 짧은 이름은 사전 위치 파일로, 파일 표기가 있으면 괄호 줄 무시",
              got == [("server/service/system/sys_api.go", 26, 26), ("server/service/system/sys_api.go", 26, 29),
                      ("object/user.go", 850, 850), ("object/user.go", 959, 959), ("object/user.go", 970, 970),
                      ("object/user.go", 980, 980)], got)
        # 14. (v1.4, D28) 인자 변화 = d(20) ≥ 20 그리고 d(20) − d(1) ≥ 19
        r = res["T14a"]
        check("14a d(1)=d(20)=21(고정 인자 집합) → 인자 동일 → 동적 동일 조회", (r["동적_결과"], r["인자변화"]) == ("동적 동일 조회", "동일"), r)
        r = res["T14b"]
        check("14b 경계 d(1)=2, d(20)=21(차 19) → 인자 변화 → 동적 양성", (r["동적_결과"], r["인자변화"]) == ("동적 양성", "변화"), r)
        ca = dyn_analyze.classify_args
        got = [ca(1, 20), ca(2, 20), ca(1, 19), ca(21, 21), ca(21, 40), ca(21, 39), ca(20, 20), ca(0, 20)]
        check("14c 경계값: (1,20)변화 (2,20)부분 (1,19)부분 (21,21)동일 (21,40)변화 (21,39)부분 (20,20)동일 (0,20)변화",
              got == ["변화", "부분", "부분", "동일", "변화", "부분", "동일", "변화"], got)
        both = [(d1, d20) for d1 in range(0, 60) for d20 in range(d1, 60) if d20 >= 20 and d20 - d1 >= 19 and d20 == d1]
        check("14d 인자 변화와 인자 동일이 함께 성립하는 (d1, d20) 없음", both == [], both[:5])
        # 12. 단위 로그 머리글 판: 실행 기록(runs/t/PROTOCOL_VERSION v1.3)이 PROTOCOL.md(v1.1)보다 우선
        open(os.path.join(dyn, "runs/t/PROTOCOL_VERSION"), "w").write("# 동적 실행 검증 규칙 (PROTOCOL v1.3)\ngit: x\n")
        subprocess.run([sys.executable, ANALYZE, "merge", "--runs", "t"], env=env, check=True, stdout=subprocess.DEVNULL)
        head = open(os.path.join(dyn, "logs", "T1.txt"), encoding="utf-8").readline().strip()
        check("12 로그 머리글 판 = 실행 기록의 판(v1.3)", head == "# T1 동적 실행 로그 (PROTOCOL v1.3)", head)
        # 13. --structural/--tag: 정정 전 구조 판정 파일(T11a 읽기수정쓰기 X)로 같은 기록을 다시 판정(5.1절 대안 라벨).
        #     결과는 *_pre.json·results_pre.csv로 따로 쓰고, 기본 결과(analysis.json, results.csv, logs/)는 그대로다.
        pre = os.path.join(dyn, "structural_pre.csv")
        with open(pre, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(units[0]))
            w.writeheader()
            w.writerows([dict(u, 읽기수정쓰기="X", 읽기수정쓰기_근거="") if u["unit_id"] == "T11a" else u for u in units])
        before = {fn: open(os.path.join(dyn, fn), "rb").read() for fn in ("results.csv", "logs/T11a.txt", "runs/t/T11a/analysis.json")}
        subprocess.run([sys.executable, ANALYZE, "unit", "--run", "t", "--structural", pre, "--tag", "pre", "T11a"],
                       env=env, check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, ANALYZE, "merge", "--runs", "t", "--structural", pre, "--tag", "pre"],
                       env=env, check=True, stdout=subprocess.DEVNULL)
        r = json.load(open(os.path.join(dyn, "runs/t/T11a/analysis_pre.json"), encoding="utf-8"))
        check("13a 정정 전 구조(RMW X)로 다시 판정 → 동적 양성", r["동적_결과"] == "동적 양성", r)
        rows = {x["unit_id"]: x for x in csv.DictReader(open(os.path.join(dyn, "results_pre.csv"), encoding="utf-8"))}
        check("13b results_pre.csv에 다시 판정한 단위만(T11a 가능성 높음)", list(rows) == ["T11a"] and rows["T11a"]["최종_정답"] == "가능성 높음", rows)
        after = {fn: open(os.path.join(dyn, fn), "rb").read() for fn in before}
        check("13c 기본 결과·단위 로그는 그대로", before == after, [k for k in before if before[k] != after[k]])
        check("13e 다시 판정한 단위 로그는 logs_pre/에 따로", os.path.exists(os.path.join(dyn, "logs_pre", "T11a.txt")), os.listdir(dyn))
        rc = subprocess.run([sys.executable, ANALYZE, "unit", "--run", "t", "--structural", pre, "T11a"], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
        check("13d 기본이 아닌 --structural에 --tag가 없으면 거부", rc != 0, rc)
        print("임시 디렉터리:", root, "(종료 시 삭제)")
        sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

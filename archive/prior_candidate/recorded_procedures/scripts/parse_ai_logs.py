#!/usr/bin/env python3
"""AI 평가자의 응답 원문에서 판정 CSV를 뽑고 빈 입력표와 맞는지 검증한다.

usage:
  python3 scripts/parse_ai_logs.py RAW.txt --blank blank.csv [--out OUT.csv]
  python3 scripts/parse_ai_logs.py --judge gpt5-6luna            # verdicts_test/raw/<평가자>/의 원문 전부(자동 실행)
  python3 scripts/parse_ai_logs.py --chat [--session session_01] [--partial]
      # 채팅 원문 eval/test/chat/session_*/raw_<평가자>.txt → verdicts_test/test_NN/<평가자>.csv
      # 제외한 평가자(sessions.json excluded)는 읽지 않는다. --include-excluded면 검사만 한다(CSV 안 씀)
      # 판정자 오류 처리 규칙(eval/test/README.md 3.2절)을 적용해 packet마다 상태를 표시하고 chat/judge_errors.md에 모은다.
      # 규칙 1로 다시 받은 원문은 같은 세션 폴더의 retry_<평가자>_packet_NN.txt

검증: 빈 입력표의 case_id가 모두 같은 순서로 있고 더하거나 빠진 행이 없는지, 기준 값(O/X/?/-/빈칸),
판정 값(가능성 높음/보류/아님/반복 쓰기), 출처 값. 오류가 없으면 UTF-8 BOM CSV(입력표와 같은 열)로 쓴다.
"""
import argparse
import csv
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERIFY = os.path.join(ROOT, "feasibility", "verify")
CRIT = {"O", "X", "?", "-", ""}
VERDICTS = {"가능성 높음", "보류", "아님", "반복 쓰기"}
SOURCES = {"", "DB 행", "요청 입력", "외부", "고정 목록(코드)", "고정 목록"}


def read_blank(path):
    text = read_text(path)
    rows = list(csv.reader(io.StringIO(text)))
    return rows[0], [r[1] for r in rows[1:] if len(r) > 1]


def extract_csv(raw, header):
    """응답에서 CSV 부분을 찾는다: 코드 울타리 안 또는 머리행(순서,case_id…)부터 끝까지."""
    text = raw.replace("\r\n", "\n")
    fences = re.findall(r"```[a-zA-Z]*\n(.*?)```", text, re.S)
    for block in fences + [text]:
        lines = block.split("\n")
        for i, ln in enumerate(lines):
            if ln.lstrip("﻿").startswith(header[0] + "," + header[1]) or ln.lstrip("﻿").startswith("case_id"):
                return "\n".join(lines[i:]).strip()
    return None


def norm(v):
    return (v or "").strip().strip("*`").strip()


WRITE = "반복 쓰기"


def fix_row(cells):
    """칸 맞춤 정규화(eval/test/README.md 3.2.2절). LLM이 빈 칸(,,,,)의 개수를 틀려 값이 옆 칸으로 밀린 행을
    빈 칸만 더하거나 빼서 `순서,case_id,기준1,기준2,기준3,기준4,출처,판정,메모`(9칸)로 되돌린다. 값은 바꾸지 않는다.
    - 판정: case_id 뒤에서 처음 나오는 판정 값. 메모: 그 뒤 칸 전부.
    - 출처: 판정 바로 앞의 값이 출처 값이면 출처. 나머지 값은 모두 기준 값(O·X·?·-)이어야 한다.
    - 기준 값이 0개나 4개이거나, 행의 맨 앞(기준1부터)에 빈 칸 없이 이어져 있을 때만 위치가 분명하므로 고친다.
    - 반복 쓰기 행은 기준 칸을 모두 `-`로 채운다(기준 칸 값은 쓰지 않고, 빈 칸이 길게 이어지지 않게).
    반환: 고친 행(9칸). 이미 맞는 행은 그대로(반복 쓰기의 빈 기준 칸만 `-`), 위치가 분명하지 않거나 값이 틀린 행은 None."""
    k = next((i for i in range(2, len(cells)) if cells[i].strip() in VERDICTS), None)
    if k is None:
        return None
    verdict = cells[k].strip()
    pre = [c.strip() for c in cells[2:k]]
    vals = [c for c in pre if c]
    source = ""
    if vals and vals[-1] in SOURCES and vals[-1].upper() not in CRIT:
        source = vals.pop()
    if any(v.upper() not in CRIT for v in vals):
        return None
    memo = ",".join(cells[k + 1:]).strip()
    if verdict == WRITE and all(v == "-" for v in vals):
        return [cells[0], cells[1], "-", "-", "-", "-", source, WRITE, memo]
    if len(vals) == 4:
        crit = vals
    elif not vals:
        crit = [""] * 4
    elif all(pre[i] for i in range(len(vals))) and len(vals) < 4:
        crit = vals + [""] * (4 - len(vals))  # 기준1부터 이어진 값: 뒤 기준 칸만 빔
    else:
        return None
    return [cells[0], cells[1], *crit, source, verdict, memo]


def fix_note(uid, before, after):
    """칸 수나 판정 위치를 맞춘 경우만 알린다. 반복 쓰기의 빈 기준 칸을 `-`로 바꾸기만 한 경우는 알리지 않는다."""
    if len(before) != len(after) or before[7].strip() != after[7]:
        return f"칸 맞춤 정규화(3.2.2절): {uid} 칸 {len(before)}개 → 9개(빈 칸만 더하거나 뺌, 판정 '{after[7]}')"
    return None


def parse(raw, blank_path, notes=None):
    """(rows, errors). rows는 입력표 열 순서의 목록. notes(list)를 주면 반복 쓰기 행 정규화 내역을 적는다."""
    header, ids = read_blank(blank_path)
    body = extract_csv(raw, header)
    if body is None:
        return None, ["CSV 머리행(순서,case_id,…)을 찾지 못함"]
    rows = [r for r in csv.reader(io.StringIO(body)) if any(c.strip() for c in r)]
    got_header = [norm(c).lstrip("﻿") for c in rows[0]]
    errors = []
    # 열 이름은 앞부분(순서, case_id, 기준1…기준4, 출처, 판정, 메모)으로 맞춘다. 개수가 다르거나 순서가 다르면 오류
    keys = [h.split("_")[0] for h in header]
    if len(got_header) < len(header) or [h.split("_")[0] for h in got_header[: len(header)]] != keys:
        errors.append(f"열이 다름: {got_header}")
    data = rows[1:]
    idx = {h: i for i, h in enumerate(header)}
    out, seen = [], []
    for r in data:
        r = [norm(c) for c in r]
        fixed = fix_row(r) if len(header) == 9 else None
        if fixed is not None:
            if notes is not None and (m := fix_note(r[1], r, fixed)):
                notes.append(m)
            r = fixed
        r = r + [""] * (len(header) - len(r))
        if len(r) > len(header):  # 메모에 따옴표 없는 쉼표 → 뒤를 메모로 합친다
            r = r[: len(header) - 1] + [",".join(r[len(header) - 1:])]
        cid = r[idx["case_id"]]
        seen.append(cid)
        for h in header:
            if h.startswith("기준") and r[idx[h]].upper() not in CRIT:
                errors.append(f"{cid} {h} 값 {r[idx[h]]!r}")
            elif h.startswith("기준"):
                r[idx[h]] = r[idx[h]].upper()
        if r[idx["판정"]] not in VERDICTS:
            errors.append(f"{cid} 판정 값 {r[idx['판정']]!r}")
        if r[idx["출처"]] not in SOURCES:
            errors.append(f"{cid} 출처 값 {r[idx['출처']]!r}")
        out.append(r)
    missing = [i for i in ids if i not in seen]
    extra = [i for i in seen if i not in ids]
    if missing:
        errors.append(f"빠진 판정 단위 {len(missing)}개: {missing[:10]}")
    if extra:
        errors.append(f"입력표에 없는 행 {len(extra)}개: {extra[:10]}")
    if not missing and not extra and seen != ids:
        errors.append("행 순서가 입력표와 다름")
    return out, errors


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(header)
        w.writerows(rows)


def parse_file(raw_path, blank_path, out_path=None):
    rows, errors = parse(open(raw_path, encoding="utf-8").read(), blank_path)
    if rows is not None and not errors and out_path:
        header, _ = read_blank(blank_path)
        write_csv(out_path, header, rows)
    return {"raw": os.path.relpath(raw_path, ROOT), "rows": len(rows or []), "errors": errors, "ok": rows is not None and not errors}


# ───────────────────────── 채팅 원문 ─────────────────────────

# 시험용: CHAT_DIR(채팅 폴더), VERDICTS_OUT(판정 CSV를 쓸 verdicts_test 대신 폴더)으로 위치를 바꿀 수 있다
CHAT = os.environ.get("CHAT_DIR") or os.path.join(ROOT, "eval", "test", "chat")
VERDICTS_OUT = os.environ.get("VERDICTS_OUT") or os.path.join(VERIFY, "verdicts_test")
UNIT_RE = re.compile(r"^[A-Z]{1,2}X?\d{3}-(\d+|a\d+)$")
HEAD_RE = re.compile(r"^\s*#{1,6}\s*packet[_ ]?(\d+)", re.I)


def read_text(path):
    """UTF-8(BOM 포함), UTF-16, CP949 순으로 읽는다."""
    raw = open(path, "rb").read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def chat_rows(text, ncols):
    """채팅 원문에서 판정 행을 모은다. 반환: [(줄 번호, 제목 packet, 열 목록, 완전한가)].
    - `### packet_NN` 제목으로 지금 packet을 기억한다(행의 packet은 case_id로 정한다).
    - 코드 울타리 안팎을 가리지 않고, 둘째 칸이 판정 단위 id인 줄을 행으로 본다(머리행은 건너뜀).
    - 답이 끊겨 열이 모자란 행 뒤에 id로 시작하지 않는 줄이 오면 이어 붙여 본다(끊긴 줄 중간부터 이어 쓴 경우).
    """
    out = []
    cur = None
    pending = None
    for no, line in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        line = line.lstrip("\ufeff")
        m = HEAD_RE.match(line)
        if m:
            cur = f"test_{int(m.group(1)):02d}"
            pending = None
            continue
        st = line.strip()
        if not st or st.startswith("```"):
            continue
        cells = next(csv.reader(io.StringIO(st)), [])
        cells = [norm(c) for c in cells]
        if len(cells) >= 2 and UNIT_RE.match(cells[1]):
            complete = len(cells) >= ncols - 1  # 메모가 비면 마지막 쉼표가 빠질 수 있다
            out.append([no, cur, cells, complete])
            pending = out[-1] if not complete else None
        elif pending is not None:
            joined = next(csv.reader(io.StringIO(",".join(pending[2]) + st)), [])
            pending[2] = [norm(c) for c in joined]
            pending[3] = len(pending[2]) >= ncols - 1
            if pending[3]:
                pending = None
    return out


def evaluate_text(text, packets, blanks):
    """채팅 원문 하나를 packets의 입력표와 맞춰 검사한다(파일은 쓰지 않음).
    반환: ({packet: {header, ids, rows, missing, errors, notes}}, 폴더 밖 id 목록)"""
    owner = {uid: p for p in packets for uid in blanks[p][1]}
    case_owner = {uid.rsplit("-", 1)[0]: p for uid, p in owner.items()}
    rows = chat_rows(text, len(blanks[packets[0]][0]))
    by_id, stray = {}, []
    issues = {p: [] for p in packets}
    invented = {p: [] for p in packets}  # 입력표의 사례에 없는 판정 단위를 만든 경우
    for no, head, cells, complete in rows:
        uid = cells[1]
        p = owner.get(uid)
        if p is None:
            cp = case_owner.get(uid.rsplit("-", 1)[0])
            (invented[cp] if cp else stray).append(f"{no}줄 {uid}")
            continue
        if head and head != p:
            issues[p].append(f"{no}줄 {uid}: 제목 packet_{head[-2:]} 아래에 있음")
        if not complete:
            issues[p].append(f"{no}줄 {uid}: 끊긴 행(열 {len(cells)}개). 뒤에 같은 단위의 완전한 행이 있으면 그 행을 쓴다")
            if uid not in by_id:
                by_id[uid] = (no, cells, False)
            continue
        if uid in by_id and by_id[uid][2]:
            if by_id[uid][1][2:] != cells[2:]:
                issues[p].append(f"{no}줄 {uid}: 중복(앞선 {by_id[uid][0]}줄과 값이 다름, 뒤의 것을 씀)")
            else:
                issues[p].append(f"{no}줄 {uid}: 중복(같은 값)")
        by_id[uid] = (no, cells, True)
    out = {}
    for p in packets:
        header, ids = blanks[p]
        idx = {h: i for i, h in enumerate(header)}
        out_rows, errs = [], []
        missing = [u for u in ids if u not in by_id or not by_id[u][2]]
        if invented[p]:
            cases = sorted({x.split()[1].rsplit("-", 1)[0] for x in invented[p]})
            errs.append(f"지어낸 id: 사례 {', '.join(cases)}에 없는 판정 단위({', '.join(invented[p])}). 같은 사례의 다른 행도 판정 단위 표와 어긋났을 수 있다")
        shifted = 0
        for n, uid in enumerate(ids, 1):
            if uid not in by_id or not by_id[uid][2]:
                continue
            raw_cells = by_id[uid][1]
            fixed = fix_row(raw_cells) if len(header) == 9 else None
            if fixed is not None:
                if (m := fix_note(uid, raw_cells, fixed)):
                    issues[p].append(m)
                raw_cells = fixed
            if len(raw_cells) == len(header) + 1 and raw_cells[idx["판정"]] == "" and raw_cells[idx["판정"] + 1] in VERDICTS:
                errs.append(f"칸 밀림: {uid} 열이 하나 많음(빈 칸 하나를 더 넣어 판정 '{raw_cells[idx['판정'] + 1]}'이 메모 칸으로 밀림)")
                shifted += 1
                continue
            if len(raw_cells) == len(header) - 1 and raw_cells[idx["판정"] - 1] in VERDICTS:
                errs.append(f"칸 밀림: {uid} 열이 하나 적음(빈 칸 하나가 빠져 판정 '{raw_cells[idx['판정'] - 1]}'이 출처 칸으로 밀림)")
                shifted += 1
                continue
            cells = (raw_cells + [""] * len(header))[: len(header)]
            if len(raw_cells) > len(header):  # 메모의 따옴표 없는 쉼표
                cells = raw_cells[: len(header) - 1] + [",".join(raw_cells[len(header) - 1:])]
            cells[0] = str(n)
            for h in header:
                if h.startswith("기준"):
                    cells[idx[h]] = cells[idx[h]].upper()
                    if cells[idx[h]] not in CRIT:
                        errs.append(f"잘못된 값: {uid} {h} {cells[idx[h]]!r}")
            if cells[idx["판정"]] not in VERDICTS:
                errs.append(f"잘못된 값: {uid} 판정 {cells[idx['판정']]!r}")
            if cells[idx["출처"]] not in SOURCES:
                errs.append(f"잘못된 값: {uid} 출처 {cells[idx['출처']]!r}")
            out_rows.append(cells)
        out[p] = {"header": header, "ids": ids, "rows": out_rows, "missing": missing, "errors": errs, "notes": issues[p],
                  "n_rows": len(out_rows) + shifted, "ok": not missing and not errs}
    return out, stray


def error_kinds(r):
    """형식 오류의 종류(판정자 오류 처리 규칙 1): 빠진 단위, 지어낸 id, 잘못된 값, 칸 밀림."""
    k = []
    if r["missing"]:
        k.append(f"빠진 단위 {len(r['missing'])}개")
    for name in ("지어낸 id", "잘못된 값", "칸 밀림"):
        n = sum(1 for e in r["errors"] if e.startswith(name))
        if n:
            k.append(f"{name} {n}건" if name != "지어낸 id" else name)
    return k


RETRY = "retry_{judge}_packet_{num}.txt"  # 규칙 1: 새 대화에서 그 packet만 다시 받은 원문


def cli_packet(judge, p, blanks):
    """CLI로 받는 평가자(scripts/run_ai_judges.py)의 packet 하나를 호출 기록(calls.jsonl)으로 판정자 오류 처리 규칙에 맞춘다.
    형식 검사를 거친 시도(status ok·format_error)를 시각 순서로 보고, 첫 시도 = 처음 답, 둘째 시도 = 새 대화에서 다시 받은 답.
    호출 실패(error)와 속도 제한은 답이 아니므로 세지 않는다. 받은 적이 없으면 None."""
    log = os.path.join(VERDICTS_OUT, "raw", judge, "calls.jsonl")
    rs = [r for line in open(log, encoding="utf-8") if (r := json.loads(line)).get("packet") == p] if os.path.exists(log) else []
    # 개정 규칙(README 3.2절)의 재실행: 마지막 superseded 표시 뒤의 시도만 본다. 재실행은 답을 한 번만 받는다
    cut = max((i for i, r in enumerate(rs) if r.get("status") == "superseded"), default=-1)
    fresh = rs[cut] if cut >= 0 else None
    tries = [r for r in rs[cut + 1:] if r.get("status") in ("ok", "format_error")]
    header, ids = blanks[p]

    raw_dir = os.path.join(VERDICTS_OUT, "raw", judge)
    blank_path = os.path.join(VERIFY, "verdicts_test", p, "blank.csv")

    def one(r):
        # 받은 원문을 지금 검증 규칙(반복 쓰기 행 정규화 포함)으로 다시 검사한다. 원문이 없으면 실행 때의 기록을 쓴다
        name = f"packet_{p}.txt" if r["status"] == "ok" else f"packet_{p}.try{r.get('attempt')}.txt"
        path = os.path.join(raw_dir, name)
        notes, rows, recheck = [], None, False
        if os.path.exists(path):
            rows, errs = parse(read_text(path), blank_path, notes)
            errs = [f"형식 오류(CLI): {e}" for e in errs] if rows is not None else ["형식 오류(CLI): CSV를 찾지 못함"]
            ok, recheck = rows is not None and not errs, True
        else:
            errs = [f"형식 오류(CLI): {e}" for e in r.get("format_errors") or []]
            if r["status"] == "format_error" and not errs:
                errs = ["형식 오류(CLI): calls.jsonl에 내용 없음"]
            ok = r["status"] == "ok"
        if recheck and ok != (r["status"] == "ok"):
            notes.insert(0, f"실행 때 판정({r['status']})과 다름: 지금 검증 규칙으로 {'통과' if ok else '형식 오류'} (`{name}`)")
        return {"header": header, "ids": ids, "rows": rows if ok else None, "missing": [], "errors": [] if ok else errs, "notes": notes,
                "n_rows": len(ids) if ok else 0, "ok": ok, "cli": True, "time": r.get("time"), "warnings": r.get("warnings") or []}
    if fresh:
        return {"orig": one(tries[0]) if tries else None, "retry": None, "cli": True, "fresh": fresh, "header": header,
                "retry_file": "", "extra_tries": len(tries) - 1 if len(tries) > 1 else 0}
    if not tries:
        return None
    return {"orig": one(tries[0]), "retry": one(tries[1]) if len(tries) > 1 else None, "cli": True,
            "retry_file": f"CLI 두 번째 시도({tries[1].get('time')})" if len(tries) > 1 else f"run_ai_judges.py --judges {judge} --only packet_{p}",
            "extra_tries": len(tries) - 2 if len(tries) > 2 else 0}


def collect(blanks, include_excluded):
    """모든 세션의 원문을 검사한다. 반환: sessions.json, [(세션, 평가자, 상태 줄)], {(세션, 평가자): {packet: {orig, retry}}}"""
    sessions = json.load(open(os.path.join(CHAT, "sessions.json"), encoding="utf-8"))
    expected, excluded = sessions["judges"], sessions.get("excluded", {})
    cli = sessions.get("cli_judges", {})
    info, results = [], {}
    for sd in sorted(os.listdir(CHAT)):
        sdir = os.path.join(CHAT, sd)
        if not sd.startswith("session_") or not os.path.isdir(sdir):
            continue
        packets = json.load(open(os.path.join(sdir, "session.json"), encoding="utf-8"))["packets"]
        present = {m.group(1) for f in os.listdir(sdir) if (m := re.fullmatch(r"raw_(.+)\.txt", f))}
        for j in sorted(x for x in present if x.endswith("_chat")):
            info.append((sd, j, "CLI로 바꾸기 전에 채팅으로 받은 원문 보관본. 읽지 않음(채점에 쓰지 않음)"))
        origs = {x[:-5] for x in present if x.endswith("_orig")}
        for j in sorted(origs):
            info.append((sd, j, f"처음 답 보관본 `raw_{j}_orig.txt`가 있음: 폴더 전체를 새 대화에서 다시 받은 답(`raw_{j}.txt`)을 재요청본으로 본다(README 3.2절 개정)"))
        present = {x for x in present if not x.endswith(("_chat", "_orig")) and x not in cli}
        for j in cli:  # CLI 평가자: 원문 파일 대신 run_ai_judges.py의 호출 기록을 본다
            res = {p: r for p in packets if (r := cli_packet(j, p, blanks)) is not None}
            missing = [p for p in packets if p not in res]
            if missing:
                info.append((sd, j, f"CLI로 받음: 아직 받지 않은 packet {', '.join(missing)}"))
            if res:
                results[(sd, j)] = res
        for j in expected:
            if j not in present:
                info.append((sd, j, "원문 파일 없음"))
        for j in sorted(present):
            if j in excluded:
                if not include_excluded:
                    info.append((sd, j, "제외된 평가자, 읽지 않음"))
                    continue
                info.append((sd, j, "제외된 평가자: 검사만 하고 CSV는 쓰지 않음"))
            elif j not in expected:
                info.append((sd, j, f"평가자 목록({', '.join(expected)})에 없는 이름. 그래도 읽는다"))
            text = read_text(os.path.join(sdir, f"raw_{j}.txt"))
            if not text.strip():
                info.append((sd, j, "비어 있음"))
                continue
            orig, stray = evaluate_text(text, packets, blanks)
            if stray:
                info.append((sd, j, "이 폴더에 없는 판정 단위: " + ", ".join(stray[:20])))
            res = {}
            if j in origs:
                # 폴더 전체를 다시 받은 경우: 보관한 처음 답이 원문, 지금 raw 파일이 재요청본(모든 packet)
                first, _ = evaluate_text(read_text(os.path.join(sdir, f"raw_{j}_orig.txt")), packets, blanks)
                for p in packets:
                    res[p] = {"orig": first[p], "retry": orig[p], "retry_file": f"raw_{j}.txt", "replaced": True}
                results[(sd, j)] = res
                continue
            for p in packets:
                rp = os.path.join(sdir, RETRY.format(judge=j, num=p.split("_")[1]))
                retry = evaluate_text(read_text(rp), [p], blanks)[0][p] if os.path.exists(rp) and read_text(rp).strip() else None
                res[p] = {"orig": orig[p], "retry": retry, "retry_file": os.path.basename(rp)}
            results[(sd, j)] = res
    return sessions, info, results


def decide_packets(sessions, results):
    """판정자 오류 처리 규칙(README 3.2절)을 packet마다 적용한다. 반환: {(세션, 평가자, packet): (쓸 결과 또는 None, 상태, 규칙)}"""
    excluded = sessions.get("excluded", {})
    err_sessions = {}
    for (sd, j), res in results.items():
        # 개정 규칙의 재실행 packet은 이전 오류를 세지 않는다(재실행 결과는 그 packet에서만 판단)
        if any(r["orig"] and not r["orig"]["ok"] and not r.get("fresh") for r in res.values()):
            err_sessions.setdefault(j, set()).add(sd)
    out = {}
    for (sd, j), res in results.items():
        many = len(err_sessions.get(j, ())) >= 2
        for p, r in res.items():
            fr = r.get("fresh")
            if j in excluded:
                out[(sd, j, p)] = (None, "제외된 평가자(쓰지 않음)", "")
            elif fr and r["orig"] is None:
                out[(sd, j, p)] = (None, "재실행 대기", f"개정 규칙: 이전 결과를 옮겨 두고 새로 한 번 받기({fr.get('reason', '')})")
            elif fr and r["orig"]["ok"]:
                out[(sd, j, p)] = (r["orig"], "완료(재실행본 사용)", f"개정 규칙: 재실행 결과에 형식 오류 없음({fr.get('reason', '')})")
            elif fr:
                out[(sd, j, p)] = (None, "쓰지 않음 → 이 packet의 단위는 연구자 확인", "개정 규칙: 재실행도 형식 오류")
            elif r.get("replaced") and not many and r["retry"]["ok"]:
                out[(sd, j, p)] = (r["retry"], "완료(재요청본 사용)", f"규칙 1: 폴더 전체를 새 대화에서 다시 받은 `{r['retry_file']}` 사용(처음 답은 `_orig`로 보관)")
            elif r["orig"]["ok"]:
                out[(sd, j, p)] = (r["orig"], "완료", "")
            elif many:
                out[(sd, j, p)] = (None, "쓰지 않음 → 이 packet의 단위는 연구자 확인",
                                   f"규칙 2: {j}가 {len(err_sessions[j])}개 session({', '.join(sorted(err_sessions[j]))})에서 형식 오류")
            elif r["retry"] is None and r.get("cli"):
                out[(sd, j, p)] = (None, "다시 받기 대기",
                                   f"규칙 1: 새 대화에서 이 packet만 한 번 다시 받기(`{r['retry_file']}`)")
            elif r["retry"] is None:
                out[(sd, j, p)] = (None, "다시 받기 대기",
                                   f"규칙 1: 새 대화에서 이 packet만 한 번 다시 받아 `{r['retry_file']}`로 저장(원문은 그대로 둠)")
            elif r["retry"]["ok"]:
                out[(sd, j, p)] = (r["retry"], "완료(재요청본 사용)", f"규칙 1: 다시 받은 원문 `{r['retry_file']}` 사용")
            else:
                out[(sd, j, p)] = (None, "쓰지 않음 → 이 packet의 단위는 연구자 확인", "규칙 2: 다시 받아도 형식 오류")
    return out, err_sessions


def write_outputs(sessions, results, decisions, partial):
    """받아들인 packet만 CSV로 쓴다. 규칙 2로 쓰지 않는 packet은 CSV를 치우고 까닭을 적은 파일을 남긴다."""
    for (sd, j, p), (use, status, rule) in decisions.items():
        if j in sessions.get("excluded", {}):
            continue
        dest = os.path.join(VERDICTS_OUT, p, j + ".csv")
        marker = os.path.join(VERDICTS_OUT, p, j + ".rule2.txt")
        header = results[(sd, j)][p].get("header") or results[(sd, j)][p]["orig"]["header"]
        cli = results[(sd, j)][p].get("cli")
        if use is not None and cli:
            # CLI 평가자도 받아들인 시도의 원문을 지금 검증 규칙으로 다시 읽어 CSV를 쓴다(반복 쓰기 행 정규화가 반영됨)
            if use.get("rows"):
                write_csv(dest, header, use["rows"])
            for f in (marker, dest + ".rejected"):
                if os.path.exists(f):
                    os.remove(f)
            continue
        if use is not None:
            write_csv(dest, header, use["rows"])
            for f in (marker, dest + ".rejected"):
                if os.path.exists(f):
                    os.remove(f)
            continue
        if rule.startswith("규칙 2"):
            if os.path.exists(dest):
                os.replace(dest, dest + ".rejected")  # 채점에 쓰지 않는다(채점은 *.csv만 읽음)
            os.makedirs(os.path.dirname(marker), exist_ok=True)
            open(marker, "w", encoding="utf-8").write(f"{j} {p}: {status}. {rule}\n")
        elif cli:
            continue  # 다시 받기 대기: run_ai_judges.py는 형식 오류 시도의 CSV를 쓰지 않는다
        elif partial and results[(sd, j)][p]["orig"]["rows"]:
            write_csv(dest, header, results[(sd, j)][p]["orig"]["rows"])
        elif os.path.exists(dest):
            os.remove(dest)  # 다시 받기 대기: 예전 실행이 남긴 CSV를 채점에 쓰지 않는다(원문에서 다시 만들 수 있음)


def render_report(sd, info, results, decisions):
    L = [f"# {sd} 파싱 결과", ""]
    for s2, j, msg in info:
        if s2 == sd:
            L.append(f"- {j}: {msg}")
    for (s2, j), res in sorted(results.items()):
        if s2 != sd:
            continue
        for p, r in res.items():
            use, status, rule = decisions[(sd, j, p)]
            o = r["orig"]
            if o is None:
                L.append(f"- {j} · {p}: **{status}**" + (f" — {rule}" if rule else ""))
                continue
            where = f"CLI, 첫 시도 {o['time']}" if r.get("cli") else f"원문 행 {o['n_rows']}/{len(o['ids'])}"
            L.append(f"- {j} · {p}: **{status}** ({where})" + (f" — {rule}" if rule else ""))
            if r.get("cli") and use is not None and not os.path.exists(os.path.join(VERDICTS_OUT, p, j + ".csv")):
                L.append(f"  - 주의: 받아들인 시도가 있지만 `{p}/{j}.csv`가 없음")
            for x in (use or {}).get("warnings") or []:
                L.append(f"  - CLI 경고: {x}")
            if r.get("extra_tries"):
                L.append(f"  - 규칙 밖 추가 시도 {r['extra_tries']}번(세 번째 이후 시도는 쓰지 않음)")
            kinds = error_kinds(o)
            if kinds:
                L.append(f"  - 원문 형식 오류: {', '.join(kinds)}")
            if o["missing"]:
                L.append(f"  - 빠진 판정 단위: {', '.join(o['missing'][:30])}{' …' if len(o['missing']) > 30 else ''}")
            for x in o["errors"][:20]:
                L.append(f"  - {x}")
            for x in o["notes"][:20]:
                L.append(f"  - {x}")
            if r["retry"] is not None:
                rk = error_kinds(r["retry"])
                L.append(f"  - 재요청본 `{r['retry_file']}`: " + ("형식 오류 없음" if not rk else "형식 오류: " + ", ".join(rk)))
    return "\n".join(L) + "\n"


def render_summary(sessions, decisions, err_sessions):
    """eval/test/chat/judge_errors.md: 판정자 오류 처리 규칙에 해당하는 packet 목록."""
    L = ["# 판정자 오류 처리 현황", "", "<!-- scripts/parse_ai_logs.py --chat이 만든 파일. 규칙은 eval/test/README.md 3.2절. -->", "",
         "| 평가자 | 형식 오류가 난 session |", "|---|---|"]
    for j in sessions["judges"] + list(sessions.get("cli_judges", {})):
        L.append(f"| {j} | {', '.join(sorted(err_sessions.get(j, ()))) or '없음'} |")
    L += ["", "| session | 평가자 | packet | 상태 | 규칙 |", "|---|---|---|---|---|"]
    rows = [(k, v) for k, v in sorted(decisions.items()) if v[2]]
    for (sd, j, p), (_, status, rule) in rows:
        L.append(f"| {sd} | {j} | {p} | {status} | {rule} |")
    if not rows:
        L.append("| — | — | — | 규칙에 해당하는 packet 없음 | |")
    return "\n".join(L) + "\n"


def run_chat(session=None, partial=False, include_excluded=False):
    blanks = {}
    for d in sorted(os.listdir(os.path.join(VERIFY, "verdicts_test"))):
        b = os.path.join(VERIFY, "verdicts_test", d, "blank.csv")
        if os.path.exists(b):
            blanks[d] = read_blank(b)
    # 규칙 2(두 개 이상의 session에서 오류)를 보려면 모든 세션을 검사해야 한다. --session은 보고서 출력만 줄인다
    sessions, info, results = collect(blanks, include_excluded)
    decisions, err_sessions = decide_packets(sessions, results)
    write_outputs(sessions, results, decisions, partial)
    ok = True
    for sd in sorted({k[0] for k in results} | {i[0] for i in info}):
        text = render_report(sd, info, results, decisions)
        open(os.path.join(CHAT, sd, "parse_report.md"), "w", encoding="utf-8").write(text)
        if not session or sd == session:
            print(text)
    open(os.path.join(CHAT, "judge_errors.md"), "w", encoding="utf-8").write(render_summary(sessions, decisions, err_sessions))
    for (sd, j, p), (use, status, rule) in decisions.items():
        if (not session or sd == session) and use is None and j not in sessions.get("excluded", {}):
            ok = False
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw", nargs="?")
    ap.add_argument("--blank")
    ap.add_argument("--out")
    ap.add_argument("--judge", help="verdicts_test/raw/<평가자>/packet_test_NN.txt 전부를 검증해 test_NN/<평가자>.csv로 쓴다")
    ap.add_argument("--chat", action="store_true", help="eval/test/chat/session_*/raw_<평가자>.txt를 packet별 CSV로 나눈다")
    ap.add_argument("--session", help="--chat: 세션 폴더 하나만(예: session_01)")
    ap.add_argument("--partial", action="store_true", help="--chat: 빠진 단위가 있어도 받은 행만 CSV로 쓴다")
    ap.add_argument("--include-excluded", action="store_true", help="--chat: 제외한 평가자(sessions.json excluded)의 원문도 검사한다(CSV는 쓰지 않음)")
    a = ap.parse_args()
    if a.chat:
        sys.exit(0 if run_chat(a.session, a.partial, a.include_excluded) else 1)
    results = []
    if a.judge:
        d = os.path.join(VERIFY, "verdicts_test", "raw", a.judge)
        for f in sorted(os.listdir(d)):
            m = re.fullmatch(r"packet_(test_\d+)\.txt", f)
            if m:
                results.append(parse_file(os.path.join(d, f), os.path.join(VERIFY, "verdicts_test", m.group(1), "blank.csv"),
                                          os.path.join(VERIFY, "verdicts_test", m.group(1), a.judge + ".csv")))
    else:
        results.append(parse_file(a.raw, a.blank, a.out))
    print(json.dumps(results, ensure_ascii=False, indent=1))
    sys.exit(0 if all(r["ok"] for r in results) else 1)


if __name__ == "__main__":
    main()

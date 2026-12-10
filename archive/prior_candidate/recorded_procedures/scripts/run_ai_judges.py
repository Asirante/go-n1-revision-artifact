#!/usr/bin/env python3
"""AI 평가자에게 시험 세트 판정 자료를 보내 판정을 받는다. 판정은 외부 AI가 한다(이 스크립트는 실행 도구).

입력: feasibility/verify/packet_test_*.md, feasibility/verify/ai_prompt_v1_1.md, eval/test/judges.yaml
출력(평가자마다):
  feasibility/verify/verdicts_test/raw/<평가자>/packet_test_NN.txt       응답 원문(받아들인 시도). 앞선 실패 시도는 .tryK.txt
  feasibility/verify/verdicts_test/raw/<평가자>/packet_test_NN.cli.txt   CLI 표준 출력 전체(통계·이벤트, CLI 백엔드만)
  feasibility/verify/verdicts_test/raw/<평가자>/calls.jsonl              호출 기록(시도마다 한 줄)
  feasibility/verify/verdicts_test/raw/<평가자>/summary.tsv              packet별 상태·경고
  feasibility/verify/verdicts_test/test_NN/<평가자>.csv                   검증을 통과한 판정(scripts/parse_ai_logs.py)

usage:
  python3 scripts/run_ai_judges.py [--judges a,b] [--backend cli|api] [--only packet_test_01[,packet_test_02]] [--dry-run]
  python3 scripts/run_ai_judges.py --judges gpt5-6luna --only test_05,test_14 --fresh --reason "…"   # 개정 규칙의 재실행(README 3.2절)
  python3 scripts/run_ai_judges.py --calibrate [--judges a,b]      # packet3.md(1~3차 20건)로 조건 확인
  python3 scripts/run_ai_judges.py --check-models                   # API 모델 목록에 모델 ID가 있는지(.env 키 필요)

규칙: packet 하나당 새 대화로 한 번 호출한다(이전 packet 결과를 넣지 않음). 이미 받은 packet은 건너뛴다.
형식 오류(판정 단위 누락 등)는 같은 프롬프트로 새 대화에서 최대 format_retries번(기본 1, README 3.2절 규칙 1) 다시 요청한다. 속도 제한은 rate_limit_waits만큼
기다리며 다시 시도하고, 그래도 막히거나 긴 한도(하루 한도 등)면 진행 상황을 저장하고 멈춘다(종료 코드 75).
API 키(.env)는 어떤 로그·출력에도 남기지 않는다.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import yaml

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import parse_ai_logs  # noqa: E402

VERIFY = os.path.join(ROOT, "feasibility", "verify")
# 시험용: JUDGES_CONFIG, JUDGES_OUT(verdicts_test 대신 쓸 폴더)으로 설정과 출력 위치를 바꿀 수 있다
VDIR = os.environ.get("JUDGES_OUT") or os.path.join(VERIFY, "verdicts_test")
CONFIG = os.environ.get("JUDGES_CONFIG") or os.path.join(ROOT, "eval", "test", "judges.yaml")
PROMPT = os.path.join(VERIFY, "ai_prompt_v1_1.md")
GUIDE = os.path.join(ROOT, "docs", "labeling-guide.md")
CALIB = os.path.join(ROOT, "eval", "test", "calibration")
EXIT_BLOCKED = 75


# ───────────────────────── 비밀값 ─────────────────────────

SECRETS = []


def load_env():
    """.env의 KEY=VALUE를 읽는다(환경 변수가 이미 있으면 그대로). 값은 SECRETS에 넣어 출력에서 가린다."""
    env = {}
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip().removeprefix("export ").strip()] = v.strip().strip("'\"")
    for k in ("GEMINI_API_KEY", "OPENAI_API_KEY"):
        v = os.environ.get(k) or env.get(k)
        if v:
            env[k] = v
            SECRETS.append(v)
    return env


def redact(s):
    s = str(s)
    for v in SECRETS:
        if v:
            s = s.replace(v, "***")
    return re.sub(r"(key=)[A-Za-z0-9_\-]{10,}", r"\1***", s)


def now():
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


# ───────────────────────── 프롬프트 ─────────────────────────

def prompt_text(cfg, packet_path, blank_path):
    """AI 평가자에게 보내는 전체 텍스트: 프롬프트 절 + (판정 기준 원문) + 판정 자료 + 빈 입력표."""
    p = open(PROMPT, encoding="utf-8").read()
    body = p.split("## 프롬프트", 1)[1].strip()
    parts = [body]
    if cfg.get("attach_guide"):
        parts.append("=== 첨부: 판정 기준 원문 (docs/labeling-guide.md) ===\n" + open(GUIDE, encoding="utf-8").read())
    parts.append(f"=== 첨부: 판정 자료 ({os.path.basename(packet_path)}) ===\n" + open(packet_path, encoding="utf-8").read())
    parts.append(f"=== 첨부: 빈 입력표 (blank.csv) ===\n" + open(blank_path, "rb").read().decode("utf-8-sig"))
    parts.append("위 빈 입력표를 채운 CSV만 출력하라.")
    return "\n\n".join(parts)


def est_tokens(text):
    """토큰 수 대략치: ASCII 4자당 1, 그 밖(한글 등) 1자당 0.8."""
    a = sum(1 for c in text if ord(c) < 128)
    return int(a / 4 + (len(text) - a) * 0.8)


# ───────────────────────── 오류 분류 ─────────────────────────

class RateLimited(Exception):
    def __init__(self, msg, long=False):
        super().__init__(msg)
        self.long = long


LONG_PAT = re.compile(r"(per.?day|daily|usage limit|try again (at|in \d+ ?h)|quota.*(exhausted|exceeded)|RESOURCE_EXHAUSTED.*day|plan limit)", re.I)
RATE_PAT = re.compile(r"(429|rate.?limit|usage limit|hit your .*limit|too many requests|RESOURCE_EXHAUSTED|quota|overloaded|503|UNAVAILABLE|capacity)", re.I)


def classify_failure(text):
    if RATE_PAT.search(text or ""):
        raise RateLimited(redact(text[-500:]), long=bool(LONG_PAT.search(text)))


# ───────────────────────── 백엔드 ─────────────────────────

def find_key(obj, pred, path=""):
    """중첩 JSON에서 pred(key, value)를 만족하는 (경로, 값)들."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if pred(k, v):
                out.append((path + "." + k, v))
            out += find_key(v, pred, path + "." + k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += find_key(v, pred, f"{path}[{i}]")
    return out


def call_cli_gemini(cfg, judge, prompt, workdir, timeout):
    alias = "judge-" + judge["name"]
    settings = {"modelConfigs": {"customAliases": {alias: {"modelConfig": {
        "model": judge["model"], "generateContentConfig": {"thinkingConfig": judge.get("thinking", {})}}}}}}
    os.makedirs(os.path.join(workdir, ".gemini"), exist_ok=True)
    json.dump(settings, open(os.path.join(workdir, ".gemini", "settings.json"), "w"), indent=1)
    c = cfg["cli"]["gemini"]
    cmd = c["command"] + ["-m", alias] + c["args"] + ["-p", "위 지시에 따라 CSV만 출력하라."]
    p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=workdir, timeout=timeout)
    raw_out = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else "")
    if p.returncode != 0:
        classify_failure(p.stdout + p.stderr)
        raise RuntimeError(f"gemini CLI 종료 코드 {p.returncode}: {redact(p.stderr[-800:])}")
    data = json.loads(p.stdout[p.stdout.find("{"):])
    stats = data.get("stats", {})
    models = sorted((stats.get("models") or {}).keys())
    thoughts = [v for _, v in find_key(stats, lambda k, v: "thought" in k.lower() and isinstance(v, (int, float)))]
    inp = [v for _, v in find_key(stats, lambda k, v: k in ("prompt", "input", "promptTokenCount") and isinstance(v, (int, float)))]
    outp = [v for _, v in find_key(stats, lambda k, v: k in ("candidates", "output", "candidatesTokenCount") and isinstance(v, (int, float)))]
    return {"text": data.get("response", ""), "cli_stdout": raw_out, "actual_models": models,
            "thought_tokens": sum(thoughts) if thoughts else None, "input_tokens": sum(inp) if inp else None,
            "output_tokens": sum(outp) if outp else None, "tool_calls": (stats.get("tools") or {}).get("totalCalls")}


def call_cli_codex(cfg, judge, prompt, workdir, timeout):
    c = cfg["cli"]["openai"]
    last = os.path.join(workdir, "last_message.txt")
    effort = judge.get("thinking", {}).get("reasoning_effort")
    cmd = c["command"] + c["args"] + ["-m", judge["model"], "-C", workdir, "-o", last]
    if effort:
        cmd += ["-c", f'model_reasoning_effort="{effort}"']
    cmd += ["-"]
    p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=workdir, timeout=timeout)
    raw_out = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else "")
    events = []
    for line in p.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    errs = [e for e in events if "error" in str(e.get("type", "")) or e.get("type") in ("turn.failed",)]
    if p.returncode != 0 or (errs and not os.path.exists(last)):
        classify_failure(p.stdout + p.stderr)
        raise RuntimeError(f"codex 종료 코드 {p.returncode}: {redact((p.stderr or json.dumps(errs, ensure_ascii=False))[-800:])}")
    usage = {}
    for e in events:
        if e.get("type") == "turn.completed" and isinstance(e.get("usage"), dict):
            for k, v in e["usage"].items():
                if isinstance(v, (int, float)):
                    usage[k] = usage.get(k, 0) + v
    models = sorted({v for _, v in find_key(events, lambda k, v: k == "model" and isinstance(v, str))})
    tools = sum(1 for _, v in find_key(events, lambda k, v: k == "type" and v in ("command_execution", "web_search", "mcp_tool_call", "file_change")))
    reasoning = [v for k, v in usage.items() if "reasoning" in k]
    return {"text": open(last, encoding="utf-8").read() if os.path.exists(last) else "", "cli_stdout": raw_out,
            "actual_models": models, "thought_tokens": sum(reasoning) if reasoning else None,
            "input_tokens": usage.get("input_tokens"), "output_tokens": usage.get("output_tokens"), "tool_calls": tools, "usage": usage}


def http_json(url, body, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **headers}, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")
        if e.code in (429, 503):
            raise RateLimited(redact(f"HTTP {e.code}: {msg[-500:]}"), long=bool(LONG_PAT.search(msg)))
        raise RuntimeError(redact(f"HTTP {e.code}: {msg[-800:]}"))


def call_api_gemini(cfg, judge, prompt, env, timeout):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{judge['model']}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"thinkingConfig": judge.get("thinking", {})}}
    data = http_json(url, body, {"x-goog-api-key": env["GEMINI_API_KEY"]}, timeout)
    parts = ((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    u = data.get("usageMetadata", {})
    return {"text": text, "api_response_meta": {k: v for k, v in data.items() if k != "candidates"},
            "finish_reason": (data.get("candidates") or [{}])[0].get("finishReason"),
            "actual_models": [data.get("modelVersion")] if data.get("modelVersion") else [],
            "thought_tokens": u.get("thoughtsTokenCount"), "input_tokens": u.get("promptTokenCount"),
            "output_tokens": u.get("candidatesTokenCount"), "tool_calls": 0}


def call_api_openai(cfg, judge, prompt, env, timeout):
    body = {"model": judge["model"], "input": prompt}
    if judge.get("thinking", {}).get("reasoning_effort"):
        body["reasoning"] = {"effort": judge["thinking"]["reasoning_effort"]}
    data = http_json("https://api.openai.com/v1/responses", body, {"Authorization": "REDACTED_35e5a9632e18" + env["OPENAI_API_KEY"]}, timeout)
    text = "".join(c.get("text", "") for o in data.get("output", []) if o.get("type") == "message"
                   for c in o.get("content", []) if c.get("type") == "output_text")
    u = data.get("usage") or {}
    return {"text": text, "api_response_meta": {k: v for k, v in data.items() if k not in ("output", "instructions")},
            "finish_reason": data.get("status") + (f"/{data['incomplete_details']}" if data.get("incomplete_details") else ""),
            "actual_models": [data.get("model")] if data.get("model") else [],
            "thought_tokens": (u.get("output_tokens_details") or {}).get("reasoning_tokens"),
            "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"), "tool_calls": 0}


def call(cfg, judge, prompt, env):
    timeout = cfg.get("timeout_sec", 1800)
    backend, prov = judge["backend"], judge["provider"]
    if backend == "api":
        key = "GEMINI_API_KEY" if prov == "gemini" else "OPENAI_API_KEY"
        if not env.get(key):
            raise SystemExit(f"{key}가 .env에 없다(API 백엔드)")
        return (call_api_gemini if prov == "gemini" else call_api_openai)(cfg, judge, prompt, env, timeout)
    work = tempfile.mkdtemp(prefix="judge-")  # 매번 빈 작업 폴더 = 새 대화, 저장소 파일에 접근하지 않게
    try:
        return (call_cli_gemini if prov == "gemini" else call_cli_codex)(cfg, judge, prompt, work, timeout)
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ───────────────────────── 경고 ─────────────────────────

def warnings_for(judge, res):
    w = []
    want = judge["model"]
    models = [m for m in res.get("actual_models") or [] if m]
    if not models:
        if judge.get("provider") == "openai" and judge.get("backend") == "cli":
            # codex exec --json 이벤트(thread/turn/item/usage)에는 모델 필드가 없고, --ephemeral이라 세션 기록(turn_context)도 남지 않는다
            w.append("실제 모델 이름을 응답에서 확인할 수 없음(Codex --json 이벤트에 모델 필드 없음, --ephemeral로 세션 기록 없음)")
        else:
            w.append("실제 모델 이름을 응답에서 확인할 수 없음")
    elif not any(m == want or m.startswith(want) or m.endswith("/" + want) for m in models):
        w.append(f"실제 모델이 지정과 다름: {models}")
    elif len(models) > 1:
        w.append(f"여러 모델이 쓰임(CLI 보조 모델일 수 있음): {models}")
    t = res.get("thought_tokens")
    if t is None:
        w.append("사고 토큰 사용량을 확인할 수 없음")
    elif t == 0:
        w.append("사고 토큰 0: 사고가 쓰이지 않은 것으로 보임")
    if res.get("tool_calls"):
        w.append(f"도구 호출 {res['tool_calls']}회(채팅 조건과 다를 수 있음)")
    if res.get("finish_reason") and not str(res["finish_reason"]).upper().startswith(("STOP", "COMPLETED")):
        w.append(f"응답 종료 상태: {res['finish_reason']}")
    return w


# ───────────────────────── 실행 ─────────────────────────

def judges_from(cfg, names, backend):
    out = []
    for n in names:
        j = dict(cfg["judges"][n])
        j["name"] = n
        if backend:
            j["backend"] = backend
        out.append(j)
    return out


def thinking_desc(j):
    return ", ".join(f"{k}={v}" for k, v in (j.get("thinking") or {}).items()) or "(없음)"


def packet_log(raw_dir, label):
    """이 packet의 호출 기록 중 마지막 재실행 표시(status superseded) 뒤의 것과, 재실행 중인지 여부."""
    log = os.path.join(raw_dir, "calls.jsonl")
    rs = [r for line in open(log, encoding="utf-8") if (r := json.loads(line)).get("packet") == label] if os.path.exists(log) else []
    cut = max((i for i, r in enumerate(rs) if r.get("status") == "superseded"), default=-1)
    return rs[cut + 1:], cut >= 0


def answered_tries(raw_dir, label):
    """이 packet에서 형식 검사까지 간 시도(ok·format_error) 수(마지막 재실행 표시 뒤). 호출 실패와 속도 제한은 세지 않는다."""
    return sum(1 for r in packet_log(raw_dir, label)[0] if r.get("status") in ("ok", "format_error"))


def supersede(judge, label, raw_dir, reason):
    """개정 규칙(README 3.2절)의 재실행: 이 packet의 이전 결과(원문·CLI 출력·CSV·규칙 2 표시)를
    raw/<평가자>/superseded/<packet>/<시각>/으로 옮기고, calls.jsonl에 status superseded 한 줄을 남긴다.
    이후 이 packet은 답을 한 번만 받는다(다시 받기 없음)."""
    stamp = dt.datetime.now().strftime("%Y%m%dT%H%M%S")
    dest = os.path.join(raw_dir, "superseded", label, stamp)
    moved = []
    names = [f for f in os.listdir(raw_dir) if f.startswith(f"packet_{label}.")] if os.path.isdir(raw_dir) else []
    extra = [os.path.join(VDIR, label, judge + x) for x in (".csv", ".csv.rejected", ".rule2.txt")]
    for src in [os.path.join(raw_dir, f) for f in names] + extra:
        if os.path.exists(src):
            os.makedirs(dest, exist_ok=True)
            shutil.move(src, os.path.join(dest, os.path.basename(src)))
            moved.append(os.path.relpath(src, ROOT))
    os.makedirs(raw_dir, exist_ok=True)
    with open(os.path.join(raw_dir, "calls.jsonl"), "a", encoding="utf-8") as log:
        log.write(json.dumps({"time": now(), "judge": judge, "packet": label, "status": "superseded", "reason": reason,
                              "moved_to": os.path.relpath(dest, ROOT), "moved": moved}, ensure_ascii=False) + "\n")
    print(f"[{judge}] {label}: 이전 결과 {len(moved)}개를 {os.path.relpath(dest, ROOT)}로 옮기고 새로 받는다")


def run_one(cfg, judge, env, packet_path, blank_path, raw_dir, csv_out, label, max_answers=None):
    """packet 하나. 받아들인 결과 dict 또는 None(형식 오류가 남음). max_answers: 이번에 받을 수 있는 답의 수(규칙 1)."""
    os.makedirs(raw_dir, exist_ok=True)
    prompt = prompt_text(cfg, packet_path, blank_path)
    phash = hashlib.sha256(prompt.encode()).hexdigest()
    log = open(os.path.join(raw_dir, "calls.jsonl"), "a", encoding="utf-8")
    waits = list(cfg.get("rate_limit_waits", [60, 180, 600]))
    attempts = 1 + cfg.get("format_retries", 1)
    if max_answers is not None:
        attempts = min(attempts, max_answers)
    final = None
    for k in range(1, attempts + 1):
        rate_tries = 0
        while True:
            t0 = time.time()
            rec = {"time": now(), "judge": judge["name"], "packet": label, "attempt": k, "retry": k > 1, "backend": judge["backend"],
                   "model": judge["model"], "thinking": judge.get("thinking"), "prompt_sha256": phash, "prompt_chars": len(prompt)}
            try:
                res = call(cfg, judge, prompt, env)
            except RateLimited as e:
                rec.update({"status": "rate_limited", "error": str(e), "long_block": e.long, "wait_index": rate_tries})
                log.write(json.dumps(rec, ensure_ascii=False) + "\n")
                log.flush()
                if e.long or rate_tries >= len(waits):
                    print(f"  [{judge['name']}] {label}: 사용 한도에 막힘 → 진행 상황을 저장하고 멈춘다", file=sys.stderr)
                    sys.exit(EXIT_BLOCKED)
                print(f"  [{judge['name']}] {label}: 속도 제한, {waits[rate_tries]}초 기다린다", file=sys.stderr)
                time.sleep(waits[rate_tries])
                rate_tries += 1
                continue
            except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
                rec.update({"status": "error", "error": redact(e)[-800:], "sec": round(time.time() - t0, 1)})
                log.write(json.dumps(rec, ensure_ascii=False) + "\n")
                log.flush()
                res = None
            break
        if res is None:
            continue
        name = f"packet_{label}"
        raw_path = os.path.join(raw_dir, f"{name}.try{k}.txt")
        open(raw_path, "w", encoding="utf-8").write(res["text"])
        if res.get("cli_stdout"):
            open(os.path.join(raw_dir, f"{name}.try{k}.cli.txt"), "w", encoding="utf-8").write(redact(res["cli_stdout"]))
        rows, errors = parse_ai_logs.parse(res["text"], blank_path)
        warn = warnings_for(judge, res)
        rec.update({"status": "ok" if rows is not None and not errors else "format_error", "sec": round(time.time() - t0, 1),
                    "actual_models": res.get("actual_models"), "input_tokens": res.get("input_tokens"),
                    "output_tokens": res.get("output_tokens"), "thought_tokens": res.get("thought_tokens"),
                    "tool_calls": res.get("tool_calls"), "finish_reason": res.get("finish_reason"), "usage": res.get("usage"),
                    "warnings": warn, "format_errors": errors[:20], "raw": os.path.relpath(raw_path, ROOT)})
        log.write(json.dumps(rec, ensure_ascii=False) + "\n")
        log.flush()
        if rec["status"] == "ok":
            # 받아들인 시도를 packet_test_NN.txt(.cli.txt)로 둔다. 앞선 시도는 .tryK로 남는다
            shutil.move(raw_path, os.path.join(raw_dir, f"packet_{label}.txt"))
            cli = os.path.join(raw_dir, f"packet_{label}.try{k}.cli.txt")
            if os.path.exists(cli):
                shutil.move(cli, os.path.join(raw_dir, f"packet_{label}.cli.txt"))
            header, _ = parse_ai_logs.read_blank(blank_path)
            parse_ai_logs.write_csv(csv_out, header, rows)
            final = rec
            for x in warn:
                print(f"  경고 [{judge['name']}] {label}: {x}", file=sys.stderr)
            break
        print(f"  [{judge['name']}] {label}: 형식 오류({'; '.join(errors[:3])}), 다시 요청 {k}/{attempts - 1}", file=sys.stderr)
    log.close()
    summary(raw_dir)
    return final


def summary(raw_dir):
    """calls.jsonl에서 packet별 마지막 상태와 경고를 summary.tsv로 쓴다."""
    last = {}
    for line in open(os.path.join(raw_dir, "calls.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r["status"] != "rate_limited":
            last.setdefault(r["packet"], []).append(r)
    with open(os.path.join(raw_dir, "summary.tsv"), "w", encoding="utf-8") as f:
        f.write("packet\tstatus\tattempts\tmodel\tactual_models\tthinking\tinput_tokens\toutput_tokens\tthought_tokens\twarnings\n")
        for p, rs in sorted(last.items()):
            r = rs[-1]
            f.write("\t".join(str(x) for x in [p, r["status"], len(rs), r["model"], ",".join(r.get("actual_models") or []),
                                                json.dumps(r.get("thinking"), ensure_ascii=False), r.get("input_tokens"), r.get("output_tokens"),
                                                r.get("thought_tokens"), " / ".join(r.get("warnings") or [])]) + "\n")


def packets(only):
    out = []
    want = {x.strip().removeprefix("packet_") for x in only.split(",")} if only else None
    for f in sorted(os.listdir(VERIFY)):
        m = re.fullmatch(r"packet_(test_\d+)\.md", f)
        if m and (not want or m.group(1) in want):
            # 빈 입력표는 언제나 원래 자리(feasibility/verify/verdicts_test)에서 읽는다
            out.append((m.group(1), os.path.join(VERIFY, f), os.path.join(VERIFY, "verdicts_test", m.group(1), "blank.csv")))
    return out


def dry_run(cfg, judges, pk, env):
    print(f"packet {len(pk)}개: {', '.join(p[0] for p in pk)}")
    total = {}
    for label, pp, bp in pk:
        t = est_tokens(prompt_text(cfg, pp, bp))
        n = len(parse_ai_logs.read_blank(bp)[1])
        total[label] = (t, n)
        print(f"  {label}: 입력 약 {t:,} 토큰(±30%), 판정 단위 {n}개")
    for j in judges:
        pr = j.get("price_per_mtok", {})
        print(f"\n[{j['name']}] 채팅 조건: {j.get('chat')}\n  백엔드 {j['backend']} · 모델 {j['model']} · 사고 {thinking_desc(j)} · 확인됨 {j.get('confirmed')}")
        print(f"  넣지 않은 설정: {'; '.join(j.get('unsupported', []))}")
        if j["backend"] == "cli":
            prog = cfg["cli"]["gemini" if j["provider"] == "gemini" else "openai"]["command"]
            print(f"  CLI: {' '.join(prog)} (구독 로그인 사용, 비용은 구독 한도에서 차감)")
        else:
            key = "GEMINI_API_KEY" if j["provider"] == "gemini" else "OPENAI_API_KEY"
            print(f"  API 키 {key}: {'있음' if env.get(key) else '없음'}")
        tin = sum(t for t, _ in total.values())
        out_lo = sum(n * 40 for _, n in total.values())  # 판정 단위 한 줄 ≈ 40 토큰
        think_lo, think_hi = 2000 * len(total), 40000 * len(total)
        if pr:
            lo = (tin * 0.7 * pr["input"] + (out_lo + think_lo) * pr["output"]) / 1e6
            hi = (tin * 1.3 * pr["input"] + (out_lo * 2 + think_hi) * pr["output"]) / 1e6
            print(f"  API로 돌릴 때 예상 비용: ${lo:.2f} ~ ${hi:.2f} (입력 ±30%, 사고 토큰 packet당 2천~4만 가정, 형식 재요청 제외. {pr.get('note', '')})")


def run(cfg, judges, pk, env, fresh_reason=None):
    for j in judges:
        raw_dir = os.path.join(VDIR, "raw", j["name"])
        for label, pp, bp in pk:
            if fresh_reason:
                supersede(j["name"], label, raw_dir, fresh_reason)
            out = os.path.join(VDIR, label, j["name"] + ".csv")
            if os.path.exists(out) and os.path.exists(os.path.join(raw_dir, f"packet_{label}.txt")):
                print(f"[{j['name']}] {label}: 이미 받음, 건너뜀")
                continue
            # 판정자 오류 처리 규칙(eval/test/README.md 3.2절): packet마다 처음 답 + 새 대화에서 다시 받은 답 1번까지.
            # 규칙 2로 쓰지 않기로 한 packet(parse_ai_logs.py --chat이 <평가자>.rule2.txt를 남김)은 더 받지 않는다
            if os.path.exists(os.path.join(VDIR, label, j["name"] + ".rule2.txt")):
                print(f"[{j['name']}] {label}: 규칙 2로 쓰지 않는 packet, 건너뜀")
                continue
            limit = 1 if packet_log(raw_dir, label)[1] else 1 + cfg.get("format_retries", 1)  # 재실행은 한 번만
            left = limit - answered_tries(raw_dir, label)
            if left <= 0:
                print(f"[{j['name']}] {label}: 답을 이미 {limit}번 받았고 모두 형식 오류, 건너뜀(연구자 확인)")
                continue
            print(f"[{j['name']}] {label}: {j['backend']} {j['model']} ({thinking_desc(j)}) 호출")
            r = run_one(cfg, j, env, pp, bp, raw_dir, out, label, max_answers=left)
            print(f"[{j['name']}] {label}: {'완료' if r else '실패(형식 오류가 남음, calls.jsonl 참고)'}")


# ───────────────────────── 조건 확인(--calibrate) ─────────────────────────

def calibrate(cfg, judges, env):
    """packet3.md(1~3차 20건)를 돌려 확정 판정·3차 채팅 판정과의 일치 수를 낸다."""
    sys.path.insert(0, os.path.join(ROOT, "eval", "test"))
    from score_test import read_csv, parse_row  # noqa: E402
    packet = os.path.join(VERIFY, "packet3.md")
    blank = os.path.join(VERIFY, "verdicts3", "blank3.csv")
    ids = parse_ai_logs.read_blank(blank)[1]
    truth = {r["id"]: r["verdict"] for r in csv.DictReader(open(os.path.join(ROOT, "feasibility", "reviewed_v3.csv"), encoding="utf-8"))}
    res3 = {}
    for r in read_csv(os.path.join(VERIFY, "verdicts3", "my_verdicts3_disputed.csv")):
        v = parse_row(r)["verdict"]
        if v:
            res3[r.get("case_id") or r.get("사례 id")] = v
    lines = ["# 조건 확인: packet3.md(1~3차 20건) 자동 실행", "", f"- 실행: {now()}", "- 확정 판정: reviewed_v3.csv(판정 기준 v1.1). 3차 연구자 결정: verdicts3/my_verdicts3_disputed.csv",
             "- 주의: 1~3차 채팅은 판정 기준 v0 프롬프트로 판정했고, 자동 실행은 ai_prompt_v1_1.md(판정 기준 v1.1)를 쓴다", "",
             "| 평가자 | 모델·사고 | 확정 판정과 일치 | 3차 연구자 결정과 일치 | 같은 이름의 3차 채팅 판정과 일치 | 경고 |", "|---|---|---:|---:|---:|---|"]
    for j in judges:
        d = os.path.join(CALIB, j["name"])
        out = os.path.join(d, "packet3.csv")
        rec = None
        if not os.path.exists(out):
            rec = run_one(cfg, j, env, packet, blank, d, out, "packet3")
        else:
            print(f"[{j['name']}] packet3: 이미 받음, 건너뜀")
        if not os.path.exists(out):
            lines.append(f"| {j['name']} | {j['model']} {thinking_desc(j)} | 실패 | | | |")
            continue
        auto = {r["case_id"]: parse_row(r)["verdict"] for r in read_csv(out)}
        a1 = sum(1 for i in ids if auto.get(i) and auto.get(i) == truth.get(i))
        a2 = sum(1 for i in res3 if auto.get(i) == res3[i])
        chat_path = os.path.join(VERIFY, "verdicts3", j["name"] + ".csv")
        a3 = "—"
        if os.path.exists(chat_path):
            chat = {(r.get("case_id") or ""): parse_row(r)["verdict"] for r in read_csv(chat_path)}
            a3 = f"{sum(1 for i in ids if auto.get(i) and auto.get(i) == chat.get(i))}/{len(ids)}"
        warn = ""
        if rec is None and os.path.exists(os.path.join(d, "calls.jsonl")):
            ok = [json.loads(x) for x in open(os.path.join(d, "calls.jsonl"), encoding="utf-8") if '"status": "ok"' in x]
            warn = " / ".join(ok[-1].get("warnings") or []) if ok else ""
        elif rec:
            warn = " / ".join(rec.get("warnings") or [])
        lines.append(f"| {j['name']} | {j['model']} {thinking_desc(j)} | {a1}/{len(ids)} | {a2}/{len(res3)} | {a3} | {warn} |")
    os.makedirs(CALIB, exist_ok=True)
    open(os.path.join(CALIB, "summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


# ───────────────────────── 모델 목록 확인 ─────────────────────────

def check_models(cfg, judges, env):
    for j in judges:
        if j["provider"] == "gemini":
            if not env.get("GEMINI_API_KEY"):
                print(f"[{j['name']}] GEMINI_API_KEY 없음: 확인하지 못함")
                continue
            req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
                                         headers={"x-goog-api-key": env["GEMINI_API_KEY"]})
            names = [m["name"].removeprefix("models/") for m in json.loads(urllib.request.urlopen(req, timeout=60).read())["models"]]
        else:
            if not env.get("OPENAI_API_KEY"):
                print(f"[{j['name']}] OPENAI_API_KEY 없음: 확인하지 못함")
                continue
            req = urllib.request.Request("https://api.openai.com/v1/models", headers={"Authorization": "REDACTED_35e5a9632e18" + env["OPENAI_API_KEY"]})
            names = [m["id"] for m in json.loads(urllib.request.urlopen(req, timeout=60).read())["data"]]
        near = [n for n in names if j["model"].split("-")[1] in n][:8]
        print(f"[{j['name']}] {j['model']}: {'있음' if j['model'] in names else '없음'} (비슷한 ID: {near})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--judges", help="평가자 이름(쉼표). 기본은 judges.yaml의 default_judges")
    ap.add_argument("--backend", choices=["cli", "api"], help="judges.yaml의 backend를 덮어씀")
    ap.add_argument("--only", help="이 packet만(쉼표로 여러 개, 예: packet_test_01,test_05)")
    ap.add_argument("--fresh", action="store_true", help="--only의 packet을 이전 결과를 옮겨 두고 새로 받는다(개정 규칙, 답은 한 번만). --reason 필요")
    ap.add_argument("--reason", help="--fresh의 까닭(calls.jsonl에 남김)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--check-models", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(CONFIG, encoding="utf-8"))
    names = a.judges.split(",") if a.judges else cfg["default_judges"]
    for n in names:
        if n not in cfg["judges"]:
            sys.exit(f"judges.yaml에 없는 평가자: {n}")
    judges = judges_from(cfg, names, a.backend)
    env = load_env()
    if a.check_models:
        return check_models(cfg, judges, env)
    if a.calibrate:
        if a.dry_run:
            return dry_run(cfg, judges, [("packet3", os.path.join(VERIFY, "packet3.md"), os.path.join(VERIFY, "verdicts3", "blank3.csv"))], env)
        return calibrate(cfg, judges, env)
    pk = packets(a.only)
    if not pk:
        sys.exit("packet_test_*.md가 없다")
    if a.fresh and (not a.only or not a.reason):
        sys.exit("--fresh는 --only(packet 목록)와 --reason이 있어야 한다")
    if a.only and len(pk) != len(a.only.split(",")):
        sys.exit(f"--only의 packet 중 없는 것이 있다: {a.only}")
    if a.dry_run:
        return dry_run(cfg, judges, pk, env)
    run(cfg, judges, pk, env, a.reason if a.fresh else None)


if __name__ == "__main__":
    main()

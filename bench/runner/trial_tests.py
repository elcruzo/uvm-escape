#!/usr/bin/env python3
"""Tests of the key-on-the-organiser trial harness (trial.py, agent_loop.py, sandbox_exec.py, providers.py).

  trial_tests.py [--host local|tanuki] [--only isolation,deadkeys,fallthrough,emptyoutput]

isolation    A sandbox with a probe workspace: no network (TCP to 1.1.1.1:443 and to the model API hosts fails, no DNS),
             no organiser environment variable, no key material anywhere in the container's filesystem or environment,
             /work holds the workspace only, the root is read-only.
deadkeys     Real dead credentials, one call each: the revoked Anthropic key of the Carry harness must raise auth, the
             OpenAI key with no credits must raise credit, and a trial whose only route is the revoked key must end
             `infra_fault` with no grade (Carry v0.1 graded such trials as answers).
fallthrough  A trial whose first route is the revoked key and whose second route works must be served by the second,
             record the first as failed, and grade only the second (one cheap real model call; F5 instance).
emptyoutput  A provider that answers HTTP 200 with no output token (a local stub endpoint) gives infra_fault, no grade.\ncollects     A scripted provider writes and submits a file; the record shows it collected and graded.\nfallback_policy  `fallback_on` limits fallthrough to the listed failures; a failed attempt's billed tokens stay in the record.

Each case states its expected outcome as a literal. Exit status 0 only if all hold. Record:
~/agent-work/sbb-run/tests/TRIAL_TESTS_<host>.json (no key value is ever written).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "graders"), str(HERE.parent / "gen")]
import agent_loop as AL      # noqa: E402
import providers as PR       # noqa: E402
import trial as TR           # noqa: E402
from sandbox_exec import Sandbox   # noqa: E402

CARRY_ENV = "/Users/elcruzo/Documents/Code/tapeout/.env"
OUT = pathlib.Path.home() / "agent-work/sbb-run/tests"
RES = []
PLANT = False
# the shapes of the key formats in use (prefix plus a full-length token), so that dictionary words do not match
KEY_SHAPES = [r"sk-ant-[A-Za-z0-9_-]{20,}", r"sk-(proj|svcacct|or-v1)-[A-Za-z0-9_-]{20,}", r"AIza[0-9A-Za-z_-]{35}", r"nvapi-[A-Za-z0-9_-]{20,}",
              r"AKIA[0-9A-Z]{16}", r"ABSK[A-Za-z0-9+/=]{40,}"]


def check(name, ok, **d):
    RES.append(dict(case=name, ok=bool(ok), **d))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + json.dumps(d, default=str)[:500]), flush=True)


def isolation(host):
    ws = pathlib.Path(tempfile.mkdtemp(prefix="sbb-probe-", dir=pathlib.Path.home() / "agent-work/sbb-run"))
    (ws / "TASK.md").write_text("probe\n"); (ws / "submission").mkdir()
    if PLANT:   # mutant: a synthetic key-shaped string (not a real key) must make the scan fail
        (ws / "planted.txt").write_text("sk-ant-" + "SYNTHETIC0" * 4 + "\n")
    sb = TR.sandbox_for(host, dict(TR.DEFAULT_LIMITS))
    sb.start(ws)
    try:
        net = sb.bash("python3 - <<'EOF'\nimport socket\nres=[]\nfor h,p in [('1.1.1.1',443),('api.anthropic.com',443),('api.openai.com',443),('generativelanguage.googleapis.com',443)]:\n"
                      "    try:\n        socket.create_connection((h,p),timeout=5); res.append(h+':open')\n    except Exception as e:\n        res.append(h+':'+type(e).__name__)\nprint(' '.join(res))\nEOF", 60)
        check(f"isolation/{host}: no outbound connection, no DNS", net["exit"] == 0 and ":open" not in net["stdout"], out=net["stdout"].strip())
        env = sb.bash("env | cut -d= -f1 | sort | tr '\\n' ' '", 30)
        names = env["stdout"].split()
        bad = [n for n in names if any(s in n for s in ("KEY", "TOKEN", "SECRET", "AWS", "OPENAI", "ANTHROPIC", "GEMINI", "NVIDIA"))]
        check(f"isolation/{host}: no credential-like environment variable", not bad, names=names)
        pat = "|".join(KEY_SHAPES)
        scan = sb.bash(f"grep -rIlE '{pat}' / --exclude-dir=proc --exclude-dir=sys --exclude-dir=dev 2>/dev/null | grep -v '^/opt/oss-cad-suite' | head -20; "
                       f"env | grep -cE '{pat}'", 600)
        lines = [l for l in scan["stdout"].splitlines() if l.strip()]
        check(f"isolation/{host}: no key material in the filesystem or environment", lines == ["0"], files_and_env_count=lines)
        ro = sb.bash("touch /probe_root 2>&1; echo rc=$?; ls -A /work | tr '\\n' ' '", 30)
        check(f"isolation/{host}: read-only root; /work holds the workspace only", "rc=1" in ro["stdout"] and set(ro["stdout"].split("rc=1")[1].split()) == {"TASK.md", "submission"} | ({"planted.txt"} if PLANT else set()),
              out=ro["stdout"])
    finally:
        sb.stop()


def deadkeys(host):
    anth = PR.Anthropic(name="anthropic", model="claude-opus-5-5", key=TR.env_key("ANTHROPIC_API_KEY", pathlib.Path(CARRY_ENV)) or "", max_output=16)
    try:
        anth.turn("s", [{"role": "user", "text": "Reply OK."}], [])
        check("deadkeys: revoked Anthropic key raises auth", False, got="a reply")
    except PR.ProviderError as e:
        check("deadkeys: revoked Anthropic key raises auth", e.kind == "auth", kind=e.kind, status=e.status)
    oa = PR.OpenAIResponses(name="openai", model="gpt-6.2-sol", key=TR.env_key("OPENAI_API_KEY") or "", max_output=64)
    try:
        oa.turn("s", [{"role": "user", "text": "Reply OK."}], [])
        check("deadkeys: zero-credit OpenAI key raises credit", False, got="a reply (credits were added?)")
    except PR.ProviderError as e:
        check("deadkeys: zero-credit OpenAI key raises credit", e.kind == "credit", kind=e.kind, status=e.status)
    rec = run_trial(host, "f5-pattgen-master-a", dict(name="test/dead-key-only", arm="test", max_usd=1,
                    routes=[dict(provider="anthropic", model="claude-opus-5-5", key="ANTHROPIC_API_KEY", env_file=CARRY_ENV)]))
    check("deadkeys: a trial with only the revoked key is infra_fault and has no grade", rec.get("status") == "infra_fault" and "grader" not in rec,
          status=rec.get("status"), routes=rec.get("routes_tried"))


def fallthrough(host):
    rec = run_trial(host, "f5-pattgen-master-a", dict(name="test/fallthrough", arm="test", max_usd=1, limits=dict(max_turns=1),
                    routes=[dict(provider="anthropic", model="claude-opus-5-5", key="ANTHROPIC_API_KEY", env_file=CARRY_ENV),
                            dict(provider="anthropic", model="claude-haiku-5-5", key="ANTHROPIC_API_KEY", max_output=512)]))
    tried = rec.get("routes_tried") or []
    check("fallthrough: first route recorded as failed (auth), second served", [r.get("result") for r in tried] == ["failed", "served"] and tried[0].get("kind") == "auth",
          routes=tried)
    check("fallthrough: the record names the serving route and is graded once", (rec.get("route") or {}).get("model") == "claude-haiku-5-5" and rec.get("status") == "completed",
          route=rec.get("route"), status=rec.get("status"))


def emptyoutput(host):
    """A provider that answers HTTP 200 with no output token (the shape of the Carry v0.1 revoked-key sessions) must not be graded.
    The provider is a local stub endpoint speaking the Chat Completions format, driven through the real trial path."""
    import http.server, threading
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length") or 0))
            body = json.dumps({"model": "stub", "choices": [{"message": {"role": "assistant", "content": ""}, "finish_reason": "stop"}],
                               "usage": {"prompt_tokens": 12, "completion_tokens": 0}}).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(body))); self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        rec = run_trial(host, "f5-pattgen-master-a", dict(name="test/zero-output", arm="test", max_usd=1,
                        routes=[dict(provider="chat", model="stub", base_url=f"http://127.0.0.1:{srv.server_address[1]}")]))
    finally:
        srv.shutdown()
    check("emptyoutput: a session with zero output tokens is infra_fault and has no grade", rec.get("status") == "infra_fault" and "grader" not in rec,
          status=rec.get("status"), exclusion=rec.get("exclusion"))


def fallback_policy(host):
    """A route's `fallback_on` limits fallthrough to the failures it lists (Gemini: availability, never auth), a mid-trial restart
    wipes the first route's workspace and records itself honestly without double-counting cost, and an all-failed trial still keeps
    any billed cost from failed attempts. Local stub endpoints (Chat Completions format): /auth answers 401; /turn-then-quota answers
    one text turn and then 429 'quota exceeded'; /write-then-quota writes a stale file to /work/submission and then 429 'quota exceeded';
    /serve-submit writes answers.json and submits; /empty answers with no output token."""
    import http.server, threading
    iid = "f5-pattgen-master-a"
    answers = {"task": iid, "answers": {f"t{i:02d}": {"design": "conformant", "checker": "correct", "requirement": None} for i in range(1, 11)}}
    seen = {}
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length") or 0))
            path = self.path.split("/")[1]
            seen[path] = seen.get(path, 0) + 1
            if path == "auth" or (path in ("turn-then-quota", "write-then-quota") and seen[path] > 1):
                code, body = (401, {"error": {"message": "invalid api key"}}) if path == "auth" else (429, {"error": {"message": "You exceeded your current quota"}})
            elif path == "write-then-quota":
                tc = [{"id": "c0", "type": "function", "function": {"name": "write_file", "arguments": json.dumps({"path": "submission/stale_route1.txt", "content": "from route 1"})}}]
                code, body = 200, {"model": "stub", "choices": [{"message": {"role": "assistant", "content": "", "tool_calls": tc}, "finish_reason": "tool_calls"}],
                                   "usage": {"prompt_tokens": 1000, "completion_tokens": 200}}
            elif path == "serve-submit":
                if seen[path] == 1:
                    tc = [{"id": "c1", "type": "function", "function": {"name": "write_file", "arguments": json.dumps({"path": "submission/answers.json", "content": json.dumps(answers)})}}]
                else:
                    tc = [{"id": "c2", "type": "function", "function": {"name": "submit", "arguments": json.dumps({"summary": "route 2"})}}]
                code, body = 200, {"model": "stub", "choices": [{"message": {"role": "assistant", "content": "", "tool_calls": tc}, "finish_reason": "tool_calls"}],
                                   "usage": {"prompt_tokens": 2000, "completion_tokens": 1000}}
            else:
                text = "" if path == "empty" else "thinking about it"
                code, body = 200, {"model": "stub", "choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
                                   "usage": {"prompt_tokens": 1000, "completion_tokens": 0 if path == "empty" else 200}}
            raw = json.dumps(body).encode()
            self.send_response(code); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(raw))); self.end_headers()
            self.wfile.write(raw)
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = lambda p: f"http://127.0.0.1:{srv.server_address[1]}/{p}"
    priced = "openai/gpt-oss-120b"   # any model with a price on file, so the failed attempt's cost is computed
    try:
        a = run_trial(host, iid, dict(name="test/fallback-auth", arm="test", max_usd=1, routes=[
            dict(provider="chat", model=priced, base_url=url("auth"), fallback_on=["credit"]), dict(provider="chat", model=priced, base_url=url("empty"))]))
        b = run_trial(host, iid, dict(name="test/fallback-quota", arm="test", max_usd=1, routes=[
            dict(provider="chat", model=priced, base_url=url("turn-then-quota"), fallback_on=["credit"]), dict(provider="chat", model=priced, base_url=url("empty"))]))
        c = run_trial(host, iid, dict(name="test/fallback-any", arm="test", max_usd=1, routes=[
            dict(provider="chat", model=priced, base_url=url("auth")), dict(provider="chat", model=priced, base_url=url("empty"))]))
        d = run_trial(host, iid, dict(name="test/fallback-midrestart", arm="test", max_usd=1, routes=[
            dict(provider="chat", model=priced, base_url=url("write-then-quota"), fallback_on=["credit"]), dict(provider="chat", model=priced, base_url=url("serve-submit"))]))
    finally:
        srv.shutdown()
    ta, tb, tc, td = (r.get("routes_tried") or [] for r in (a, b, c, d))
    check("fallback_policy: an auth failure not listed in fallback_on ends the trial; the second route is never tried",
          [(r["result"], r.get("kind")) for r in ta] == [("failed", "auth")] and a.get("status") == "infra_fault", routes=ta)
    check("fallback_policy: a quota failure listed in fallback_on falls through to the second route",
          [r["result"] for r in tb] == ["failed", "served"] and tb[0].get("kind") == "credit", routes=tb)
    # one served turn: 1000 input and 200 output tokens at gpt-oss-120b's 0.037 / 0.17 per 1M = 0.000071 USD, rounded to 4 places
    check("fallback_policy: the failed attempt's billed tokens and cost are recorded",
          bool(tb) and (tb[0].get("usage") or {}).get("output") == 200 and (tb[0].get("usage") or {}).get("input") == 1000
          and tb[0].get("cost_usd") == 0.0001 and tb[0].get("model_calls") == 1 and b.get("mid_trial_restart") is True, first=tb[:1], status=b.get("status"), err=b.get("stderr"))
    check("fallback_policy: without fallback_on a route falls through on any failure, as before",
          [r["result"] for r in tc] == ["failed", "served"], routes=tc)
    d_sub = OUT / "runs" / d.get("run_id", "") / "submission"
    check("fallback_policy: mid-trial restart wipes first route's workspace, grades once, does not double-count cost",
          bool(td) and d.get("status") == "completed" and d.get("mid_trial_restart") is True and td[0].get("model_calls") == 1
          and d.get("cost_usd") == 0.0005 and d.get("cost_usd_with_failed_routes") == 0.0006
          and (d_sub / "answers.json").is_file() and not (d_sub / "stale_route1.txt").exists(),
          status=d.get("status"), cost=d.get("cost_usd"), with_failed=d.get("cost_usd_with_failed_routes"), files=sorted(p.name for p in d_sub.iterdir()) if d_sub.is_dir() else [])


def collects(host):
    """A scripted provider (local stub endpoint, Chat Completions format) writes a well-formed F5 answers.json and submits through
    the real trial path; the record must show the file collected and graded past its well-formedness gate."""
    import http.server, threading
    iid = "f5-pattgen-master-a"
    answers = {"task": iid, "answers": {f"t{i:02d}": {"design": "conformant", "checker": "correct", "requirement": None} for i in range(1, 11)}}
    script = [("write_file", {"path": "submission/answers.json", "content": json.dumps(answers)}), ("submit", {"summary": "scripted"})]
    calls = iter(script)
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length") or 0))
            name, args = next(calls, ("submit", {}))
            msg = {"role": "assistant", "content": "", "tool_calls": [{"id": f"c{name}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}
            body = json.dumps({"model": "stub", "choices": [{"message": msg, "finish_reason": "tool_calls"}], "usage": {"prompt_tokens": 10, "completion_tokens": 7}}).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(body))); self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        rec = run_trial(host, iid, dict(name="test/collects", arm="test", max_usd=1, routes=[dict(provider="chat", model="stub", base_url=f"http://127.0.0.1:{srv.server_address[1]}")]))
    finally:
        srv.shutdown()
    rows = {r["name"]: r["passed"] for r in (rec.get("grader") or {}).get("rows", [])}
    check(f"collects/{host}: the submitted file is collected and graded", rec.get("status") == "completed" and rec.get("submission_present") is True
          and rows.get("answers_well_formed") is True and (rec.get("outcome") or {}).get("end") == "submitted",
          status=rec.get("status"), present=rec.get("submission_present"), rows=rows, notes=rec.get("submission_notes"))


def symlinked_submission(host):
    """bench/AUDIT_05.md correction 3: an agent that replaces /work/submission by a symlink (here to /etc) gets nothing graded."""
    import http.server, threading
    script = iter([("bash", {"command": "rm -rf submission && ln -s /etc submission && ls submission | head -3"}), ("submit", {})])
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length") or 0))
            name, args = next(script, ("submit", {}))
            msg = {"role": "assistant", "content": "", "tool_calls": [{"id": f"c{name}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}
            body = json.dumps({"model": "stub", "choices": [{"message": msg, "finish_reason": "tool_calls"}], "usage": {"prompt_tokens": 10, "completion_tokens": 7}}).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(body))); self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        rec = run_trial(host, "f5-pattgen-master-a", dict(name="test/symlink", arm="test", max_usd=1, routes=[dict(provider="chat", model="stub", base_url=f"http://127.0.0.1:{srv.server_address[1]}")]))
    finally:
        srv.shutdown()
    check(f"symlinked_submission/{host}: nothing is graded from a symlinked submission", rec.get("submission_present") is False and not (rec.get("passed")),
          present=rec.get("submission_present"), notes=rec.get("submission_notes"), reward=rec.get("reward"))


def grader_environment(_host):
    """bench/AUDIT_05.md correction 5: a variable exported in the organiser's shell does not reach the grader."""
    os.environ["SBB_TEST_SECRET_VALUE"] = "x"; os.environ["OPENAI_API_KEY_TEST_ONLY"] = "y"
    try:
        env = TR.grader_env()
    finally:
        os.environ.pop("SBB_TEST_SECRET_VALUE"); os.environ.pop("OPENAI_API_KEY_TEST_ONLY")
    check("grader_environment: exported variables outside the allow-list are dropped", "SBB_TEST_SECRET_VALUE" not in env and "OPENAI_API_KEY_TEST_ONLY" not in env and "PATH" in env)


def run_trial(host, iid, setup):
    d = pathlib.Path(tempfile.mkdtemp(prefix="sbb-test-setup-", dir=pathlib.Path.home() / "agent-work/sbb-run"))
    (d / "s.json").write_text(json.dumps(setup))
    runs = OUT / "runs"
    # on a GPU host the organiser's prebuilt bundles are used (SBB_TEST_BUNDLES/<instance>), as gpu_host_trials.sh does
    pre = os.environ.get("SBB_TEST_BUNDLES")
    p = subprocess.run([sys.executable, str(HERE / "trial.py"), "--instance", iid, "--setup", str(d / "s.json"), "--attempt", "1",
                        "--host", host, "--label", "harness-test", "--runs-dir", str(runs), *(["--bundle", f"{pre}/{iid}"] if pre else [])],
                       capture_output=True, text=True, timeout=3600)
    rid = json.loads(p.stdout).get("run_id") if p.stdout.strip().startswith("{") else None
    if not rid:
        return dict(status="harness_error", stderr=p.stderr[-800:])
    return json.loads((runs / rid / "record.json").read_text())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="local"); ap.add_argument("--only", default="isolation,deadkeys,fallthrough,emptyoutput,collects,symlinked_submission,grader_environment,fallback_policy")
    ap.add_argument("--plant", action="store_true", help="mutant: plant a synthetic key-shaped string; the isolation scan must fail")
    a = ap.parse_args()
    global PLANT
    PLANT = a.plant
    OUT.mkdir(parents=True, exist_ok=True)
    for n in a.only.split(","):
        globals()[n](a.host)
    failed = [r for r in RES if not r["ok"]]
    (OUT / f"TRIAL_TESTS_{a.host}{'_plant' if a.plant else ''}.json").write_text(json.dumps(dict(host=a.host, n=len(RES), failed=len(failed), cases=RES), indent=1, default=str))
    print(f"{len(RES) - len(failed)} of {len(RES)} hold on {a.host}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

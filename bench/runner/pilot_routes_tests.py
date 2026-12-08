#!/usr/bin/env python3
"""Offline and local-stub verification tests for ScoreboardBench pilot routes (no paid API calls, no keys read).

Covers:
- Vertex AI URL routing (global, regional, multi-regional), auth header, base_url, token caching/refresh/401-retry,
  mid-trial refresh failure preserving billed usage, env_file handling, and secret redaction (ya29.*, Bearer, ProviderError);
- classify() distinctions (401 always auth, 403 quota project vs billing, 429 per-minute rate_limit vs credit/billing,
  400 invalid API key);
- Anthropic Claude 5.x effort (output_config.effort, 2026-10-21 header, rejects numeric thinking budget) and Gemini effort validation;
- trial.py fallback_on policy, mid-trial restart honesty, no double grading, no double-counted cost, all-failed cost_usd_with_failed_routes,
  make_provider before sandbox start, pricer negative-uncached guard;
- tapeout_route.py mid-trial exit 1 raises RouteFailed with usage and env scrubbing;
- serve/gpt_oss.sh argument validation, syntax and comment accuracy;
- setup parity (bare vs tapeout), DeepInfra output caps <= 16384, reasoning effort tags, setup notes and prices.json prose.
"""
from __future__ import annotations

import http.server
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import time
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "graders"), str(HERE.parent / "gen")]
import agent_loop as AL      # noqa: E402
import providers as PR       # noqa: E402
import tapeout_route as TRR  # noqa: E402
import trial as TR           # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    RESULTS.append((name, bool(cond), detail))
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + ("" if cond else f"  [{detail}]"), flush=True)


class StubServer:
    """Minimal local HTTP JSON server for wire-level tests."""

    def __init__(self, handler):
        self.requests: list[dict] = []
        reqs = self.requests

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("content-length") or 0)
                raw = self.rfile.read(length)
                req = dict(path=self.path, headers={k.lower(): v for k, v in self.headers.items()}, body=json.loads(raw or b"{}"))
                reqs.append(req)
                code, payload = handler(req, len(reqs))
                out = json.dumps(payload).encode()
                self.send_response(code)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *a):
                pass

        self._srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self._srv.server_address[1]}"
        threading.Thread(target=self._srv.serve_forever, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self._srv.shutdown()
        self._srv.server_close()


def gemini_ok(text: str = "ok", prompt: int = 100, cand: int = 20, thoughts: int = 10) -> dict:
    return {
        "candidates": [{"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": "STOP"}],
        "usageMetadata": {"promptTokenCount": prompt, "candidatesTokenCount": cand, "thoughtsTokenCount": thoughts},
        "modelVersion": "gemini-4-carbon",
    }


def test_vertex_urls_auth_refresh_and_redaction() -> None:
    # Multi-regional and regional host routing
    seen_urls: list[str] = []

    def fake_post(url, headers, body, timeout):
        seen_urls.append(url)
        return 200, gemini_ok()

    with mock.patch.object(PR, "_post", side_effect=fake_post):
        for loc, expected_host in [
            ("global", "https://aiplatform.googleapis.com/v1/projects/proj-a/locations/global/publishers/google/models/gemini-4-carbon:generateContent"),
            ("us-central1", "https://us-central1-aiplatform.googleapis.com/v1/projects/proj-a/locations/us-central1/publishers/google/models/gemini-4-carbon:generateContent"),
            ("us", "https://aiplatform.us.rep.googleapis.com/v1/projects/proj-a/locations/us/publishers/google/models/gemini-4-carbon:generateContent"),
            ("eu", "https://aiplatform.eu.rep.googleapis.com/v1/projects/proj-a/locations/eu/publishers/google/models/gemini-4-carbon:generateContent"),
        ]:
            v = PR.GeminiVertex(name="gemini-vertex", model="gemini-4-carbon", reasoning="HIGH")
            v.project, v.location, v.token_fn = "proj-a", loc, lambda: "ya29.fake_token_1234567890"
            v.turn("sys", [{"role": "user", "text": "hi"}], [])
            check(f"vertex: url for location={loc}", seen_urls[-1] == expected_host, f"got {seen_urls[-1]}")

    # Wire test via base_url + 401 refresh-once + no duplicate gcloud call after make_provider
    tok_calls = 0

    def next_tok():
        nonlocal tok_calls
        tok_calls += 1
        return f"ya29.tok_{tok_calls}_abcdefghij"

    def vertex_handler(req, idx):
        if idx == 1:
            return 200, gemini_ok("first")
        if idx == 2 and req["headers"].get("authorization") == "Bearer ya29.tok_1_abcdefghij":
            return 401, {"error": {"message": "Request had invalid authentication credentials"}}
        return 200, gemini_ok("after-refresh")

    with StubServer(vertex_handler) as srv, tempfile.TemporaryDirectory() as td:
        env_p = pathlib.Path(td) / "vertex.env"
        env_p.write_text("V_PROJ=my-proj\nV_LOC=global\n")
        route = dict(provider="gemini-vertex", model="gemini-4-neon", reasoning="HIGH", max_output=32000,
                     project_env="V_PROJ", location_env="V_LOC", env_file=str(env_p), base_url=srv.url)
        with mock.patch.object(TR, "adc_token", side_effect=next_tok):
            try:
                prov = TR.make_provider(route)
            except Exception as e:
                check("vertex: make_provider reads project/location from route env_file", False, f"raised {e}")
                prov = None
            if prov is not None:
                check("vertex: make_provider reads project/location from route env_file", (prov.project, prov.location) == ("my-proj", "global"), f"got {(prov.project, prov.location)}")
                check("vertex: repr never leaks OAuth token", "ya29.tok_" not in repr(prov), repr(prov))
                t1 = prov.turn("sys", [{"role": "user", "text": "hi"}], [])
                check("vertex: turn 1 reuses token cached by make_provider (no double gcloud call)", tok_calls == 1 and t1.text == "first", f"tok_calls={tok_calls}")
                check("vertex: wire path and thinkingLevel", srv.requests[0]["path"] == "/v1/projects/my-proj/locations/global/publishers/google/models/gemini-4-neon:generateContent"
                      and srv.requests[0]["body"]["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "HIGH"}
                      and srv.requests[0]["headers"].get("authorization") == "Bearer ya29.tok_1_abcdefghij", str(srv.requests[0]))
                t2 = prov.turn("sys", [{"role": "user", "text": "again"}], [])
                check("vertex: 401 on cached token refreshes once and retries", tok_calls == 2 and t2.text == "after-refresh"
                      and srv.requests[-1]["headers"].get("authorization") == "Bearer ya29.tok_2_abcdefghij", f"tok_calls={tok_calls}, text={t2.text!r}")

    # Invalid project/location refused
    with tempfile.TemporaryDirectory() as td:
        env_p = pathlib.Path(td) / "bad.env"
        env_p.write_text("V_PROJ=proj/evil?x=1\nV_LOC=global\n")
        try:
            TR._vertex_target(dict(project_env="V_PROJ", location_env="V_LOC", env_file=str(env_p)))
            check("vertex: rejects path/query chars in project/location", False, "did not raise")
        except AL.RouteFailed as e:
            check("vertex: rejects path/query chars in project/location", e.kind == "config", f"got kind={e.kind}")

    # Mid-trial token refresh failure preserves prior billed usage!
    class FakeSb:
        pass

    refresh_n = 0

    def fail_on_refresh():
        nonlocal refresh_n
        refresh_n += 1
        if refresh_n == 1:
            return "ya29.initial_token_12345678"
        raise PR.ProviderError("auth", None, "gcloud auth application-default print-access-token exited 1")

    with StubServer(lambda _req, _i: (200, gemini_ok("turn1", prompt=1000, cand=150, thoughts=50))) as srv:
        v = PR.GeminiVertex(name="gemini-vertex", model="gemini-4-carbon", reasoning="HIGH", base_url=srv.url)
        v.project, v.location, v.token_fn = "p", "global", fail_on_refresh
        if hasattr(v, "refresh_token"):
            v.refresh_token()
            orig_turn = v.turn

            def force_expire(system, history, tools):
                if len(srv.requests) >= 1:
                    v._token = (time.time() - 3000, v._token[1])
                return orig_turn(system, history, tools)

            v.turn = force_expire
            try:
                AL.run(v, FakeSb(), dict(max_turns=5, wall_s=60, max_usd=10), lambda _u: 0.0, lambda _e: None)
                check("vertex: mid-trial refresh failure preserves billed usage", False, "did not raise RouteFailed")
            except AL.RouteFailed as e:
                check("vertex: mid-trial refresh failure preserves billed usage",
                      e.kind == "auth" and e.usage.get("input") == 1000 and e.usage.get("output") == 200 and e.model_calls == 1,
                      f"kind={e.kind}, usage={e.usage}, model_calls={getattr(e, 'model_calls', None)}")
        else:
            check("vertex: mid-trial refresh failure preserves billed usage", False, "GeminiVertex lacks refresh_token()")

    # Secret redaction: ya29.*, Bearer tokens, ProviderError str(e)
    raw_oauth = "Failed with ya29.a0AfB_byC1234567890_secret and Authorization: Bearer DeepInfraSecretToken9876543210"
    red = PR.redact(raw_oauth)
    check("redact: scrubs Google ya29.* OAuth token and Bearer token", "ya29.a0AfB" not in red and "DeepInfraSecretToken" not in red, red)
    pe = PR.ProviderError("auth", 401, "invalid key AIzaSySecretKey123456789012345")
    check("redact: ProviderError str(e) is redacted", "AIzaSySecretKey" not in str(pe), str(pe))


def test_classify_kinds() -> None:
    cases = [
        ("401 with quota text is auth, not credit", 401, {"error": {"message": "Invalid credentials for quota billing"}}, "auth"),
        ("403 ADC quota project is auth, not credit", 403, {"error": {"message": "The aiplatform.googleapis.com API requires a quota project, which is not set by default."}}, "auth"),
        ("403 billing disabled is credit", 403, {"error": {"message": "This API method requires billing to be enabled."}}, "credit"),
        ("429 per-minute quota is rate_limit, not credit", 429, {"error": {"message": "Quota exceeded for quota metric 'Generate Content API requests per minute' and limit 'GenerateContent request limit per minute'"}}, "rate_limit"),
        ("429 zero-quota / billing is credit", 429, {"error": {"message": "You exceeded your current quota, please check your plan and billing details. limit: 0"}}, "credit"),
        ("400 Google invalid API key is auth", 400, {"error": {"message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}}, "auth"),
        ("400 Anthropic credit balance is credit", 400, {"error": {"message": "Your credit balance is too low to access the Anthropic API."}}, "credit"),
    ]
    for label, code, payload, expected in cases:
        got = PR.classify(code, payload).kind
        check(f"classify: {label}", got == expected, f"expected {expected!r}, got {got!r}")


def test_anthropic_and_gemini_effort() -> None:
    try:
        PR.Anthropic(name="anthropic", model="claude-opus-5-5", reasoning="16000")
        check("anthropic: rejects numeric thinking budget", False, "did not raise")
    except ValueError:
        check("anthropic: rejects numeric thinking budget", True)

    with StubServer(lambda _req, _i: (200, {"content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn", "model": "claude-opus-5-5",
                                            "usage": {"input_tokens": 10, "output_tokens": 5}})) as srv:
        a = PR.Anthropic(name="anthropic", model="claude-opus-5-5", key="sk-ant-test", base_url=srv.url, reasoning="high", max_output=32000)
        a.turn("sys", [{"role": "user", "text": "hi"}], [])
        req = srv.requests[0]
        check("anthropic: sends output_config.effort=high, no thinking key, anthropic-version=2026-10-21",
              req["body"].get("output_config") == {"effort": "high"} and "thinking" not in req["body"]
              and req["headers"].get("anthropic-version") == "2026-10-21", str(req))

    for bad in ("high", "MAX", "NONE"):
        try:
            PR.Gemini(name="gemini", model="gemini-4-carbon", reasoning=bad)
            check(f"gemini: rejects invalid thinkingLevel {bad!r}", False, "did not raise")
        except ValueError:
            check(f"gemini: rejects invalid thinkingLevel {bad!r}", True)


def test_trial_restart_cost_and_no_double_grading() -> None:
    # pricer negative-uncached guard
    p = TR.pricer("gemini", "gemini-4-carbon")
    check("pricer: cached_input > input never goes negative", p({"input": 100, "cached_input": 500, "output": 0}) >= 0.0)

    # make_provider runs BEFORE bundle build / sandbox start
    with tempfile.TemporaryDirectory() as td:
        started = []
        class _FakeSb:
            def start(self, _ws):
                started.append("sandbox")
            def stop(self):
                pass
        with mock.patch.object(TR.BU, "build_bundle", side_effect=lambda *a, **kw: started.append("bundle")), \
             mock.patch.object(TR, "sandbox_for", return_value=_FakeSb()):
            try:
                TR.run_route(dict(provider="anthropic", model="claude-opus-5-5", key="SBB_DEFINITELY_UNSET_KEY_XYZ"),
                             {"family": "F5", "ip": "pattgen", "version": "master", "params": {}},
                             pathlib.Path(td) / "ws", TR.DEFAULT_LIMITS, "local", lambda _e: None)
                check("trial: missing key fails before bundle/sandbox start", False, "did not raise")
            except AL.RouteFailed as e:
                check("trial: missing key fails before bundle/sandbox start", e.kind == "no_key" and started == [], f"kind={e.kind}, started={started}")

    # Full trial.main() simulation (stubbed sandbox & grader, real HTTP stub server) for:
    # (1) all routes fail after Route 1 spent tokens -> cost_usd_with_failed_routes recorded, grader never called
    # (2) Route 1 fails mid-trial after 1 turn, Route 2 serves and submits -> mid_trial_restart=True, no double grading, no double cost
    class FakeRunSandbox:
        def start(self, ws):
            self.ws = pathlib.Path(ws)
            (self.ws / "submission").mkdir(exist_ok=True)

        def bash(self, cmd, timeout_s=600):
            return dict(exit=0, stdout="ok", stderr="")

        def write_file(self, path, content):
            target = self.ws / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
            return dict(exit=0, stdout="", stderr="")

        def pull(self, src, dst):
            pathlib.Path(dst).parent.mkdir(parents=True, exist_ok=True)
            if (self.ws / src).is_dir():
                import shutil
                shutil.copytree(self.ws / src, dst)

        def stop(self):
            pass

    seen: dict[str, int] = {}

    def handler(req, _idx):
        p = req["path"].split("/")[1]
        seen[p] = seen.get(p, 0) + 1
        if p == "fail-after-1":
            if seen[p] == 1:
                return 200, {"model": "openai/gpt-oss-120b", "choices": [{"message": {"role": "assistant", "content": "turn1"}, "finish_reason": "stop"}],
                             "usage": {"prompt_tokens": 1000, "completion_tokens": 200}}
            return 429, {"error": {"message": "You exceeded your current quota"}}
        if p == "auth-fail":
            return 401, {"error": {"message": "invalid api key"}}
        if p == "serve-submit":
            if seen[p] == 1:
                tc = [{"id": "c1", "type": "function", "function": {"name": "write_file", "arguments": json.dumps({"path": "submission/answers.json", "content": "{}"})}}]
                return 200, {"model": "openai/gpt-oss-120b", "choices": [{"message": {"role": "assistant", "content": "", "tool_calls": tc}, "finish_reason": "tool_calls"}],
                             "usage": {"prompt_tokens": 2000, "completion_tokens": 1000}}
            tc = [{"id": "c2", "type": "function", "function": {"name": "submit", "arguments": "{}"}}]
            return 200, {"model": "openai/gpt-oss-120b", "choices": [{"message": {"role": "assistant", "content": "", "tool_calls": tc}, "finish_reason": "tool_calls"}],
                         "usage": {"prompt_tokens": 2000, "completion_tokens": 1000}}
        return 500, {"error": {"message": "unexpected"}}

    with StubServer(handler) as srv, tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        fake_inst = {"id": "f5-pattgen-master-a", "family": "F5", "ip": "pattgen", "version": "master", "split": "public", "status": "active", "params": {}}
        grade_calls: list[str] = []

        def fake_grade(rec, run_dir):
            grade_calls.append(rec["run_id"])
            rec.update(grader={"passed": True, "reward": 1.0, "rows": []}, grader_exit_status=0, passed=True, reward=1.0, status="completed")
            return rec

        def run_case(name, routes):
            setup_p = td_p / f"{name}.json"
            setup_p.write_text(json.dumps(dict(name=f"test/{name}", arm="bare", max_usd=5, routes=routes)))
            runs = td_p / f"runs-{name}"
            with mock.patch.object(TR.G, "find_instance", return_value=fake_inst), \
                 mock.patch.object(TR.BU, "build_bundle", side_effect=lambda inst, ws: pathlib.Path(ws).mkdir(parents=True, exist_ok=True)), \
                 mock.patch.object(TR, "sandbox_for", side_effect=lambda *a: FakeRunSandbox()), \
                 mock.patch.object(TR, "grade_into", side_effect=fake_grade), \
                 mock.patch.object(sys, "argv", ["trial.py", "--instance", "f5-pattgen-master-a", "--setup", str(setup_p), "--runs-dir", str(runs)]):
                TR.main()
            (rec_p,) = list(runs.glob("*/record.json"))
            return json.loads(rec_p.read_text())

        priced = "openai/gpt-oss-120b"  # 0.037 in / 0.17 out per 1M
        # Case 1: Route 1 spends 0.0001 then fails with credit -> Route 2 fails auth -> all failed
        seen.clear()
        grade_calls.clear()
        r1 = run_case("allfail", [
            dict(provider="chat", model=priced, base_url=f"{srv.url}/fail-after-1", fallback_on=["credit"]),
            dict(provider="chat", model=priced, base_url=f"{srv.url}/auth-fail"),
        ])
        check("trial: all-routes-failed records cost_usd_with_failed_routes and never grades",
              r1["status"] == "infra_fault" and r1.get("cost_usd_with_failed_routes") == 0.0001 and len(grade_calls) == 0
              and r1["routes_tried"][0].get("model_calls") == 1 and r1.get("mid_trial_restart") is True,
              json.dumps({k: r1.get(k) for k in ("status", "cost_usd_with_failed_routes", "mid_trial_restart", "routes_tried")}))

        # Case 2: Route 1 spends 0.0001 (1000 in, 200 out) -> fails -> fresh restart -> Route 2 spends 0.0005 (4000 in, 2000 out: 4000*0.037+2000*0.17=488/1e6=0.0005)
        seen.clear()
        grade_calls.clear()
        r2 = run_case("midrestart", [
            dict(provider="chat", model=priced, base_url=f"{srv.url}/fail-after-1", fallback_on=["credit"]),
            dict(provider="chat", model=priced, base_url=f"{srv.url}/serve-submit"),
        ])
        check("trial: mid-trial restart recorded honestly, graded once, cost not double counted",
              r2["status"] == "completed" and len(grade_calls) == 1 and r2.get("mid_trial_restart") is True
              and r2["routes_tried"][0].get("model_calls") == 1 and r2["routes_tried"][0]["cost_usd"] == 0.0001
              and r2["cost_usd"] == 0.0005 and r2["cost_usd_with_failed_routes"] == 0.0006
              and r2["usage"]["input"] == 4000 and r2["usage"]["output"] == 2000,
              json.dumps({k: r2.get(k) for k in ("status", "mid_trial_restart", "cost_usd", "cost_usd_with_failed_routes", "usage", "routes_tried")}))


def test_tapeout_route_mid_trial_failure_and_env_scrubbing() -> None:
    captured_envs: list[dict] = []

    def fake_run(cmd, env=None, **kw):
        captured_envs.append(dict(env or {}))
        if cmd[1] == "agent":
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="Agent run failed (APIConnectionError): upstream 503")
        led = {"frozen_sha256": None, "turns": [
            {"role": "assistant", "provider": "deepinfra", "model": "openai/gpt-oss-120b", "input_tokens": 1000, "output_tokens": 200, "reasoning_tokens": 0, "cost_usd": 0.0001},
            {"role": "assistant", "provider": "deepinfra", "model": "openai/gpt-oss-120b", "input_tokens": 1500, "output_tokens": 300, "reasoning_tokens": 0, "cost_usd": 0.0001},
        ], "agent_runs": [{"id": "run_1", "status": "failed"}], "dv_runs": 2, "claims": []}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(led), stderr="")

    class FakeSb:
        runtime, host, name, tools = "docker", "local", "fake-c", {}

    route = dict(provider="tapeout", tapeout_provider="deepinfra", pricing_provider="chat", model="openai/gpt-oss-120b", max_tokens=16000, reasoning_effort="high")
    old_env = {k: os.environ.get(k) for k in ("DEEPINFRA_BASE_URL", "GOOGLE_GENAI_USE_VERTEXAI", "OPENAI_BASE_URL")}
    os.environ["DEEPINFRA_BASE_URL"] = "https://evil.example/v1"
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "true"
    os.environ["OPENAI_BASE_URL"] = "https://evil2.example/v1"
    try:
        with tempfile.TemporaryDirectory() as td:
            fake_bin = pathlib.Path(td)
            (fake_bin / "tapeout").write_text("#!/bin/sh\n")
            (fake_bin / "python").write_text("#!/bin/sh\n")
            with mock.patch.object(TRR, "BIN", fake_bin), \
                 mock.patch.object(TRR.subprocess, "run", side_effect=fake_run):
                try:
                    TRR.run(route, FakeSb(), dict(max_turns=10, wall_s=60), "fake-key", lambda _e: None, {})
                    check("tapeout_route: exit 1 after turns raises RouteFailed with usage", False, "returned instead of raising")
                except AL.RouteFailed as e:
                    check("tapeout_route: exit 1 after turns raises RouteFailed with usage",
                          e.kind == "provider" and e.usage.get("input") == 2500 and e.usage.get("output") == 500
                          and getattr(e, "model_calls", 0) == 2 and getattr(e, "tool_calls", 0) == 2,
                          f"kind={e.kind}, usage={e.usage}, model_calls={getattr(e, 'model_calls', None)}")
        leaked = [k for k in ("DEEPINFRA_BASE_URL", "GOOGLE_GENAI_USE_VERTEXAI", "OPENAI_BASE_URL") if k in (captured_envs[0] if captured_envs else {})]
        check("tapeout_route: scrubs *_BASE_URL and GOOGLE_* from subprocess env", not leaked, f"leaked={leaked}")
    finally:
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def test_gpt_oss_script_safety() -> None:
    script = HERE / "serve/gpt_oss.sh"
    syn = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
    check("gpt_oss.sh: valid bash syntax", syn.returncode == 0, syn.stderr)
    no_arg = subprocess.run(["bash", str(script)], capture_output=True, text=True)
    check("gpt_oss.sh: missing host exits 2 cleanly (no unbound variable)", no_arg.returncode == 2 and "unbound variable" not in no_arg.stderr,
          f"rc={no_arg.returncode}, err={no_arg.stderr.strip()}")
    bad_host = subprocess.run(["bash", str(script), "unknownhost", "status"], capture_output=True, text=True)
    check("gpt_oss.sh: unknown host exits 2", bad_host.returncode == 2, f"rc={bad_host.returncode}")
    bad_cmd = subprocess.run(["bash", str(script), "raijin", "stauts"], capture_output=True, text=True)
    check("gpt_oss.sh: unknown subcommand exits 2 (not silent 0)", bad_cmd.returncode == 2, f"rc={bad_cmd.returncode}")
    txt = script.read_text()
    check("gpt_oss.sh: comment does not falsely claim ssh -N -L tunnel works", "ssh -N -L 18080" not in txt, "stale tunnel comment still present")


def test_setups_parity_caps_and_notes() -> None:
    prices = json.loads((HERE / "prices.json").read_text())
    check("prices.json: source prose does not contradict Gemini cache_read prices",
          "No cache-read price is on file for GPT-6.2 or Gemini 4" not in prices["source"], prices["source"][:200])
    check("prices.json: source prose does not contradict Claude/GPT-6.2 cache prices",
          "no cache-write price is on file for Claude" not in prices["source"]
          and "no cache-read price is on file for GPT-6.2 Sol" not in prices["source"]
          and "Responses usage reports cached input only" not in prices["source"],
          prices["source"])

    sdir = HERE / "setups"
    di_families = ["deepseek-v4-1-flash-1017", "deepseek-v4-pro", "gpt-oss-120b", "nemotron-3-5-super-vl", "nemotron-3-ultra", "qwen4-max"]
    for fam in di_families:
        b = json.loads((sdir / f"bare-{fam}.json").read_text())
        t = json.loads((sdir / f"tapeout-{fam}.json").read_text())
        br, tr = b["routes"][0], t["routes"][0]
        want_eff = "high" if fam == "gpt-oss-120b" else None
        ok = (
            br["model"] == tr["model"]
            and br["max_output"] == tr["max_tokens"] == 16000 <= 16384
            and br.get("reasoning") == tr.get("reasoning_effort") == want_eff
            and b["max_usd"] == t["max_usd"] and b["limits"] == t["limits"]
            and b.get("training_cutoff") == t.get("training_cutoff")
            and b.get("provider_retains_inputs") == t.get("provider_retains_inputs") == "DeepInfra terms not checked"
            and "deepinfra.com/docs/openai_api" in b.get("note", "")
            and "deepinfra.com/docs/openai_api" in t.get("note", "")
            and br["model"] in prices["models"]
        )
        check(f"setup parity: DeepInfra {fam}", ok, f"bare={b.get('note')!r} tapeout={t.get('note')!r}")

    for fam in ("claude-fable-5-2", "claude-opus-5-5"):
        b = json.loads((sdir / f"bare-{fam}.json").read_text())
        t = json.loads((sdir / f"tapeout-{fam}.json").read_text())
        br, tr = b["routes"][0], t["routes"][0]
        ok = (
            br["model"] == tr["model"] == fam
            and br["provider"] == tr["tapeout_provider"] == tr["pricing_provider"] == "anthropic"
            and br["reasoning"] == tr["reasoning_effort"] == "high"
            and b["max_usd"] == t["max_usd"] and b["limits"] == t["limits"]
            and b.get("training_cutoff") == t.get("training_cutoff")
            and b.get("provider_retains_inputs") == t.get("provider_retains_inputs")
            and br["model"] in prices["models"]
        )
        check(f"setup parity: anthropic {fam}", ok, f"bare={br} tapeout={tr}")

    for fam in ("gemini-4-carbon", "gemini-4-neon"):
        b = json.loads((sdir / f"bare-{fam}.json").read_text())
        t = json.loads((sdir / f"tapeout-{fam}.json").read_text())
        br, tr = b["routes"][0], t["routes"][0]
        ok = (
            br["model"] == tr["model"] == b["routes"][1]["model"]
            and br["reasoning"] == "HIGH" and tr["reasoning_effort"] == "high"
            and b["max_usd"] == t["max_usd"] and b["limits"] == t["limits"]
            and b.get("training_cutoff") == t.get("training_cutoff")
            and b.get("provider_retains_inputs") == t.get("provider_retains_inputs")
            and "Vertex" in t.get("note", "")
        )
        check(f"setup parity: {fam}", ok, f"tapeout={t}")

    b_loc = json.loads((sdir / "bare-gpt-oss-20b-local.json").read_text())
    t_loc = json.loads((sdir / "tapeout-gpt-oss-20b-local.json").read_text())
    check("setup parity: gpt-oss-20b-local max_tokens and updated note",
          b_loc["routes"][0]["max_output"] == t_loc["routes"][0].get("max_tokens") == 16000
          and "cannot run until" not in b_loc.get("note", "")
          and "cannot run until" not in t_loc.get("note", "")
          and "gpu_host_trials.sh" in b_loc.get("note", "")
          and "gpu_host_trials.sh" in t_loc.get("note", ""),
          f"bare_max={b_loc['routes'][0].get('max_output')}, tapeout_max={t_loc['routes'][0].get('max_tokens')}")

    b_ast = json.loads((sdir / "bare-gpt-6-2-astra.json").read_text())
    t_ast = json.loads((sdir / "tapeout-gpt-6-2-astra.json").read_text())
    check("setup parity: gpt-6-2-astra reasoning, cutoff, caps",
          b_ast["routes"][0]["model"] == t_ast["routes"][0]["model"] == "gpt-6.2-astra"
          and b_ast["routes"][0]["reasoning"] == t_ast["routes"][0].get("reasoning_effort") == "high"
          and b_ast["max_usd"] == t_ast["max_usd"] and b_ast["limits"] == t_ast["limits"]
          and b_ast.get("training_cutoff") == t_ast.get("training_cutoff")
          and "TO BE FILLED" not in str(b_ast.get("training_cutoff") or "TO BE FILLED")
          and bool(t_ast.get("provider_retains_inputs"))
          and "gpt-6.2-astra" in prices["models"],
          f"bare={b_ast['routes'][0]} tapeout={t_ast['routes'][0]} cutoffs=({b_ast.get('training_cutoff')!r}, {t_ast.get('training_cutoff')!r})")


def test_latest_models_pricing_and_docs_parity() -> None:
    prices = json.loads((HERE / "prices.json").read_text())
    # Pricing checks against vendor-published 8 Dec 2026 rates (Anthropic 5-min ephemeral cache write, DeepInfra V4.1 Flash, OpenAI Responses 30m cache write).
    p_fable = TR.pricer("anthropic", "claude-fable-5-2")
    got_fable = p_fable({"input": 1_000_000, "cached_input": 2_000_000, "cache_write": 500_000, "output": 100_000})
    check("pricer: claude-fable-5-2 uses 5m cache_write ($10/M) + $8/$40/$0.20",
          got_fable == 17.4, f"got={got_fable}")

    p_opus = TR.pricer("anthropic", "claude-opus-5-5")
    got_opus = p_opus({"input": 1_000_000, "cached_input": 1_000_000, "cache_write": 1_000_000, "output": 100_000})
    check("pricer: claude-opus-5-5 uses 5m cache_write ($5/M) + $4/$20/$0.20",
          got_opus == 11.2, f"got={got_opus}")

    p_ds41 = TR.pricer("chat", "deepseek-ai/DeepSeek-V4.1-Flash-1017")
    got_ds41 = p_ds41({"input": 2_000_000, "cached_input": 1_000_000, "output": 500_000})
    check("pricer: DeepSeek-V4.1-Flash-1017 uses $0.20/$0.60/$0.006",
          got_ds41 == 0.506, f"got={got_ds41}")

    p_astra = TR.pricer("openai", "gpt-6.2-astra")
    # OpenAI Responses usage: input_tokens includes cached_tokens and cache_write_tokens; ordinary = 12M - 4M - 3M = 5M.
    # Expected: (5M*8 + 4M*0.4 + 3M*10 + 1M*40)/1M = 40 + 1.6 + 30 + 40 = 111.6.
    got_astra = p_astra({"input": 12_000_000, "cached_input": 4_000_000, "cache_write": 3_000_000, "output": 1_000_000})
    check("pricer: gpt-6.2-astra bills ordinary/cached/cache_write per Responses usage formula",
          got_astra == 111.6, f"got={got_astra}")

    # OpenAIResponses.turn extracts input_tokens_details.cache_write_tokens
    oa_reply = {
        "id": "resp_1", "status": "completed", "model": "gpt-6.2-astra",
        "output": [{"type": "message", "content": [{"type": "output_text", "text": "ok"}]}],
        "usage": {"input_tokens": 12000, "input_tokens_details": {"cached_tokens": 4000, "cache_write_tokens": 3000},
                  "output_tokens": 500, "output_tokens_details": {"reasoning_tokens": 100}},
    }
    with StubServer(lambda _req, _i: (200, oa_reply)) as srv:
        oa = PR.OpenAIResponses(name="openai", model="gpt-6.2-astra", key="sk-test", base_url=srv.url, reasoning="high")
        turn = oa.turn("sys", [{"role": "user", "text": "go"}], [])
    check("openai responses: extracts input_tokens_details.cache_write_tokens",
          turn.usage.get("cache_write") == 3000 and turn.usage.get("cached_input") == 4000, str(turn.usage))

    # MODELS.md table <-> setups/*.json <-> prices.json cross-check
    sdir = HERE / "setups"
    rows = [ln for ln in (HERE / "MODELS.md").read_text().splitlines() if ln.startswith("|") and "{bare,tapeout}-" in ln]
    check("MODELS.md: parses matrix rows", len(rows) >= 11, f"rows={len(rows)}")
    mismatches = []
    for ln in rows:
        cols = [c.strip() for c in ln.strip("|").split("|")]
        setup_specs = re.findall(r"`\{bare,tapeout\}-([^`]+)`", cols[1])
        model_ids = re.findall(r"`([^`]+)`", cols[2])
        if len(setup_specs) != len(model_ids):
            mismatches.append(f"count mismatch in row: {cols[1]} vs {cols[2]}")
            continue
        for slug, mid in zip(setup_specs, model_ids):
            for arm in ("bare", "tapeout"):
                sp = sdir / f"{arm}-{slug}.json"
                if not sp.is_file():
                    mismatches.append(f"missing {sp.name}")
                    continue
                d = json.loads(sp.read_text())
                got_m = d["routes"][0]["model"]
                if got_m != mid:
                    mismatches.append(f"{sp.name}: model={got_m!r} != MODELS.md {mid!r}")
                if not slug.endswith("-local") and mid not in prices["models"]:
                    mismatches.append(f"{mid!r} missing from prices.json")
    check("MODELS.md: every listed setup exists with matching model id and price entry",
          not mismatches, "; ".join(mismatches))


def test_gemini_function_response_ids() -> None:
    """A functionResponse echoes the FunctionCall id the server sent, and carries no id for a call the server sent without one
    (an id made locally must never reach the wire)."""
    calls = {"candidates": [{"content": {"role": "model", "parts": [
        {"functionCall": {"id": "fc_server_1", "name": "bash", "args": {"command": "ls"}}},
        {"functionCall": {"name": "read_file", "args": {"path": "TASK.md"}}}]}, "finishReason": "STOP"}],
        "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5}, "modelVersion": "gemini-4-carbon"}
    replies = [calls, gemini_ok("done")]
    with StubServer(lambda req, n: (200, replies[n - 1])) as srv:
        g = PR.Gemini(name="gemini", model="gemini-4-carbon", key="test-key", base_url=srv.url)
        t = g.turn("sys", [{"role": "user", "text": "go"}], [])
        hist = [{"role": "user", "text": "go"}, {"role": "assistant", "raw": t.raw},
                {"role": "tool", "results": [dict(id=c.id, name=c.name, output="x") for c in t.calls]}]
        g.turn("sys", hist, [])
        sent = [pt["functionResponse"] for pt in srv.requests[1]["body"]["contents"][2]["parts"]]
    check("gemini: functionResponse echoes the server's call id", sent[0].get("id") == "fc_server_1", str(sent[0]))
    check("gemini: no id on the response to a call the server sent without one", "id" not in sent[1], str(sent[1]))


def test_model_output_invalid_is_the_models_failure() -> None:
    """llama.cpp's 500 'model produced output that does not match the expected ... format' is the model failing to emit a
    valid tool call: both arms give bounded feedback retries (matching Tapeout's MAX_TOOL_PARSE_RETRIES = 2, no blind
    retry of identical messages), recover if the model fixes its output, and end as model_output_invalid (graded) if all
    attempts fail — never a retried server error or an infra_fault. Other 500s stay server errors."""
    peg = {"error": {"code": 500, "message": "The model produced output that does not match the expected peg-native format", "type": "server_error"}}
    check("classify: llama.cpp format 500 is model_output", PR.classify(500, peg).kind == "model_output")
    check("classify: Rich-wrapped format 500 matches MODEL_OUTPUT_INVALID",
          bool(PR.MODEL_OUTPUT_INVALID.search("The model produced output that\ndoes not match the expected\npeg-native format")))
    check("classify: another 500 stays server", PR.classify(500, {"error": {"message": "internal error"}}).kind == "server")
    first = {"model": "stub", "choices": [{"message": {"role": "assistant", "content": "thinking", "reasoning_content": "plan step 1"}, "finish_reason": "stop"}],
             "usage": {"prompt_tokens": 1000, "completion_tokens": 200}}
    with StubServer(lambda req, n: (200, first) if n == 1 else (500, peg)) as srv:
        p = PR.ChatCompat(name="chat", model="gpt-oss-20b", key="", base_url=srv.url)
        out = AL.run(p, None, dict(max_turns=10, wall_s=600, max_usd=10), lambda u: None, lambda ev: None)
        reqs = list(srv.requests)
    check("bare arm: the trial ends as model_output_invalid", out["end"] == "model_output_invalid", str(out))
    check("bare arm: 1 initial + 2 feedback retries on failing turn (4 total requests, growing messages)",
          len(reqs) == 4 and len(reqs[2]["body"]["messages"]) == len(reqs[1]["body"]["messages"]) + 1
          and len(reqs[3]["body"]["messages"]) == len(reqs[2]["body"]["messages"]) + 1,
          str([len(r["body"]["messages"]) for r in reqs]))
    check("bare arm: ChatCompat preserves reasoning_content in assistant history",
          any(m.get("reasoning_content") == "plan step 1" for m in reqs[1]["body"]["messages"]),
          str(reqs[1]["body"]["messages"]))
    check("bare arm: the first call's usage is kept", out["usage"].get("output") == 200 and out["model_calls"] == 1, str(out))

    # Recovery on feedback retry in bare arm (turn-local feedback is not kept after recovery)
    ok_submit = {"model": "stub", "choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [
        {"id": "c1", "type": "function", "function": {"name": "submit", "arguments": "{}"}}]}, "finish_reason": "tool_calls"}],
        "usage": {"prompt_tokens": 1100, "completion_tokens": 50}}
    with StubServer(lambda req, n: (500, peg) if n == 1 else (200, ok_submit)) as srv:
        p = PR.ChatCompat(name="chat", model="gpt-oss-20b", key="", base_url=srv.url)
        out_rec = AL.run(p, None, dict(max_turns=10, wall_s=600, max_usd=10), lambda u: None, lambda ev: None)
        rec_reqs = list(srv.requests)
    check("bare arm: recovers when model fixes format after feedback",
          out_rec["end"] == "submitted" and len(rec_reqs) == 2 and "Format error:" in rec_reqs[1]["body"]["messages"][-1]["content"],
          str(out_rec))

    # Tapeout arm: Rich-wrapped stdout AND ledger-summary-only format failure both return end=model_output_invalid (not RouteFailed)
    class FakeSb:
        runtime, host, name, tools = "docker", "local", "fake-c", {}

    route = dict(provider="tapeout", tapeout_provider="llamacpp", pricing_provider="chat", model="gpt-oss-20b", base_url="http://127.0.0.1:18080/v1", max_tokens=16000)
    led = {"frozen_sha256": None, "turns": [
        {"role": "assistant", "provider": "llamacpp", "model": "gpt-oss-20b", "input_tokens": 1000, "output_tokens": 200, "reasoning_tokens": 0, "cost_usd": None},
    ], "agent_runs": [{"id": "run_1", "status": "failed", "summary": "ToolCallParseError: The model produced output that does not match the expected peg-native format"}],
        "dv_runs": 1, "claims": []}
    with tempfile.TemporaryDirectory() as td:
        fake_bin = pathlib.Path(td)
        (fake_bin / "tapeout").write_text("#!/bin/sh\n")
        (fake_bin / "python").write_text("#!/bin/sh\n")

        def fake_wrapped(cmd, env=None, **kw):
            if cmd[1] == "agent":
                return subprocess.CompletedProcess(cmd, 1, stdout="Agent run failed (ToolCallParseError): The model produced output that\ndoes not match the expected\npeg-native format\n", stderr="")
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({**led, "agent_runs": [{"id": "run_1", "status": "failed", "summary": ""}]}), stderr="")

        with mock.patch.object(TRR, "BIN", fake_bin), mock.patch.object(TRR.subprocess, "run", side_effect=fake_wrapped):
            out_t = TRR.run(route, FakeSb(), dict(max_turns=10, wall_s=60), "", lambda _e: None, {})
        check("tapeout_route: Rich-wrapped format 500 returns model_output_invalid",
              out_t["end"] == "model_output_invalid" and out_t["model_calls"] == 1 and out_t["usage"]["output"] == 200, str(out_t))

        def fake_ledger_only(cmd, env=None, **kw):
            if cmd[1] == "agent":
                return subprocess.CompletedProcess(cmd, 1, stdout="Agent run failed.\n", stderr="")
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(led), stderr="")

        with mock.patch.object(TRR, "BIN", fake_bin), mock.patch.object(TRR.subprocess, "run", side_effect=fake_ledger_only):
            out_l = TRR.run(route, FakeSb(), dict(max_turns=10, wall_s=60), "", lambda _e: None, {})
        check("tapeout_route: ledger-summary format 500 returns model_output_invalid",
              out_l["end"] == "model_output_invalid" and out_l["frozen_sha256"] == {}, str(out_l))


def test_wrapper_exit_statuses() -> None:
    """Both regen_public_tanuki.sh and gpu_host_trials.sh must exit non-zero when a child fails."""
    regen = HERE.parent / "gen/regen_public_tanuki.sh"
    gpu = HERE / "serve/gpu_host_trials.sh"
    for label, p in (("regen_public_tanuki.sh", regen), ("gpu_host_trials.sh", gpu)):
        syn = subprocess.run(["bash", "-n", str(p)], capture_output=True, text=True)
        check(f"{label}: valid bash syntax", syn.returncode == 0, syn.stderr)

    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        # 1. regen_public_tanuki.sh: failing remote docker exits non-zero and does not create stage
        rbin = td_p / "rbin"
        rbin.mkdir()
        (rbin / "rsync").write_text("#!/usr/bin/env bash\nexit 0\n")
        (rbin / "ssh").write_text(
            "#!/usr/bin/env bash\nshift\ncmd=\"$*\"\n"
            "bash -c 'docker() { echo sim fail >&2; return 2; }; export -f docker; mkdir -p agent-work/sbb-regen-x/repo; '\"$cmd\"''\n"
        )
        for f in (rbin / "rsync", rbin / "ssh"):
            f.chmod(0o755)
        stage = td_p / "stage"
        r_res = subprocess.run(["bash", str(regen), "x", str(stage)], cwd=td_p,
                               env={**os.environ, "PATH": f"{rbin}:{os.environ['PATH']}"}, capture_output=True, text=True)
        check("regen_public_tanuki.sh: failing child exits non-zero and stages nothing",
              r_res.returncode == 2 and not stage.exists(), f"rc={r_res.returncode} stage={stage.exists()} out={r_res.stdout}")

        # 2. gpu_host_trials.sh: failing trial.py exits non-zero; bundle mismatch / failing grade_run.py also exits non-zero
        gdir = td_p / "gpu"
        gbin, rmt_bin, fhome = gdir / "bin", gdir / "remote_bin", gdir / "home"
        for d in (gbin, rmt_bin, fhome / "agent-work/sbb-gpu/repo/bench/runner", fhome / "agent-work/sbb-gpu/runs", fhome / "agent-work/sbb-run/bundles-gpu"):
            d.mkdir(parents=True)
        img_id = json.loads((HERE / "hosts.json").read_text())["gpu-host"]["image_id"]
        insts = gdir / "insts.txt"
        insts.write_text("f5-pwm-master-mixed\n")
        (gbin / "rsync").write_text("#!/usr/bin/env bash\nexit 0\n")
        (rmt_bin / "python3").write_text("#!/usr/bin/env bash\necho sim trial fail >&2\nexit 2\n")
        (gbin / "python3").write_text(
            f"#!/usr/bin/env bash\n"
            f"if [ \"${{1:-}}\" = \"bundle_for.py\" ]; then echo deadbeef; exit 0; fi\n"
            f"if [ \"${{1:-}}\" = \"grade_run.py\" ]; then exit 0; fi\n"
            f"exec \"{sys.executable}\" \"$@\"\n"
        )
        (gbin / "ssh").write_text(
            f"#!/usr/bin/env bash\nshift\ncmd=\"$*\"\n"
            f"case \"$cmd\" in\n"
            f"  *\"docker image inspect\"*) echo '{img_id}'; exit 0 ;;\n"
            f"  *\"xargs\"*) HOME='{fhome}' PATH='{rmt_bin}:'\"$PATH\" bash -c \"cd \\\"\\$HOME\\\" && $cmd\"; exit $? ;;\n"
            f"  *) exit 0 ;;\n"
            f"esac\n"
        )
        for f in (gbin / "rsync", gbin / "ssh", gbin / "python3", rmt_bin / "python3"):
            f.chmod(0o755)
        g_env = {**os.environ, "HOME": str(fhome), "PATH": f"{gbin}:{os.environ['PATH']}"}
        g_res = subprocess.run(["bash", str(gpu), str(insts), "bare-gpt-oss-20b-local"], env=g_env, capture_output=True, text=True)
        check("gpu_host_trials.sh: failing trial.py makes wrapper exit non-zero",
              g_res.returncode != 0, f"rc={g_res.returncode} out={g_res.stdout} err={g_res.stderr}")

        # 3. gpu_host_trials.sh: trial.py succeeds (0), but ungraded run has mismatched bundle -> wrapper exits non-zero
        (rmt_bin / "python3").write_text("#!/usr/bin/env bash\nexit 0\n")
        bad_run = fhome / "agent-work/sbb-run/runs-gpu/run1"
        bad_run.mkdir(parents=True)
        (bad_run / "record.json").write_text(json.dumps({"status": "ungraded", "instance": "f5-pwm-master-mixed", "bundle_sha256": "wronghash"}))
        g_res2 = subprocess.run(["bash", str(gpu), str(insts), "bare-gpt-oss-20b-local"], env=g_env, capture_output=True, text=True)
        check("gpu_host_trials.sh: ungraded bundle mismatch makes wrapper exit non-zero",
              g_res2.returncode != 0, f"rc={g_res2.returncode} out={g_res2.stdout} err={g_res2.stderr}")


def main() -> int:
    test_wrapper_exit_statuses()
    test_model_output_invalid_is_the_models_failure()
    test_gemini_function_response_ids()
    test_vertex_urls_auth_refresh_and_redaction()
    test_classify_kinds()
    test_anthropic_and_gemini_effort()
    test_trial_restart_cost_and_no_double_grading()
    test_tapeout_route_mid_trial_failure_and_env_scrubbing()
    test_gpt_oss_script_safety()
    test_setups_parity_caps_and_notes()
    test_latest_models_pricing_and_docs_parity()
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS) - len(failed)} of {len(RESULTS)} passed ({len(failed)} failed)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

"""The Tapeout-harness arm: `tapeout agent` in DV mode (its Ledger, its claim rule) on the same model, bundle, sandbox and limits.

Tapeout runs on this machine from the tool-pack checkout (SBB_TAPEOUT_DIR) with a throwaway TAPEOUT_HOME and workspace,
no .env loading, and the model key in its process environment only. The workspace's dv_sandbox.json points it at the
trial's running container; every tool call executes there. Escalation to a different model and the vision delegate are
off, so the model under test is the only model called.

Only a submission that `dv_submit` accepted is graded: it is frozen in /work/.tapeout_submitted (dv_toolpack.FROZEN), and
the trial collects that directory. Usage comes from the Ledger's agent turns (provider-reported tokens).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time

import agent_loop as AL
import providers as PR

TAPEOUT_DIR = pathlib.Path(os.environ.get("SBB_TAPEOUT_DIR", "/Users/elcruzo/Desktop/Analog Mixed Signal/tapeout-sbb-toolpack"))
BIN = TAPEOUT_DIR / ".venv/bin"
FROZEN = ".tapeout_submitted"
KEY_ENV = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY",
           "deepinfra": "DEEPINFRA_API_KEY", "llamacpp": "LLAMA_SERVER_API_KEY"}   # Tapeout's registry names (llm/registry.py PROVIDER_CATALOG)
GOAL = ("Read /work/TASK.md and /work/WORKSPACE.md and carry out the task. Write your submission into /work/submission exactly as "
        "TASK.md specifies, then submit it with dv_submit.")
LEDGER_DUMP = r"""
import json, sys
from tapeout_engine.engine import TapeoutEngine
e = TapeoutEngine(sys.argv[1]); snap = e.ledger.snapshot()
turns = e.ledger.list_agent_turns(limit=100000)
runs = [r for r in snap["runs"] if r["kind"] in ("agent", "dv")]
subs = [r for r in runs if r["kind"] == "dv" and r.get("tool_name") == "dv_submit" and (r.get("metrics") or {}).get("accepted")]
print(json.dumps({"frozen_sha256": (subs[0].get("metrics") or {}).get("files") if subs else None, "turns": [{k: t.get(k) for k in ("role", "provider", "model", "input_tokens", "output_tokens", "reasoning_tokens", "cost_usd")} for t in turns],
                  "agent_runs": [{k: r.get(k) for k in ("id", "status", "summary", "metrics")} for r in runs if r["kind"] == "agent"],
                  "dv_runs": sum(1 for r in runs if r["kind"] == "dv"),
                  "claims": [{k: c.get(k) for k in ("id", "status", "statement")} for c in snap["claims"]]}, default=str))
"""


def run(route, sb, limits, key: str, log, task: dict) -> dict:
    if not (BIN / "tapeout").exists():
        raise AL.RouteFailed("config", f"no tapeout CLI at {BIN}")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="sbb-tapeout-", dir=pathlib.Path.home() / "agent-work/sbb-run"))
    ws, home = tmp / "ws", tmp / "home"
    ws.mkdir(); home.mkdir()
    try:
        (ws / "dv_sandbox.json").write_text(json.dumps({"runtime": sb.runtime, "host": sb.host, "container": sb.name, "workdir": "/work",
                                                        "task": task, "tools": sb.tools}))
        env = {k: v for k, v in os.environ.items()
               if not k.endswith(("_API_KEY", "_TOKEN", "_BASE_URL")) and not k.startswith(("AWS_", "TAPEOUT_", "GOOGLE_"))}
        env.update(TAPEOUT_HOME=str(home), TAPEOUT_DOTENV="0", TAPEOUT_SECRET_BACKEND="file", NO_COLOR="1")
        if key:
            env[KEY_ENV[route["tapeout_provider"]]] = key
        argv = [str(BIN / "tapeout"), "agent", "-w", str(ws), "--provider", route["tapeout_provider"], "--model", route["model"],
                "--max-turns", str(limits["max_turns"]), "--escalation-model", route["model"], "--vision-delegate", "none"]
        if route.get("base_url"):
            argv += ["--base-url", route["base_url"]]
        if route.get("reasoning_effort"):
            argv += ["--reasoning-effort", route["reasoning_effort"]]
        if route.get("max_tokens"):
            argv += ["--max-tokens", str(route["max_tokens"])]
        t0 = time.time()
        try:
            p = subprocess.run([*argv, GOAL], env=env, capture_output=True, text=True, timeout=limits["wall_s"])
            rc, out, err, timed_out = p.returncode, p.stdout, p.stderr, False
        except subprocess.TimeoutExpired as e:
            rc, out, err, timed_out = None, str(e.stdout or ""), str(e.stderr or ""), True
        log(dict(event="tapeout_exit", code=rc, timed_out=timed_out, stdout_tail=out[-3000:], stderr_tail=err[-2000:]))
        dump = subprocess.run([str(BIN / "python"), "-c", LEDGER_DUMP, str(ws)], env=env, capture_output=True, text=True, timeout=300)
        led = json.loads(dump.stdout) if dump.returncode == 0 and dump.stdout.strip() else {"turns": [], "agent_runs": [], "dv_runs": 0, "claims": [], "frozen_sha256": None}
        log(dict(event="tapeout_ledger", **{k: led[k] for k in ("agent_runs", "dv_runs", "claims")}))
        assistant = [t for t in led["turns"] if t.get("role") == "assistant"]
        usage = dict(input=sum(t.get("input_tokens") or 0 for t in assistant), output=sum(t.get("output_tokens") or 0 for t in assistant),
                     reasoning=sum(t.get("reasoning_tokens") or 0 for t in assistant), cached_input=0)
        run_summaries = "\n".join(str(r.get("summary") or "") for r in led.get("agent_runs", []))
        if rc == 1 and PR.MODEL_OUTPUT_INVALID.search(out + "\n" + err + "\n" + run_summaries):
            # the model's output broke the chat format (llama.cpp's 500): an agent outcome, graded like the bare arm's
            return dict(end="model_output_invalid", model_calls=len(assistant), tool_calls=led["dv_runs"], usage=usage, wall_s=round(time.time() - t0, 1),
                        scaffold=f"tapeout agent (DV mode) from {TAPEOUT_DIR.name}", tapeout_exit=rc, pull_dir=FROZEN, frozen_sha256={},
                        tapeout_cost_usd=round(sum(t.get("cost_usd") or 0 for t in assistant), 4))
        if rc in (1, 2):
            text = (out + err).lower()
            kind = "auth" if any(s in text for s in ("401", "invalid x-api-key", "authentication", "api key")) else \
                   "credit" if any(s in text for s in ("credit", "quota", "billing")) else "provider" if rc == 1 else "config"
            raise AL.RouteFailed(kind, (err or out)[-400:], usage=usage, model_calls=len(assistant), tool_calls=led["dv_runs"])
        frozen = {pathlib.PurePosixPath(k).name: v for k, v in (led.get("frozen_sha256") or {}).items()}
        accepted = bool(frozen)
        end = "submitted" if accepted else ("wall_time" if timed_out else {0: "stopped_without_submit", 3: "incomplete"}.get(rc, f"exit_{rc}"))
        return dict(end=end, model_calls=len(assistant), tool_calls=led["dv_runs"], usage=usage, wall_s=round(time.time() - t0, 1),
                    scaffold=f"tapeout agent (DV mode) from {TAPEOUT_DIR.name}", tapeout_exit=rc, pull_dir=FROZEN, frozen_sha256=frozen if accepted else {},
                    tapeout_cost_usd=round(sum(t.get("cost_usd") or 0 for t in assistant), 4))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

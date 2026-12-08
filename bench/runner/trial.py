#!/usr/bin/env python3
"""One ScoreboardBench trial with a model: (instance, setup, attempt). The model is called from this machine; the agent's
commands run in a sandbox container with no network and no credential (sandbox_exec.py).

  trial.py --instance ID --setup bench/runner/setups/<file>.json --attempt N [--host local|tanuki] [--runs-dir DIR] [--label pilot]

Steps: build the bundle; start the sandbox on the host; run the setup's first route (agent_loop.py, or the Codex login
route, codex_route.py); if the route fails (auth, credit, persistent outage) the trial is discarded and started fresh on
the next route, so a failed call is never graded; collect /work/submission; grade it here with bench/graders/grade.py;
write runs/<run-id>/record.json and transcript.jsonl.

Validity, enforced here and in the record (`status`):
  completed        the route served the trial and the grader reached a verdict (passed or not);
  infra_fault      no route served it, the sandbox failed, no model output token was produced, or the grader refused;
                   excluded from every rate and re-run.
Keys: read by name from the file in SBB_ENV_FILE (default: the Tapeout product .env), held in this process only, never
written, logged or passed to a subprocess other than the route that needs them.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import uuid

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path[:0] = [str(HERE), str(BENCH / "graders"), str(BENCH / "gen")]
import agent_loop as AL          # noqa: E402
import bundle as BU              # noqa: E402
import grade as G                # noqa: E402
import providers as PR           # noqa: E402
from run import collect          # noqa: E402
from sandbox_exec import Sandbox, SandboxError   # noqa: E402

RUNNER_VERSION = "0.2.0"
ENV_FILE = pathlib.Path(os.environ.get("SBB_ENV_FILE", "/Users/elcruzo/Desktop/Analog Mixed Signal/Tapeout/.env"))
HOSTS = json.loads((HERE / "hosts.json").read_text())
PRICES = json.loads((HERE / "prices.json").read_text())
DEFAULT_LIMITS = dict(max_turns=200, wall_s=3600, memory="6g", cpus="2", pids=1024)


def env_key(name: str, env_file: pathlib.Path | None = None) -> str | None:
    """The value of one variable of the env file (ENV_FILE unless a route names its own), or None. Nothing is printed."""
    f = env_file or ENV_FILE
    if not name or not f.is_file():
        return None
    for line in f.read_text().splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[7:]
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if k.strip() == name:
                return v.strip().strip('"').strip("'") or None
    return None


GRADER_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "USER", "LOGNAME", "SHELL", "DOCKER_HOST")


def grader_env() -> dict:
    """The grader's environment: an allow-list (and the benchmark's own SB_* settings), never the organiser's whole shell,
    which may hold credentials (bench/AUDIT_05.md, correction 5)."""
    return {k: v for k, v in os.environ.items() if k in GRADER_ENV or k.startswith("SB_")}


def pricer(provider: str, model: str):
    """usage -> USD from bench/runner/prices.json, or None when the route is not metered or the model has no price."""
    p = PRICES["models"].get(model)
    if provider == "codex-login" or p is None:
        return lambda u: None

    def usd(u):
        inp, cr, cw, out = (u.get(k) or 0 for k in ("input", "cached_input", "cache_write", "output"))   # a provider may report None
        crp = p.get("cache_read", p["input"])
        if provider == "anthropic":           # input_tokens excludes cache reads and writes
            c = inp * p["input"] + cr * crp + cw * p.get("cache_write", p["input"]) + out * p["output"]
        else:                                 # input_tokens includes cached reads and (for OpenAI Responses) cache writes
            c = max(0, inp - cr - cw) * p["input"] + cr * crp + cw * p.get("cache_write", p["input"]) + out * p["output"]
        return round(c / 1e6, 4)
    return usd


def price_basis(provider, model):
    p = PRICES["models"].get(model)
    if provider == "codex-login":
        return "plan, not metered (ChatGPT login)"
    if p is None:
        return "not metered: no price on file for this route (free tier or local GPU)"
    notes = [f"provider-reported token counts times bench/runner/prices.json ({PRICES['date']})"]
    if "cache_read" not in p:
        notes.append("cached input priced at the input rate (no cache-read price on file): an upper bound")
    if provider in ("anthropic", "openai") and "cache_write" not in p:
        notes.append("cache writes priced at the input rate (no cache-write price on file): a lower bound")
    return "; ".join(notes)


_VERTEX_ID = re.compile(r"^[A-Za-z0-9._:-]+$")


def make_provider(route):
    kind = route["provider"]
    key = env_key(route["key"], pathlib.Path(route["env_file"]) if route.get("env_file") else None) if route.get("key") else ""
    if route.get("key") and not key:
        raise AL.RouteFailed("no_key", f"{route['key']} is not set in the harness env file")
    cls = PR.KINDS[kind]
    p = cls(name=kind, model=route["model"], key=key or "", base_url=route.get("base_url", ""), reasoning=route.get("reasoning"),
            max_output=route.get("max_output", 32000))
    if kind == "gemini-vertex":
        p.project, p.location = _vertex_target(route)
        p.token_fn = adc_token
        try:
            p.refresh_token()   # fails loudly now, before a sandbox starts, and caches the token for turn 1
        except PR.ProviderError as e:
            raise AL.RouteFailed(e.kind, e.message) from None
    return p


def _vertex_target(route):
    """(project, location) for a Vertex route, from the variables the route names in the env file."""
    env_file = pathlib.Path(route["env_file"]) if route.get("env_file") else None
    got = {v: env_key(route[v], env_file) for v in ("project_env", "location_env")}
    missing = [route[v] for v, val in got.items() if not val]
    if missing:
        raise AL.RouteFailed("no_key", f"{', '.join(missing)} not set in the harness env file")
    for v, val in got.items():
        if not _VERTEX_ID.fullmatch(val):
            raise AL.RouteFailed("config", f"{route[v]} has invalid Vertex identifier characters")
    return got["project_env"], got["location_env"]


def adc_token() -> str:
    """An OAuth access token from this machine's gcloud application-default credentials. Never printed or logged.
    Raises ProviderError so a mid-trial refresh timeout is retried and a refresh failure preserves prior billed usage."""
    try:
        r = subprocess.run(["gcloud", "auth", "application-default", "print-access-token"], capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise PR.ProviderError("transport", None, "gcloud auth application-default print-access-token timed out") from None
    except OSError as e:
        raise PR.ProviderError("auth", None, f"gcloud application-default credentials unavailable: {type(e).__name__}") from None
    if r.returncode != 0 or not r.stdout.strip():
        raise PR.ProviderError("auth", None, f"gcloud auth application-default print-access-token exited {r.returncode}")
    return r.stdout.strip()


def bundle_sha(d: pathlib.Path) -> str:
    """sha256 over a bundle's files: sorted relative paths and contents."""
    h = hashlib.sha256()
    for f in sorted(p for p in pathlib.Path(d).rglob("*") if p.is_file()):
        h.update(str(f.relative_to(d)).encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def sandbox_for(host: str, limits: dict) -> Sandbox:
    """A sandbox on `host` (hosts.json): on this machine for `local` and for an entry marked `here`, else over ssh."""
    h = HOSTS[host]
    return Sandbox("local" if host == "local" or h.get("here") else host, h["image"], limits)


def run_route(route, inst, ws_dir, limits, host, log, bundle=None):
    """Fresh bundle and sandbox for this route (a copy of `bundle` when the organiser built it elsewhere). Returns (outcome,
    sandbox) with the sandbox still running."""
    prov, key = None, ""
    if route["provider"] == "tapeout":
        key = env_key(route["key"], pathlib.Path(route["env_file"]) if route.get("env_file") else None) if route.get("key") else ""
        if route.get("key") and not key:
            raise AL.RouteFailed("no_key", f"{route['key']} is not set in the harness env file")
    elif route["provider"] != "codex-login":
        prov = make_provider(route)   # validate credentials/ADC before building the bundle or starting a sandbox
    if ws_dir.exists():
        shutil.rmtree(ws_dir)
    if bundle:
        shutil.copytree(bundle, ws_dir, symlinks=True)
    else:
        BU.build_bundle(inst, ws_dir)
    sb = sandbox_for(host, limits)
    sb.start(ws_dir)
    try:
        if route["provider"] == "codex-login":
            import codex_route
            out = codex_route.run(route, sb, limits, log)
        elif route["provider"] == "tapeout":
            import tapeout_route
            task = dict(family=inst["family"], ip=inst["ip"], version=inst["version"], allow_agent_cfg_lag=bool(inst["params"].get("allow_agent_cfg_lag")))
            out = tapeout_route.run(route, sb, limits, key, log, task)
        else:
            out = AL.run(prov, sb, limits, pricer(route["provider"], route["model"]), log)
    except BaseException:
        sb.stop()
        raise
    return out, sb


def grade_into(rec: dict, run_dir: pathlib.Path) -> dict:
    """Grade the collected submission of a run (run_dir/submission) with the benchmark's grader, and record the result."""
    g = subprocess.run([sys.executable, str(BENCH / "graders/grade.py"), rec["instance"], str(run_dir / "submission")], capture_output=True, text=True,
                       timeout=4 * 3600, env=grader_env())
    try:
        res = json.loads(g.stdout)
    except ValueError:
        res = dict(passed=False, reward=0.0, rows=[], notes=["grader output was not JSON: " + g.stdout[-300:] + g.stderr[-300:]])
    rec.update(grader=res, grader_exit_status=g.returncode, passed=bool(res.get("passed")), reward=float(res.get("reward") or 0.0))
    rec["status"] = "completed" if g.returncode == 0 else "infra_fault"
    if g.returncode:
        rec["exclusion"] = "grader exit status " + str(g.returncode) + ": " + str((res.get("notes") or [""])[0])[:300]
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instance", required=True); ap.add_argument("--setup", required=True); ap.add_argument("--attempt", type=int, default=1)
    ap.add_argument("--host", default="local", choices=sorted(HOSTS)); ap.add_argument("--label", default="")
    ap.add_argument("--runs-dir", default=str(pathlib.Path.home() / "agent-work/sbb-run/runs"))
    ap.add_argument("--no-grade", action="store_true", help="collect only; grade_run.py grades the run directory later (trials run on a GPU host)")
    ap.add_argument("--bundle", help="the instance's bundle, built by the organiser (bundle_for.py); the GPU host cannot render one")
    a = ap.parse_args()
    setup = json.loads(pathlib.Path(a.setup).read_text())
    inst = G.find_instance(a.instance)
    if inst is None or inst.get("status") in ("suspended", "provisional"):
        sys.exit(f"instance {a.instance} is unknown, suspended or provisional; not run")
    limits = dict(DEFAULT_LIMITS, **setup.get("limits", {}), max_usd=setup.get("max_usd", 10))
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rid = f"{stamp}-{a.instance}-{setup['name'].replace('/', '_')}-a{a.attempt}-{uuid.uuid4().hex[:6]}"
    run_dir = pathlib.Path(a.runs_dir).expanduser() / rid
    run_dir.mkdir(parents=True)
    tlog = (run_dir / "transcript.jsonl").open("w")

    def log(ev):
        tlog.write(json.dumps(dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), **ev), default=str) + "\n"); tlog.flush()

    rec = dict(run_id=rid, runner_version=RUNNER_VERSION, label=a.label, instance=a.instance, family=inst["family"], ip=inst["ip"], version=inst["version"],
               split=inst["split"], instance_status=inst.get("status"), open_book=bool(inst.get("open_book")), open_book_only=bool(inst.get("open_book_only")),
               setup=dict(name=setup["name"], arm=setup.get("arm"), training_cutoff=setup.get("training_cutoff"), provider_retains_inputs=setup.get("provider_retains_inputs")),
               attempt=a.attempt, host=a.host, image=HOSTS[a.host]["image"], limits=limits,
               network="none (sandbox); model called from " + ("the GPU host itself (local model)" if HOSTS[a.host].get("here") else "the organiser's machine"),
               credentials_in_sandbox="none", bundle_sha256=bundle_sha(a.bundle) if a.bundle else None, started=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), routes_tried=[])
    out, sb, route = None, None, None
    for idx, route in enumerate(setup["routes"]):
        log(dict(event="route_start", route_index=idx, provider=route["provider"], model=route["model"], restarted_fresh_sandbox=idx > 0))
        try:
            out, sb = run_route(route, inst, run_dir / "workspace", limits, a.host, log, a.bundle)
            rec["routes_tried"].append(dict(provider=route["provider"], model=route["model"], result="served"))
            break
        except AL.RouteFailed as e:
            spent = getattr(e, "usage", None) or {}
            calls = getattr(e, "model_calls", 0) or 0
            tools_n = getattr(e, "tool_calls", 0) or 0
            price_as = route.get("pricing_provider", route["provider"])
            failed_cost = pricer(price_as, route["model"])(spent) if spent else 0.0
            rec["routes_tried"].append(dict(provider=route["provider"], model=route["model"], result="failed", kind=e.kind, message=PR.redact(e.message),
                                            model_calls=calls, tool_calls=tools_n, usage=spent, cost_usd=failed_cost))
            log(dict(event="route_failed", route_index=idx, kind=e.kind, message=PR.redact(e.message), model_calls=calls, tool_calls=tools_n, usage=spent))
            if "fallback_on" in route and e.kind not in route["fallback_on"]:
                break   # this route's fallback is for the listed failures only (Gemini: availability, not auth or a bad request)
        except SandboxError as e:
            rec["routes_tried"].append(dict(provider=route["provider"], model=route["model"], result="sandbox_fault", message=str(e)[:300]))
            break
    failed = [r.get("cost_usd") for r in rec["routes_tried"] if r["result"] == "failed"]
    rec["mid_trial_restart"] = len(rec["routes_tried"]) > 1 and any(r.get("model_calls", 0) > 0 for r in rec["routes_tried"][:-1] if r["result"] == "failed")
    if out is None:
        rec.update(status="infra_fault",
                   cost_usd_with_failed_routes=None if None in failed else round(sum(failed), 4),
                   exclusion="no route served the trial: " + "; ".join(f"{r['provider']}: {r.get('kind') or r['result']}" for r in rec["routes_tried"]))
    else:
        try:
            sb.pull(out.get("pull_dir", "submission"), run_dir / "pulled" / "submission")   # run.collect reads <dir>/submission
        finally:
            sb.stop()
        if "frozen_sha256" in out:   # Tapeout arm: only the files dv_submit accepted, unchanged since, are graded
            got = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (run_dir / "pulled" / "submission").iterdir()} \
                if (run_dir / "pulled" / "submission").is_dir() else {}
            if got != out["frozen_sha256"]:
                rec["submission_withheld"] = dict(reason="no accepted dv_submit" if not out["frozen_sha256"] else "frozen files changed after acceptance",
                                                  accepted=out["frozen_sha256"], found=got)
                shutil.rmtree(run_dir / "pulled", ignore_errors=True)
        notes, have = collect(run_dir / "pulled", run_dir / "submission") if (run_dir / "pulled" / "submission").is_dir() else (["no submission directory"], False)
        shutil.rmtree(run_dir / "pulled", ignore_errors=True)
        price_as = route.get("pricing_provider", route["provider"])
        usd = pricer(price_as, route["model"])(out["usage"])
        route_info = dict(provider=route["provider"], model=route["model"], reasoning=route.get("reasoning") or route.get("reasoning_effort"))
        if route.get("tapeout_provider"):
            route_info["tapeout_provider"] = route["tapeout_provider"]
        rec.update(route=route_info, outcome=out, usage=out["usage"],
                   cost_usd=usd, cost_basis=price_basis(price_as, route["model"]), submission_notes=notes, submission_present=have,
                   cost_usd_with_failed_routes=None if usd is None or None in failed else round(usd + sum(failed), 4))
        if out.get("model_calls", 0) == 0 or not out["usage"].get("output"):
            rec.update(status="infra_fault", exclusion="the route produced no model output token; not graded")
        elif a.no_grade:
            rec["status"] = "ungraded"   # graded later on the organiser's machine by grade_run.py, from this run directory
        else:
            grade_into(rec, run_dir)
    shutil.rmtree(run_dir / "workspace", ignore_errors=True)
    rec["ended"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    tlog.close()
    rec["transcript_sha256"] = hashlib.sha256((run_dir / "transcript.jsonl").read_bytes()).hexdigest()
    (run_dir / "record.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
    print(json.dumps({k: rec.get(k) for k in ("run_id", "status", "passed", "reward", "cost_usd", "exclusion")} | {"route": (rec.get("route") or {}).get("provider"),
                      "end": (rec.get("outcome") or {}).get("end")}, indent=1))
    return 0 if rec["status"] in ("completed", "ungraded") else 2


if __name__ == "__main__":
    sys.exit(main())

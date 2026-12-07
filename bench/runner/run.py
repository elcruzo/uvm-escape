#!/usr/bin/env python3
"""ScoreboardBench agent runner: one (task instance, agent setup, attempt) per invocation.

  run.py --instance ID --setup bench/runner/setups/<file>.json --attempt N [--runs-dir DIR]
         [--network none|proxy] [--keep-workspace] [--force-provisional]

Steps: (1) build the task bundle into a fresh workspace (bundle.py: allow-listed files, leak check);
(2) start the agent in a container that mounts only that workspace; (3) collect workspace/submission;
(4) grade it on the organiser side with bench/graders/grade.py; (5) write a run record.

ISOLATION, AS ENFORCED BY THIS SCRIPT (verified by bench/runner/selftest.py; see bench/runner/README.md)
  * Container from a pinned local image; `--read-only` root; `--cap-drop ALL`; `no-new-privileges`;
    non-root user; memory, CPU and process limits; wall-clock limit enforced from the host.
  * Mounts: the workspace at /work (read-write) and a tmpfs at /tmp. Nothing else of the host. The
    repository, the oracle, the mutants, the results, the hidden instances and the secret seed are
    not mounted; the bundle is checked for them before the container starts.
  * Network `none`: no interface but loopback. Network `proxy`: the container is attached only to a
    Docker `--internal` network; its sole peer is a sidecar that admits HTTPS CONNECT to the
    adapter's allow-list (the model API host) and refuses everything else; the container's DNS
    forwarder is set to an unroutable address. The proxy's request log is stored with the record.
  * Credentials: the adapter names environment variables (e.g. ANTHROPIC_API_KEY). Their values are
    read from this process's environment at run time and handed to `docker run -e NAME`; they are not
    written to the workspace, the record, the transcript header or any image.

NOT ENFORCED
  * Cost and token counts are AGENT-REPORTED: they are parsed from the transcript, which is the
    container's output, so an agent can print a result event and set its own cost. The only
    independent measure is the byte count of the proxy (record field proxy_bytes). A grader result is
    never returned to the agent: the grader JSON contains ground truth (bench/AUDIT_02.md, 5.2).
  * What the agent sends to the model provider through the allowed host (TLS is not inspected): the
    bundle content can leave the container that way, and anything the provider's servers return can
    enter it. A provider-side web-search or code-execution tool, if the model has one, is outside
    this control.
  * Kernel or container-runtime escapes; side channels; Docker's default seccomp profile is used.
  * The agent can read its own API key from its environment.
  * Dummy agents get one extra read-only mount (/dummy) with a stored submission; the record says so.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, pathlib, shutil, subprocess, sys, time, uuid

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(HERE), str(BENCH / "graders"), str(BENCH / "gen")]
import adapters               # noqa: E402
import bundle as BU           # noqa: E402
import grade as G             # noqa: E402
from adapters.base import PROMPT, BASE_IMAGE   # noqa: E402

RUNNER_VERSION = "0.1.0-rc3"
MAX_SUB_FILES, MAX_SUB_BYTES = 16, 4 << 20
PRICES = json.loads((HERE / "prices.json").read_text())


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def image_id(image):
    r = sh(["docker", "image", "inspect", "--format", "{{.Id}}", image])
    return r.stdout.strip() if r.returncode == 0 else None


def collect(workspace: pathlib.Path, dest: pathlib.Path):
    """Copy workspace/submission to dest: top-level regular files only, bounded. Returns notes."""
    src, notes = workspace / "submission", []
    if dest.exists():
        shutil.rmtree(dest)
    if not src.is_dir() or src.is_symlink():
        return ["no submission directory"], False
    dest.mkdir(parents=True)
    n = size = 0
    for p in sorted(src.iterdir()):
        if p.is_symlink() or not p.is_file():
            notes.append(f"skipped {p.name}: not a regular file"); continue
        if not G.plain_name(p.name):
            notes.append(f"skipped {p.name!r}: not a plain name"); continue
        s = p.stat().st_size
        if n >= MAX_SUB_FILES or size + s > MAX_SUB_BYTES:
            notes.append(f"skipped {p.name}: submission limit ({MAX_SUB_FILES} files, {MAX_SUB_BYTES} bytes)"); continue
        shutil.copyfile(p, dest / p.name); n += 1; size += s
    return notes, True


def cost(usage, setup):
    """(usd, basis). The CLI's own figure when it reports one; else tokens times the price table; else None."""
    if usage.get("cost_usd_reported_by_cli") is not None:
        return float(usage["cost_usd_reported_by_cli"]), "AGENT-REPORTED: read from the transcript the container printed; not verified by the organiser"
    p = PRICES["models"].get(setup.get("model") or "")
    if p and usage.get("input_tokens") is not None and usage.get("output_tokens") is not None:
        c = usage["input_tokens"] * p["input"] + usage["output_tokens"] * p["output"]
        c += (usage.get("cache_read_input_tokens") or 0) * (p.get("cache_read") or p["input"])
        c += (usage.get("cache_creation_input_tokens") or 0) * (p.get("cache_write") or p["input"])
        return round(c / 1e6, 4), f"AGENT-REPORTED token counts (read from the transcript) times bench/runner/prices.json ({PRICES['date']}); cache-write tokens priced at the input rate when no cache-write price is on file"
    return None, "not available: the CLI reported neither a cost nor token counts"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instance", required=True); ap.add_argument("--setup", required=True)
    ap.add_argument("--attempt", type=int, default=1); ap.add_argument("--runs-dir", default=str(HERE / "runs"))
    ap.add_argument("--network", choices=["none", "proxy"]); ap.add_argument("--keep-workspace", action="store_true")
    ap.add_argument("--force-provisional", action="store_true")
    a = ap.parse_args()
    setup = json.loads(pathlib.Path(a.setup).read_text())
    inst = G.find_instance(a.instance)
    if inst is None:
        sys.exit(f"unknown instance {a.instance}")
    if inst.get("status") == "suspended":
        sys.exit(f"instance {a.instance} is SUSPENDED and is not run: {inst.get('suspended_reason')}")
    if inst.get("status") == "provisional" and not a.force_provisional:
        sys.exit(f"instance {a.instance} is PROVISIONAL and is not run")
    ad = adapters.get(setup["scaffold"])
    if ad.api_key_env:   # a key in the agent's container is not allowed; model setups run through trial.py
        sys.exit(f"scaffold {ad.name} needs a model key; model setups run through bench/runner/trial.py, which keeps the key on this machine")
    network = a.network or setup.get("network") or ("proxy" if ad.allow_hosts else "none")
    if network == "none" and ad.api_key_env:
        sys.exit(f"scaffold {ad.name} needs the model API; use --network proxy")
    missing = [k for k in ad.api_key_env if not os.environ.get(k)]
    if missing:
        sys.exit(f"environment variable(s) {', '.join(missing)} not set. The runner reads the API key from the environment at run time; "
                 "it does not read a keychain, an OAuth session or a file.")
    img = image_id(ad.image)
    if img is None:
        sys.exit(f"image {ad.image} is not present locally (bench/runner/README.md, Section 3)")
    rid = f"{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{a.instance}-{setup['name'].replace('/', '_')}-a{a.attempt}-{uuid.uuid4().hex[:6]}"
    run_dir = pathlib.Path(a.runs_dir).resolve() / rid
    ws = run_dir / "workspace"
    run_dir.mkdir(parents=True)
    rec = dict(run_id=rid, runner_version=RUNNER_VERSION, instance=a.instance, family=inst["family"], ip=inst["ip"], version=inst["version"],
               split=inst["split"], instance_status=inst.get("status"), open_book=bool(inst.get("open_book")), open_book_only=bool(inst.get("open_book_only")),
               setup=dict(name=setup["name"], scaffold=ad.name, model=setup.get("model"), effort=setup.get("effort"),
                          training_cutoff=setup.get("training_cutoff"), provider_retains_inputs=setup.get("provider_retains_inputs")),
               attempt=a.attempt, dummy=bool(ad.dummy), image=ad.image, image_id=img, network=network, status="started",
               started=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    try:
        rec["bundle"] = BU.build_bundle(inst, ws)
    except Exception as e:                              # noqa: BLE001
        rec.update(status="infra_fault", exclusion=f"bundle not built: {type(e).__name__}: {str(e)[:300]}")
        (run_dir / "record.json").write_text(json.dumps(rec, indent=1) + "\n"); print(json.dumps(rec, indent=1)); return 2
    if ad.name == "nettest":
        shutil.copyfile(HERE / "nettest.py", ws / "nettest.py")
    ad.prepare(inst, run_dir)
    lim = dict(wall_s=3600, memory="6g", cpus="2", pids="1024"); lim.update(setup.get("limits") or {})
    name = "sb-agent-" + uuid.uuid4().hex[:10]
    cmd = ["docker", "run", "--rm", "--name", name, "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
           "--memory", str(lim["memory"]), "--memory-swap", str(lim["memory"]), "--cpus", str(lim["cpus"]), "--pids-limit", str(lim["pids"]),
           "--user", f"{os.getuid()}:{os.getgid()}", "--tmpfs", "/tmp:rw,exec,size=2g,mode=1777", "-v", f"{ws}:/work", "--workdir", "/work",
           "-e", "HOME=/tmp/home"]
    mounts = [dict(host="<run>/workspace (the bundle)", container="/work", mode="rw"), dict(host="tmpfs", container="/tmp", mode="rw")]
    for h, c in ad.extra_mounts:
        cmd += ["-v", f"{h}:{c}:ro"]; mounts.append(dict(host="<run>/" + pathlib.Path(h).name + " (organiser material for a dummy agent)", container=c, mode="ro"))
    env = dict(ad.env(setup))
    proxy = net = None
    if network == "none":
        cmd += ["--network", "none"]
    else:
        net, proxy = "sb-int-" + uuid.uuid4().hex[:10], "sb-proxy-" + uuid.uuid4().hex[:10]
        r = sh(["docker", "network", "create", "--internal", net])
        if r.returncode != 0:
            rec.update(status="infra_fault", exclusion="docker network create failed: " + r.stderr[:200])
            (run_dir / "record.json").write_text(json.dumps(rec, indent=1) + "\n"); return 2
        sh(["docker", "run", "-d", "--rm", "--name", proxy, "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--memory", "256m",
            "--user", f"{os.getuid()}:{os.getgid()}", "-e", "ALLOW=" + ",".join(ad.allow_hosts), "-e", "PYTHONUNBUFFERED=1",
            "-v", f"{HERE / 'proxy.py'}:/proxy.py:ro", BASE_IMAGE, "python3", "/proxy.py", "8080"])
        r2 = sh(["docker", "network", "connect", net, proxy])
        if r2.returncode != 0:
            sh(["docker", "rm", "-f", proxy]); sh(["docker", "network", "rm", net])
            rec.update(status="infra_fault", exclusion="proxy could not be attached: " + r2.stderr[:200])
            (run_dir / "record.json").write_text(json.dumps(rec, indent=1) + "\n"); return 2
        time.sleep(1.5)
        cmd += ["--network", net, "--dns", "192.0.2.1"]
        env.update(HTTPS_PROXY=f"http://{proxy}:8080", HTTP_PROXY=f"http://{proxy}:8080", https_proxy=f"http://{proxy}:8080", NO_PROXY="localhost,127.0.0.1")
    for k, v in env.items():
        cmd += ["-e", f"{k}={v}"]
    for k in ad.api_key_env:
        cmd += ["-e", k]                               # by name: docker takes the value from this process's environment
    cmd += [ad.image] + ad.command(setup, PROMPT)
    rec.update(mounts=mounts, limits=lim, environment_names=sorted(list(env) + list(ad.api_key_env) + ["HOME"]),
               allow_hosts=ad.allow_hosts if network == "proxy" else [], credentials="by environment-variable name; values not recorded" if ad.api_key_env else "none")
    tpath = run_dir / "transcript.txt"
    t0 = time.time()
    timed_out, rc = False, 125
    try:
        with open(tpath, "w") as tf:
            try:
                p = subprocess.run(cmd, stdout=tf, stderr=subprocess.STDOUT, timeout=lim["wall_s"])
                rc = p.returncode
            except subprocess.TimeoutExpired:
                sh(["docker", "kill", name]); rc, timed_out = None, True
    finally:
        # the proxy container and the internal network are removed whatever happened above (AUDIT_02, 8.2 (b))
        if proxy:
            try:
                log = sh(["docker", "logs", proxy])
                (run_dir / "proxy.log").write_text(log.stdout + log.stderr)
            finally:
                sh(["docker", "rm", "-f", proxy]); sh(["docker", "network", "rm", net])
    wall = round(time.time() - t0, 1)
    if proxy:
        rec["proxy_log"] = "proxy.log"
        import re as _re
        plog = (run_dir / "proxy.log").read_text()
        rec["proxy_bytes"] = dict(up=sum(int(x) for x in _re.findall(r"bytes_up=(\d+)", plog)), down=sum(int(x) for x in _re.findall(r"bytes_down=(\d+)", plog)),
                                  allowed_connections=len(_re.findall(r" ALLOW ", plog)), denied_requests=len(_re.findall(r" DENY ", plog)),
                                  note="measured by the organiser's proxy; the independent measure of traffic to the model API")
    transcript = tpath.read_text(errors="replace")
    usage = ad.parse_usage(transcript)
    usd, basis = (0.0, "dummy agent: no model was called") if ad.dummy else cost(usage, setup)
    notes, have = collect(ws, run_dir / "submission")
    rec.update(wall_s=wall, agent_exit_status=rc, agent_timed_out=timed_out, usage=usage, usage_source="agent-reported (transcript)", cost_usd=usd, cost_basis=basis,
               transcript=str(tpath.relative_to(run_dir)), transcript_sha256=hashlib.sha256(transcript.encode()).hexdigest(),
               submission_notes=notes, submission_present=have)
    if rc in (125, 126, 127):
        rec.update(status="infra_fault", exclusion=f"the container did not start or the agent command was not found (exit {rc}); to be re-run")
    else:
        genv = dict(os.environ)
        for k in ad.api_key_env:
            genv.pop(k, None)                            # the grader never sees a credential
        g = sh([sys.executable, str(BENCH / "graders/grade.py")] + (["--force-provisional"] if a.force_provisional else []) +
               [a.instance, str(run_dir / "submission")], env=genv, timeout=4 * 3600)
        try:
            res = json.loads(g.stdout)
        except ValueError:
            res = dict(passed=False, reward=0.0, rows=[], notes=["grader output was not JSON: " + g.stdout[-300:] + g.stderr[-300:]])
        rec.update(grader=res, grader_exit_status=g.returncode, passed=bool(res.get("passed")), reward=float(res.get("reward") or 0.0))
        if g.returncode != 0:
            rec.update(status="infra_fault", exclusion="grader exit status " + str(g.returncode) + ": " + str((res.get("notes") or [""])[0])[:300] + "; to be re-run")
        else:
            rec["status"] = "completed" if not timed_out else "completed_agent_timeout"
    rec["ended"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    if not a.keep_workspace:
        shutil.rmtree(ws, ignore_errors=True)
        shutil.rmtree(run_dir / "dummy", ignore_errors=True)
    (run_dir / "record.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
    print(json.dumps({k: rec.get(k) for k in ("run_id", "instance", "status", "passed", "reward", "wall_s", "cost_usd", "network", "exclusion")}, indent=1))
    return 0 if rec["status"].startswith("completed") else 2


if __name__ == "__main__":
    sys.exit(main())

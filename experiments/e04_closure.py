#!/usr/bin/env python3
"""E04: false-alarm classes of the OpenTitan PWM master scoreboard and bounded statements under
listed assumptions (the file name is historical: E04 is not a closure, docs/RESULTS_E04.md Section 7).

Counterexample-guided exclusion with the real RTL in the loop (harness/formal/conf_rtl.sv).  Each
job is one bounded cover query; a reached c_reject is validated by
harness/formal/validate_rtl_witness.py (RTL re-simulation, Python port, oracle, real UVM classes).

  python3 experiments/e04_closure.py                 # run every job that has no result yet
  python3 experiments/e04_closure.py --only 's2_'    # jobs whose name matches the regex
  python3 experiments/e04_closure.py --force         # rerun even when a result exists
  python3 experiments/e04_closure.py --adopt         # do not run; parse build/formal/<name>.out as it
                                                     # stands (finished or stopped) and revalidate
  python3 experiments/e04_closure.py --table         # print the stage table from results/e04
  python3 experiments/e04_closure.py --compare       # run 2 (results/e04) against run 1 (results/e04/run1)

At most --jobs (default 3) solver processes run at a time.  Results: results/e04/<name>.json,
witness traces results/e04/<name>_trace*.txt, summary results/e04/summary.json.
"""
import argparse, concurrent.futures, hashlib, json, os, pathlib, re, subprocess, sys, threading, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "results/e04"
BF = ROOT / "build/formal"
sys.path[:0] = [str(ROOT / "harness/formal"), str(ROOT / "experiments")]

BASE = ["CHECKER_MASTER", "NO_ORACLE", "VACUITY"]
LEAD = "MIN_SKEW=3 MAX_SKEW=4"          # scoreboard lead of the real register CDC (replay AUDIT_01)
C1, N1, S1, C2, C3 = "X_LATE_EN", "X_RESETDC", "X_HTBT_EQ", "X_SYNC_EXPIRED", "X_SYNC_SHORT"   # N1 = class C4 of the report


def cfg(div, resn):
    return f"MIN_CLK_DIV={div} MAX_CLK_DIV={div} MIN_DC_RESN={resn} MAX_DC_RESN={resn}"


def job(name, stage, depth, params, defines, space, solver="yices", docker=True, model="live", timeout=4 * 3600, expect=None):
    return dict(name=name, stage=stage, depth=depth, params=f"{params} {LEAD} END={depth - 2}", defines=BASE + defines,
                space=space, solver=solver, docker=docker, model=model, timeout=timeout, expect=expect)


NARROW = "MIN_CNTR_AT=6 MAX_CNTR_AT=7"
BL = "MAX_BLINK_X=5 MAX_BLINK_Y=5"
def vac(name, of, mode_defs, depth, params, space, n=3):
    """c_few alone: is there a trace of the space with fewer than n compared items at the last step?"""
    j = job(name, "vacuity", depth, params + f" VAC_N={n}", mode_defs + ["VAC_ONLY"], space)
    j["defines"] = [d for d in j["defines"] if d != "VACUITY"]; j["of"] = of
    return j


JOBS = [
    # Solver benchmark: plain mode, period 2, C1 excluded, depth 47.
    job("rtl_bench_yices", "bench", 47, cfg(0, 0), ["PLAIN_ONLY", C1], "plain, CLK_DIV=0, DC_RESN=0"),
    job("rtl_bench_bitwuzla", "bench", 47, cfg(0, 0), ["PLAIN_ONLY", C1], "plain, CLK_DIV=0, DC_RESN=0", solver="bitwuzla"),
    job("rtl_bench_z3", "bench", 47, cfg(0, 0), ["PLAIN_ONLY", C1], "plain, CLK_DIV=0, DC_RESN=0", solver="z3", docker=False),
    # Stage (i): plain mode, CLK_DIV 0..1, DC_RESN 0..1, one job per pulse period.
    job("rtl_s1_d0r0", "i", 47, cfg(0, 0), ["PLAIN_ONLY", C1], "plain, CLK_DIV=0, DC_RESN=0 (P=2)"),
    job("rtl_s1_d1r0_a", "i", 71, cfg(1, 0), ["PLAIN_ONLY", C1], "plain, CLK_DIV=1, DC_RESN=0 (P=4)"),
    job("rtl_s1_d0r1_a", "i", 71, cfg(0, 1), ["PLAIN_ONLY", C1], "plain, CLK_DIV=0, DC_RESN=1 (P=4)", expect="reject"),
    job("rtl_s1_d0r1_b", "i", 71, cfg(0, 1), ["PLAIN_ONLY", C1, N1], "plain, CLK_DIV=0, DC_RESN=1 (P=4)"),
    job("rtl_s1_d1r1_b", "i", 113, cfg(1, 1) + " " + NARROW, ["PLAIN_ONLY", C1, N1], "plain, CLK_DIV=1, DC_RESN=1 (P=8), CNTR_EN at 6..7"),
    job("rtl_s1_d0r1_skip0", "i", 71, cfg(0, 1), ["PLAIN_ONLY", C1, "ONLY_RESETDC", "CSR_SKIP0"],
        "plain, CLK_DIV=0, DC_RESN=1, DUTY_CYCLE = reset value, DUTY_CYCLE write seen by the scoreboard"),
    job("rtl_s1_d0r1_skip0n", "i", 66, cfg(0, 1) + " " + NARROW, ["PLAIN_ONLY", C1, "ONLY_RESETDC", "CSR_SKIP0"],
        "as rtl_s1_d0r1_skip0, CNTR_EN at 6..7"),
    # Controls on stage (i), period 2.
    job("rtl_ctl_tight", "control", 47, cfg(0, 0) + " LATE_SLACK=1", ["PLAIN_ONLY", C1], "as rtl_s1_d0r0, C1 bound relaxed by one cycle", expect="reject"),
    job("rtl_ctl_planted", "control", 47, cfg(0, 0), ["PLAIN_ONLY", C1], "as rtl_s1_d0r0, planted defect in a copy of the checker port",
        model="build/formal/planted", expect="reject"),
    # Stage (ii): blink mode, X, Y in 0..5, CNTR_EN at 6..7.
    job("rtl_s2_p2_a", "ii", 71, cfg(0, 0) + f" {NARROW} {BL}", ["BLINK_ONLY", C1, N1], "blink, P=2, X,Y<=5", expect="reject"),
    job("rtl_s2_p2_b", "ii", 71, cfg(0, 0) + f" {NARROW} {BL}", ["BLINK_ONLY", C1, N1, C3], "blink, P=2, X,Y<=5", expect="reject"),
    job("rtl_s2_p2_c", "ii", 71, cfg(0, 0) + f" {NARROW} {BL}", ["BLINK_ONLY", C1, N1, C2], "blink, P=2, X,Y<=5", expect="reject"),
    job("rtl_s2_p2_d", "ii", 71, cfg(0, 0) + f" {NARROW} {BL}", ["BLINK_ONLY", C1, N1, C2, C3], "blink, P=2, X,Y<=5"),
    job("rtl_s2_p4_d", "ii", 107, cfg(0, 1) + f" {NARROW} {BL}", ["BLINK_ONLY", C1, N1, C2, C3], "blink, CLK_DIV=0, DC_RESN=1 (P=4), X,Y<=5"),
    job("rtl_s2_small", "ii", 61, cfg(0, 0) + f" {NARROW} MAX_BLINK_X=3 MAX_BLINK_Y=3", ["BLINK_ONLY", C1, N1], "blink, P=2, X,Y<=3 (FIDELITY M1)"),
    # Stage (iii): heartbeat mode, X in 0..5, Y free, CNTR_EN at 6..7.
    job("rtl_s3_p2_a", "iii", 67, cfg(0, 0) + f" {NARROW} MAX_BLINK_X=5", ["HTBT_ONLY", C1, N1], "heartbeat, P=2, X<=5", expect="reject"),
    job("rtl_s3_p2_b", "iii", 67, cfg(0, 0) + f" {NARROW} MAX_BLINK_X=5", ["HTBT_ONLY", C1, N1, S1], "heartbeat, P=2, X<=5", expect="reject"),
    job("rtl_s3_p2_c", "iii", 67, cfg(0, 0) + f" {NARROW} MAX_BLINK_X=5", ["HTBT_ONLY", C1, N1, C2, C3], "heartbeat, P=2, X<=5", expect="reject"),
    job("rtl_s3_p2_d", "iii", 67, cfg(0, 0) + f" {NARROW} MAX_BLINK_X=5", ["HTBT_ONLY", C1, N1, S1, C2, C3], "heartbeat, P=2, X<=5, A, B, Y free (16 bit)"),
    job("rtl_s3_p2_e", "iii", 67, cfg(0, 0) + f" {NARROW} MAX_BLINK_X=5", ["HTBT_ONLY", "HTBT_COARSE", C1, N1, S1, C2, C3],
        "heartbeat, P=2, X<=5, A,B in {0,0x4000,0x8000,0xC000}, Y in {0x3FFF,0x7FFF}"),
    # Universal vacuity check (c_few alone) on the closed spaces.
    vac("rtl_v_s1_d0r0", "rtl_s1_d0r0", ["PLAIN_ONLY", C1], 47, cfg(0, 0), "plain, P=2"),
    vac("rtl_v_s1_d1r0", "rtl_s1_d1r0_a", ["PLAIN_ONLY", C1], 71, cfg(1, 0), "plain, CLK_DIV=1, DC_RESN=0 (P=4)"),
    vac("rtl_v_s1_d0r1", "rtl_s1_d0r1_b", ["PLAIN_ONLY", C1, N1], 71, cfg(0, 1), "plain, CLK_DIV=0, DC_RESN=1 (P=4)"),
    vac("rtl_v_s2_p2", "rtl_s2_p2_d", ["BLINK_ONLY", C1, N1, C2, C3], 71, cfg(0, 0) + f" {NARROW} {BL}", "blink, P=2, X,Y<=5"),
    vac("rtl_v_s2_p2_x4", "rtl_s2_p2_d", ["BLINK_ONLY", C1, N1, C2, C3], 71, cfg(0, 0) + f" {NARROW} MIN_BLINK_X=4 MAX_BLINK_X=5 MAX_BLINK_Y=5", "blink, P=2, X in 4..5, Y<=5", n=1),
    vac("rtl_v_s3_p2", "rtl_s3_p2_e", ["HTBT_ONLY", "HTBT_COARSE", C1, N1, S1, C2, C3], 67, cfg(0, 0) + f" {NARROW} MAX_BLINK_X=5", "heartbeat (reduced), P=2, X<=5"),
    vac("rtl_v_s3_p2_x4", "rtl_s3_p2_e", ["HTBT_ONLY", "HTBT_COARSE", C1, N1, S1, C2, C3], 67, cfg(0, 0) + f" {NARROW} MIN_BLINK_X=4 MAX_BLINK_X=5", "heartbeat (reduced), P=2, X in 4..5", n=1),
    job("rtl_s3_p4_d", "iii", 99, cfg(0, 1) + f" {NARROW} MAX_BLINK_X=5", ["HTBT_ONLY", C1, N1, S1, C2, C3], "heartbeat, CLK_DIV=0, DC_RESN=1 (P=4), X<=5"),
]


VLOCK = threading.Lock()   # witness validation is serialised (it redirects stdout)


def parse(name, suffix=""):
    f = BF / f"{name}{suffix}.out"
    t = f.read_text() if f.exists() else ""
    reached = {m.group(2): int(m.group(1)) for m in re.finditer(r"Reached cover statement in step (\d+) at \S+: (\S+)", t)}
    unreached = sorted(set(re.findall(r"summary:\s+conf_rtl\.(c_\w+) at ", t)) - set(reached))
    el = re.search(r"Elapsed clock time \[H:MM:SS \(secs\)\]: (\S+) \((\d+)\)", t)
    steps = [int(x) for x in re.findall(r"Checking cover reachability in step (\d+)", t)]
    return dict(done="DONE (" in t, reached=reached, unreached=unreached, wall_s=int(el.group(2)) if el else None,
                last_step=max(steps) if steps else None,
                undriven=bool(re.search(r"has no driver|implicitly declared", t)), error=bool(re.search(r"ERROR", t)))


def run(j, adopt=False):
    name = j["name"]
    t0 = time.time()
    if not adopt:
        env = dict(os.environ, TOP="conf_rtl", SOLVER=j["solver"], PARAMS=j["params"], DOCKER="1" if j["docker"] else "0")
        cmd = [str(ROOT / "harness/formal/run_conf.sh"), name, str(j["depth"]), j["model"] if j["model"] == "live" else str(ROOT / j["model"])] + j["defines"]
        try:
            subprocess.run(cmd, env=env, cwd=ROOT, timeout=j["timeout"], capture_output=True)
        except subprocess.TimeoutExpired:
            ids = subprocess.run(["docker", "ps", "-q", "--filter", f"name=sby_{name}_"], capture_output=True, text=True).stdout.split()
            if ids:
                subprocess.run(["docker", "kill"] + ids, capture_output=True)
    r = dict(j, **parse(name), driver_wall_s=round(time.time() - t0))
    r["complete"] = r["done"] and not r["undriven"] and not r["error"]
    sby = BF / f"{name}.sby"
    r["sby_script"] = sby.read_text() if sby.exists() else None      # the script SBY actually ran (authoritative)
    r["sha256"] = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:16] for f in
                   ("harness/formal/conf_rtl.sv", "harness/formal/run_conf.sh", "checker_models/pwm_checker_master.sv", "build/formal/pwm_rtl_flat.v")}
    r["command"] = f'TOP=conf_rtl SOLVER={j["solver"]} DOCKER={int(j["docker"])} PARAMS="{j["params"]}" harness/formal/run_conf.sh {name} {j["depth"]} {j["model"]} ' + " ".join(j["defines"])
    r["witnesses"] = []
    if r["reached"] and j["model"] == "live":
        import validate_rtl_witness as VW, e04_scout as SC
        import contextlib, io
        buf = io.StringIO()
        with VLOCK, contextlib.redirect_stdout(buf):
            ws = VW.main(str(BF / name), "master", str(OUT), "CSR_SKIP0" in j["defines"])
        (OUT / f"{name}_validation.txt").write_text(buf.getvalue())
        allx = [C1, N1, S1, C2, C3]
        for w in ws:
            w["excluded_by"] = [x for x in allx if SC.excluded(w["cfg"], w["cntr_at"], w["en_wr_at"], w["skew_cfg"], w["skew_en"], {x})]
        r["witnesses"] = ws
    if "c_reject" not in r["reached"] and not r["complete"] and "VAC_ONLY" not in j["defines"]:
        # SBY works step by step: when step k has started, steps 0..k-1 are finished and c_reject is
        # unreached in them; a cover reports the previous step, so trace cycles 0..k-3 are decided.
        k = r["last_step"] or 0
        r["outcome"] = f"STOPPED before depth {j['depth']}: c_reject unreached through step {k - 1} (trace cycles 0..{k - 3})"
        r["decided_depth"] = k
    elif not r["complete"]:
        r["outcome"] = f"INCOMPLETE (last step started: {r['last_step']})"
    elif "c_reject" in r["reached"]:
        k = [w["kind"] for w in r["witnesses"] if "c_reject" in w.get("covers", [])]
        r["outcome"] = f"c_reject reached at step {r['reached']['c_reject']}" + (f": {k[0]}" if k else "")
    elif "VAC_ONLY" in j["defines"]:
        r["outcome"] = (f"c_few reached at step {r['reached']['c_few']}: some trace has fewer than N compared items" if "c_few" in r["reached"]
                        else f"c_few unreached to depth {j['depth']}: every trace has at least N compared items")
    else:
        r["outcome"] = f"c_reject unreached to depth {j['depth']}"
    (OUT / f"{name}.json").write_text(json.dumps(r, indent=1))
    print(f"[{name}] {r['outcome']} | wall {r['wall_s']} s | reached {r['reached']} | unreached {r['unreached']}", flush=True)
    return r


def table():
    order = ["bench", "i", "control", "ii", "iii", "vacuity"]
    short = {"X_LATE_EN": "C1", "X_RESETDC": "C4", "X_HTBT_EQ": "S1", "X_SYNC_EXPIRED": "C2", "X_SYNC_SHORT": "C3"}
    rows, allr = [], []
    for j in sorted(JOBS, key=lambda j: order.index(j["stage"])):
        f = OUT / f"{j['name']}.json"
        x = " ".join(short.get(d, d) for d in j["defines"] if d.startswith(("X_", "ONLY_", "CSR_"))) or "none"
        if not f.exists():
            rows.append(f"| {j['stage']} | `{j['name']}` | {j['space']} | {x} | {j['depth']} | | not run | |"); continue
        r = json.loads(f.read_text()); allr.append(r)
        vac = ", ".join(f"{k[6:]}@{v}" for k, v in sorted(r["reached"].items(), key=lambda kv: kv[1]) if k.startswith("c_vac")) or "none"
        if "VAC_ONLY" in r["defines"]:
            vac = "n/a"
        name = f"`{r['name']}`" + (f" ({r['solver']})" if r["stage"] == "bench" else "")
        rows.append(f"| {r['stage']} | {name} | {r['space']} | {x} | {r['depth']} | {r['wall_s'] if r['wall_s'] is not None else 'stopped'} | {r['outcome']} | {vac} |")
    print("| Stage | Job | Space | Excluded classes | Depth | Wall time (s) | Outcome | `c_vac_*` covers reached (cover@step) |\n|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    (OUT / "summary.json").write_text(json.dumps(allr, indent=1))


def compare():
    """Run 2 (current records) against run 1 (results/e04/run1): does each job reproduce?"""
    print("| Job | Run 1 | Run 2 (frozen file) | `c_vac_*` steps equal | `c_cfg_oob` | Wall time run 1 / run 2 (s) | Reproduces |\n|---|---|---|---|---|---|---|")
    for f in sorted((OUT / "run1").glob("rtl_*.json")):
        a = json.loads(f.read_text()); g = OUT / f.name
        b = json.loads(g.read_text()) if g.exists() else None
        if b is None or b.get("sha256") is None:
            print(f"| `{a['name']}` | {a['outcome']} | not rerun | | | {a['wall_s']} / | no statement |"); continue
        vac = lambda r: {k: v for k, v in r["reached"].items() if k.startswith("c_vac")}
        # c_few of a run-1 non-VAC_ONLY job may be void (K3); it is compared for the VAC_ONLY jobs only.
        key = lambda r: (r["complete"], "c_reject" in r["reached"], r["reached"].get("c_reject"), ("c_few" in r["reached"]) if "VAC_ONLY" in r["defines"] else None)
        same = key(a) == key(b) and (vac(a) == vac(b))
        oob = "n/a" if "VAC_ONLY" in b["defines"] else ("unreached" if "c_cfg_oob" in b["unreached"] else "REACHED" if "c_cfg_oob" in b["reached"] else "?")
        print(f"| `{a['name']}` | {a['outcome']} | {b['outcome']} | {'yes' if vac(a) == vac(b) else 'no'} | {oob} | {a['wall_s']} / {b['wall_s']} | {'**yes**' if same and b['complete'] else '**NO**'} |")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--compare", action="store_true")
    ap.add_argument("--only"); ap.add_argument("--force", action="store_true"); ap.add_argument("--adopt", action="store_true")
    ap.add_argument("--jobs", type=int, default=3); ap.add_argument("--table", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.table:
        return table()
    if a.compare:
        return compare()
    todo = [j for j in JOBS if (not a.only or re.search(a.only, j["name"])) and (a.force or a.adopt or not (OUT / f"{j['name']}.json").exists())]
    if a.adopt:
        todo = [j for j in todo if (BF / f"{j['name']}.out").exists()]
    # The flattened RTL is produced once, before the parallel jobs start (run_conf.sh regenerates it atomically).
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(lambda j: run(j, a.adopt), todo))
    table()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Experiment 05: escape classes of the OpenTitan PWM scoreboards by counterexample-guided exclusion.

  e05_escapes.py [--chains NAME ...] [--jobs 3] [--timeout 900] [--solver yices]
  e05_escapes.py --controls
  e05_escapes.py --summary            # rebuild results/e05/summary.json from the stage records
  e05_escapes.py --tables             # Markdown tables (results/e05/tables.md)

One chain = one scenario / configuration stage. A chain repeats:
  1. run the query c_unsound (harness/formal/run_unsound.sh) with the exclusions collected so far;
  2. if a witness is returned, validate it (harness/formal/validate_escape_witness.py: Python
     oracle, Python checker port, REAL UVM classes, unmodified-RTL baseline) and classify it;
  3. add the exclusion define of the witness's class and search again;
until the query is unreached within the depth, the wall-clock limit expires, a witness is not
confirmed, or a class repeats (the exclusion did not remove it). Every stage is recorded in
results/e05/stages/<chain>.json; witness traces are copied to results/e05/.

At most --jobs solver processes run at a time (shared machine: at most 3).
The mutant campaigns are in experiments/e05_mutants.py; the earlgrey oracle calibration in
experiments/e05_eg_baseline.py.
"""
import argparse, concurrent.futures as cf, json, os, pathlib, re, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results/e05"
PY = sys.executable

# class tag (validate_escape_witness.py) -> exclusion define (harness/formal/conf_top2.sv)
EXCL = {"UNOBSERVED": "X_UNOBSERVED", "BLINKX0": "X_BLINKX0", "RESETDC": "X_RESETDC",
        "STARTWIN": "X_STARTWIN", "PERIOD": "X_PERIOD", "DC0": "X_DC0", "SETTLEWIN": "X_SETTLEWIN",
        "IGNORED": "X_IGNORED", "FULLCYCLE": "X_FULLCYCLE", "FIRSTACT": "X_FIRSTACT",
        "RESYNC": "X_RESYNC",
        "COMPARED": "X_COMPARED", "PHASE": "X_COMPARED", "START": "HONEST_START"}

EG_ALL = ["X_UNOBSERVED", "X_BLINKX0", "X_STARTWIN", "X_PERIOD", "X_COMPARED", "X_RESETDC", "X_DC0"]
M_PLAIN = ["X_UNOBSERVED", "X_IGNORED", "X_FULLCYCLE", "X_FIRSTACT"]
P_EG = "SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1"
P_EGB = "SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1"
P_M = "SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1"
REAL = " MIN_SKEW=3 MAX_SKEW=4"

# name: (version, depth, params, base defines, initial exclusions, max iterations)
# The master port assumes that csr_update skips the DUTY_CYCLE write for A = B = 0x7fff and that
# the scoreboard then holds duty 0 (FIDELITY.md 3.1). The replay harness cannot reproduce that
# state (docs/RESULTS_E05.md 3.6), so X_RESETDC is applied to every master chain except m_resetdc.
CHAINS = {
    # earlgrey_1.0.0 ------------------------------------------------------------------------
    "eg_plain":   ("eg", 56, P_EG, ["PLAIN_ONLY", "ORACLE_EG"], [], 10),
    "eg_real":    ("eg", 56, P_EG + REAL, ["PLAIN_ONLY", "ORACLE_EG", "EN_AFTER_CNTR"], [], 10),
    # Earlgrey blink/heartbeat regions are restricted to where the unmodified earlgrey RTL is
    # oracle-clean (docs/RESULTS_E05.md 3.1): X + Y + 1 < 2^16 (blink), B > A (heartbeat).
    "eg_blink":   ("eg", 52, P_EGB + " MAX_BLINKX=7 MAX_BLINKY=7", ["BLINK_ONLY", "ORACLE_EG"], EG_ALL, 4),
    "eg_htbt":    ("eg", 52, P_EGB + " MAX_BLINKX=3", ["HTBT_ONLY", "HTBT_UP", "ORACLE_EG"], EG_ALL, 4),
    # compared-and-matched cell in blink / heartbeat with the position class removed by X_PHASE
    "eg_blink_cmp": ("eg", 48, P_EGB + " MAX_BLINKX=7 MAX_BLINKY=7", ["BLINK_ONLY", "ORACLE_EG", "X_PHASE"],
                     [x for x in EG_ALL if x != "X_COMPARED"] + ["X_SETTLEWIN"], 1),
    "eg_div1":    ("eg", 56, P_EGB + " MAX_CLK_DIV=1 MAX_DC_RESN=0", ["PLAIN_ONLY", "ORACLE_EG"], EG_ALL, 3),
    "eg_silent":  ("eg", 48, "SETTLE=24 MIN_ITEMS=0 MAX_DC_RESN=1", ["PLAIN_ONLY", "ORACLE_EG"], EG_ALL, 1),
    # master --------------------------------------------------------------------------------
    "m_plain":    ("master", 60, P_M, ["PLAIN_ONLY", "HONEST_START", "X_RESETDC"], [], 8),
    "m_real":     ("master", 60, P_M + REAL, ["PLAIN_ONLY", "HONEST_START", "X_RESETDC", "EN_AFTER_CNTR"], [], 8),
    "m_blink":    ("master", 56, P_M, ["BLINK_ONLY", "HONEST_START", "X_RESETDC"], M_PLAIN, 4),
    "m_htbt":     ("master", 56, P_M, ["HTBT_ONLY", "HONEST_START", "X_RESETDC"], M_PLAIN, 4),
    "m_start":    ("master", 60, P_M, ["PLAIN_ONLY", "X_RESETDC"], M_PLAIN, 2),
    "m_div1":     ("master", 60, P_M + " MAX_CLK_DIV=1 MAX_DC_RESN=0", ["PLAIN_ONLY", "HONEST_START", "X_RESETDC"], M_PLAIN, 3),
    "m_silent":   ("master", 52, "SETTLE=32 MIN_ITEMS=0 MAX_DC_RESN=1", ["PLAIN_ONLY", "HONEST_START", "X_RESETDC"], M_PLAIN, 1),
    "m_resetdc":  ("master", 52, P_M, ["PLAIN_ONLY", "HONEST_START"], M_PLAIN, 1),
}

# Soundness controls: (name, version, model dir, defines, expectation)
CTL_EG = ["PLAIN_ONLY", "ORACLE_EG", "X_UNOBSERVED", "X_BLINKX0", "X_RESETDC", "REQ_PERIOD"]
CTL_M = ["PLAIN_ONLY", "HONEST_START", "X_RESETDC", "X_UNOBSERVED", "REQ_IGNORED"]
CONTROLS = [
    ("ctl_eg_period_live", "eg", "live", 44, P_EG, CTL_EG, "reached"),
    ("ctl_eg_period_nofilter", "eg", "build/formal/esc_control_models", 44, P_EG, CTL_EG, "unreached"),
    ("ctl_m_ignored_live", "master", "live", 48, P_M, CTL_M, "reached"),
    ("ctl_m_ignored_nowindow", "master", "build/formal/esc_control_models", 48, P_M, CTL_M, "unreached"),
]


def run_stage(name, version, depth, params, defines, solver, timeout, models="live"):
    chk = "CHECKER_EG" if version == "eg" else "CHECKER_MASTER"
    env = dict(os.environ, SOLVER=solver, PARAMS=params, TIMEOUT=str(timeout))
    t0 = time.time()
    r = subprocess.run([str(ROOT / "harness/formal/run_unsound.sh"), name, str(depth), models, chk] + defines,
                       capture_output=True, text=True, env=env)
    out = r.stdout + r.stderr
    rec = dict(stage=name, version=version, depth=depth, params=params, defines=defines, solver=solver,
               models=models, wall_s=round(time.time() - t0), runner_rc=r.returncode)
    warn = subprocess.run(f"grep -c -i -E 'warning|has no driver|implicitly declared' {ROOT}/build/formal/esc_{name}.out",
                          shell=True, capture_output=True, text=True).stdout.strip()
    rec["yosys_warnings"] = int(warn or 0)
    m = re.search(r"reached cover statement \S+\s+step (\d+)", out)
    if r.returncode != 0:
        rec["result"] = "ABORT"; rec["log"] = out[-600:]
    elif m:
        rec["result"] = "reached"; rec["step"] = int(m.group(1))
    elif "timeout; last step started" in out:
        rec["result"] = "timeout"
        rec["unreached_through_step"] = int(re.search(r"last step started: (\d+)", out).group(1)) - 1
    else:
        rec["result"] = "unreached"; rec["unreached_through_step"] = depth - 1
    return rec


def run_chain(cname, solver, timeout):
    version, depth, params, base, init, max_iter = CHAINS[cname]
    excl, stages = list(init), []
    for i in range(max_iter):
        name = f"{cname}_{i}"
        rec = run_stage(name, version, depth, params, base + excl, solver, timeout)
        rec["exclusions"] = list(excl)
        if rec["result"] == "reached":
            v = subprocess.run([PY, str(ROOT / "harness/formal/validate_escape_witness.py"),
                                str(ROOT / f"build/formal/esc_{name}"), version, "--out", str(RES / name), "--quiet"],
                               capture_output=True, text=True)
            w = json.loads((RES / f"{name}_witnesses.json").read_text())[0]
            rec["witness"] = {k: w.get(k) for k in ("trace", "status", "cls", "tags", "oracle_spec", "first_viol",
                                                    "covering_item", "replay", "vacuous", "rtl_baseline_clean",
                                                    "cfg", "cfg_at", "pwm_en_at", "replay_mode", "replay_with_duty_write")}
            stages.append(rec)
            print(f"[{name}] reached step {rec['step']} {rec['wall_s']}s -> {w['status'][:60]} class={w['cls']} tags={w['tags']} "
                  f"n_compared={w.get('replay', {}).get('n_compared')}", flush=True)
            if not w["status"].startswith("CONFIRMED"):
                rec["chain_end"] = "witness not confirmed"; break
            new = EXCL.get(w["cls"])
            if new is None or new in excl or new in base:
                rec["chain_end"] = f"class {w['cls']} is not removed by an available exclusion"; break
            excl.append(new)
        else:
            stages.append(rec)
            print(f"[{name}] {rec['result']} (through step {rec.get('unreached_through_step')}) {rec['wall_s']}s", flush=True)
            break
    (RES / "stages").mkdir(parents=True, exist_ok=True)
    (RES / "stages" / f"{cname}.json").write_text(json.dumps(stages, indent=1))
    return cname, stages


def run_controls(solver, timeout, jobs):
    def one(c):
        name, version, models, depth, params, defines, expect = c
        rec = run_stage(name, version, depth, params, defines, solver, timeout, models)
        rec["expected"] = expect
        rec["control_ok"] = (rec["result"] == expect)
        print(f"[{name}] {rec['result']} step={rec.get('step')} through={rec.get('unreached_through_step')} "
              f"expected {expect} -> {'OK' if rec['control_ok'] else 'FAILED'} {rec['wall_s']}s", flush=True)
        return rec
    with cf.ThreadPoolExecutor(jobs) as ex:
        recs = list(ex.map(one, CONTROLS))
    (RES / "controls.json").write_text(json.dumps(recs, indent=1))


def summary():
    out = {}
    for f in sorted((RES / "stages").glob("*.json")):
        out[f.stem] = json.loads(f.read_text())
    (RES / "summary.json").write_text(json.dumps(out, indent=1))
    for c, st in out.items():
        for s in st:
            w = s.get("witness") or {}
            print(f"{s['stage']:14s} {s['result']:9s} step={s.get('step', s.get('unreached_through_step'))!s:4s} "
                  f"{s['wall_s']:5d}s warn={s['yosys_warnings']} cls={w.get('cls')} {str(w.get('status'))[:12]} "
                  f"ncmp={(w.get('replay') or {}).get('n_compared')} excl={' '.join(s['exclusions'])}")


def tables():
    """Markdown tables for docs/RESULTS_E05.md (stage table, mutant table, controls)."""
    def lead(w):
        """Scoreboard lead of the witness: core-domain rise minus bus-side rise, (CFG, PWM_EN)."""
        try:
            cy = [tuple(int(x) for x in l.split()) for l in (ROOT / w["trace"]).read_text().split("---")[1].split("\n") if l.strip()]
            first = lambda col: next((i for i, c in enumerate(cy) if c[col]), None)
            f = lambda core, tl: "-" if first(core) is None or first(tl) is None else str(first(core) - first(tl))
            return f"{f(0, 5)}, {f(3, 4)}"
        except Exception:
            return "?"
    L = ["| Stage | Defines (base; exclusions) | Parameters | Depth | Result | Wall s | Witness class (all tags) | Real UVM: verdict, n_items, n_compared | Baseline RTL clean | Lead (CFG, PWM_EN) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for f in sorted((RES / "stages").glob("*.json")):
        base = CHAINS[f.stem][3] if f.stem in CHAINS else []
        for s in json.loads(f.read_text()):
            w = s.get("witness") or {}
            rp = w.get("replay") or {}
            res = f"reached, step {s['step']}" if s["result"] == "reached" else f"{s['result']}, unreached through step {s.get('unreached_through_step')}"
            cls = f"{w['cls']} ({', '.join(w['tags'])})" if w else "none"
            if w and not w["status"].startswith("CONFIRMED"):
                cls += " NOT CONFIRMED: " + w["status"][14:80]
            L.append(f"| `{s['stage']}` | {' '.join(base)}; {' '.join(s['exclusions']) or 'none'} | {s['params']} | {s['depth']} | {res} | {s['wall_s']} | {cls} | "
                     f"{(rp.get('verdict') + ', ' + str(rp.get('n_items')) + ', ' + str(rp.get('n_compared'))) if rp else 'n/a'} | {w.get('rtl_baseline_clean', 'n/a') if w else 'n/a'} | {lead(w) if w else 'n/a'} |")
    L += ["", "| Campaign | Class | Mutant | Configurations | Baseline unclean (oracle) | Baseline rejected (checker) | Valid | Flagged by oracle | Accepted by real UVM | of these with n_compared > 0 | Acceptance rate |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    mj = RES / "mutants.json"
    if mj.exists():
        for k, m in json.loads(mj.read_text()).items():
            L.append(f"| `{k}` | {m['cls']} | `{m['mutant']}` | {m['n']} | {m['baseline_unclean']} | {m['baseline_rejected']} | {m['valid']} | {m['flagged']} | {m['accepted']} | {m['accepted_compared']} | {m['acceptance_rate']} |")
    cj = RES / "controls.json"
    if cj.exists():
        L += ["", "| Control | Checker models | Defines | Depth | Expected | Result | Wall s | OK |", "|---|---|---|---|---|---|---|---|"]
        for c in json.loads(cj.read_text()):
            res = f"reached, step {c['step']}" if c["result"] == "reached" else f"{c['result']}, unreached through step {c.get('unreached_through_step')}"
            L.append(f"| `{c['stage']}` | {c['models']} | {' '.join(c['defines'])} | {c['depth']} | {c['expected']} | {res} | {c['wall_s']} | {c['control_ok']} |")
    (RES / "tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chains", nargs="*"); ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=900); ap.add_argument("--solver", default="yices")
    ap.add_argument("--controls", action="store_true"); ap.add_argument("--summary", action="store_true")
    ap.add_argument("--tables", action="store_true")
    a = ap.parse_args()
    RES.mkdir(parents=True, exist_ok=True)
    if a.tables:
        return tables()
    if a.summary:
        return summary()
    if a.controls:
        return run_controls(a.solver, a.timeout, min(a.jobs, 3))
    names = a.chains or list(CHAINS)
    with cf.ThreadPoolExecutor(min(a.jobs, 3)) as ex:
        for _ in ex.map(lambda n: run_chain(n, a.solver, a.timeout), names):
            pass
    summary()


if __name__ == "__main__":
    main()

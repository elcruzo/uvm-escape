#!/usr/bin/env python3
"""Validation of the PATTGEN replay engine.

  validate.py master|eg [--keep-traces]

For the given version:
  1. SAMPLING   two hand-made traces in which pda changes on the line of the sampling pcl edge
                (SAMPLING.md); prints which line the monitor read.
  2. RTL        real RTL traces (rtl_harness/pattgen/run_rtl.py, same version) for every
                configuration in CONFIGS. A REJECT here is a candidate checker false alarm and is
                printed unfiltered with the checker report. Each trace is replayed a second time
                with --chk-prediv (the monitor's pcl period check, which no regression sequence
                enables).
  3. PERTURBED  for each configuration, perturbed copies of the RTL trace, one per class in
                PERTURBATIONS. An ACCEPT here is a candidate escape and is printed unfiltered with
                n_compared.
  4. CFGSWEEP   five RTL traces replayed with the agent-cfg update, and the CTRL configuration
                write, on each line around the line on which the pins react to that write.
  5. TIMING     the RTL trace of three configurations replayed over a grid of checker-side
                timings (CTRL-enable write lead, INTR_STATE read lag, polls, omitted clear/disable).

Output lines are self-describing; a summary table per perturbation class follows. Nothing is
filtered: every real-RTL rejection and every accepted perturbation is listed again at the end.
Traces are written to validation/traces/<version>/.
"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "rtl_harness/pattgen")]
import replay  # noqa: E402
import run_rtl as R  # noqa: E402
import ptrace as T  # noqa: E402

# (label, configuration, regression-reachable?)  Ranges of the regression: pattgen_env_pkg.sv
# (prediv 0..20, len 0..10, reps 0..30 for the base sequence), pattgen_perf_vseq / cnt_rollover
# (len up to 63). Inactive levels are 0 whenever the scoreboard is enabled.
CONFIGS = [
    ("c01", dict(prediv=0, len=0, reps=0, data=0x1, polarity=0), True),
    ("c02", dict(prediv=0, len=0, reps=0, data=0x0, polarity=1), True),
    ("c03", dict(prediv=0, len=3, reps=1, data=0xA, polarity=0), True),
    ("c04", dict(prediv=0, len=3, reps=1, data=0x5, polarity=1), True),
    ("c05", dict(prediv=1, len=7, reps=0, data=0xC5, polarity=0), True),
    ("c06", dict(prediv=1, len=7, reps=2, data=0x3A, polarity=1), True),
    ("c07", dict(prediv=2, len=2, reps=0, data=0x5, polarity=1), True),
    ("c08", dict(prediv=2, len=4, reps=3, data=0x16, polarity=0), True),
    ("c09", dict(prediv=3, len=10, reps=1, data=0x5B3, polarity=0), True),
    ("c10", dict(prediv=3, len=10, reps=1, data=0x2CD, polarity=1), True),
    ("c11", dict(prediv=0, len=63, reps=0, data=0xDEADBEEFCAFEF00D, polarity=0), True),
    ("c12", dict(prediv=0, len=63, reps=1, data=0x0123456789ABCDEF, polarity=1), True),
    ("c13", dict(prediv=5, len=1, reps=4, data=0x2, polarity=0), True),
    ("c14", dict(prediv=7, len=0, reps=5, data=0x1, polarity=1), True),
    ("c15", dict(prediv=0, len=31, reps=2, data=0x80000001, polarity=0), True),
    ("c16", dict(prediv=1, len=32, reps=0, data=0x15555AAAA, polarity=1), True),
    ("c17", dict(prediv=4, len=5, reps=0, data=0x00, polarity=0), True),
    ("c18", dict(prediv=4, len=5, reps=0, data=0x3F, polarity=1), True),
    ("c19", dict(prediv=0, len=9, reps=7, data=0x2AA, polarity=0), True),
    ("c20", dict(prediv=10, len=2, reps=1, data=0x6, polarity=0), True),
    ("c21", dict(prediv=20, len=0, reps=0, data=0x1, polarity=1), True),
    ("c22", dict(prediv=0, len=15, reps=3, data=0xF00F, polarity=1), True),
    # outside the regression: non-zero inactive levels with the scoreboard enabled
    ("x23", dict(prediv=1, len=3, reps=1, data=0x9, polarity=0, inact_pcl=1), False),
    ("x24", dict(prediv=1, len=3, reps=1, data=0x9, polarity=0, inact_pda=1), False),
    ("x25", dict(prediv=2, len=2, reps=1, data=0x3, polarity=1, inact_pcl=1, inact_pda=1), False),
    ("x26", dict(prediv=0, len=4, reps=0, data=0x1B, polarity=1, inact_pcl=1), False),
]
EN_AT = 16


def geometry(cfg):
    """(E, P, N, D): enable line, lines per bit, number of bits, first intr_done line."""
    P = 2 * (cfg["prediv"] + 1)
    N = (cfg["len"] + 1) * (cfg["reps"] + 1)
    return EN_AT, P, N, EN_AT + N * P + 1


def setcol(line, col, val):
    c = list(line); c[col] = val
    return tuple(c)


def p_pda_flip(tr, g):
    """pda inverted during the whole slot of bit N//2."""
    E, P, N, D = g; k = N // 2; t = tr.copy()
    for i in range(E + 1 + k * P, E + 1 + (k + 1) * P):
        t.cycles[i] = setcol(t.cycles[i], T.PDA, 1 - t.cycles[i][T.PDA])
    return t


def p_pda_glitch(tr, g):
    """pda inverted on the first line of the slot of bit N//2 only (not the line of the sampling edge)."""
    E, P, N, D = g; k = N // 2; t = tr.copy(); i = E + 1 + k * P
    t.cycles[i] = setcol(t.cycles[i], T.PDA, 1 - t.cycles[i][T.PDA])
    return t


def p_pcl_stretch(tr, g):
    """One line of bit N//2 duplicated: that pcl period is one cycle longer; later lines shift."""
    E, P, N, D = g; k = N // 2; t = tr.copy(); i = E + 1 + k * P
    t.cycles.insert(i, t.cycles[i])
    return t


def p_extra_bit(tr, g):
    """One further bit period (pcl waveform of the last bit, pda = complement of the last bit)
    inserted after the last expected bit; later lines shift."""
    E, P, N, D = g; t = tr.copy(); s = E + 1 + (N - 1) * P
    extra = [setcol(c, T.PDA, 1 - c[T.PDA]) for c in t.cycles[s:s + P]]
    t.cycles[s + P:s + P] = extra
    return t


def idle(col, after):
    def f(tr, g):
        E, P, N, D = g; t = tr.copy()
        rng = range(D, len(t.cycles)) if after else range(0, E + 1)
        for i in rng:
            t.cycles[i] = setcol(t.cycles[i], col, 1 - t.cycles[i][col])
        return t
    f.__doc__ = f"{'pcl' if col == T.PCL else 'pda'} inverted on every line " + \
                ("from the first intr_done line on (idle after the pattern)." if after
                 else "up to and including the first enable line (idle before the pattern).")
    return f


# (name, function, replay options)
PERTURBATIONS = [
    ("pda_flip", p_pda_flip, {}),
    ("pda_glitch", p_pda_glitch, {}),
    ("pcl_stretch", p_pcl_stretch, {}),
    ("pcl_stretch+chk_prediv", p_pcl_stretch, {"chk_prediv": True}),
    ("extra_bit", p_extra_bit, {}),
    ("idle_after_pda", idle(T.PDA, True), {}),
    ("idle_after_pcl", idle(T.PCL, True), {}),
    ("idle_before_pda", idle(T.PDA, False), {}),
    ("idle_before_pcl", idle(T.PCL, False), {}),
]


def fmt(r):
    rep = r.get("reports", [])
    first = (rep[0][:230] + (" ..." if len(rep[0]) > 230 else "")) if rep else "-"
    bits = ",".join(i["bits"] for i in r.get("items", [])) or "-"
    return (f"{r['verdict']:7s} items={r.get('n_items')} compared={r.get('n_compared')} "
            f"matched={r.get('n_matched')} ignored={r.get('n_ignored')} order_ok={r.get('sequence_order_ok')} "
            f"item_bits={bits} n_reports={len(rep)} first_report={first}")


def sampling(version, td):
    hdr = dict(T.CFG_DEFAULT, len=3, data=0xA)
    body = [(0, 0, 0, 0)] * 4 + [(1, 0, 0, 0)] * 2
    # enable on line 4; pcl rises on lines 6, 8, 10, 12; pda toggles on exactly those lines:
    # line i carries 1,0,1,0 at the four edges, line i-1 carries 0,1,0,1.
    for b in (1, 0, 1, 0):
        body += [(1, 0, 1, b), (1, 0, 0, b)]
    body += [(1, 0, 0, 0)] + [(1, 1, 0, 0)] * 5
    for pol in (0, 1):
        # polarity 1: pcl inverted on the active lines 5..12, so the sampling (falling) edges are
        # again on lines 6, 8, 10, 12
        cyc = [setcol(c, T.PCL, 1 - c[T.PCL]) if pol and 5 <= i <= 12 else c for i, c in enumerate(body)]
        tr = T.Trace(dict(hdr, polarity=pol), cyc)
        p = td / f"sampling_pol{pol}.txt"; T.write(p, tr)
        for pda_first in (False, True):
            r = replay.run(p, version, drv_pda_first=pda_first)
            bits = r["items"][0]["bits"] if r.get("items") else "?"
            which = {"1010": "line i (the line on which pcl has the edge)", "0101": "line i-1"}.get(bits, "UNDETERMINED")
            print(f"SAMPLING polarity={pol} flop_order={'pda,pcl' if pda_first else 'pcl,pda'} item_bits={bits} "
                  f"-> monitor read pda of {which}; {fmt(r)}")


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else "master"
    td = HERE / "validation/traces" / version
    td.mkdir(parents=True, exist_ok=True)
    print(f"# PATTGEN replay validation, version={version}")
    sampling(version, td)

    false_alarms, escapes = [], []
    summary = {n: {"REJECT": 0, "ACCEPT": 0, "HARNESS_ERROR": 0} for n, _, _ in PERTURBATIONS}
    clean = {"ACCEPT": 0, "REJECT": 0, "HARNESS_ERROR": 0}
    clean_chk = {"ACCEPT": 0, "REJECT": 0, "HARNESS_ERROR": 0}
    clean_lag = {"ACCEPT": 0, "REJECT": 0, "HARNESS_ERROR": 0}
    n_edges = n_coincident = 0
    for idx, (label, c, reach) in enumerate(CONFIGS):
        cfg = dict(T.CFG_DEFAULT); cfg.update(c)
        g = geometry(cfg)
        clr, dis = 3 + idx % 6, 5 + idx % 6 + (idx * 3) % 5
        name = f"rtl_{version}_{label}"
        tr = R.run(cfg, 0, EN_AT, clr, dis, version, out=td / f"{name}.txt")
        assert tr.col(T.EN).index(1) == g[0] and tr.col(T.INTR).index(1) == g[3], "geometry"
        desc = " ".join(f"{k}={cfg[k]:#x}" if k == "data" else f"{k}={cfg[k]}" for k in T.CFG_KEYS)
        tag = "regression-range" if reach else "OFF-REGRESSION(inactive level)"
        # sampling edges of the RTL trace on which pda changes on the same line (SAMPLING.md Section 5)
        pcl, pda, pol = tr.col(T.PCL), tr.col(T.PDA), cfg["polarity"]
        for i in range(1, len(pcl)):
            if pcl[i - 1] == pol and pcl[i] == 1 - pol:
                n_edges += 1
                n_coincident += pda[i] != pda[i - 1]
        r = replay.run(td / f"{name}.txt", version)
        clean[r["verdict"]] += 1
        print(f"RTL       {name} [{tag}] {desc} clr_lag={clr} dis_lag={dis} bits={g[2]} :: {fmt(r)}")
        if r["verdict"] != "ACCEPT":
            false_alarms.append((name, desc, r))
        if version == "master":
            # master: update_pattgen_agent_cfg follows the CTRL response; d_ready delay 2 puts it
            # after the line on which the pins react to the CTRL write (README Section 5.4)
            rl = replay.run(td / f"{name}.txt", version, agent_cfg_lag=2)
            clean_lag[rl["verdict"]] += 1
            print(f"RTL+agent_cfg_lag2 {name} :: {fmt(rl)}")
            if rl["verdict"] != "ACCEPT":
                false_alarms.append((name + "+agent_cfg_lag2", desc, rl))
        # the same trace with the monitor's pcl period check switched on (no regression sequence does)
        rc = replay.run(td / f"{name}.txt", version, chk_prediv=True)
        clean_chk[rc["verdict"]] += 1
        print(f"RTL+chk_prediv {name} :: {fmt(rc)}")
        if rc["verdict"] != "ACCEPT":
            false_alarms.append((name + "+chk_prediv", desc, rc))
        for pname, fn, opts in PERTURBATIONS:
            bad = fn(tr, g)
            p = td / f"{name}__{pname.split('+')[0]}.txt"; T.write(p, bad)
            rb = replay.run(p, version, **opts)
            summary[pname][rb["verdict"]] += 1
            print(f"PERTURBED {name}__{pname} :: {fmt(rb)}")
            if rb["verdict"] != "REJECT":
                escapes.append((f"{name}__{pname}", desc, rb))

    print("# CFGSWEEP: line of the configuration actions (pins react to the CTRL write on line 13)")
    for label in ("x23", "x26", "x25", "c04", "c03"):
        p = td / f"rtl_{version}_{label}.txt"
        r = replay.run(p, version, cfg_at=-1)
        print(f"CFGSWEEP  {label} all configuration actions before line 0 :: {fmt(r)}")
        for al in (9, 10, 11, 12, 13, 14, 15):
            r = replay.run(p, version, at={"agent": al})
            print(f"CFGSWEEP  {label} ctrl=11 agent={al} :: {fmt(r)}")
        for cl in (9, 11, 12, 13, 14, 15):  # CTRL write and agent update moved together
            ag = cl - 1 if version == "eg" else cl + 1
            r = replay.run(p, version, at={"ctrl": cl, "agent": ag})
            print(f"CFGSWEEP  {label} ctrl={cl} agent={ag} :: {fmt(r)}")
    print("# TIMING grid (verdict must not depend on realistic checker-side timing)")
    grid_bad = 0; grid_n = 0
    for label in ("c03", "c06", "c09"):
        p = td / f"rtl_{version}_{label}.txt"
        tr = T.read(p); d = tr.col(T.INTR).index(1); e = tr.col(T.EN).index(1)
        for en_lead in (0, 1, 2, 3):
            for done_lag in (2, 3, 4):  # the read precedes CLR (clr_lag >= 5 in these three traces)
                for extra in ({}, {"clear": False}, {"disable": False}, {"poll_at": [e + 2, d - 1]},
                              {"cfg_at": 2}):
                    r = replay.run(p, version, en_lead=en_lead, done_lag=done_lag, **extra)
                    grid_n += 1
                    if r["verdict"] != "ACCEPT" or r.get("n_compared") != 1:
                        grid_bad += 1
                        print(f"TIMING    {label} en_lead={en_lead} done_lag={done_lag} {extra} :: {fmt(r)}")
    print(f"TIMING    {grid_n - grid_bad}/{grid_n} grid points ACCEPT with n_compared=1")
    # Orders the sequence cannot produce, shown for information: a read below the bus minimum, and
    # a read placed after the CTRL disable write (the scoreboard's error-injection branch).
    p = td / f"rtl_{version}_c03.txt"
    for lag, note in ((0, "below the bus minimum 2"), (1, "below the bus minimum 2"),
                      (9, "after DIS at D+8: not a sequence order")):
        r = replay.run(p, version, done_lag=lag)
        print(f"TIMING    c03 done_lag={lag} ({note}) :: {fmt(r)} warnings={r.get('warnings')}")

    print("# SUMMARY")
    print(f"real RTL traces: {clean['ACCEPT']} ACCEPT, {clean['REJECT']} REJECT, {clean['HARNESS_ERROR']} HARNESS_ERROR "
          f"of {len(CONFIGS)}")
    print(f"real RTL traces with --chk-prediv: {clean_chk['ACCEPT']} ACCEPT, {clean_chk['REJECT']} REJECT, "
          f"{clean_chk['HARNESS_ERROR']} HARNESS_ERROR of {len(CONFIGS)}")
    if version == "master":
        print(f"real RTL traces with --agent-cfg-lag 2: {clean_lag['ACCEPT']} ACCEPT, {clean_lag['REJECT']} REJECT, "
              f"{clean_lag['HARNESS_ERROR']} HARNESS_ERROR of {len(CONFIGS)}")
    print(f"sampling pcl edges in the real RTL traces: {n_edges}; edges with a pda change on the same line: {n_coincident}")
    print(f"{'perturbation class':26s} REJECT ACCEPT HARNESS_ERROR")
    for pname, _, _ in PERTURBATIONS:
        s = summary[pname]
        print(f"{pname:26s} {s['REJECT']:6d} {s['ACCEPT']:6d} {s['HARNESS_ERROR']:6d}")
    print(f"# REAL-RTL REJECTIONS (candidate false alarms), unfiltered: {len(false_alarms)}")
    for name, desc, r in false_alarms:
        print(f"FALSE_ALARM_CANDIDATE {name} {desc}")
        for rep in r.get("reports", [r.get("log_tail", "")]):
            print("    " + rep)
    print(f"# ACCEPTED PERTURBATIONS (candidate escapes), unfiltered: {len(escapes)}")
    for name, desc, r in escapes:
        print(f"ESCAPE_CANDIDATE {name} {desc} verdict={r['verdict']} n_items={r.get('n_items')} "
              f"n_compared={r.get('n_compared')} n_matched={r.get('n_matched')} n_ignored={r.get('n_ignored')}")


if __name__ == "__main__":
    main()

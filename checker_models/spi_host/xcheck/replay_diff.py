#!/usr/bin/env python3
"""Differential test of the Python checker port against the REAL UVM classes (SPI Host).

  .venv/bin/python checker_models/spi_host/xcheck/replay_diff.py [--versions master eg]
        [--n-rtl N] [--n-syn N] [--seed S] [--jobs 2] [--out FILE] [--limit-validation N]

Every trace runs through harness/replay_spi_host/batch.py (the original spi_monitor, spi_agent_cfg,
spi_if and spi_host_scoreboard under Verilator) and through spi_host_checker_model.py.

Trace sources, per version:
  val    the 104 recordings of the unmodified RTL in harness/replay_spi_host/validation/traces/,
         unchanged and with every class of harness/replay_spi_host/perturb.py (data bit flips, SCK
         stretch and period, lead / trail / idle shortened and lengthened, SCK inverted and idle
         level, late launch, output-enable faults);
  rtl    N new recordings of the unmodified RTL (rtl_harness/spi_host/run_rtl.py) with random
         configurations across the slice (one or two commands, back to back or separated,
         LEN 0/1/3, both directions, read lag 8..60, TXDATA-to-COMMAND gap 2..24), unchanged and
         with mutations of xcheck/gen.py (including events on line 0, removed / moved / added
         events, early reads, stall columns, extra clocks, csb glitches, truncated transactions);
  syn    N synthetic waveforms (gen.ideal) unchanged and mutated; they add event placements the
         RTL testbench cannot produce (events on line 0, reads at every lag, a second command at
         any line).
  dir    directed classes on synthetic waveforms, K traces per class (--n-dir):
           line0_event   the first TXDATA write on line 0
           line0_sck     sck = 1 from line 0 (an edge on line 0)
           line0_csb     csb = 0 on line 0 (raises N3)
           b2b           two commands, the second written while the first is on the bus
           b2b_idle-1    the same with the idle time between the transactions one line short
           rx_lag_K      the RXDATA read K lines after the rising edge of csb, K in 0..40
                         (K < 8 raises O5)
           trail+1_stall the trail one line longer than the check_csaat window, with and without
                         a stall bit during the window
           extra_clocks, truncate, csb_gap (csb high between two bytes for the idle time; -1:
           one line less), no_sck (csb pulse without clock), short (fewer bytes than LEN + 1),
           read_missing, read_extra, active0 (st_active = 0 throughout), extra_edge1_cpha1 (one
           SCK edge after the last sampling edge, CPHA = 1), extra_byte (16 more SCK edges)
Control experiments (--controls, not part of the verdict comparison; FIDELITY.md Section 8):
  sva    number of reports of the control instances of the bound stability checker (replay key
         sva_control_reports) against the port's INTENDED bit 1 model
  lead   verdict and first-error line of the control build with a 1 ps time unit
         (build variant "ps", master) against the port's INTENDED bit 0 model
  en_scb the replay with +en_scb=0 against the port with en_scb = 0
Before both runs sd_i is recomputed from sd_o, sd_en and the pull-ups (gen.rewire): the replay
drives that resolved level, the port reads sd_i.

Compared: verdict, number of monitor items, n_compared, n_ignored, line of the first checker
report. The port runs with engine_finish = 1 and hold = 1, the two properties of the replay engine
that are not properties of the bench (spi_host_checker_model.py docstring): Verilator completes
the time slot after $finish, and the engine calls check_phase one cycle after the eot line. The
port is run a second time with the default options (the semantics of the SystemVerilog ports);
verdict and first-error line of the two runs must be equal on every trace without scn_oob.

Classification of a trace:
  in      the port raises neither scn_oob nor cfg_oob, and the replay reports race_free
  race    no flag, but the replay marks the trace as race-dependent (an SCK edge on the line of a
          csb edge, or sio changing on the line of a sampling edge)
  oob     the port raises scn_oob or cfg_oob (outside the contract; agreement still reported)
Exit status 0 iff every `in` trace agrees.
"""
from __future__ import annotations
import argparse, collections, json, pathlib, random, re, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent), str(ROOT / "harness/replay_spi_host"), str(ROOT / "rtl_harness/spi_host")]
import spi_host_checker_model as PM   # noqa: E402
import gen as G                       # noqa: E402
import batch as BATCH                 # noqa: E402
import perturb as PERT                # noqa: E402
import strace as T                    # noqa: E402

VALDIR = ROOT / "harness/replay_spi_host/validation/traces"


def info_of(tr):
    """gen-style info (f, s, r) of an RTL trace, from perturb.txns."""
    out = []
    for x in PERT.txns(tr):
        if x.samp:
            out.append(dict(f=x.f, s=x.samp[-1], r=x.r))
    return out


def mk(cfg, lines, version):
    c = dict(T.CFG_DEFAULT)
    c.update({k: v for k, v in cfg.items() if k in T.CFG_KEYS})
    c["version"] = version
    return T.Trace(c, G.rewire([tuple(l) for l in lines]))


def rand_rtl_cfg(rng):
    n_cmd = rng.choice([1, 2, 2])
    c = dict(cpol=rng.randrange(2), cpha=rng.randrange(2), fullcyc=rng.randrange(2), clkdiv=rng.randrange(2),
             csnlead=rng.randrange(4), csntrail=rng.randrange(4), csnidle=rng.randrange(4), n_cmd=n_cmd,
             tx1_at=rng.randrange(1, 6), cmd1_gap=rng.choice([2, 3, 4, 7, 12, 24]),
             cmd2_gap=rng.choice([2, 3, 4, 7, 12, 24]), dev_mode=rng.randrange(2), dev_bits=rng.getrandbits(64),
             rx_lag=rng.choice([8, 9, 12, 16, 30, 60]), eot_gap=rng.choice([16, 17, 20, 100]))
    for k in (1, 2):
        c[f"len{k}"] = rng.choice([0, 1, 3, 3])
        c[f"dir{k}"] = rng.choice([2, 3])
        c[f"data{k}"] = rng.choice([rng.getrandbits(32), rng.getrandbits(32), 0, 0xffffffff])
    # second command: during the first transaction (back to back), in its trail, or after it
    c["tx2_at"] = c["tx1_at"] + c["cmd1_gap"] + rng.choice([rng.randrange(2, 20), rng.randrange(20, 120),
                                                           rng.randrange(150, 260)])
    return c


def build_traces(version, a):
    rng = random.Random(a.seed + (0 if version == "master" else 1))
    out = []   # (source, class, Trace)
    val = sorted((VALDIR / version).glob("*.txt"))[: a.limit_validation or None]
    for p in val:
        tr = T.read(p)
        out.append(("val", "rtl", mk(tr.cfg, tr.lines, version)))
        for name, fn in PERT.CLASSES.items():
            try:
                t = fn(tr)
            except Exception:
                t = None
            if t is not None:
                out.append(("val", name, mk(t.cfg, t.lines, version)))
    if a.n_rtl:
        import run_rtl as RTL
        for i in range(a.n_rtl):
            cfg = rand_rtl_cfg(rng)
            tr = RTL.run(cfg, version, out=ROOT / f"build/spi_host_scratch/cmdiff_{version}_{a.seed}.txt")
            out.append(("rtl", "rtl", mk(tr.cfg, tr.lines, version)))
            info = info_of(tr)
            for _ in range(a.mut_per_rtl):
                c2, l2, used = G.mutate(rng, dict(tr.cfg), list(tr.lines), info)
                out.append(("rtl", "+".join(used), mk(c2, l2, version)))
    for i in range(a.n_syn):
        cfg, lines, info = G.ideal(rng, lag=rng.choice([None, 8, 8, 9, 10, 11, 12, 13, 15, 19, 25, 40]))
        out.append(("syn", "ideal", mk(cfg, lines, version)))
        for _ in range(a.mut_per_syn):
            c2, l2, used = G.mutate(rng, dict(cfg), list(lines), info)
            out.append(("syn", "+".join(used), mk(c2, l2, version)))
    for cls, cfg, lines in directed(rng, a):
        out.append(("dir", cls, mk(cfg, lines, version)))
    return out


def directed(rng, a):
    """(class, cfg, lines) of the directed classes."""
    S = G._setc
    out = []
    for _ in range(a.n_dir):
        cfg, L, info = G.ideal(rng, tx_at=3)
        L = list(L)
        t = [i for i, l in enumerate(L) if l[8] and l[8][0] == "T"][0]
        L[0] = S(L[0], 8, L[t][8]); L[t] = S(L[t], 8, None)
        out.append(("line0_event", cfg, L))
        cfg, L, info = G.ideal(rng, sck0=1)
        out.append(("line0_sck", cfg, [S(l, 0, 1) if (l[1] == 1 and i < info[0]["f"]) else l for i, l in enumerate(L)]))
        cfg, L, info = G.ideal(rng)
        L = list(L)
        for i in range(rng.choice([1, 2, 3])):
            L[i] = S(L[i], 1, 0)
        out.append(("line0_csb", cfg, L))
        # back to back: second TXDATA / COMMAND during the first transaction
        for _try in range(20):
            cfg, L, info = G.ideal(rng, n_cmd=2)
            if info[1]["c"] < info[0]["r"] - 1 and info[1]["f"] - info[0]["r"] == (cfg["csnidle"] + 1) * (cfg["clkdiv"] + 1):
                break
        out.append(("b2b", cfg, L))
        if info[1]["f"] - info[0]["r"] >= 2:
            r0 = info[0]["r"]
            L2 = L[:r0] + L[r0 + 1:] + [L[-1][:8] + (None,)]
            ev = {i: l[8] for i, l in enumerate(L) if l[8]}
            L2 = [l[:8] + (None,) for l in L2]
            for i, e in ev.items():
                j = i if (i < r0 or e[0] in "TC") else i - 1
                while L2[j][8] is not None:
                    j += 1
                L2[j] = S(L2[j], 8, e)
            out.append(("b2b_idle-1", cfg, L2))
        for k in (0, 1, 3, 5, 7, 8, 9, 10, 11, 12, 16, 24, 40):
            cfg, L, info = G.ideal(rng, n_cmd=1, dirs=(3,), lag=k)
            out.append((f"rx_lag_{'0-7' if k < 8 else '8-40'}", cfg, L))
        for stall in (0, 1):
            cfg, L, info = G.ideal(rng, n_cmd=1)
            x = info[0]
            k = rng.choice([1, 1, 2, 6])
            L = L[:x["r"]] + [L[x["r"] - 1][:8] + (None,)] * k + L[x["r"]:]
            if stall:
                W = (cfg["csntrail"] + 2) * (cfg["clkdiv"] + 1)
                j = x["s"] + rng.randint(0, W + 1)
                L[j] = S(L[j], rng.choice([5, 6]), 1)
            out.append((f"trail+{'n_stall' if stall else 'n'}", cfg, L))
        for name in ("extra_clocks", "truncate"):
            cfg, L, info = G.ideal(rng)
            c2, l2 = G.MUTATIONS[name](rng, cfg, L, info)
            out.append((name, c2, l2))
        # csb high between two bytes for exactly the idle time (HYPOTHESES.md H-10)
        cfg, L, info = G.ideal(rng, n_cmd=1, lens=(1, 3))
        x = info[0]
        H = cfg["clkdiv"] + 1
        b = x["edges"][8]                 # line of the first SCK edge of the second byte
        k = rng.choice([0, 0, -1, 2])
        gap = (cfg["csnidle"] + 1) * H + k
        idle = (cfg["cpol"], 1, 0, 0, 0xF, 0, 0, 1, None)
        if gap > 0:
            # csb high for `gap` lines, then one lead-in line with csb low before the edge
            recs = L[:b] + [idle] * gap + [L[b - 1][:8] + (None,)] + L[b:]
            out.append((f"csb_gap{'' if k >= 0 else '-1'}", cfg,
                        G._shift_events(L, recs, lambda q: q + gap + 1 if q >= b else q, True)))
        cfg, L, info = G.ideal(rng, n_cmd=1)
        x = info[0]
        L = [((cfg["cpol"],) + l[1:]) if x["f"] <= i < x["r"] else l for i, l in enumerate(L)]
        out.append(("no_sck", cfg, L))
        cfg, L, info = G.ideal(rng, n_cmd=1, lens=(1, 3))
        x = info[0]
        cut = x["edges"][8 * rng.randint(1, x["len"])] - (cfg["clkdiv"] + 1 if cfg["cpha"] == 0 else 0)
        L = [((cfg["cpol"], 1, 0, 0, 0xF) + l[5:]) if cut <= i < x["r"] else l for i, l in enumerate(L)]
        out.append(("short", cfg, L))
        cfg, L, info = G.ideal(rng, n_cmd=1, dirs=(3,))
        out.append(("read_missing", cfg, [l[:8] + (None,) if (l[8] and l[8][0] == "R") else l for l in L]))
        # st_active = 0 on every line (HYPOTHESES.md H-6)
        cfg, L, info = G.ideal(rng)
        out.append(("active0", cfg, [S(l, 7, 0) for l in L]))
        # one extra SCK edge / one extra byte before csb rises (H-7); the trail after the last
        # added edge keeps the configured length
        for name, n_edges in (("extra_edge1", 1), ("extra_byte", 16)):
            cfg, L, info = G.ideal(rng, n_cmd=1)
            x = info[0]
            H = cfg["clkdiv"] + 1
            base = L[x["r"] - 1]
            lvl = base[0]
            add = []
            for _ in range(n_edges):
                lvl = 1 - lvl
                add += [S(base, 0, lvl)] * H
            if n_edges == 1:
                # the extra edge directly after the last sampling edge, csb rising at its usual line
                e = x["s"] + H
                if e < x["r"] - 1 and cfg["cpha"] == 1:
                    L2 = [S(l, 0, 1 - l[0]) if e <= i <= x["r"] else l for i, l in enumerate(L)]
                    out.append((name + "_cpha1", cfg, L2))
            else:
                recs = L[:x["r"]] + add + [S(base, 0, lvl)] * ((cfg["csntrail"] + 1) * H) + L[x["r"]:]
                k = len(recs) - len(L)
                out.append((name, cfg, G._shift_events(L, recs, lambda q: q + k if q >= x["r"] else q, True)))
        cfg, L, info = G.ideal(rng, n_cmd=1, dirs=(2, 3))
        L = list(L)
        j = info[0]["r"] + rng.randint(8, 12)
        if L[j][8] is None:
            L[j] = S(L[j], 8, ("R", rng.choice([0, 0xFFFFFFFF, rng.getrandbits(32)])))
        out.append(("read_extra", cfg, L))
    return out


def first_line(r):
    for rep in r.get("reports", []):
        if rep.startswith("CHECKER_REPORT"):
            return int(re.search(r"cycle=(-?\d+)", rep).group(1))
    return None


def first_site(r):
    for rep in r.get("reports", []):
        if rep.startswith("CHECKER_REPORT"):
            return int(re.search(r"file=\S+:(\d+)", rep).group(1))
    return None


def run_version(version, a, fo):
    traces = build_traces(version, a)
    t0 = time.time()
    res = BATCH.run_many([t for _, _, t in traces], version=version, jobs=a.jobs, timeout=a.timeout)
    dt = time.time() - t0
    stat = collections.Counter()
    per_class = collections.defaultdict(collections.Counter)
    sites = collections.defaultdict(collections.Counter)
    dis = []
    for k, ((src, cls, tr), r) in enumerate(zip(traces, res)):
        if r["verdict"] not in ("ACCEPT", "REJECT"):
            stat["harness_error"] += 1
            dis.append((k, src, cls, "HARNESS_ERROR", r.get("log_tail", "")[-300:]))
            continue
        m = PM.run(tr, version, engine_finish=1, hold=1)
        d = PM.run(tr, version, engine_finish=0, hold=0)
        rep = (r["verdict"], r["n_items"], r["n_compared"], r["n_ignored"], first_line(r))
        por = (m.verdict, m.n_items, m.n_compared, m.n_ignored, m.first_err_line)
        kind = "oob" if (m.scn_oob or m.cfg_oob) else ("in" if r["race_free"] else "race")
        agree = rep == por
        src_site = first_site(r)
        port_site = m.reports[0][2] if m.reports else None
        site_ok = src_site == port_site
        stat[(kind, "agree" if agree else "DISAGREE")] += 1
        stat[(kind, r["verdict"])] += 1
        if agree and not site_ok:
            stat[(kind, "site_differs")] += 1
        cl0 = cls if src == "val" else src + ":" + (cls if src == "dir" else ("mut" if cls not in ("rtl", "ideal") else cls))
        per_class[cl0][(kind, "agree" if agree and site_ok else "DISAGREE")] += 1
        per_class[cl0][(kind, r["verdict"])] += 1
        if r["verdict"] == "REJECT":
            sites[cl0][src_site] += 1
        if kind != "oob":
            dd = (d.verdict, d.first_err_line)
            if dd != (m.verdict, m.first_err_line):
                stat["default_vs_engine_differs"] += 1
                dis.append((k, src, cls, "DEFAULT_VS_ENGINE", f"default {dd} engine {(m.verdict, m.first_err_line)}"))
            if not (m.n_items == d.n_items):
                stat["default_vs_engine_items"] += 1
        if not r["race_free"] and not m.race_id:
            stat["race_flag_differs"] += 1
        # consistency of the flags with the replay's own analysis (informative)
        if bool(r["warnings"]) and not m.scn_oob and not m.cfg_oob:
            other = [w for w in r["warnings"] if not w.startswith("line 0:")]
            if other:
                stat["replay_warns_port_no_flag"] += 1
                if stat["replay_warns_port_no_flag"] <= 5:
                    print(f"  [info] replay warning without port flag: {src}/{cls} {other[:2]}", file=fo)
            else:
                stat["line0_warning_only"] += 1
        if not agree or not site_ok:
            cmds = [e[1:] for _, e in tr.events("C")]
            cause = [n for n, hit in (("speed!=0", any(c[2] != 0 for c in cmds)), ("csaat=1", any(c[3] for c in cmds)),
                                      ("len>3", any(c[0] > 3 for c in cmds))) if hit]
            stat[("dis_cause", kind, "+".join(cause) or "other")] += 1
            dis.append((k, src, cls, kind, f"replay {rep} site {src_site} | port {por} site {port_site} "
                        f"errors {m.errors} oob {m.oob} race {r['race'][:2]} commands(len,dir,speed,csaat) {cmds}"))
            if a.keep and len(dis) <= a.keep:
                p = ROOT / f"build/spi_host_scratch/cmdiff_dis_{version}_{k}.txt"
                T.write(p, tr)
    print(f"== {version}: {len(traces)} traces, replay {dt:.0f} s", file=fo)
    for kind in ("in", "race", "oob"):
        n = stat[(kind, 'agree')] + stat[(kind, 'DISAGREE')]
        print(f"  {kind:5s}: {n:5d} traces; agree {stat[(kind, 'agree')]}, disagree {stat[(kind, 'DISAGREE')]}; "
              f"replay ACCEPT {stat[(kind, 'ACCEPT')]} REJECT {stat[(kind, 'REJECT')]}; "
              f"agree but different report site {stat[(kind, 'site_differs')]}", file=fo)
    print(f"  harness errors {stat['harness_error']}; default-mode port differs from engine-mode port in verdict or "
          f"first-error line on non-oob traces: {stat['default_vs_engine_differs']}; "
          f"replay sequence-order warning without a port flag: {stat['replay_warns_port_no_flag']} "
          f"(not counted: {stat['line0_warning_only']} traces whose only warning is an event on line 0, which the "
          f"port models); "
          f"replay race flag without port race_id: {stat['race_flag_differs']}", file=fo)
    print("  disagreements by unmodelled COMMAND field (FIDELITY.md A8, B5): " +
          (", ".join(f"{k[1]} {k[2]}: {v}" for k, v in sorted(stat.items(), key=str)
                     if isinstance(k, tuple) and k[0] == "dis_cause") or "none"), file=fo)
    print("  per class: kind: agree/disagree (replay ACCEPT/REJECT); first report sites of the rejections", file=fo)
    for c in sorted(per_class):
        pc = per_class[c]
        print(f"    {c:22s} " + "  ".join(f"{kd}: {pc[(kd, 'agree')]}/{pc[(kd, 'DISAGREE')]} "
                                         f"({pc[(kd, 'ACCEPT')]}/{pc[(kd, 'REJECT')]})" for kd in ("in", "race", "oob"))
              + "  sites " + (", ".join(f":{k} x{v}" for k, v in sorted(sites[c].items(), key=str)) or "-"), file=fo)
    for x in dis[:a.show]:
        print("  DIS", x, file=fo)
    fo.flush()
    return stat, dis


def controls(version, a, fo):
    """Control experiments: the `as apparently intended` models and en_scb = 0."""
    rng = random.Random(a.seed + 77)
    val = sorted((VALDIR / version).glob("*.txt"))[: a.limit_validation or None]
    traces = []
    for p in val:
        tr = T.read(p)
        traces.append(mk(tr.cfg, tr.lines, version))
        for name in ("late_launch_half", "oe_off_on_ones", "sck_stretch", "data_bit_flip", "lead_long_12", "lead_short",
                     "trail_long_1"):
            t = PERT.CLASSES[name](tr)
            if t is not None:
                traces.append(mk(t.cfg, t.lines, version))
    res = BATCH.run_many(traces, version=version, jobs=a.jobs, timeout=a.timeout)
    eq = sum(1 for tr, r in zip(traces, res) if PM.run(tr, version, intended=2).chk.sva_n == r["sva_control_reports"])
    nz = sum(1 for r in res if r["sva_control_reports"])
    print(f"  control sva [{version}]: {len(traces)} traces, {nz} with control reports; number of reports equal to the "
          f"port's INTENDED[1] count in {eq} of {len(traces)}", file=fo)
    sub = traces[:: max(1, len(traces) // 60)]
    res0 = BATCH.run_many(sub, version=version, jobs=a.jobs, timeout=a.timeout, en_scb=0)
    eq0 = 0
    for tr, r in zip(sub, res0):
        m = PM.run(tr, version, en_scb=0)
        eq0 += (r["verdict"], r["n_items"], r["n_compared"], r["n_ignored"]) == (m.verdict, m.n_items, m.n_compared, m.n_ignored)
    print(f"  control en_scb=0 [{version}]: verdict, n_items, n_compared, n_ignored equal in {eq0} of {len(sub)} "
          f"(all ACCEPT: {all(r['verdict'] == 'ACCEPT' for r in res0)})", file=fo)
    if version == "master":
        resp = BATCH.run_many(traces, version=version, jobs=a.jobs, timeout=a.timeout, build_variant="ps")
        eqp = rej = 0
        for tr, r in zip(traces, resp):
            m = PM.run(tr, version, intended=1, engine_finish=1)
            ok = (r["verdict"], first_line(r), first_site(r)) == (m.verdict, m.first_err_line, m.reports[0][2] if m.reports else None)
            eqp += ok
            rej += first_site(r) == 179
            if not ok and eqp + 5 > len(traces) - 5:
                print("   lead control differs:", r["verdict"], first_line(r), first_site(r), m.verdict, m.first_err_line, file=fo)
        print(f"  control lead [master, build variant ps = 1 ps time unit, NOT the bench]: verdict, first-error line and "
              f"report site equal to the port's INTENDED[0] model in {eqp} of {len(traces)}; "
              f"{rej} rejected at spi_host_scoreboard.sv:179", file=fo)
    fo.flush()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--versions", nargs="+", default=["master", "eg"])
    ap.add_argument("--n-rtl", type=int, default=60)
    ap.add_argument("--mut-per-rtl", type=int, default=8)
    ap.add_argument("--n-syn", type=int, default=150)
    ap.add_argument("--n-dir", type=int, default=12)
    ap.add_argument("--controls", action="store_true", help="also run the control experiments")
    ap.add_argument("--mut-per-syn", type=int, default=6)
    ap.add_argument("--limit-validation", type=int, default=0)
    ap.add_argument("--seed", type=int, default=20261124)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--show", type=int, default=40)
    ap.add_argument("--keep", type=int, default=0, help="write the first N disagreeing traces to build/spi_host_scratch/")
    ap.add_argument("--timeout", type=int, default=20, help="seconds per replay run")
    ap.add_argument("--out")
    a = ap.parse_args()
    fo = open(a.out, "w") if a.out else sys.stdout
    print(f"# replay_diff.py seed={a.seed} n_rtl={a.n_rtl} mut_per_rtl={a.mut_per_rtl} n_syn={a.n_syn} "
          f"mut_per_syn={a.mut_per_syn} limit_validation={a.limit_validation}", file=fo)
    bad = 0
    for v in a.versions:
        stat, dis = run_version(v, a, fo)
        bad += stat[("in", "DISAGREE")] + stat["harness_error"]
        if a.controls:
            controls(v, a, fo)
    sys.exit(1 if bad else 0)

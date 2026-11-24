#!/usr/bin/env python3
"""Second pattern on channel 0 with the same configuration (experiment E06, revision after
docs/AUDIT_E06.md): do the single-pattern escapes of the RTL mutants survive a second pattern?

  second_pattern.py [--n 100] [--seed 6] [--only MUTANT ...]

Scope label: REPLAY-ONLY.  A second pattern is outside the audited scenario of the checker ports
(checker_models/pattgen/FIDELITY.md, Q13) and of the oracle (requirements.md, X-02: no verdict
from the second rise of enable).  The traces are therefore judged by the oracle on the first
pattern only and run through the real UVM classes only.

RTL: a generated copy of rtl_harness/pattgen/pattgen_rtl_wrap.sv (build/formal_pattgen/tb2/) with
one more schedule input, en2_gap: CTRL.ENABLE_CH0 is 1 again en2_gap lines after it fell; the
clear and disable lags then apply to the second done interrupt.  The original wrapper is not
edited.  With en2_gap = 0 the copy must reproduce run_rtl.py (self-check, --n configurations).

Sequence for the second pattern (pattgen_base_vseq.sv, same configuration): csr_update(SIZE) and
csr_update(CTRL) issue no write when the value equals the mirror (csr_utils_pkg.sv:137); PREDIV and
DATA are written (csr_wr); update_pattgen_agent_cfg; enable; INTR_STATE read; clear; disable;
channel_done = 0.  Replay actions of the second pattern: prediv, data0, data1 and agent on the
lines F+2, F+4, F+6, F+7 (F = line on which enable fell), en on the second rise, rd1 two lines
after the second done, clr and dis on the lines of the trace, cd0 one line after each dis.
A change of configuration between the patterns is not expressible: a replay trace has one
configuration.
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, os, pathlib, random, re, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e06lib as L          # noqa: E402
import batch as BATCH       # noqa: E402
R, PT, ROOT = L.R, L.PT, L.ROOT
TB2 = ROOT / "build/formal_pattgen/tb2"
EN2_GAP = 10


def gen_sources():
    TB2.mkdir(parents=True, exist_ok=True)
    w = (ROOT / "rtl_harness/pattgen/pattgen_rtl_wrap.sv").read_text()

    def sub(old, new):
        nonlocal w
        assert w.count(old) == 1, old
        w = w.replace(old, new)
    sub("module pattgen_rtl_wrap\n", "module pattgen_rtl_wrap2\n")
    sub("  // dynamic (trace columns)", "  input  logic [15:0] en2_gap,   // enable is 1 again en2_gap lines after it fell; 0 = never\n  // dynamic (trace columns)")
    sub("      if (intr_done_seen && since_done != 16'hffff) since_done <= since_done + 16'd1;",
        "      if (we_ctrl_en2) since_done <= '0;\n"
        "      else if (intr_done_seen && since_done != 16'hffff) since_done <= since_done + 16'd1;\n"
        "      if (we_ctrl_dis) dis_seen <= 1'b1;\n"
        "      if (dis_seen && since_dis != 16'hffff) since_dis <= since_dis + 16'd1;\n"
        "      if (we_ctrl_en2) pat2 <= 1'b1;")
    sub("      since_done <= '0;\n    end else begin", "      since_done <= '0; dis_seen <= 1'b0; since_dis <= '0; pat2 <= 1'b0;\n    end else begin")
    sub("    else if (intr_done) done_sticky <= 1'b1;", "    else if (we_ctrl_en2) done_sticky <= 1'b0;\n    else if (intr_done) done_sticky <= 1'b1;")
    sub("  logic        done_sticky, intr_done_seen;", "  logic        done_sticky, intr_done_seen, dis_seen, pat2, we_ctrl_en2;\n  logic [15:0] since_dis;")
    sub("  assign we_ctrl_en     = (cyc + 16'd1 == en_at);",
        "  assign we_ctrl_en2    = dis_seen && !pat2 && (en2_gap != 16'd0) && (since_dis + 16'd1 == en2_gap);\n"
        "  assign we_ctrl_en     = (cyc + 16'd1 == en_at) | we_ctrl_en2;")
    (TB2 / "pattgen_rtl_wrap2.sv").write_text(w)
    t = (ROOT / "rtl_harness/pattgen/trace_tb.sv").read_text()
    for old, new in (("module trace_tb;", "module trace_tb2;"), ("pattgen_rtl_wrap dut (", "pattgen_rtl_wrap2 dut ("),
                     ("clr_lag = 0, dis_lag = 0;", "clr_lag = 0, dis_lag = 0, en2_gap = 0;"),
                     (".dis_lag(16'(dis_lag)),", ".dis_lag(16'(dis_lag)), .en2_gap(16'(en2_gap)),"),
                     ('    void\'($value$plusargs("out=%s", out));', '    void\'($value$plusargs("en2_gap=%d", en2_gap));\n    void\'($value$plusargs("out=%s", out));')):
        assert t.count(old) == 1, old
        t = t.replace(old, new)
    (TB2 / "trace_tb2.sv").write_text(t)


def build(variant):
    mdir = TB2 / variant
    exe = mdir / "trace_tb2"
    srcs, defines, incdir = R.sources(variant)
    deps = srcs[:-1] + [TB2 / "pattgen_rtl_wrap2.sv", TB2 / "trace_tb2.sv"]
    if exe.exists() and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps):
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    cmd = ["verilator", "--binary", "--timing", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNOPTFLAT", "--top-module", "trace_tb2",
           "-Mdir", str(mdir), "-o", "trace_tb2", f"-I{incdir}"] + [f"-D{d}" for d in defines] + [str(d) for d in deps]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("verilator build failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    return exe


def run(cfg, variant, en_at, clr_lag, dis_lag, en2_gap, n):
    exe = build(variant)
    full = dict(PT.CFG_DEFAULT); full.update(cfg)
    raw = TB2 / f"raw_{variant}_{os.getpid()}.txt"
    args = [str(exe)] + [f"+{k}={full[k]}" for k in PT.CFG_KEYS if k != "data"] + [f"+data={full['data']:x}"] + \
           [f"+n_cycles={n}", f"+en_at={en_at}", f"+clr_lag={clr_lag}", f"+dis_lag={dis_lag}", f"+en2_gap={en2_gap}", f"+out={raw}"]
    subprocess.run(args, check=True, capture_output=True)
    cyc = [tuple(int(x) for x in l.split()) for l in raw.read_text().splitlines() if l.strip()]
    raw.unlink()
    return PT.Trace(full, cyc)


def plan2(tr):
    """Replay `at` plan for a two-pattern trace, or None if the trace has no complete second pattern."""
    en, dn = tr.enable, tr.intr_done
    rise = [i for i in range(1, len(en)) if en[i] and not en[i - 1]]
    fall = [i for i in range(1, len(en)) if not en[i] and en[i - 1]]
    drise = [i for i in range(1, len(dn)) if dn[i] and not dn[i - 1]]
    dfall = [i for i in range(1, len(dn)) if not dn[i] and dn[i - 1]]
    if len(rise) != 2 or len(fall) != 2 or len(drise) != 2 or len(dfall) != 2:
        return None
    F = fall[0]
    return dict(en=rise, rd1=[d + 2 for d in drise], cd1=[d + 2 for d in drise], clr=dfall, dis=fall,
                cd0=[f + 1 for f in fall], prediv=[5, F + 2], data0=[7, F + 4], data1=[9, F + 6],
                agent=[None, F + 7])


def _one(job):
    name, v, i, cfg, sch = job
    variant = v if name == "baseline" else f"e06_{name}_{'m' if v == 'master' else 'e'}"
    dur = R.duration(cfg)
    n1 = sch["en_at"] + 2 * dur + sch["dis_lag"] + 40
    n2 = n1 + EN2_GAP + 2 * dur + sch["dis_lag"] + 40
    one = run(cfg, variant, sch["en_at"], sch["clr_lag"], sch["dis_lag"], 0, n1)
    two = run(cfg, variant, sch["en_at"], sch["clr_lag"], sch["dis_lag"], EN2_GAP, n2)
    base = run(cfg, v, sch["en_at"], sch["clr_lag"], sch["dis_lag"], 0, n1)
    j, jlb, jb = L.judge(one, v, PREDIV_W=5), L.judge(one, v, PREDIV_W=5, LAT_OPEN=0), L.judge(base, v, PREDIV_W=5, LAT_OPEN=0)
    return dict(i=i, cfg=cfg, sched=sch, spec=j["spec"], spec_lb=jlb["spec"], base_spec=jb["spec"],
                one=one.cycles, two=two.cycles, base=base.cycles)


def campaign(names, n, seed, lag=0):
    out = []
    for name in names:
        for v in ("master", "eg"):
            build(v if name == "baseline" else f"e06_{name}_{'m' if v == 'master' else 'e'}"); build(v)
            rng = random.Random(f"{seed}/second/{v}")
            jobs = []
            for i in range(n):
                cfg = L.rand_cfg(rng, "reg")
                clr = rng.randrange(3, 9)
                jobs.append((name, v, i, cfg, dict(en_at=rng.randrange(15, 30), clr_lag=clr, dis_lag=clr + rng.randrange(2, 9))))
            with cf.ProcessPoolExecutor(3) as ex:
                recs = list(ex.map(_one, jobs, chunksize=8))
            T = PT.Trace
            agent1 = (12 + lag) if v == "master" else 10
            specs1 = [dict(trace=T(r["cfg"], r["one"]), agent_cfg_lag=lag) for r in recs]
            specs2, ok2 = [], []
            for r in recs:
                tr = T(r["cfg"], r["two"]); p = plan2(tr)
                ok2.append(p is not None)
                if p is None:
                    p = {}
                else:
                    p["agent"] = [agent1, p["agent"][1]]
                specs2.append(dict(trace=tr, at=p))
            rb = BATCH.run_many([T(r["cfg"], r["base"]) for r in recs], v, jobs=3)
            r1 = BATCH.run_many(specs1, v, jobs=3)
            r2 = BATCH.run_many(specs2, v, jobs=3, items=True)
            esc1 = [bool(r["spec"]) and not r["base_spec"] and b["verdict"] == "ACCEPT" and x["verdict"] == "ACCEPT"
                    and (x.get("n_compared") or 0) >= 1 and x.get("sequence_order_ok") for r, b, x in zip(recs, rb, r1)]
            esc1lb = [bool(r["spec_lb"]) and not r["base_spec"] and b["verdict"] == "ACCEPT" and x["verdict"] == "ACCEPT"
                      and (x.get("n_compared") or 0) >= 1 and x.get("sequence_order_ok") for r, b, x in zip(recs, rb, r1)]
            acc2 = [k and x["verdict"] == "ACCEPT" and x.get("n_compared") == 2 and x.get("sequence_order_ok") for k, x in zip(ok2, r2)]
            pol1 = [r["cfg"]["polarity"] == 1 for r in recs]
            row = dict(mutant=name, version=v, n=n, agent_cfg_lag=lag, two_pattern_traces=sum(ok2),
                       polarity1=dict(n=sum(pol1), escape_lat_bound=sum(a and p for a, p in zip(esc1lb, pol1)),
                                      surviving=sum(a and b and p for a, b, p in zip(esc1lb, acc2, pol1)),
                                      caught=sum(a and p and x["verdict"] == "REJECT" for a, p, x in zip(esc1lb, pol1, r2))),
                       second_differs=sum(r["two"][:len(r["one"])] != r["one"] for r in recs),
                       one_pattern=dict(accept=sum(x["verdict"] == "ACCEPT" for x in r1), escape=sum(esc1), escape_lat_bound=sum(esc1lb)),
                       two_patterns=dict(accept_n2=sum(acc2), reject=sum(x["verdict"] == "REJECT" for x in r2),
                                         order_not_ok=sum(not x.get("sequence_order_ok") for x in r2),
                                         other=sum(k and x["verdict"] == "ACCEPT" and x.get("n_compared") != 2 for k, x in zip(ok2, r2)),
                                         escape_surviving=sum(a and b for a, b in zip(esc1, acc2)),
                                         escape_lat_bound_surviving=sum(a and b for a, b in zip(esc1lb, acc2)),
                                         escape_caught=sum(a and x["verdict"] == "REJECT" for a, x in zip(esc1, r2)),
                                         escape_lat_bound_caught=sum(a and x["verdict"] == "REJECT" for a, x in zip(esc1lb, r2)),
                                         reject_reports=sorted({(x.get("reports") or [" file=? "])[0].split("file=")[1].split(" ")[0]
                                                                for x in r2 if x["verdict"] == "REJECT"})))
            k = next((i for i, (a, x) in enumerate(zip(esc1lb, r2)) if a and x["verdict"] == "REJECT"), None)
            if k is None:
                k = next((i for i, (a, b) in enumerate(zip(esc1lb, acc2)) if a and b), None)
            if k is not None and name != "baseline":
                d = ROOT / "results/e06/second"; d.mkdir(parents=True, exist_ok=True)
                f = d / f"{name}_{v}_lag{lag}_ex.txt"
                PT.write(f, T(recs[k]["cfg"], recs[k]["two"]))
                row["example"] = dict(file=str(f.relative_to(ROOT / "results/e06")), cfg=recs[k]["cfg"], sched=recs[k]["sched"],
                                      verdict=r2[k]["verdict"], n_compared=r2[k].get("n_compared"), items=r2[k].get("items"),
                                      plan=specs2[k]["at"])
            out.append(row)
            print(json.dumps(row), flush=True)
    return out


def selfcheck(n, seed):
    rng = random.Random(f"{seed}/selfcheck")
    bad = 0
    for v in ("master", "eg"):
        for _ in range(n):
            cfg = L.rand_cfg(rng, "reg"); clr = rng.randrange(3, 9); dis = clr + rng.randrange(2, 9); en = rng.randrange(13, 30)
            ref = R.run(cfg, 0, en, clr, dis, v, out=TB2 / f"ref_{os.getpid()}.txt")
            got = run(cfg, v, en, clr, dis, 0, len(ref.cycles))
            bad += [tuple(c) for c in ref.cycles] != got.cycles
    return dict(n=2 * n, mismatches=bad)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100); ap.add_argument("--seed", type=int, default=6)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    gen_sources()
    import make_mutants as MM
    MM.make()
    sc = selfcheck(30, a.seed)
    print("selfcheck", sc, flush=True)
    if sc["mismatches"]:
        sys.exit("wrapper copy differs from the original wrapper with en2_gap = 0")
    names = a.only or ["baseline"] + [m for m in MM.MUTANTS]
    rows = campaign(names, a.n, a.seed)
    rows += [r for r in campaign([m for m in ("pcl_idle_polarity", "pcl_idle_end") if m in names], a.n, a.seed, lag=2)
             if r["version"] == "master"]
    (ROOT / "results/e06/second_pattern.json").write_text(json.dumps(dict(selfcheck=sc, en2_gap=EN2_GAP, rows=rows), indent=1))

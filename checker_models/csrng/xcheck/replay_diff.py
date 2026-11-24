#!/usr/bin/env python3
"""Differential test of the Python checker port against the REAL CSRNG UVM classes.

  python3 checker_models/csrng/xcheck/replay_diff.py [--versions master eg] [--n-rtl 40]
          [--n-rand 150] [--seed S] [--jobs 2] [--out DIR] [--keep-bad]

Engine: harness/replay_csrng/batch.py (original csrng_monitor, csrng_scoreboard and AES reference
model under Verilator, with the patches of harness/replay_csrng/README.md Section 3).

Traces, per version:
  rtl        real RTL traces: the 34 stored grammar traces of harness/replay_csrng/validation/
             traces/<version>/ and --n-rtl new runs of rtl_harness/csrng/run_rtl.py (grammar of
             csrng_cmds_vseq; glen limited to 1..7 so that the canonical tag range covers them)
  oog        the six out-of-grammar RTL streams (stored)
  mutant     the stored traces of the RTL mutants (early acknowledgement, short Generate, wrong
             status, inverted FIPS flag)
  settle     the stored directed traces of SETTLED.md, and the G1 stream with its bit flip
  <class>    every perturbation class of harness/replay_csrng/tracegen.PERTURB applied to every
             rtl trace to which it applies
  directed   scenarios.directed(): hand-written tag-level traces
  ideal, mutated, random   scenarios.py generators (tag level), --n-rand of each

Mapping between tags and data (harness/replay_csrng/README.md Section 6), used in both
directions and checked here:
  concrete trace (RTL, perturbed)  -> replay as is;  port reads label(trace)
  tag-level trace                  -> replay of concretise(trace);  port reads the ORIGINAL tags
                                      and, as a second run, label(concretise(trace))
Four port runs per trace:
  P1  canonical 3-bit tags, bit mode (the semantics of the SV ports), glen bound 7
  P2  canonical tags, term mode
  P3  wide tags (block index 0..31 from the real model), bit mode, no glen bound
  P4  wide tags, term mode
Compared with the replay: verdict, number of monitor items, n_compared, line of the first checker
report; also n_status_compared, n_words_compared, the item list (line, acmd, status, words), the
original-source line of the report and scn_oob.

INVALID replay runs (liveness failure, crash) have no verdict: excluded and counted.
A run in which P1 raises cfg_oob is "flagged" (FIDELITY.md Section 6): counted separately; its
agreement is still reported.  A P4 run that raises tag_oob (FIDELITY.md Section 5.7) still agrees with the replay of the canonical
concretisation; class scb_data replays the same pins with the scoreboard's prediction on the
flagged word and requires that the flagged comparison passes there.
Exit status 0 iff every unflagged P1 run and every P4 run agrees and no scb_data word fails.
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "harness/replay_csrng"))
sys.path.insert(0, str(ROOT / "rtl_harness/csrng"))
import csrng_checker_model as PM  # noqa: E402
import scenarios as S             # noqa: E402
import replay, batch, tracegen as G, ctrace as T   # noqa: E402
import run_rtl as R               # noqa: E402

NB = 32   # blocks per request for the wide tags


def typed(cfg, rows) -> T.Trace:
    """scenarios.py rows -> ctrace.Trace (tag level, no data)."""
    lines = [T.Line(rv=r["rv"], rr=r["rr"], bus=r["bus"], ack=r["ack"], sts=r["sts"], gv=r["gv"], gr=r["gr"],
                    gf=r["gf"], tag=r["tag"], er=r["er"], ea=r["ea"], ef=r["ef"], arb=r["arb"], eot=r["eot"])
             for r in rows]
    return T.Trace(dict(cfg), lines, [], True)


def wide_tags(tr, version, exe):
    """Block index (0..NB-1) of each generated word in the stream of the request in progress,
    computed by the real model; -1 otherwise.  ctrace.label with NB blocks instead of 7."""
    cmds = T.commands(tr)
    ops, gi = T.reference_ops(tr, cmds)
    blocks = replay.model_blocks(version, ops, n_blocks=NB, exe=exe) if any(o[0] == "G" for o in ops) else []
    cur = T.gen_of_line(tr, cmds)
    out = []
    for i, l in enumerate(tr.lines):
        t = -1
        k = cur[i]
        if l.gv and k is not None and k in gi and l.gb is not None:
            b = blocks[gi[k]]
            for j, x in enumerate(b):
                if x == l.gb:
                    t = j
                    break
        out.append(t)
    return out


def max_glen(tr):
    return max([c.glen for c in T.commands(tr) if (c.acmd & 7) == T.GEN] + [0])


def port_sig(tr, version, **kw):
    rej, items, log = PM.check(tr, version, **kw)
    return dict(rej=rej, n_items=log["n_items"], n_compared=log["n_compared"], err_line=log["first_err_line"],
                n_status=log["n_status_compared"], n_words=log["n_words_compared"],
                items=[(i["line"], i["acmd"], i["status"], i["n_words"]) for i in items],
                orig=log["err_orig_line"], scn=log["scn_oob_bits"], cfg_oob=log["cfg_oob"],
                bound=log["bound_oob"], hist=log["hist_oob"], eqd=log["eq_disagree_unflagged"],
                tag=log["tag_oob"], order_dep=log["order_dep"], pending=log["pending_eot"],
                seq_pending=log["seq_pending"], tag_amb=log["tag_amb"], s_ops=log["s_ops"])


def replay_sig(r):
    line = orig = None
    for x in r.get("reports", []):
        if x.startswith("CHECKER_REPORT"):
            line = int(x.split("cycle=")[1].split()[0])
            if "orig_line=" in x:
                orig = int(x.split("orig_line=")[1].split()[0])
            break
    return dict(rej=r["verdict"] == "REJECT", n_items=r.get("n_items"), n_compared=r.get("n_compared"),
                err_line=line, n_status=r.get("n_status_compared"), n_words=r.get("n_words_compared"),
                items=[(i["cycle"], i["acmd"], i["status"], i["n_words"]) for i in r.get("items", [])],
                orig=orig, scn=r.get("scn_oob"))


MAIN = ("rej", "n_items", "n_compared", "err_line")
ALL = MAIN + ("n_status", "n_words", "items", "orig")


def differs(a, b, keys):
    return [k for k in keys if a[k] != b[k]]


def scb_data(conc, p, version, exe):
    """FIDELITY.md Section 5.7: the concrete trace in which the word of the first tag_oob
    comparison carries the scoreboard's own prediction (computed by the real model from the
    operations the scoreboard model executed).  None if the seed data is not available."""
    line, gi, k = p["tag_amb"]
    ops, n_g = [], -1
    k_lc = T.lc_const(conc)
    for o in p["s_ops"]:
        if o[0] in "IR":
            if o[1] is None:
                seed = 0
            else:
                if conc.lines[o[1]].es is None:
                    return None
                seed = conc.lines[o[1]].es ^ k_lc
            ops.append((o[0], seed, o[2], o[3]))
        else:
            ops.append(o)
        if o[0] == "G":
            n_g += 1
            if n_g == gi:
                break
    blocks = replay.model_blocks(version, ops, n_blocks=NB, exe=exe)
    out = conc.copy()
    out.lines[line].gb = blocks[gi][k]
    return out


def collect(version, n_rtl, n_rand, seed, exe):
    """List of (class, name, kind, trace): kind 'c' = concrete ctrace.Trace, 't' = tag-level."""
    out = []
    vdir = ROOT / f"harness/replay_csrng/validation/traces/{version}"
    rtl = []
    for p in sorted(vdir.glob(f"rtl_{version}_*.txt")):
        if "__" in p.name:
            continue
        rtl.append((p.stem, T.read(p)))
    rng = random.Random(f"rd-{version}-{seed}")
    for s in R.gen_scenarios(n_rtl, 20261199 + seed, version):
        for c in s["cmds"]:
            if c.get("glen", 0) > 7:
                c["glen"] = rng.randint(1, 7)
        tr = R.run(s, version)
        if not tr.meta["completed"] or tr.meta["tl_err"] or tr.meta["alert_cycles"]:
            print(f"RTL run anomaly {s['name']}: {tr.meta}")
        rtl.append((f"rtlnew_{s['name']}", tr))
    # C1 of harness/csrng/HYPOTHESES.md on the RTL: deterministic Instantiate, seeded Reseed with a
    # FIPS-qualified seed, Generate; FIPS_FORCE off.
    c1 = dict(name="c1_det_ins_seeded_res", cfg=dict(fips_force_en=0, fips_force=0, lc_hw_debug_en=0),
              cmds=[dict(acmd=T.INS, flag0=G.MUBI_T, clen=0, data=[]), dict(acmd=T.GEN, glen=1, clen=0, flag0=0, data=[]),
                    dict(acmd=T.RES, flag0=G.MUBI_F, clen=0, data=[]), dict(acmd=T.GEN, glen=2, clen=0, flag0=0, data=[]),
                    dict(acmd=T.UNI, clen=0, flag0=0, data=[])],
              ready=[1, 0, 3], entropy=[dict(delay=2, fips=1, seed=T.default_seed(11))], tail=4)
    tr = R.run(c1, version)
    print(f"C1 RTL trace ({version}): genbits_fips per transferred word = "
          f"{[l.gf for l in tr.lines if l.gv and l.gr]}, seed FIPS bits = {[l.ef for l in tr.lines if l.er and l.ea]}, "
          f"completed = {tr.meta['completed']}")
    rtl.append(("rtlnew_c1_det_ins_seeded_res", tr))
    for name, tr in rtl:
        out.append(("rtl", name, "c", tr))
    for p in sorted(vdir.glob("oog_*.txt")):
        out.append(("oog", p.stem, "c", T.read(p)))
    for p in sorted(vdir.glob("mut_*.txt")):
        out.append(("mutant_" + p.stem.split("_ready")[0][4:], p.stem, "c", T.read(p)))
    for p in sorted(list(vdir.glob("settle_*.txt")) + list(vdir.glob("g1_stream*.txt"))):
        out.append(("settle", p.stem, "c", T.read(p)))
    for name, tr in rtl:
        for pname, f, _desc in G.PERTURB:
            p = f(tr)
            if p is not None:
                out.append((pname, f"{name}__{pname}", "c", p))
    for name, cfg, rows, _desc in S.directed(version):
        out.append(("directed", name, "t", typed(cfg, rows)))
    for k in range(n_rand):
        oog = k % 3 == 2
        cfg, rows = S.ideal(rng, version, oog=oog, max_glen=7)
        out.append(("ideal_oog" if oog else "ideal", f"ideal_{k}", "t", typed(cfg, rows)))
        cfg, rows = S.mutate(rng, *S.ideal(rng, version, oog=oog, max_glen=7))
        out.append(("mutated_oog" if oog else "mutated", f"mutated_{k}", "t", typed(cfg, rows)))
        cfg, rows = S.rand_rows(rng, version)
        out.append(("random", f"random_{k}", "t", typed(cfg, rows)))
    return out


def run_version(version, a):
    exe = replay.build(version)
    work = collect(version, a.n_rtl, a.n_rand, a.seed, exe)
    conc, labs, wides, origs = [], [], [], []
    for cls, name, kind, tr in work:
        if kind == "t":
            c = replay.concretise(tr, version, exe)
            origs.append(tr)
        else:
            c = tr
            origs.append(None)
        conc.append(c)
        labs.append(replay.label(c, version, exe))
        wides.append(wide_tags(c, version, exe))
    res = batch.run_many(conc, version=version, jobs=a.jobs, items=True)
    st = collections.defaultdict(lambda: collections.Counter())
    bad, invalid, flagged_bad = [], [], []
    amb = []      # (class, name, concrete trace with the scoreboard's word, P4 signature)
    for (cls, name, kind, tr), c, lab, wt, orig, r in zip(work, conc, labs, wides, origs, res):
        s = st[cls]
        s["runs"] += 1
        if r["verdict"] == "INVALID":
            s["invalid"] += 1
            invalid.append((cls, name, r.get("invalid_reason", "")[:160]))
            continue
        rs = replay_sig(r)
        s["reject" if rs["rej"] else "accept"] += 1
        s["race"] += int(bool(r.get("race")))
        p1 = port_sig(lab, version)
        p2 = port_sig(lab, version, exact=True)
        p3 = port_sig(lab, version, xtag=wt, gl=None)
        p4 = port_sig(lab, version, xtag=wt, gl=None, exact=True)
        if p4["tag"] and p4["tag_amb"] is not None:
            c2 = scb_data(c, p4, version, exe)
            if c2 is not None:
                amb.append((cls, name, c2, p4))
        s["order_dep"] += int(p4["order_dep"])
        s["pending"] += int(p4["pending"])
        if bool(p4["seq_pending"]) != bool(r.get("seq_pending")):
            s["seq_pending_differs"] += 1
            bad.append((cls, name, "seq_pending", p4["seq_pending"], r.get("seq_pending")))
        if p1["scn"] != rs["scn"]:
            s["scn_differs"] += 1
            bad.append((cls, name, "scn_oob", p1["scn"], rs["scn"]))
        s["scn_any"] += int(any(rs["scn"]))
        s["eq_disagree_unflagged"] += p1["eqd"]
        # P4: no bound, exact state comparison
        d4 = differs(p4, rs, ALL)
        if d4:
            s["p4_differ"] += 1
            bad.append((cls, name, "P4", d4, {k: p4[k] for k in d4}, {k: rs[k] for k in d4}))
        else:
            s["p4_agree"] += 1
        # P3: bit mode, wide tags; flagged only by hist_oob
        d3 = differs(p3, rs, ALL)
        if p3["cfg_oob"]:
            s["p3_flagged"] += 1
            s["p3_flagged_differ"] += int(bool(d3))
        elif d3:
            s["p3_differ"] += 1
            bad.append((cls, name, "P3", d3, {k: p3[k] for k in d3}, {k: rs[k] for k in d3}))
        else:
            s["p3_agree"] += 1
        # P1: the semantics of the SV ports
        d1 = differs(p1, rs, ALL)
        if p1["cfg_oob"]:
            s["flagged"] += 1
            s["flag_bound"] += int(p1["bound"]); s["flag_hist"] += int(p1["hist"]); s["flag_tag"] += int(p1["tag"])
            if differs(p1, rs, MAIN):
                s["flagged_differ"] += 1
                flagged_bad.append((cls, name, "bound" if p1["bound"] else "hist" if p1["hist"] else "tag"))
        elif d1:
            s["p1_differ"] += 1
            bad.append((cls, name, "P1", d1, {k: p1[k] for k in d1}, {k: rs[k] for k in d1}))
        else:
            s["p1_agree"] += 1
        d2 = differs(p2, rs, ALL)
        if not p2["bound"]:
            s["p2_differ" if d2 else "p2_agree"] += 1
            if d2:
                bad.append((cls, name, "P2", d2, {k: p2[k] for k in d2}, {k: rs[k] for k in d2}))
        # tag-level original: the port on the tags as written (before concretise/label)
        if orig is not None:
            p0 = port_sig(orig, version)
            s["unrealised"] += int(any(x.tag != y.tag for x, y in zip(orig.lines, lab.lines)))
            if p0["cfg_oob"]:
                s["p0_flagged"] += 1
            elif differs(p0, rs, ALL):
                s["p0_differ"] += 1
                bad.append((cls, name, "P0", differs(p0, rs, ALL), p0["rej"], rs["rej"]))
            else:
                s["p0_agree"] += 1
        if a.keep_bad and any(b[1] == name for b in bad):
            d = pathlib.Path(a.out) / f"bad_{version}"
            d.mkdir(parents=True, exist_ok=True)
            T.write(d / f"{name}.txt", lab)
    # ---- class scb_data: the same pins with the scoreboard's prediction on the tag_oob word
    res2 = batch.run_many([a_[2] for a_ in amb], version=version, jobs=a.jobs, items=True)
    for (cls, name, c2, p4), r2 in zip(amb, res2):
        s = st["scb_data"]
        s["runs"] += 1
        if r2["verdict"] == "INVALID":
            s["invalid"] += 1
            invalid.append(("scb_data", name, r2.get("invalid_reason", "")[:160]))
            continue
        r2s = replay_sig(r2)
        s["reject" if r2s["rej"] else "accept"] += 1
        # the comparison the port flagged passes in the real classes: the run goes further
        same_stop = (r2s["rej"] and r2s["err_line"] == p4["err_line"] and r2s["orig"] == p4["orig"]
                     and r2s["n_compared"] == p4["n_compared"])
        s["word_passes" if not same_stop else "word_fails"] += 1
        if same_stop:
            bad.append(("scb_data", name, "the flagged word comparison still fails with the scoreboard's block"))
    return st, bad, invalid, flagged_bad, len(work)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--versions", nargs="+", default=["master", "eg"])
    ap.add_argument("--n-rtl", type=int, default=40)
    ap.add_argument("--n-rand", type=int, default=150)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--keep-bad", action="store_true")
    a = ap.parse_args()
    rc = 0
    cols = ("runs", "invalid", "accept", "reject", "race", "scn_any", "flagged", "p1_agree", "p1_differ",
            "flagged_differ", "p3_agree", "p3_differ", "p3_flagged", "p4_agree", "p4_differ", "p0_agree",
            "p0_differ", "unrealised", "order_dep", "pending", "word_passes", "word_fails")
    for v in a.versions:
        st, bad, invalid, flagged_bad, n = run_version(v, a)
        lines = [f"replay_diff version={v} seed={a.seed} n_rtl={a.n_rtl} n_rand={a.n_rand} traces={n}",
                 "columns: runs; invalid (no replay verdict, excluded); accept / reject (replay verdict); race "
                 "(replay flag); scn_any (some scn_oob bit); flagged (P1 cfg_oob); p1_agree / p1_differ (unflagged "
                 "P1 against replay, all compared fields); flagged_differ (flagged P1 runs whose verdict, items, "
                 "n_compared or first-error line differ); p3: wide tags, bit mode; p4: wide tags, term mode; p0: "
                 "tag-level original before concretise; unrealised: tag-level traces in which label(concretise) "
                 "changes a tag; order_dep, pending: P4 runs with the flag order_dep / the output pending_eot; "
                 "class scb_data: for every trace on which P4 raises tag_oob, the same pins with the scoreboard's own "
                 "prediction on the flagged word (accept / reject = replay verdict; word_passes: the real comparison "
                 "the port flagged passes; word_fails: it still fails)",
                 f"{'class':28} " + " ".join(f"{c:>9}" if len(c) <= 9 else f" {c}" for c in cols)]
        tot = collections.Counter()
        for cls in sorted(st):
            s = st[cls]
            lines.append(f"{cls:28} " + " ".join(f"{s[c]:>{max(9, len(c) + 1)}}" for c in cols))
            tot.update(s)
        lines.append(f"{'TOTAL':28} " + " ".join(f"{tot[c]:>{max(9, len(c) + 1)}}" for c in cols))
        lines.append(f"flag causes: bound {tot['flag_bound']}, hist_oob {tot['flag_hist']}, tag_oob {tot['flag_tag']}; "
                     f"seq_pending differing from replay.py: {tot['seq_pending_differs']}; scn_oob differing from "
                     f"replay.py: {tot['scn_differs']}; Generates on which bit mode and term mode differ without "
                     f"hist_oob: {tot['eq_disagree_unflagged']}; P2 (canonical tags, term mode) agree "
                     f"{tot['p2_agree']} differ {tot['p2_differ']}")
        lines.append(f"INVALID runs: {len(invalid)}")
        lines += [f"  INVALID {c} {nm}: {why}" for c, nm, why in invalid]
        lines.append(f"flagged runs that differ from the replay: {len(flagged_bad)}")
        lines += [f"  FLAGGED_DIFFER {c} {nm} ({why})" for c, nm, why in flagged_bad]
        lines.append(f"disagreements outside flagged runs: {len(bad)}")
        lines += ["  DISAGREE " + json.dumps(b, default=str)[:600] for b in bad]
        txt = "\n".join(lines) + "\n"
        print(txt)
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"replay_diff_{v}.txt").write_text(txt)
        if bad:
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())

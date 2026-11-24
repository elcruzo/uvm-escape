#!/usr/bin/env python3
"""Validate the witnesses of a PATTGEN product-machine run (experiment E06).

  validate_pg.py build/formal_pattgen/NAME master|eg [--rtl VARIANT] [--out DIR] [--checker-dir DIR]

The top module is read from build/formal_pattgen/NAME.json (written by run_pg.py).

pg_conf_rtl witness (real RTL in the loop), four checks:
  1. RTL re-simulation: configuration and schedule of the witness through the original
     SystemVerilog RTL under Verilator (rtl_harness/pattgen/run_rtl.py); the four trace columns
     must equal the witness.
  2. Python checker port on the witness with the witness's event lines.
  3. Oracle (Python model), default parameters and LAT_OPEN = 0, documentation of the version.
  4. Real UVM classes (harness/replay_pattgen) with the same event lines; sequence_order_ok.
  The oracle is run with SETTLE = 14 on these traces (the wrapper writes CTRL in cycle 10; the pins
  react on line 13), and S-06 / S-07 are disregarded when intr_done falls (clear write, X-09).
  Kinds: CONFIRMED FALSE ALARM (1 holds, 3 silent in both layers, 4 rejects);
         REJECTION, SILENT-DEFAULT ONLY; REJECTION, SPEC VIOLATION BY RTL; VACUITY WITNESS;
         UNCHECKED TRACE (c_few); NOT CONFIRMED.
pg_conf_free witness (free pins), checks:
  1. Python checker port accepts with at least one compare.
  2. Oracle: specification violation (default parameters; LAT_OPEN = 0 reported separately).
  3. Baseline: the unmodified RTL of the version in the same configuration is specification-clean.
  4. Real UVM classes: ACCEPT, n_compared >= 1, sequence_order_ok.
  Kinds: CONFIRMED ESCAPE; ESCAPE UNDER LAT_OPEN=0 ONLY; CONTROL WITNESS (c_clean / c_few);
         ACCEPTED WITHOUT COMPARE (NOT AN ESCAPE) for the NODONE stages; NOT CONFIRMED.
A trace in which pda changes on the line of a sampling edge is flagged race_dependent
(harness/replay_pattgen/SAMPLING.md Section 5 item 4).
"""
from __future__ import annotations
import glob, json, pathlib, shutil, sys, threading
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e06lib as L, run_pg as RP  # noqa: E402
import batch as BATCH             # noqa: E402  (harness/replay_pattgen)
ROOT = L.ROOT
CFG_KEYS = L.PT.CFG_KEYS


def _rows(s):
    return [dict(enable=x["enable"], intr_done=x["intr_done"], pcl=x["pcl"], pda=x["pda"],
                 done_seen=x.get("done_seen", 0), eot=x.get("eot", 0), en_tl=x.get("en_tl", 0),
                 dis_tl=x.get("dis_tl", 0), cfg_upd=x.get("cfg_upd", 0), done_clr=x.get("done_clr", 0),
                 err_inj=0, rd0_seen=x.get("rd0_seen", 0)) for x in s]


def _port(version, cfg, rows, cfg_pre, checker=None):
    C = checker or L.C
    chk = C.PattgenChecker(version, cfg, cfg_pre=cfg_pre)
    for r in rows:
        chk.step(r)
    return dict(rejects=bool(chk.chk_err), n_compared=chk.n_compared, n_items=len(chk.items),
                oob=bool(chk.scn_oob or chk.cfg_oob))


def race_lines(cfg, pcl, pda, pol=None):
    pol = cfg["polarity"] if pol is None else pol
    out = []
    for i in range(len(pcl)):
        pp = pcl[i - 1] if i else 0
        dp = pda[i - 1] if i else 0
        edge = (pp and not pcl[i]) if pol else (not pp and pcl[i])
        if edge and pda[i] != dp:
            out.append(i)
    return out


def load(d, checker=None):
    meta = json.loads(pathlib.Path(str(d) + ".json").read_text())
    cov = RP.covers_by_trace(d)
    for vcd in sorted(glob.glob(f"{d}/engine_0/trace*.vcd")):
        s = [x for x in L.parse_vcd(vcd) if x.get("rst_n", 0) and "pcl" in x]
        e = next((i for i, x in enumerate(s) if x.get("eot")), None)
        if e is not None:
            s = s[:e + 1]
        yield meta, pathlib.Path(vcd).name, cov.get(pathlib.Path(vcd).name, []), s, e is not None


def one(meta, name, covers, s, has_eot, version, rtl_variant=None, checker=None):
    top = meta["top"]
    # private scratch file: validators of several stages run concurrently in one process
    tmp = RP.B / f"val_{meta['name']}_{name}_{threading.get_ident()}.txt"
    last = s[-1]
    cfg = {k: last[k] for k in CFG_KEYS}
    rows = _rows(s)
    intrace = "CFG_INTRACE" in meta["defines"] or top == "pg_conf_rtl"
    tr6 = L.PT.Trace(cfg, [(r["enable"], r["intr_done"], r["pcl"], r["pda"], r["done_seen"],
                            int(r["eot"] or (not has_eot and i == len(rows) - 1))) for i, r in enumerate(rows)])
    if not has_eot:
        rows[-1]["eot"] = 1          # the replay ends the test after the last line
    tr4 = L.base4(tr6)
    port = _port(version, cfg, rows, cfg_pre=not intrace, checker=checker)
    # Wrapper schedule (configuration written inside the trace): the pins react to the CTRL write
    # on line 13, so the silent settle bound S-08 is evaluated with SETTLE = 14.  Free-pin traces
    # with the configuration before line 0 keep the default SETTLE = 2.
    sp = dict(SETTLE=14) if intrace else {}
    o_def = L.judge(tr4, version, **sp)
    o_lb = L.judge(tr4, version, LAT_OPEN=0, **sp)
    # S-06 / S-07 after the sequence's W1C clear of INTR_STATE are induced by the scenario (X-09).
    cleared = any(a and not b for a, b in zip(tr4.intr_done, tr4.intr_done[1:]))
    o_def["silent_net"] = [x for x in o_def["silent"] if not (cleared and x in ("S-06", "S-07"))]
    cd0 = next((i for i, r in enumerate(rows) if r["done_clr"]), None)
    polls = [i for i, r in enumerate(rows) if r["rd0_seen"]]
    agent = last["agent_at"] if intrace else None
    spec = L.replay_spec(tr6, version, agent=agent, cd0=cd0, poll=polls)
    if cd0 is None:
        spec["at"]["cd0"] = [len(rows) + 5]          # not within the trace
    if top == "pg_conf_free" and intrace:
        spec["cfg_at"] = 1                            # wrapper lines 1..11 for the configuration writes
    rep = BATCH.run_many([spec], version, jobs=1, items=True)[0]
    en = next((i for i, r in enumerate(rows) if r["enable"]), None)
    rec = dict(witness=name, covers=[c for c, _ in covers], cover_steps=dict(covers), cfg=cfg, lines=len(rows),
               en_at=en, events={k: [i for i, r in enumerate(rows) if r[k]] for k in
                                 ("cfg_upd", "en_tl", "rd0_seen", "done_seen", "dis_tl", "done_clr", "eot")},
               agent_at=agent, python_port=port, oracle_default=o_def, oracle_lat_bound=o_lb,
               uvm_verdict=rep["verdict"], uvm_n_items=rep.get("n_items"), uvm_n_compared=rep.get("n_compared"),
               uvm_items=rep.get("items"), uvm_reports=rep.get("reports", [])[:2],
               sequence_order_ok=rep.get("sequence_order_ok"), replay_warnings=rep.get("warnings"),
               replay_writes=rep.get("writes"), cfg_schedule=rep.get("cfg_schedule"),
               race_lines=race_lines(cfg, tr4.pcl, tr4.pda))
    rec["race_dependent"] = bool(rec["race_lines"])
    ctl = bool(covers) and all(c in ("c_clean", "c_few", "c_vac") for c, _ in covers)
    if top == "pg_conf_rtl":
        variant = rtl_variant or meta["rtl"]
        sch = dict(en_at=last["en_at"], clr_lag=last["done_lag"] + last["clr_gap"],
                   dis_lag=last["done_lag"] + last["clr_gap"] + last["dis_gap"])
        ref = L.R.run(cfg, len(rows), sch["en_at"], sch["clr_lag"], sch["dis_lag"], variant,
                      out=tmp)
        rtl_ok = [tuple(c[:4]) for c in tr6.cycles] == [tuple(c) for c in ref.cycles]
        rec.update(sched=sch, rtl_variant=variant, rtl_resimulation_identical=rtl_ok)
        rej = rep["verdict"] == "REJECT"
        if ctl or not any(c.startswith("c_reject") for c, _ in covers):
            kind = ("UNCHECKED TRACE" if any(c == "c_few" for c, _ in covers) else
                    "VACUITY WITNESS" if rtl_ok and not rej and (rep.get("n_compared") or 0) > 0 else
                    "ORACLE WITNESS" if any(c.startswith("c_specviol") for c, _ in covers) else "NOT CONFIRMED")
        else:
            kind = ("NOT CONFIRMED" if not rtl_ok or not rej or not port["rejects"] or not rep.get("sequence_order_ok")
                    else "REJECTION, SPEC VIOLATION BY RTL" if o_def["spec"]
                    else "REJECTION, SILENT-DEFAULT ONLY" if o_def["silent_net"]
                    else "CONFIRMED FALSE ALARM")
    else:
        base = L.R.run(cfg, 0, 16, 3, 5, "master" if version == "master" else "eg", out=tmp)
        b = L.judge(base, version); b_lb = L.judge(base, version, LAT_OPEN=0)
        rec.update(baseline_spec=b["spec"], baseline_spec_lat_bound=b_lb["spec"])
        acc = (rep["verdict"] == "ACCEPT" and (rep.get("n_compared") or 0) >= 1 and rep.get("sequence_order_ok")
               and not port["rejects"])
        if "NODONE" in meta["defines"]:
            acc = rep["verdict"] == "ACCEPT" and rep.get("sequence_order_ok") and not port["rejects"]
        if ctl:
            kind = "CONTROL WITNESS"
        elif "NODONE" in meta["defines"]:
            # Not an escape (docs/AUDIT_E06.md Section 2.1, class E6 refuted): nothing is compared, and the
            # real sequence loops until a done read, so the test would end by timeout.
            kind = "ACCEPTED WITHOUT COMPARE (NOT AN ESCAPE)" if acc and o_def["spec"] else "NOT CONFIRMED"
        elif not acc or b["spec"] or b_lb["spec"]:
            kind = "NOT CONFIRMED"
        elif o_def["spec"]:
            kind = "CONFIRMED ESCAPE"
        elif o_lb["spec"]:
            kind = "ESCAPE UNDER LAT_OPEN=0 ONLY"
        else:
            kind = "NOT CONFIRMED"
    rec["kind"] = kind
    tmp.unlink(missing_ok=True)
    return rec, tr6


def main(d, version, out=None, rtl_variant=None, checker=None, quiet=False):
    res = []
    d = pathlib.Path(d)
    for meta, name, covers, s, has_eot in load(d):
        rec, tr6 = one(meta, name, covers, s, has_eot, version, rtl_variant, checker)
        f = d / "engine_0" / name.replace(".vcd", ".txt")
        L.PT.write(f, tr6)
        if out:
            pathlib.Path(out).mkdir(parents=True, exist_ok=True)
            rec["trace_file"] = f"{d.name}_{f.name}"
            shutil.copy(f, pathlib.Path(out, rec["trace_file"]))
        res.append(rec)
        if not quiet:
            print(f"{name} {rec['covers']}: {rec['kind']}")
            print("   cfg", {k: (hex(v) if v > 9 else v) for k, v in rec["cfg"].items()}, "| events", rec["events"])
            print(f"   port rejects={rec['python_port']['rejects']} cmp={rec['python_port']['n_compared']} | oracle spec={rec['oracle_default']['spec']}"
                  f" first={rec['oracle_default']['first']} silent={rec['oracle_default']['silent']} | LAT_OPEN=0 spec={rec['oracle_lat_bound']['spec']}")
            print(f"   real UVM: {rec['uvm_verdict']} items={rec['uvm_items']} compared={rec['uvm_n_compared']} order_ok={rec['sequence_order_ok']}"
                  f" race={rec['race_lines']} {rec.get('rtl_resimulation_identical', '')} {rec['uvm_reports'][:1]}")
            print("   " + L.PT.show(tr6).replace("\n", "\n   "))
    (d / "witnesses.json").write_text(json.dumps(res, indent=1))
    if out:
        pathlib.Path(out, d.name + "_witnesses.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    kw = {}
    for flag, key in (("--out", "out"), ("--rtl", "rtl_variant")):
        if flag in a:
            i = a.index(flag); kw[key] = a[i + 1]; del a[i:i + 2]
    if "--checker-dir" in a:
        i = a.index("--checker-dir"); sys.path.insert(0, a[i + 1]); del a[i:i + 2]
        import importlib; kw["checker"] = importlib.reload(L.C)
    main(a[0], a[1], **kw)

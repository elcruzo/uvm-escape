#!/usr/bin/env python3
"""Validate the witnesses of a pg_matrix run (experiment E09).

  validate_mx.py build/formal_matrix/NAME master|eg [--out DIR] [--checker-dir DIR]

For every witness trace (cut at its end-of-test line), independent of the product machine:
  1. Python checker port (checker_models/pattgen) on the witness with the witness's event lines.
  2. Python oracle model (spec_pattgen), real configuration, default parameters: REQ ids, first line.
  3. Twin judgement by the Python model: the configuration with the parameter selected by msel
     changed (LAT_OPEN = 0), early enable or masked intr_done as in pg_matrix.sv.
  4. Baseline: the unmodified RTL of the version in the witness's configuration is specification-clean.
  5. Real UVM classes (harness/replay_pattgen): verdict, n_compared, sequence_order_ok.
  6. Race flag: pda changes on a sampling-edge line.
Kinds:
  CONFIRMED ESCAPE  an e_ cover; 1 accepts; 2 reports a violation before the eot line; 4 clean;
                    5 ACCEPT with sequence_order_ok; not race-dependent; for a P cell 3 is clean.
  DETECTED          a v_ cover without e_ cover: 1 rejects and 5 REJECT (vacuity witness).
  CONTROL WITNESS   c_clean / c_clean_max: 5 ACCEPT with n_compared >= 1, 2 clean.
  NOT CONFIRMED     anything else (reasons listed).
Derived from harness/formal_pattgen/validate_pg.py (read, not edited).
"""
from __future__ import annotations
import glob, json, pathlib, re, shutil, sys, threading
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_pattgen"))
sys.path.insert(0, str(HERE))
import e06lib as L          # noqa: E402  shared helpers of E06 (read-only use)
import run_mx as RM         # noqa: E402
import batch as BATCH       # noqa: E402  (harness/replay_pattgen)
CFG_KEYS = L.PT.CFG_KEYS
MUT = {1: "PREDIV", 2: "POL", 3: "DATA", 4: "LEN", 5: "REPS", 6: "IPCL", 7: "IPDA", 8: "EARLY", 9: "DONE"}


def _rows(s):
    return [dict(enable=x["enable"], intr_done=x["intr_done"], pcl=x["pcl"], pda=x["pda"],
                 done_seen=x.get("done_seen", 0), eot=x.get("eot", 0), en_tl=x.get("en_tl", 0),
                 dis_tl=x.get("dis_tl", 0), cfg_upd=x.get("cfg_upd", 0), done_clr=x.get("done_clr", 0),
                 err_inj=0, rd0_seen=x.get("rd0_seen", 0)) for x in s]


def _port(version, cfg, rows, checker=None):
    C = checker or L.C
    chk = C.PattgenChecker(version, cfg, cfg_pre=True)
    for r in rows:
        chk.step(r)
    return dict(rejects=bool(chk.chk_err), n_compared=chk.n_compared, n_items=len(chk.items),
                oob=bool(chk.scn_oob or chk.cfg_oob))


def race_lines(cfg, pcl, pda):
    out = []
    for i in range(len(pcl)):
        pp = pcl[i - 1] if i else 0
        dp = pda[i - 1] if i else 0
        edge = (pp and not pcl[i]) if cfg["polarity"] else (not pp and pcl[i])
        if edge and pda[i] != dp:
            out.append(i)
    return out


def load(d):
    cov = RM.covers_by_trace(d)
    for vcd in sorted(glob.glob(f"{d}/engine_0/trace*.vcd")):
        s = [x for x in L.parse_vcd(vcd) if x.get("rst_n", 0) and "pcl" in x]
        e = next((i for i, x in enumerate(s) if x.get("eot")), None)
        if e is not None:
            s = s[:e + 1]
        yield pathlib.Path(vcd).name, cov.get(pathlib.Path(vcd).name, []), s, e is not None


def twin_judge(last, cfg, tr4, version):
    k = last.get("msel", 0)
    if k not in MUT:
        return None
    c2 = dict(cfg)
    for key in ("prediv", "len", "reps", "data", "polarity", "inact_pcl", "inact_pda"):
        c2[key] = last[key + "2"]
    d = last.get("early_d", 0)
    en2 = list(tr4.enable)
    if d:
        e = next((i for i, v in enumerate(en2) if v), None)
        if e is not None:
            for i in range(max(0, e - d), e):
                en2[i] = 1
    done2 = [0] * len(en2) if k == 9 else list(tr4.intr_done)
    # The twin of the machine: bounded latency and SETTLE = 0 (docs/AUDIT_E09_02.md Section 3.3, D2:
    # revision 1 and 2 of this validator called the Python twin with the default SETTLE = 2).
    r = L.S.judge(c2, en2, done2, tr4.pcl, tr4.pda, L.DOC[version], LAT_OPEN=0, SETTLE=0)
    changed = {key: (cfg[key], c2[key]) for key in c2 if c2[key] != cfg[key]}
    e2 = next((i for i, v in enumerate(en2) if v), len(en2))
    quiet = all(tr4.pcl[i] == c2["inact_pcl"] and tr4.pda[i] == c2["inact_pda"] for i in range(e2))
    return dict(parameter=MUT[k], changed=changed, early_d=d, spec=r.req_ids, first=r.first_viol, quiet=quiet,
                silent=[x for x in r.silent_ids if x not in ("S-06", "S-07")])


def level_ok(cn, tw):
    """The Python twin satisfies the level of every tier P cover of the witness: quiet before the
    enable for a PQ cover, silent layer clean (S-06, S-07 excepted) and quiet for a PD cover."""
    if tw is None or tw["spec"]:
        return False
    lv = {mm.group(2) for mm in (re.match(r"[ev]_(N[01]{3}_)?(PD|PQ|P)_", c) for c in cn) if mm}
    return not ("PQ" in lv and not tw["quiet"]) and not ("PD" in lv and (tw["silent"] or not tw["quiet"]))


def baseline_at_enable_line(base, cfg, en_w, version):
    """Oracle verdicts on the baseline RTL trace trimmed so that its enable lies on line en_w."""
    en_b = next((i for i, v in enumerate(base.enable) if v), None)
    if en_w is None or en_b is None or en_b < en_w:
        return None
    tr = L.PT.Trace(dict(cfg), [tuple(c[:4]) for c in base.cycles[en_b - en_w:]])
    a, b = L.judge(tr, version), L.judge(tr, version, LAT_OPEN=0)
    return dict(dropped_lines=en_b - en_w, spec=a["spec"], spec_lat_bound=b["spec"], first=a["first"])


def one(meta, name, covers, s, has_eot, version, checker=None):
    tmp = RM.B / f"val_{meta['name']}_{name}_{threading.get_ident()}.txt"
    last = s[-1]
    cfg = {k: last[k] for k in CFG_KEYS}
    rows = _rows(s)
    tr6 = L.PT.Trace(cfg, [(r["enable"], r["intr_done"], r["pcl"], r["pda"], r["done_seen"], r["eot"]) for r in rows])
    tr4 = L.base4(tr6)
    port = _port(version, cfg, rows, checker=checker)
    o_def = L.judge(tr4, version)
    o_lb = L.judge(tr4, version, LAT_OPEN=0)
    tw = twin_judge(last, cfg, tr4, version)
    cd0 = next((i for i, r in enumerate(rows) if r["done_clr"]), None)
    polls = [i for i, r in enumerate(rows) if r["rd0_seen"]]
    spec = L.replay_spec(tr6, version, cd0=cd0, poll=polls)
    if cd0 is None:
        spec["at"]["cd0"] = [len(rows) + 5]
    rep = BATCH.run_many([spec], version, jobs=1, items=True)[0]
    base = L.R.run(cfg, 0, 16, 3, 5, "master" if version == "master" else "eg", out=tmp)
    b = L.judge(base, version); b_lb = L.judge(base, version, LAT_OPEN=0)
    tmp.unlink(missing_ok=True)
    # Second baseline (results/e09/PREREG_ABLATIONS.md Section 7; docs/AUDIT_E09_02.md Section 3.3, D3):
    # the same RTL trace trimmed so that its enable lies on the witness's enable line.
    bt = baseline_at_enable_line(base, cfg, next((i for i, r in enumerate(rows) if r["enable"]), None), version)
    # Real oracle of the stage: LAT_OPEN = 0 in a LAT0 stage, otherwise the default.
    lat0 = "LAT0" in meta.get("defines", [])
    o_real = o_lb if lat0 else o_def
    cn = [c for c, _ in covers]
    eot_line = len(rows) - 1
    rec = dict(witness=name, covers=cn, cover_steps=dict(covers), cfg=cfg, lines=len(rows),
               en_at=next((i for i, r in enumerate(rows) if r["enable"]), None),
               events={k: [i for i, r in enumerate(rows) if r[k]] for k in
                       ("en_tl", "rd0_seen", "done_seen", "dis_tl", "done_clr", "eot")},
               python_port=port, oracle_default=o_def, oracle_lat_bound=o_lb, twin=tw,
               baseline_spec=b["spec"], baseline_spec_lat_bound=b_lb["spec"],
               uvm_verdict=rep["verdict"], uvm_n_items=rep.get("n_items"), uvm_n_compared=rep.get("n_compared"),
               uvm_items=rep.get("items"), uvm_reports=rep.get("reports", [])[:2],
               sequence_order_ok=rep.get("sequence_order_ok"), replay_warnings=rep.get("warnings"),
               race_lines=race_lines(cfg, tr4.pcl, tr4.pda))
    rec["race_dependent"] = bool(rec["race_lines"])
    why = []
    rec.update(baseline_trimmed=bt, real_oracle_lat_open=0 if lat0 else 1, oracle_real=o_real)
    viol = bool(o_real["spec"]) and o_real["first"] is not None and o_real["first"] < eot_line
    is_e = any(c.startswith("e_") for c in cn)
    is_v = any(c.startswith("v_") for c in cn)
    is_p = any(re.match(r"[ev]_(N[01]{3}_)?P", c) for c in cn)   # tier P cover, with or without a grid node
    if any(c in ("c_clean", "c_clean_max") for c in cn) and not is_e and not is_v:
        ok = rep["verdict"] == "ACCEPT" and (rep.get("n_compared") or 0) >= 1 and not o_def["spec"]
        kind = "CONTROL WITNESS" if ok else "NOT CONFIRMED"
    elif is_e:
        if not has_eot: why.append("no eot line")
        if port["rejects"]: why.append("python port rejects")
        if not viol: why.append("python oracle: no violation before the eot line")
        if b["spec"] or b_lb["spec"]: why.append("baseline RTL not clean")
        if bt is None or bt["spec"] or bt["spec_lat_bound"]: why.append("baseline RTL trimmed to the enable line not clean")
        if rep["verdict"] != "ACCEPT": why.append(f"real classes: {rep['verdict']}")
        if not rep.get("sequence_order_ok"): why.append("sequence order")
        if rec["race_dependent"]: why.append("race-dependent")
        if is_p and not level_ok(cn, tw): why.append("python twin not clean at the level of the cover")
        kind = "CONFIRMED ESCAPE" if not why else "NOT CONFIRMED"
    elif is_v:
        if not viol: why.append("python oracle: no violation before the eot line")
        if not port["rejects"]: why.append("python port accepts")
        if rep["verdict"] != "REJECT": why.append(f"real classes: {rep['verdict']}")
        if is_p and not level_ok(cn, tw): why.append("python twin not clean at the level of the cover")
        kind = "DETECTED" if not why else "NOT CONFIRMED"
    else:
        kind = "OTHER"
    rec["kind"] = kind; rec["why_not"] = why
    return rec, tr6


def main(d, version, out=None, checker=None, quiet=False):
    d = pathlib.Path(d)
    meta = json.loads(pathlib.Path(str(d) + ".json").read_text())
    res = []
    for name, covers, s, has_eot in load(d):
        rec, tr6 = one(meta, name, covers, s, has_eot, version, checker)
        f = d / "engine_0" / name.replace(".vcd", ".txt")
        L.PT.write(f, tr6)
        if out:
            pathlib.Path(out).mkdir(parents=True, exist_ok=True)
            rec["trace_file"] = f"{d.name}_{f.name}"
            shutil.copy(f, pathlib.Path(out, rec["trace_file"]))
        res.append(rec)
        if not quiet:
            print(f"{name} {rec['kind']} {rec['why_not']} covers={[c for c in rec['covers'] if c[0] != 'v' or not any(x[0]=='e' for x in rec['covers'])]}")
            print("   cfg", {k: (hex(v) if v > 9 else v) for k, v in rec["cfg"].items()}, "| events", rec["events"])
            print(f"   port rejects={rec['python_port']['rejects']} cmp={rec['python_port']['n_compared']} | oracle spec={rec['oracle_default']['spec']}"
                  f" first={rec['oracle_default']['first']} silent={rec['oracle_default']['silent']} | twin={rec['twin']}")
            print(f"   real UVM: {rec['uvm_verdict']} items={rec['uvm_items']} compared={rec['uvm_n_compared']} order_ok={rec['sequence_order_ok']}"
                  f" race={rec['race_lines']} {rec['uvm_reports'][:1]}")
            print("   " + L.PT.show(tr6).replace("\n", "\n   "))
    (d / "witnesses.json").write_text(json.dumps(res, indent=1))
    if out:
        pathlib.Path(out, d.name + "_witnesses.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    kw = {}
    if "--out" in a:
        i = a.index("--out"); kw["out"] = a[i + 1]; del a[i:i + 2]
    if "--checker-dir" in a:
        i = a.index("--checker-dir"); sys.path.insert(0, a[i + 1]); del a[i:i + 2]
        import importlib; kw["checker"] = importlib.reload(L.C)
    main(a[0], a[1], **kw)

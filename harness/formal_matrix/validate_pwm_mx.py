#!/usr/bin/env python3
"""Validate the witnesses of a pwm_matrix run (experiment E09, prototype).

  validate_pwm_mx.py build/formal_matrix/NAME [--out DIR]

Uses, unmodified and read-only: tools/vcd2trace.py and harness/formal/validate_escape_witness.py
(function analyse: Python oracle, Python checker port, baseline RTL, replay on the real UVM classes
with the witness's scoreboard-side write times).

Per witness:
  1. analyse() on the witness trace.
  2. Twin: the Python oracle on the configuration with the parameter selected by msel changed.
  3. Extension (design Section 5.3 item 3), for witnesses of an e_ cover: the last pulse cycle of the
     trace is repeated EXT_H * P_H times (the register and event columns keep their last value) and
     steps 1 and 2 are repeated on the extended trace.
Kinds:
  CONFIRMED ESCAPE   e_ cover; analyse() status CONFIRMED on the witness and on its extension; for a
                     P cell the twin is clean on both.
  ESCAPE AT HORIZON ONLY  e_ cover; confirmed on the witness; the extension is rejected or is not
                     twin-clean: the checker had not yet decided.  Not an escape.
  DETECTED           v_ cover without e_ cover: Python port rejects and the real classes REJECT.
  CONTROL WITNESS    c_clean: real classes ACCEPT with n_compared >= 1 and the oracle is clean.
  NOT CONFIRMED      anything else.
"""
from __future__ import annotations
import json, glob, pathlib, shutil, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "harness/formal"))
sys.path.insert(0, str(HERE))
import validate_escape_witness as VE   # noqa: E402  (read-only use)
import run_mx as RM                    # noqa: E402
V, T = VE.V, VE.T
MUT = {1: "RESN", 2: "PHASE", 3: "DUTY", 4: "INVERT"}
TWIN_KEYS = {"dc_resn": "dc_resn2", "phase_delay": "phase_delay2", "dc_a": "dc_a2", "invert": "invert2"}
P_H, EXT_H = 7, 3


def top_values(vcd, names=("msel", "dc_resn2", "phase_delay2", "dc_a2", "invert2", "dc_resn", "clk_div")):
    """Last value of the named top-level signals of a witness VCD (the twin configuration is constant)."""
    import re
    ids, vals, depth = {}, {}, 0
    for ln in pathlib.Path(vcd).read_text().splitlines():
        ln = ln.strip()
        if ln.startswith("$scope"): depth += 1
        elif ln.startswith("$upscope"): depth -= 1
        m = re.match(r"\$var\s+\S+\s+\d+\s+(\S+)\s+(\S+)", ln)
        if m and depth == 1 and m.group(2) in names:
            ids.setdefault(m.group(1), []).append(m.group(2))
        elif ln[:1] == "b" and " " in ln:
            val, k = ln[1:].split()
            for n in ids.get(k, ()): vals[n] = int(val.replace("x", "0").replace("z", "0"), 2)
        elif ln[:1] in "01" and ln[1:] in ids:
            for n in ids[ln[1:]]: vals[n] = int(ln[0])
    return vals


def series(vcd, names):
    """Per-sample values (one per solver step with rst_n = 1, same sampling as tools/vcd2trace.py:
    the values while clk = 1) of the named top-level one-bit signals."""
    import re
    ids, vals, depth, out, started = {}, {}, 0, [], False

    def flush():
        if vals.get("clk") == 1:
            out.append(dict(vals)); vals["clk"] = None
    body = False
    for ln in pathlib.Path(vcd).read_text().splitlines():
        ln = ln.strip()
        if not body:
            if ln.startswith("$scope"): depth += 1
            elif ln.startswith("$upscope"): depth -= 1
            m = re.match(r"\$var\s+\S+\s+\d+\s+(\S+)\s+(\S+)", ln)
            if m and depth == 1 and m.group(2) in tuple(names) + ("clk", "rst_n"):
                ids.setdefault(m.group(1), []).append(m.group(2))
            if "$enddefinitions" in ln: body = True
            continue
        if not ln: continue
        if ln[0] == "#":
            if started: flush()
            started = True
        elif ln[0] == "b" and " " in ln:               # smtbmc writes one-bit signals as "b1 <id>"
            val, k = ln[1:].split()
            for n in ids.get(k, ()): vals[n] = int(val.replace("x", "0").replace("z", "0"), 2)
        elif ln[0] in "01" and ln[1:] in ids:
            for n in ids[ln[1:]]: vals[n] = int(ln[0])
    flush()
    return [x for x in out if x.get("rst_n", 1)]


def horizon_index(vcd, n_samples):
    """Index (among the samples with rst_n = 1) of the horizon line of a witness, or None."""
    ser = series(vcd, ("opp_now", "opp", "clean_now_d"))
    if len(ser) == n_samples + 1 and ser[-1] == ser[-2]:
        ser.pop()                # smtbmc repeats the last step; tools/vcd2trace.py drops the repetition
    if len(ser) != n_samples:
        return None
    idx = [i for i, x in enumerate(ser) if x.get("opp_now")]
    if idx:
        return idx[-1]
    # c_clean has no named combinational event: its registered flag clean_now_d holds one step later
    idx = [i for i, x in enumerate(ser) if x.get("clean_now_d")]
    if idx and idx[-1] == len(ser) - 2:
        return idx[-1] - 1
    idx = [i for i, x in enumerate(ser) if x.get("opp")]
    return idx[-1] - 1 if idx and idx[-1] == len(ser) - 2 else None


def twin(tr, last):
    k = last.get("msel", 0)
    if k not in MUT:
        return None
    t2 = tr.copy()
    for a, b in TWIN_KEYS.items():
        t2.cfg[a] = last[b]
    perm, first, det = VE.judge_all(t2, "master")
    return dict(parameter=MUT[k], changed={a: (tr.cfg[a], t2.cfg[a]) for a in TWIN_KEYS if tr.cfg[a] != t2.cfg[a]},
                spec=perm, first=first, silent=det["doc"]["silent"])


def extend(tr, last):
    resn = max(last["dc_resn"], last.get("dc_resn2", last["dc_resn"]))
    pc = (1 << (resn + 1)) * (last["clk_div"] + 1)
    cy = list(tr.cycles)
    tail = cy[-pc:]
    hold = cy[-1]
    ext = [(hold[0], 0, c[2], hold[3], hold[4], hold[5]) for c in tail] * (EXT_H * P_H)
    return T.Trace(dict(tr.cfg), cy + ext)


def main(d, out=None, quiet=False):
    d = pathlib.Path(d)
    cov = RM.covers_by_trace(d)
    res = []
    for vcd in sorted(glob.glob(f"{d}/engine_0/trace*.vcd")):
        name = pathlib.Path(vcd).name
        tr, s = V.convert(vcd)
        consts = top_values(vcd)
        # The witness ends on the horizon line: the sample on which opp_now holds (covers of the tier
        # cells and c_cmp0) or clean_now holds (c_clean).  The cut is taken at that EVENT in the VCD,
        # not by position (docs/AUDIT_E09_02.md Section 8.1 item 2).  For the covers of pwm_matrix.sv,
        # which are registered once and clocked, the event is the third sample from the end (verified on
        # the 21 witnesses of the revision 3 stage); a witness without the event is refused.
        h = horizon_index(vcd, len(s))
        if h is None:
            raise SystemExit(f"{name}: no horizon event (opp_now, or the registered clean flag) in the witness")
        tr = T.Trace(dict(tr.cfg), list(tr.cycles)[:h + 1])
        last = dict(s[h]); last.update(consts)
        cn = [c for c, _ in cov.get(name, [])]
        f = d / "engine_0" / name.replace(".vcd", ".txt")
        T.write(f, tr)
        a = VE.analyse(tr, "master", f, replay=True, alt=False)
        tw = twin(tr, last)
        rec = dict(witness=name, covers=cn, cover_steps=dict(cov.get(name, [])), cfg=dict(tr.cfg), lines=len(tr.cycles),
                   msel=last.get("msel", 0), status=a["status"], oracle_spec=a["oracle_spec"], first_viol=a["first_viol"],
                   oracle_silent=a["oracle_silent"], port_rejects=a["py_checker_rejects"], port_compared=a["py_compared"],
                   cfg_at=a["cfg_at"], pwm_en_at=a["pwm_en_at"], baseline_clean=a["rtl_baseline_clean"],
                   uvm=a.get("replay"), tags=a["tags"], twin=tw)
        is_e = any(c.startswith("e_") for c in cn)
        is_v = any(c.startswith("v_") for c in cn)
        is_p = any(c[2:].startswith("P") for c in cn if c[:2] in ("e_", "v_"))
        why = []
        if is_e:
            if a["status"] != "CONFIRMED": why.append(a["status"])
            if is_p and (tw is None or tw["spec"]): why.append("python twin not clean")
            kind = "CONFIRMED ESCAPE" if not why else "NOT CONFIRMED"
            if not why:
                tx = extend(tr, last)
                fx = d / "engine_0" / name.replace(".vcd", "_ext.txt")
                T.write(fx, tx)
                ax = VE.analyse(tx, "master", fx, replay=True, alt=False)
                twx = twin(tx, last)
                rec["extension"] = dict(lines=len(tx.cycles), status=ax["status"], uvm=ax.get("replay"),
                                        oracle_spec=ax["oracle_spec"], twin_spec=(twx or {}).get("spec"))
                if ax["status"] != "CONFIRMED" or (is_p and twx["spec"]):
                    kind = "ESCAPE AT HORIZON ONLY"
                    why.append("extension: " + ax["status"] + ("; twin not clean" if is_p and twx["spec"] else ""))
        elif is_v:
            if not a["oracle_spec"]: why.append("python oracle: no violation")
            if not a["py_checker_rejects"]: why.append("python port accepts")
            if (a.get("replay") or {}).get("verdict") != "REJECT": why.append("real classes: %s" % (a.get("replay") or {}).get("verdict"))
            if is_p and (tw is None or tw["spec"]): why.append("python twin not clean")
            kind = "DETECTED" if not why else "NOT CONFIRMED"
        elif "c_clean" in cn:
            r = a.get("replay") or {}
            kind = "CONTROL WITNESS" if (r.get("verdict") == "ACCEPT" and (r.get("n_compared") or 0) >= 1
                                         and not a["oracle_spec"]) else "NOT CONFIRMED"
        else:
            kind = "OTHER"
        rec["kind"] = kind; rec["why_not"] = why
        if out:
            pathlib.Path(out).mkdir(parents=True, exist_ok=True)
            rec["trace_file"] = f"{d.name}_{f.name}"
            shutil.copy(f, pathlib.Path(out, rec["trace_file"]))
        res.append(rec)
        if not quiet:
            print(f"{name} {kind} {why} covers={[c for c in cn if c[0] != 'v' or not is_e]}")
            print("   cfg", {k: (hex(v) if v > 9 else v) for k, v in tr.cfg.items()}, "twin", tw)
            print(f"   oracle={a['oracle_spec']}@{a['first_viol']} port_rej={a['py_checker_rejects']} uvm={a.get('replay')}")
            print("   " + T.show(tr).replace("\n", "\n   "))
    (d / "witnesses.json").write_text(json.dumps(res, indent=1, default=str))
    if out:
        pathlib.Path(out, d.name + "_witnesses.json").write_text(json.dumps(res, indent=1, default=str))
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    kw = {}
    if "--out" in a:
        i = a.index("--out"); kw["out"] = a[i + 1]; del a[i:i + 2]
    main(a[0], **kw)

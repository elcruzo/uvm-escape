#!/usr/bin/env python3
"""Validate witnesses of the real-RTL-in-the-loop query (harness/formal/conf_rtl.sv).

  validate_rtl_witness.py <build/formal/NAME> <master|eg> [--out DIR] [--checker-dir DIR]

Only traces of the covers c_reject / c_reject_clean are rejection witnesses.  Traces of the
vacuity covers c_vac_* (E04) are replayed as well and recorded as VACUITY WITNESS with the number
of items the real scoreboard compared; a c_few trace is recorded as UNCHECKED TRACE.
--out DIR copies the witness traces and the JSON record to DIR (results/e04).
--checker-dir DIR takes the Python checker port from DIR (planted-defect control only).
--force-writes: the scoreboard sees every register write (replay.py --force-writes, Python port
csr_update_skip=False); for product-machine runs with the define CSR_SKIP0.
The replay runs in its default mode otherwise: bench start-up (the scoreboard's reset branch does
not execute) and the csr_update skip rule (harness/replay/replay.py, revision of 2026-11-23 21:57).

For each witness VCD, four independent checks:
  1. RTL re-simulation: the solver's configuration and write times are re-run through the original
     SystemVerilog RTL under Verilator; the pin and start_cntr columns must equal the witness.
  2. Python checker port: must reject (as the SV port did in the solver).
  3. Oracle: specification violations and silent-default deviations on the trace.
  4. Real UVM classes (harness/replay): verdict on the same trace with the same write times.
Classification of a rejection witness (E04):
  CONFIRMED FALSE ALARM            1 holds, 3 reports nothing in either layer, 4 rejects.
  REJECTION, SILENT-DEFAULT ONLY   1 holds, 4 rejects, 3 reports a silent-default deviation only.
  REJECTION, SPEC VIOLATION BY RTL 1 holds, 4 rejects, 3 reports a specification violation.
  NOT CONFIRMED                    1 fails or 4 accepts (port, encoding or replay disagreement).
"""
import glob, json, pathlib, re, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "checker_models"), str(ROOT / "rtl_harness")]
import trace as T, vcd2trace as V, pwm_spec_model as S, pwm_checker_model as C, run_rtl as R  # noqa: E402


def covers_by_trace(d):
    """trace file name -> cover names, from the smtbmc log (a trace follows the covers it reaches)."""
    m, pend = {}, []
    log = pathlib.Path(d, "engine_0", "logfile.txt")
    for line in (log.read_text().splitlines() if log.exists() else []):
        r = re.search(r"Reached cover statement in step (\d+) at .*: (\S+)", line)
        if r:
            pend.append(r.group(2))
        r = re.search(r"Writing trace to VCD file: engine_0/(trace\d*\.vcd)", line)
        if r:
            m[r.group(1)] = pend; pend = []
    return m


def main(d, version, out=None, force_writes=False):
    res = []
    cov = covers_by_trace(d)
    for vcd in sorted(glob.glob(f"{d}/engine_0/trace*.vcd")):
        names = cov.get(pathlib.Path(vcd).name, ["c_reject"])
        is_rej = any(n.startswith("c_reject") for n in names)
        s = [x for x in V.parse(vcd) if x.get("rst_n", 1) and "pwm" in x]
        L = s[-1]
        cfg = {k: L.get(k, T.CFG_DEFAULT[k]) for k in T.CFG_KEYS}; cfg["en"] = 1
        ca, ea, sc, se = L["cntr_at"], L["en_wr_at"], L["skew_c"], L["skew_e"]
        tr = T.Trace(cfg, [(x["cntr_en"], x["start_cntr"], x["pwm"], x.get("en_q", 0), x.get("en_tl", 0), x.get("cntr_en_tl", 0)) for x in s])
        f = vcd.replace(".vcd", ".txt"); T.write(f, tr)
        ref = R.run(cfg, len(tr.cycles), ca, version, out=f + ".rtl", en_wr_at=ea)   # private file: validators may run concurrently
        rtl_ok = [c[:4] for c in tr.cycles] == [tuple(c[:4]) for c in ref.cycles]
        reqs, silent, _, _ = S.judge_trace(tr)
        py_rej, py_items, _ = C.run(version, tr, csr_update_skip=not force_writes); py_rej = bool(py_rej)
        r = subprocess.run([sys.executable, str(ROOT / "harness/replay/replay.py"), f, "--version", version,
                            "--pwm-en-at", str(ea - se), "--cfg-at", str(ca - sc)] + (["--force-writes"] if force_writes else []),
                           capture_output=True, text=True)
        j = json.loads(r.stdout[r.stdout.index("{"):])
        if is_rej:
            kind = ("NOT CONFIRMED" if not rtl_ok or j["verdict"] != "REJECT"
                    else "REJECTION, SPEC VIOLATION BY RTL" if reqs
                    else "REJECTION, SILENT-DEFAULT ONLY" if silent
                    else "CONFIRMED FALSE ALARM")
        elif "c_few" in names:
            kind = "UNCHECKED TRACE" if rtl_ok and j["verdict"] != "REJECT" else "NOT CONFIRMED"
        else:
            kind = "VACUITY WITNESS" if rtl_ok and j["verdict"] != "REJECT" and (j.get("n_compared") or 0) > 0 else "NOT CONFIRMED"
        fatal = next((i for i in py_items if i["action"] == "FATAL"), None)
        rec = dict(witness=pathlib.Path(vcd).name, covers=names, kind=kind, cfg=cfg, cntr_at=ca, en_wr_at=ea, skew_cfg=sc, skew_en=se,
                   cycles=len(tr.cycles), rtl_resimulation_identical=rtl_ok, python_port_rejects=py_rej,
                   python_port_fatal=(dict(cycle=fatal["cycle"], observed={k: fatal[k] for k in ("period", "active_cnt", "inactive_cnt", "phase")},
                                           expected={k: fatal["exp"][k] for k in ("period", "active_cnt", "inactive_cnt", "phase")}) if fatal else None),
                   oracle_spec=reqs, oracle_silent=silent, uvm_verdict=j["verdict"], uvm_items=j.get("n_items"), uvm_compared=j.get("n_compared"),
                   uvm_reports=j.get("reports", [])[:1], replay_mode=j.get("mode"), replay_skipped_writes=j.get("skipped_writes"))
        res.append(rec)
        print(f"{rec['witness']} {names}: {kind}")
        print("   cfg", {k: (hex(v) if v > 9 else v) for k, v in cfg.items() if k != "en"},
              f"| CNTR_EN at {ca}, PWM_EN at {ea}, scoreboard leads by {sc}/{se}")
        print(f"   RTL re-simulation identical: {rtl_ok} | python port rejects: {py_rej} {rec['python_port_fatal'] or ''} | oracle spec={reqs} silent={silent}")
        print(f"   real UVM: {j['verdict']} items={j.get('n_items')} compared={j.get('n_compared')} {j.get('reports', [])[:1]}")
        if is_rej:
            print("   " + T.show(tr).replace("\n", "\n   "))
        if out:
            pathlib.Path(out).mkdir(parents=True, exist_ok=True)
            rec["trace_file"] = f"{pathlib.Path(d).name}_{pathlib.Path(f).name}"
            shutil.copy(f, pathlib.Path(out, rec["trace_file"]))
    pathlib.Path(d, "witnesses.json").write_text(json.dumps(res, indent=1))
    if out:
        pathlib.Path(out, pathlib.Path(d).name + "_witnesses.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--checker-dir" in a:
        i = a.index("--checker-dir"); sys.path.insert(0, a[i + 1]); del a[i:i + 2]
        import importlib; C = importlib.reload(C)
    fw = "--force-writes" in a
    if fw:
        a.remove("--force-writes")
    o = None
    if "--out" in a:
        i = a.index("--out"); o = a[i + 1]; del a[i:i + 2]
    main(a[0], a[1], o, fw)

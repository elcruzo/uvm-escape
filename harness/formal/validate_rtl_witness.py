#!/usr/bin/env python3
"""Validate witnesses of the real-RTL-in-the-loop query (harness/formal/conf_rtl.sv).

  validate_rtl_witness.py <build/formal/NAME> <master|eg>

For each witness VCD, four independent checks:
  1. RTL re-simulation: the solver's configuration and write times are re-run through the original
     SystemVerilog RTL under Verilator; the pin and start_cntr columns must equal the witness.
  2. Python checker port: must reject (as the SV port did in the solver).
  3. Oracle: specification violations and silent-default deviations on the trace.
  4. Real UVM classes (harness/replay): verdict on the same trace with the same write times.
A witness is a CONFIRMED FALSE ALARM when 1 holds, 3 reports nothing, and 4 rejects.
"""
import glob, json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "checker_models"), str(ROOT / "rtl_harness")]
import trace as T, vcd2trace as V, pwm_spec_model as S, pwm_checker_model as C, run_rtl as R  # noqa: E402


def main(d, version):
    out = []
    for vcd in sorted(glob.glob(f"{d}/engine_0/trace*.vcd")):
        s = [x for x in V.parse(vcd) if x.get("rst_n", 1) and "pwm" in x]
        L = s[-1]
        cfg = {k: L.get(k, T.CFG_DEFAULT[k]) for k in T.CFG_KEYS}; cfg["en"] = 1
        ca, ea, sc, se = L["cntr_at"], L["en_wr_at"], L["skew_c"], L["skew_e"]
        tr = T.Trace(cfg, [(x["cntr_en"], x["start_cntr"], x["pwm"], x.get("en_q", 0), x.get("en_tl", 0), x.get("cntr_en_tl", 0)) for x in s])
        f = vcd.replace(".vcd", ".txt"); T.write(f, tr)
        ref = R.run(cfg, len(tr.cycles), ca, version, en_wr_at=ea)
        rtl_ok = [c[:4] for c in tr.cycles] == [tuple(c[:4]) for c in ref.cycles]
        reqs, silent, _, _ = S.judge_trace(tr)
        py_rej = bool(C.run(version, tr)[0])
        r = subprocess.run([sys.executable, str(ROOT / "harness/replay/replay.py"), f, "--version", version,
                            "--pwm-en-at", str(ea - se), "--cfg-at", str(ca - sc)], capture_output=True, text=True)
        j = json.loads(r.stdout[r.stdout.index("{"):])
        kind = ("CONFIRMED FALSE ALARM" if rtl_ok and not reqs and not silent and j["verdict"] == "REJECT"
                else "REJECTION WITH ORACLE FINDING" if rtl_ok and j["verdict"] == "REJECT" else "NOT CONFIRMED")
        rec = dict(witness=pathlib.Path(vcd).name, kind=kind, cfg=cfg, cntr_at=ca, en_wr_at=ea, skew_cfg=sc, skew_en=se,
                   cycles=len(tr.cycles), rtl_resimulation_identical=rtl_ok, python_port_rejects=py_rej, oracle_spec=reqs,
                   oracle_silent=silent, uvm_verdict=j["verdict"], uvm_items=j.get("n_items"), uvm_compared=j.get("n_compared"),
                   uvm_reports=j.get("reports", [])[:1])
        out.append(rec)
        print(f"{rec['witness']}: {kind}")
        print("   cfg", {k: (hex(v) if v > 9 else v) for k, v in cfg.items() if k in ("clk_div", "dc_resn", "invert", "phase_delay", "dc_a", "blink_en")},
              f"| CNTR_EN at {ca}, PWM_EN at {ea}, scoreboard leads by {sc}/{se}")
        print(f"   RTL re-simulation identical: {rtl_ok} | python port rejects: {py_rej} | oracle spec={reqs} silent={silent}")
        print(f"   real UVM: {j['verdict']} items={j.get('n_items')} compared={j.get('n_compared')} {j.get('reports', [])[:1]}")
        print("   " + T.show(tr).replace("\n", "\n   "))
    pathlib.Path(d, "witnesses.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

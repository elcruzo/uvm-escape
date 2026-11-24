#!/usr/bin/env python3
"""Simulation of the generated SystemVerilog model (build/extract_sv/pg_derived_<v>.sv) with
Verilator, for test T2.

  build(version) -> path of the simulator binary (build/extract_sv/sim_<version>/pgd_tb)
  run_many(version, jobs) -> one result dict per job of tools/extract/stimulus.py

The testbench (TB below, hand-written) instantiates the model twice, with the two priority
orders of the micro-step scheduler (REV = 0, 1), drives one trace line per clock cycle and
prints the registered observation outputs after every cycle.  Line -1 (the actions before the
first line) is driven while rst_n = 0; the end of test is one further cycle with the pins held
and eot = 1, as replay_tb.sv's "@(posedge clk); #1; end_of_replay()".

Mapping of a replay plan to the model's inputs: replay.plan gives (line, action); bit k of
`act` on a line is the k-th action of replay.ORDER[version].  Not expressible, flagged
"repeated": the same action twice on one line.
Flags of a run: the model's flags (unmod, ovf, sched, slot; "bound" replaces unmod when len or
reps exceed the model's input bounds), "order_dep" (the two instances
differ), "multi_item" (more than one item in one cycle: only the first is reported with its
bits), "repeated".  A flagged run is outside the model's contract.
Line stamps as replay_tb.sv prints them: an event of phase A or B of line i has stamp i - 1,
an event of a later phase has stamp i; every event of the end-of-test cycle has the stamp of
the last line.
"""
import pathlib, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "harness/replay_pattgen"))
import replay  # noqa: E402

TB = r'''
`timescale 1ns/1ps
module pgd_tb;
  reg clk = 0, rst_n = 0;
  reg [31:0] prediv; reg [5:0] len; reg [9:0] reps; reg [63:0] data;
  reg polarity, inact_pcl, inact_pda, chk_prediv, pcl, pda, eot;
  reg [NACT-1:0] act;
  wire [1:0] e0, e1; wire [7:0] ni0, nc0, ng0, ni1, nc1, ng1; wire [1:0] cy0, cy1; wire ie0, ie1;
  wire [LW-1:0] il0, il1; wire [BW-1:0] ib0, ib1; wire [3:0] f0, f1;
  `MODEL #(.REV(0)) m0 (.clk, .rst_n, .prediv, .len, .reps, .data, .polarity, .inact_pcl, .inact_pda, .chk_prediv, .pcl, .pda,
     .act, .eot, .chk_err(e0[0]), .err_early(e0[1]), .n_items(ni0), .n_compared(nc0), .n_ignored(ng0), .cyc_items(cy0),
     .item_early(ie0), .item_len(il0), .item_bits(ib0), .flag_unmod(f0[0]), .flag_ovf(f0[1]), .flag_sched(f0[2]), .flag_slot(f0[3]),
     .chk_err_c(), .n_compared_c(), .n_ignored_c(), .cyc_items_c(), .flag_c());
  `MODEL #(.REV(1)) m1 (.clk, .rst_n, .prediv, .len, .reps, .data, .polarity, .inact_pcl, .inact_pda, .chk_prediv, .pcl, .pda,
     .act, .eot, .chk_err(e1[0]), .err_early(e1[1]), .n_items(ni1), .n_compared(nc1), .n_ignored(ng1), .cyc_items(cy1),
     .item_early(ie1), .item_len(il1), .item_bits(ib1), .flag_unmod(f1[0]), .flag_ovf(f1[1]), .flag_sched(f1[2]), .flag_slot(f1[3]),
     .chk_err_c(), .n_compared_c(), .n_ignored_c(), .cyc_items_c(), .flag_c());
  integer fd, r, id, n, i, a, b, c, d, pol, ip, ia, chk;
  reg odep;
  string path;
  task step;
    begin
      #5 clk = 1; #1;
      if ({e0, ni0, nc0, ng0, cy0, ie0, il0, ib0, f0} !== {e1, ni1, nc1, ng1, cy1, ie1, il1, ib1, f1}) odep = 1;
      $display("C %0d %0d %b %b %0d %0d %0d %0d %b %0d %h %b %b", id, i, e0[0], e0[1], ni0, nc0, ng0, cy0, ie0, il0, ib0, f0, odep);
      #4 clk = 0;
    end
  endtask
  initial begin
    if (!$value$plusargs("stim=%s", path)) $finish;
    fd = $fopen(path, "r");
    while ($fscanf(fd, "R %d %d %d %d %h %d %d %d %d %d\n", id, prediv, len, reps, data, pol, ip, ia, chk, n) == 10) begin
      polarity = pol[0]; inact_pcl = ip[0]; inact_pda = ia[0]; chk_prediv = chk[0]; odep = 0;
      for (i = -1; i < n; i = i + 1) begin
        r = $fscanf(fd, "%d %d %h %d\n", a, b, c, d);
        pcl = a[0]; pda = b[0]; act = c[NACT-1:0]; eot = d[0];
        rst_n = (i >= 0);
        step;
      end
      rst_n = 0;
    end
    $finish;
  end
endmodule
'''


def build(version, force=False, model="derived", k=None):
    """model: "derived" (micro-step model of lower.py) or "phase" (lower_phase.py).
    k: micro-steps per phase A..F for the micro-step model (default: the generated values)."""
    version, vbase = version.replace("@", "_"), version.split("@")[0]
    sv = ROOT / f"build/extract_sv/pg_{model}_{version}.sv"
    mdir = ROOT / f"build/extract_sv/sim_{version}" if (model == "derived" and not k) else \
        ROOT / f"build/extract_sv/sim_{version}_{model}{'_k' + '_'.join(map(str, k)) if k else ''}"
    exe = mdir / "pgd_tb"
    if exe.exists() and exe.stat().st_mtime > sv.stat().st_mtime and not force:
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    nact = len(replay.ORDER[vbase])
    import json
    st = json.load(open(ROOT / f"results/extraction/lower_{version}.json"))
    bw = 16
    tb = mdir / "pgd_tb.sv"
    tb.write_text(TB.replace("NACT", str(nact)).replace("LW", str(bw.bit_length())).replace("BW", str(bw))
                  .replace("#(.REV(0))", "#(.REV(0)" + "".join(f", .K{ph}({v})" for ph, v in zip("ABCDEF", k or [])) + ")")
                  .replace("#(.REV(1))", "#(.REV(1)" + "".join(f", .K{ph}({v})" for ph, v in zip("ABCDEF", k or [])) + ")")
                  .replace("`MODEL", f"pg_{model}_{version}"))
    cmd = ["verilator", "--binary", "--timing", "-j", "1", "-fno-inline", "-fno-gate", "-fno-dfg", "-Wno-fatal", "-Wno-lint", "-Wno-style", "-Wno-WIDTH", "-Wno-UNOPTFLAT",
           "-Wno-ALWNEVER", "--top-module", "pgd_tb", "-Mdir", str(mdir), "-o", "pgd_tb", "-CFLAGS", "-O1", str(tb), str(sv)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        raise SystemExit(f"verilator build of the generated model failed: see {mdir / 'build.log'}")
    return exe


BOUND = (3, 3)      # max len, max reps of the generated model (results/extraction/lower_<v>.json)


def stimulus_text(version, jobs):
    """Stimulus file and, per run, the number of lines and the pre-flags."""
    version = version.split("@")[0]
    order = replay.ORDER[version]
    out, meta = [], []
    for rid, (_cls, _grp, t, kw, chkp) in enumerate(jobs):
        actions, n, _s = replay.plan(t, version, **kw)
        by = {}
        rep = False
        for line, name in actions:
            m = by.setdefault(line, 0)
            if m >> order.index(name) & 1:
                rep = True
            by[line] = m | (1 << order.index(name))
        c = t.cfg
        out.append(f"R {rid} {c['prediv']} {c['len']} {c['reps']} {c['data']:x} {c['polarity']} {c['inact_pcl']} {c['inact_pda']} "
                   f"{int(chkp)} {n + 1}")
        out.append(f"0 0 {by.get(-1, 0):x} 0")
        for i in range(n):
            cy = t.cycles[i]
            out.append(f"{cy[replay.T.PCL]} {cy[replay.T.PDA]} {by.get(i, 0):x} 0")
        last = t.cycles[n - 1] if n else (0, 0, 0, 0)
        out.append(f"{last[replay.T.PCL]} {last[replay.T.PDA]} 0 1")
        meta.append(dict(n=n, repeated=rep, bound=c["len"] > BOUND[0] or c["reps"] > BOUND[1]))
    return "\n".join(out) + "\n", meta


def run_many(version, jobs, model="derived", k=None):
    exe = build(version, model=model, k=k)
    text, meta = stimulus_text(version, jobs)
    with tempfile.NamedTemporaryFile("w", suffix=".stim", delete=False, dir=exe.parent) as f:
        f.write(text)
    r = subprocess.run([str(exe), f"+stim={f.name}"], capture_output=True, text=True)
    pathlib.Path(f.name).unlink()
    res = [dict(verdict="ACCEPT", n_items=0, n_compared=0, n_ignored=0, first_err=None, items=[], flags=[]) for _ in jobs]
    seen_items = [0] * len(jobs)
    for line in r.stdout.splitlines():
        if not line.startswith("C "):
            continue
        _c, rid, i, err, early, ni, nc, ng, cyc, iearly, ilen, ibits, fl, odep = line.split()
        rid, i, n = int(rid), int(i), meta[int(rid)]["n"]
        d = res[rid]
        stamp = lambda e: max(-1, min(n - 1, i - (1 if e == "1" else 0)))     # noqa: E731
        if err == "1" and d["verdict"] == "ACCEPT":
            d["verdict"], d["first_err"] = "REJECT", stamp(early)
        d["n_items"], d["n_compared"], d["n_ignored"] = int(ni), int(nc), int(ng)
        if int(cyc) >= 1:
            ln, bits = int(ilen), int(ibits, 16)
            d["items"].append((stamp(iearly), ln, "".join(str(bits >> k & 1) for k in range(ln))[:64]))
            if int(cyc) > 1:
                d["flags"].append("multi_item")
        for k, name in enumerate(("unmod", "ovf", "sched", "slot")):
            if fl[3 - k] == "1" and name not in d["flags"]:
                d["flags"].append(name)
        if odep == "1" and "order_dep" not in d["flags"]:
            d["flags"].append("order_dep")
    for d, m in zip(res, meta):
        if m["repeated"]:
            d["flags"].append("repeated")
        if m["bound"]:       # the model reports the input bound through flag_unmod; name the cause here
            assert "unmod" in d["flags"], "len or reps beyond the bound without a flag of the model"
            d["flags"] = ["bound" if f == "unmod" else f for f in d["flags"]]
    if not r.stdout.strip():
        raise SystemExit("the simulation of the generated model printed nothing:\n" + r.stderr[-2000:])
    return res

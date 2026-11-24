#!/usr/bin/env python3
"""Cross-check pwm_checker_model.py (Python port) against pwm_checker_{master,eg}.sv (SV port).

  python3 checker_models/xcheck/xcheck.py [--n N] [--seed S] [--rtl R] [--regen-tb]

Checks performed on every trace:
  (a) SV vs Python for both versions and four SV parameter sets
      P0=(SMALL_ARITH 1, DEBUG_DC 1, CSR_UPDATE_SKIP 1) P1=(0,1,0) P2=(1,0,0) P3=(0,0,1)
      (SMALL_ARITH=1 sets are skipped when clk_div > 3, i.e. cfg_oob; DEBUG_DC=0 sets are
       compared with the Python duty_cycle fields zeroed).
  (b) v1 equivalence: every v1 (3-column) trace is mapped to v2 inputs with
      pwm_checker_model.v1_tl_columns() for each (version, ACTIVE_FROM_RESET); the new SV and new
      Python ports must reproduce the frozen v1 ports (xcheck/v1ref/) exactly (master compared
      with CSR_UPDATE_SKIP=0, since the v1 master port did not model the skip -- audit D1).

Stimulus classes (each run through BOTH versions in both ports):
  ideal  : closed-loop waveform built from the Python scoreboard's own expectation (a clone of
           the checker is asked for the next expected item before each pulse cycle)
  mutant : ideal waveform with random bit flips / dropped or stretched pulses / extra start_cntr
  random : random-run-length pwm, random start_cntr pulse(s)
  rtl    : real OpenTitan pwm_core traces (rtl_harness/run_rtl.py, master and eg RTL)
Compared per trace: final chk_err, first chk_err cycle, n_compared, n_ignored, and the full item
stream (cycle, period, active, inactive, phase, duty_cycle, expectation fields, checked flag).
The earlgrey duty_cycle field (real arithmetic, debug-only) is tallied separately.
"""
import argparse
import copy
import pathlib
import random
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "rtl_harness"))
import pwm_checker_model as PM  # noqa: E402
sys.path.insert(0, str(HERE / "v1ref"))
import pwm_checker_model_v1 as V1  # noqa: E402

KEYS = ["clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en", "dc_a",
        "dc_b", "blink_x", "blink_y"]


def rand_cfg(rng):
    c = {}
    c["clk_div"] = rng.randint(0, 3) if rng.random() < 0.85 else rng.randint(4, 7)
    c["dc_resn"] = rng.choice([0, 1, 2, 3, 3, 2, 1, 0, 15]) if rng.random() < 0.05 else rng.randint(0, 3)
    c["en"] = 1 if rng.random() < 0.85 else 0
    c["invert"] = rng.randint(0, 1)
    c["phase_delay"] = rng.choice([0, rng.randint(0, 0xFFFF)])
    mode = rng.random()
    c["blink_en"] = 1 if mode < 0.6 else 0
    c["htbt_en"] = 1 if (c["blink_en"] and rng.random() < 0.5) else (1 if rng.random() < 0.05 else 0)
    def dc():
        return rng.choice([0, 0xFFFF, 0x7FFF, 0x8000, rng.randint(0, 0xFFFF), rng.randint(0, 0xFFFF)])
    c["dc_a"], c["dc_b"] = dc(), dc()
    if rng.random() < 0.12:
        c["dc_a"] = c["dc_b"] = 0x7FFF
    c["blink_x"] = rng.choice([0, 1, 2, 3, 4, 5, 6, rng.randint(0, 20)])
    c["blink_y"] = rng.choice([0, 1, 2, 3, 4, 5, 6, rng.randint(0, 0x3000)])
    if c["htbt_en"] and rng.random() < 0.7:
        c["blink_y"] = rng.choice([0x0FFF, 0x1FFF, 0x3FFF, 0x7FFF, 0xFFFF, rng.randint(0, 0xFFFF)])
    return c


def ideal_trace(version, cfg, rng, n, v2=False):
    """Closed loop: before each pulse cycle ask a clone of the scoreboard for its expectation.
    v1: 3 columns.  v2: 6 columns, PWM_EN written at a free time, TL columns skewed early."""
    c0 = rng.randint(1, 12)
    e0 = rng.randint(1, 40) if v2 else 0
    sk_c, sk_e = rng.randint(0, 8), rng.randint(0, 8)
    def row(k, st, p):
        ce = 1 if k >= c0 else 0
        if not v2:
            return (ce, st, p)
        en = 1 if (cfg["en"] and k >= e0) else 0
        entl = 1 if (cfg["en"] and k >= e0 - sk_e) else 0
        cetl = 1 if k >= c0 - sk_c else 0
        return (ce, st, p, en, entl, cetl)
    ck = (PM.MasterChecker if version == "master" else PM.EarlgreyChecker)(cfg)
    def feed(rows):
        for r in (rows if v2 else PM.v1_tl_columns(cfg, rows, version, True)):
            ck.step(dict(zip(("cntr_en", "start_cntr", "pwm", "en", "en_tl", "cntr_en_tl"), r)))
    r, cd = cfg["dc_resn"], cfg["clk_div"]
    P = (2 ** (r + 1)) * (cd + 1)
    pdm = cfg["phase_delay"] & (~((1 << (15 - r)) - 1) & 0xFFFF)
    off = 1 + (pdm >> (15 - r)) * (cd + 1) + rng.choice([0, 0, 0, 1])
    inact_lvl = cfg["invert"]
    cyc = [row(k, 0, inact_lvl) for k in range(c0)]
    feed(cyc)
    first = True
    while len(cyc) < n:
        peek = copy.deepcopy(ck)
        e = peek._gen_exp()
        act = e["active_cnt"] if cfg["en"] else 0
        block = []
        for t in range(P):
            k = len(cyc) + len(block)
            st = 1 if first and t == 0 else 0
            on = ((t - off) % P) < act and (not v2 or (cfg["en"] and k >= e0 + 1))
            block.append(row(k, st, (1 - inact_lvl) if on else inact_lvl))
        first = False
        feed(block)
        cyc += block
    return cyc[:n]


def mutate(cyc, rng):
    cyc = [list(x) for x in cyc]
    for _ in range(rng.randint(1, 4)):
        kind = rng.random()
        i = rng.randrange(len(cyc))
        if kind < 0.5:
            cyc[i][2] ^= 1
        elif kind < 0.7:
            for j in range(i, min(len(cyc), i + rng.randint(1, 20))):
                cyc[j][2] = cyc[i][2]
        elif kind < 0.85:
            cyc[i][1] = 1
        else:
            for j in range(i, min(len(cyc), i + rng.randint(1, 6))):
                cyc[j][2] ^= 1
    return [tuple(x) for x in cyc]


def random_trace(cfg, rng, n, v2=False):
    c0 = rng.randint(0, 10)
    e0, sk_e, sk_c = rng.randint(0, 60), rng.randint(0, 8), rng.randint(0, 8)
    cyc = []
    lvl = rng.randint(0, 1)
    run = 0
    for k in range(n):
        if run == 0:
            lvl ^= 1
            run = rng.randint(1, rng.choice([2, 5, 12, 40]))
        run -= 1
        ce = 1 if k >= c0 else 0
        st = 1 if (k == c0 or (ce and rng.random() < 0.003)) else 0
        if v2:
            en = 1 if (cfg["en"] and k >= e0) else 0
            cyc.append((ce, st, lvl, en, 1 if (cfg["en"] and k >= e0 - sk_e) else 0,
                        1 if k >= c0 - sk_c else 0))
        else:
            cyc.append((ce, st, lvl))
    return cyc


KEYS6 = ("cntr_en", "start_cntr", "pwm", "en", "en_tl", "cntr_en_tl")


def _collect(ck, rows):
    items, errk = [], -1
    for k, r in enumerate(rows):
        res = ck.step(r)
        if res is not None:
            it, e = res["item"], res["exp"]
            chk = 1 if res["action"] in ("compared", "FATAL", "ERROR") else 0
            items.append((k, it["period"], it["active_cnt"], it["inactive_cnt"], it["phase"],
                          it["duty_cycle"], e["period"], e["active_cnt"], e["inactive_cnt"],
                          e["phase"], e["duty_cycle"], chk))
        if ck.err and errk < 0:
            errk = k
    return items, (int(ck.err), ck.n_compared, ck.n_ignored, errk)


def py_sim(version, cfg, rows6, skip):
    ck = (PM.MasterChecker if version == "master" else PM.EarlgreyChecker)(cfg, csr_update_skip=skip)
    return _collect(ck, [dict(zip(KEYS6, r)) for r in rows6])


def py_sim_v1(version, cfg, rows3, afr, skip):
    ck = (V1.MasterChecker if version == "master" else V1.EarlgreyChecker)(
        cfg, active_from_reset=afr, csr_update_skip=skip)
    return _collect(ck, [dict(zip(KEYS6[:3], r)) for r in rows3])


def build():
    mdir = ROOT / "build/xcheck"
    exe = mdir / "xtb"
    srcs = [HERE / "xcheck_tb.sv", HERE.parent / "pwm_checker_master.sv",
            HERE.parent / "pwm_checker_eg.sv", HERE / "v1ref/pwm_checker_master_v1.sv",
            HERE / "v1ref/pwm_checker_eg_v1.sv"]
    if exe.exists() and all(exe.stat().st_mtime > s.stat().st_mtime for s in srcs):
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["verilator", "--binary", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNUSED",
                    "--top-module", "xcheck_tb", "-Mdir", str(mdir), "-o", "xtb"]
                   + [str(s) for s in srcs], check=True, capture_output=True)
    return exe


def sv_sim(exe, entries):
    stim = ROOT / "build/xcheck/stim.txt"
    with open(stim, "w") as f:
        for e in entries:
            f.write("T " + " ".join(str(e["cfg"][k]) for k in KEYS) + "\n")
            for r in e["rows6"]:
                f.write(" ".join(str(x) for x in r) + "\n")
            f.write("E\n")
    out = subprocess.run([str(exe), f"+stim={stim}"], capture_output=True, text=True, check=True).stdout
    res, cur = [], None
    for line in out.splitlines():
        t = line.split()
        if not t or t[0] == "-":
            continue
        if t[0] == "T":
            cur = {}
            res.append(cur)
        elif t[0] == "END":
            cur.setdefault(t[1], [[], None])[1] = tuple(int(x) for x in t[2:])
        else:
            cur.setdefault(t[0], [[], None])[0].append(tuple(int(x) for x in t[1:]))
    return res


PSETS = {0: (1, 1, 1), 1: (0, 1, 0), 2: (1, 0, 0), 3: (0, 0, 1)}  # (SMALL_ARITH, DEBUG_DC, SKIP)


def strip_dc(items):
    return [x[:5] + x[6:10] + x[11:] for x in items]

TB_INST = [  # tag, module, parameters, en connection, master-only outputs, v2 TL inputs
    ("MP0", "pwm_checker_master", "(.SMALL_ARITH(1), .DEBUG_DC(1), .CSR_UPDATE_SKIP(1))", "en", True, True),
    ("MP1", "pwm_checker_master", "(.SMALL_ARITH(0), .DEBUG_DC(1), .CSR_UPDATE_SKIP(0))", "en", True, True),
    ("MP2", "pwm_checker_master", "(.SMALL_ARITH(1), .DEBUG_DC(0), .CSR_UPDATE_SKIP(0))", "en", True, True),
    ("MP3", "pwm_checker_master", "(.SMALL_ARITH(0), .DEBUG_DC(0), .CSR_UPDATE_SKIP(1))", "en", True, True),
    ("GP0", "pwm_checker_eg", "(.SMALL_ARITH(1), .DEBUG_DC(1), .CSR_UPDATE_SKIP(1))", "en", False, True),
    ("GP1", "pwm_checker_eg", "(.SMALL_ARITH(0), .DEBUG_DC(1), .CSR_UPDATE_SKIP(0))", "en", False, True),
    ("GP2", "pwm_checker_eg", "(.SMALL_ARITH(1), .DEBUG_DC(0), .CSR_UPDATE_SKIP(0))", "en", False, True),
    ("GP3", "pwm_checker_eg", "(.SMALL_ARITH(0), .DEBUG_DC(0), .CSR_UPDATE_SKIP(1))", "en", False, True),
    ("MV0", "pwm_checker_master_v1", "(.ACTIVE_FROM_RESET(0))", "en_cfg", True, False),
    ("MV1", "pwm_checker_master_v1", "(.ACTIVE_FROM_RESET(1))", "en_cfg", True, False),
    ("GV0", "pwm_checker_eg_v1", "(.ACTIVE_FROM_RESET(0))", "en_cfg", False, False),
    ("GV1", "pwm_checker_eg_v1", "(.ACTIVE_FROM_RESET(1))", "en_cfg", False, False)]


def gen_tb():
    """(Re)generate xcheck_tb.sv."""
    o = [TB_HEAD]
    for t, mod, par, enn, ism, isv2 in TB_INST:
        o.append(TB_INST_T.format(t=t, mod=mod, par=par, enn=enn,
                                  v2=" .en_tl, .cntr_en_tl," if isv2 else "",
                                  mx=" .item_synced(), .sb_synchronized()," if ism else ""))
    ends = "\n".join(f'        $display("END {t} %0d %0d %0d %0d", {t}_l0, {t}_l1, {t}_l2, {t}_fe);'
                     for t, *_ in TB_INST)
    o.append(TB_TAIL.replace("@ENDS@", ends))
    (HERE / "xcheck_tb.sv").write_text("".join(o))


TB_HEAD = '// GENERATED by `xcheck.py --regen-tb`; do not edit by hand.\n// Cross-check testbench.  Drives, with the same stimulus:\n//   * pwm_checker_master / pwm_checker_eg in 4 parameter sets each\n//       P0 = (SMALL_ARITH 1, DEBUG_DC 1, CSR_UPDATE_SKIP 1)   P1 = (0, 1, 0)\n//       P2 = (1, 0, 0)                                        P3 = (0, 0, 1)\n//   * the frozen v1 ports (xcheck/v1ref/*_v1.sv) with ACTIVE_FROM_RESET 0 and 1, fed with the\n//     first three columns and the static cfg `en` (only used for the v1 equivalence check).\n// Stimulus: "T <11 config ints>" starts a trace (2 reset cycles), then\n// "<cntr_en> <start_cntr> <pwm> <en> <en_tl> <cntr_en_tl>" per cycle, "E" ends it.\n// Output: "<tag> <cycle> <12 item fields>" per emitted item and\n// "END <tag> <chk_err> <n_compared> <n_ignored> <first_err_cycle>" per trace.\n`default_nettype none\nmodule xcheck_tb;\n  logic clk = 0, rst_n = 0;\n  logic [15:0] clk_div, phase_delay, dc_a, dc_b, blink_x, blink_y;\n  logic [3:0] dc_resn;\n  logic en_cfg, en, en_tl, cntr_en_tl, invert, blink_en, htbt_en, cntr_en, start_cntr, pwm;\n  integer k;\n  event smp, rst_ev;\n\n'
TB_INST_T = '\n  logic {t}_err, {t}_iv, {t}_chkd;\n  logic [31:0] {t}_ncmp, {t}_nign, {t}_per, {t}_act, {t}_inact, {t}_ph, {t}_dc, {t}_eper, {t}_eact,\n               {t}_einact, {t}_eph, {t}_edc;\n  integer {t}_l0, {t}_l1, {t}_l2, {t}_fe;\n  {mod} #{par} u_{t} (\n    .clk, .rst_n, .clk_div, .dc_resn, .en({enn}), .invert, .phase_delay, .blink_en, .htbt_en,\n    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,{v2}\n    .chk_err({t}_err), .n_compared({t}_ncmp), .n_ignored({t}_nign), .item_valid({t}_iv),\n    .item_period({t}_per), .item_active({t}_act), .item_inactive({t}_inact), .item_phase({t}_ph),\n    .item_dc({t}_dc), .exp_period({t}_eper), .exp_active({t}_eact), .exp_inactive({t}_einact),\n    .exp_phase({t}_eph), .exp_dc({t}_edc), .item_checked({t}_chkd), .item_match(),{mx}\n    .cfg_oob());\n  always @(smp) begin\n    if ({t}_iv) $display("{t} %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d", k, {t}_per, {t}_act,\n                         {t}_inact, {t}_ph, {t}_dc, {t}_eper, {t}_eact, {t}_einact, {t}_eph,\n                         {t}_edc, {t}_chkd);\n    {t}_l0 = {t}_err; {t}_l1 = {t}_ncmp; {t}_l2 = {t}_nign;\n    if ({t}_err && {t}_fe < 0) {t}_fe = k;\n  end\n  always @(rst_ev) begin {t}_l0 = 0; {t}_l1 = 0; {t}_l2 = 0; {t}_fe = -1; end\n\n'
TB_TAIL = '\n  integer fd, rc, a0, a1, a2, a3, a4, a5, a6, a7, a8, a9, a10;\n  string tag, fn;\n  initial begin\n    if (!$value$plusargs("stim=%s", fn)) $fatal(1, "need +stim=");\n    fd = $fopen(fn, "r");\n    while (!$feof(fd)) begin\n      rc = $fscanf(fd, "%s", tag);\n      if (rc != 1) break;\n      if (tag == "T") begin\n        rc = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d", a0, a1, a2, a3, a4, a5, a6, a7, a8,\n                     a9, a10);\n        clk_div = a0[15:0]; dc_resn = a1[3:0]; en_cfg = a2[0]; invert = a3[0];\n        phase_delay = a4[15:0]; blink_en = a5[0]; htbt_en = a6[0]; dc_a = a7[15:0];\n        dc_b = a8[15:0]; blink_x = a9[15:0]; blink_y = a10[15:0];\n        cntr_en = 0; start_cntr = 0; pwm = 0; en = 0; en_tl = 0; cntr_en_tl = 0; rst_n = 0;\n        #1 clk = 1; #1 clk = 0; #1 clk = 1; #1 clk = 0;\n        rst_n = 1; k = 0; -> rst_ev;\n        #1 $display("T");\n      end else if (tag == "E") begin\n@ENDS@\n      end else begin\n        a0 = tag.atoi();\n        rc = $fscanf(fd, "%d %d %d %d %d", a1, a2, a3, a4, a5);\n        cntr_en = a0[0]; start_cntr = a1[0]; pwm = a2[0]; en = a3[0]; en_tl = a4[0];\n        cntr_en_tl = a5[0];\n        #1 -> smp;        // combinational outputs of this step, before the posedge\n        #1 clk = 1;\n        #1 clk = 0;\n        k = k + 1;\n      end\n    end\n    $finish;\n  end\nendmodule\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300, help="synthetic traces per class")
    ap.add_argument("--rtl", type=int, default=40, help="real-RTL traces per variant and scenario")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--regen-tb", action="store_true", help="rewrite xcheck_tb.sv first")
    a = ap.parse_args()
    if a.regen_tb:
        gen_tb()
    rng = random.Random(a.seed)
    raw = []  # (class, cfg, rows, is_v1)
    for _ in range(a.n):
        cfg = rand_cfg(rng)
        n = rng.randint(150, 600)
        v = rng.choice(["master", "eg"])
        idl = ideal_trace(v, cfg, rng, n)
        raw += [("v1-ideal", cfg, idl, True), ("v1-mutant", cfg, mutate(idl, rng), True),
                ("v1-random", cfg, random_trace(cfg, rng, n), True)]
        cfg2 = rand_cfg(rng)
        idl2 = ideal_trace(v, cfg2, rng, n, v2=True)
        raw += [("v2-ideal", cfg2, idl2, False), ("v2-mutant", cfg2, mutate(idl2, rng), False),
                ("v2-random", cfg2, random_trace(cfg2, rng, n, v2=True), False)]
    if a.rtl:
        import run_rtl
        (ROOT / "build/xcheck").mkdir(parents=True, exist_ok=True)
        for var in ("master", "eg"):
            for i in range(a.rtl):
                for v2 in (False, True):
                    cfg = rand_cfg(rng)
                    cfg["clk_div"] = min(cfg["clk_div"], 3)
                    if cfg["dc_resn"] == 15:
                        cfg["dc_resn"] = 3
                    ce_at = rng.randint(6, 14)
                    en_at = rng.randint(ce_at + 1, ce_at + 60) if v2 else 5
                    tr = run_rtl.run(cfg, n_cycles=rng.randint(200, 800), cntr_en_at=ce_at,
                                     variant=var, out=ROOT / "build/xcheck/rtl.txt", en_wr_at=en_at)
                    if v2:
                        rows = PM.add_tl_columns([tuple(x[:4]) for x in tr.cycles],
                                                 rng.randint(0, 8), rng.randint(0, 8))
                    else:
                        rows = [tuple(x[:3]) for x in tr.cycles]
                    tag = ("v2" if v2 else "v1") + "-rtl-" + var
                    raw.append((tag, dict(tr.cfg), rows, not v2))
                    raw.append((tag + "-mut", dict(tr.cfg), mutate(rows, rng), not v2))
    entries = []
    for cls, cfg, rows, is_v1 in raw:
        if is_v1:
            for ver in ("master", "eg"):
                for afr in (0, 1):
                    entries.append(dict(cls=cls, cfg=cfg, rows3=rows, v1=(ver, afr),
                                        rows6=PM.v1_tl_columns(cfg, rows, ver, afr)))
        else:
            entries.append(dict(cls=cls, cfg=cfg, rows6=rows, v1=None))
    exe = build()
    sv = sv_sim(exe, entries)
    assert len(sv) == len(entries)
    stats, nfail, eg_dc_diff = {}, 0, 0
    v1stats = [0, 0]

    def report(what, e, p, s):
        nonlocal nfail
        nfail += 1
        if nfail <= 8:
            print("MISMATCH", what, e["cls"], e["cfg"], "py", p[1], "sv", s[1])
            for x, y in zip(p[0], s[0]):
                if x != y:
                    print("   ", x, "\n   ", y)
                    break
            if len(p[0]) != len(s[0]):
                print("    #items", len(p[0]), len(s[0]))

    for e, s in zip(entries, sv):
        cfg = e["cfg"]
        for ver, pre in (("master", "MP"), ("eg", "GP")):
            pyres = {}
            for pi, (sa, dd, sk) in PSETS.items():
                if sa and cfg["clk_div"] > 3:
                    continue
                if sk not in pyres:
                    pyres[sk] = py_sim(ver, cfg, e["rows6"], bool(sk))
                pit, pend = pyres[sk]
                sit, send = s.get(pre + str(pi), [[], None])
                if not dd:
                    pit = [x[:5] + (0,) + x[6:10] + (0,) + x[11:] for x in pit]
                if ver == "eg" and dd:
                    eg_dc_diff += sum(1 for x, y in zip(pit, sit) if x[5] != y[5] or x[10] != y[10])
                    pit, sit = strip_dc(pit), strip_dc(sit)
                ok = pit == sit and pend == send
                st = stats.setdefault((ver, e["cls"]), [0, 0, 0, 0])
                st[0] += 1
                st[1] += ok
                st[2] += pend[0]
                st[3] += len(pit)
                if not ok:
                    report(f"{ver}/P{pi}", e, (pit, pend), (sit, send))
        if e["v1"] and cfg["clk_div"] <= 3:
            ver, afr = e["v1"]
            ref = ("MV" if ver == "master" else "GV") + str(afr)
            new = "MP1" if ver == "master" else "GP0"
            skip = (ver == "eg")
            rsv, nsv = s[ref], s[new]
            rpy = py_sim_v1(ver, cfg, e["rows3"], bool(afr), skip)
            npy = py_sim(ver, cfg, e["rows6"], skip)
            a1, a2 = (rsv[0], tuple(rsv[1])), (nsv[0], tuple(nsv[1]))
            if ver == "eg":
                a1, a2 = (strip_dc(a1[0]), a1[1]), (strip_dc(a2[0]), a2[1])
                rpy, npy = (strip_dc(rpy[0]), rpy[1]), (strip_dc(npy[0]), npy[1])
            ok = a1 == a2 and rpy == npy
            v1stats[0] += 1
            v1stats[1] += ok
            if not ok:
                report(f"v1-equiv {ver} afr{afr}", e, a1, a2)
    print(f"{'version':8s} {'class':18s} {'runs':>6s} {'agree':>6s} {'rejected':>8s} {'items':>7s}")
    tot = [0, 0, 0]
    for (ver, cls), st in sorted(stats.items()):
        print(f"{ver:8s} {cls:18s} {st[0]:6d} {st[1]:6d} {st[2]:8d} {st[3]:7d}")
        tot[0] += st[0]
        tot[1] += st[1]
        tot[2] += st[3]
    print(f"TOTAL (a) SV vs Python: {tot[1]}/{tot[0]} runs agree, {tot[2]} items compared field-by-field")
    print(f"TOTAL (b) v1 equivalence (new SV == frozen v1 SV and new Py == frozen v1 Py): "
          f"{v1stats[1]}/{v1stats[0]}")
    print(f"eg duty_cycle debug-field differences (not used by chk_err): {eg_dc_diff}")
    return 0 if nfail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

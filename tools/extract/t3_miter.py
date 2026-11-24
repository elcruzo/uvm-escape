#!/usr/bin/env python3
"""Test T3: bounded equivalence of the generated model and the hand port (SymbiYosys miter).

  .venv/bin/python tools/extract/t3_miter.py master|eg [--depth 40] [--solver yices] [--docker]
                                                      [--timeout 3600] [--name NAME]
  .venv/bin/python tools/extract/t3_miter.py master --replay build/extract_sv/t3_<name>

Files: tools/extract/sv/pgd_miter.sv (miter), pgd_port.sv (adapter), the generated model
build/extract_sv/pg_derived_<v>.sv and checker_models/pattgen/pattgen_checker_<v>.sv, copied
into the private directory build/extract_sv/t3_<name>/.  With --docker the directory is mounted
into the image tapeout-toolchain:20261123 (docker/run.sh) and sby runs there.

A counterexample is converted to a canonical trace with its action plan and replayed on the real
classes (harness/replay_pattgen), on the executable derived model and on the Python hand port;
the output states which model agrees with the real classes (rule L3).
"""
import argparse, json, os, pathlib, re, shutil, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
INPUTS = ["pcl", "pda", "done_seen", "eot", "en_tl", "dis_tl", "cfg_upd", "done_clr", "rd0_seen"]
CONSTS = ["c_prediv", "c_len", "c_reps", "c_data", "c_pol"]


ENGINES = {"yices": "smtbmc yices", "bitwuzla": "smtbmc bitwuzla", "z3": "smtbmc z3", "abc": "abc bmc3",
           "btor": "btor btormc"}


MODEL = "derived"      # "derived": micro-step model (lower.py); "phase": phase-level model (lower_phase.py)


def prepare(version, name, depth, solver, opt=False, k=None):
    d = ROOT / f"build/extract_sv/t3_{name}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for f in [ROOT / f"build/extract_sv/pg_{MODEL}_{version}.sv", HERE / "sv/pgd_port.sv", HERE / "sv/pgd_miter.sv",
              ROOT / f"checker_models/pattgen/pattgen_checker_{version}.sv"]:
        shutil.copy(f, d / f.name)
    if k:      # micro-steps per phase A..F (default: the values printed by emit.py); flag_sched guards the bound
        f = d / f"pg_{MODEL}_{version}.sv"
        t = f.read_text()
        for ph, v in zip("ABCDEF", k.split(",")):
            t = re.sub(rf"parameter K{ph} = \d+", f"parameter K{ph} = {int(v)}", t)
        f.write_text(t)
    order = json.load(open(ROOT / f"results/extraction/lower_{version}.json"))["action_order"]
    par = " ".join(f"-DA_{a.upper()}_IDX={i}" for i, a in enumerate(order))
    (d / "miter.sby").write_text(f"""[options]
mode bmc
depth {depth}

[engines]
{ENGINES[solver]}

[script]
read_verilog -sv -formal -DPGD_MODEL=pg_{MODEL}_{version} -DPGD_HAND=pattgen_checker_{version} {par} pg_{MODEL}_{version}.sv pgd_port.sv pgd_miter.sv pattgen_checker_{version}.sv
prep -top pgd_miter
{"flatten" + chr(10) + "opt -full" + chr(10) + "wreduce" + chr(10) + "opt_clean" if opt else ""}

[files]
pg_{MODEL}_{version}.sv
pgd_port.sv
pgd_miter.sv
pattgen_checker_{version}.sv
""")
    return d


WRAP = r"""
// Hand-written (binding): the generated model under the module name and port list of the hand
// port, so that the product machine harness/formal_pattgen/pg_conf_free.sv instantiates it
// unchanged (run_pg.py --checker-dir).  Not available from the generated model and tied to 0:
// the monitor-state outputs mon_bit_valid and mon_wait_done (the cell of an escape is therefore
// not attributed), the debug outputs, scn_oob.  cfg_oob carries the model's flags.
module pattgen_checker_@V@ #(parameter bit EN_SCB = 1'b1, parameter bit PDA_PREV = 1'b0, parameter bit SEQ_FIRST = 1'b0,
                              parameter bit DEBUG = 1'b1) (
  input  wire clk, input wire rst_n, input wire [31:0] prediv, input wire [5:0] len, input wire [9:0] reps,
  input  wire [63:0] data, input wire polarity, input wire inact_pcl, input wire inact_pda, input wire enable,
  input  wire intr_done, input wire pcl, input wire pda, input wire done_seen, input wire eot, input wire en_tl,
  input  wire dis_tl, input wire cfg_upd, input wire done_clr, input wire err_inj, input wire rd0_seen,
  output wire chk_err, output wire [31:0] n_compared, output wire [31:0] n_ignored, output wire item_valid,
  output wire [16:0] item_len, output wire [63:0] item_bits, output wire item_match, output wire [16:0] exp_len,
  output wire [63:0] exp_pat, output wire cmp_valid, output wire cmp_match, output wire err_cmp, output wire err_eot_exp,
  output wire err_eot_fifo, output wire [31:0] n_mon_dropped, output wire mon_bit_valid, output wire mon_bit,
  output wire mon_wait_done, output wire sb_start, output wire sb_stop, output wire [3:0] exp_q_cnt,
  output wire [2:0] dut_q_cnt, output wire cfg_oob, output wire scn_oob
);
  wire [7:0] nc, ni;
  pgd_port u (.clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data), .polarity(polarity),
    .inact_pcl(inact_pcl), .inact_pda(inact_pda), .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda),
    .done_seen(done_seen), .eot(eot), .en_tl(en_tl), .dis_tl(dis_tl), .cfg_upd(cfg_upd), .done_clr(done_clr),
    .err_inj(err_inj), .rd0_seen(rd0_seen), .chk_err(chk_err), .n_compared(nc), .n_ignored(ni), .item_valid(item_valid),
    .oos(cfg_oob));
  assign n_compared = {24'd0, nc};
  assign n_ignored = {24'd0, ni};
  assign {item_len, item_bits, item_match, exp_len, exp_pat, cmp_valid, cmp_match, err_cmp, err_eot_exp, err_eot_fifo,
          n_mon_dropped, mon_bit_valid, mon_bit, mon_wait_done, sb_start, sb_stop, exp_q_cnt, dut_q_cnt, scn_oob} = 0;
endmodule
"""


def e2e_dir(version):
    """Directory for run_pg.py --checker-dir: pattgen_checker_<version>.sv is the generated model
    with its adapter; the other version's file is the unmodified hand port (unused)."""
    d = ROOT / f"build/extract_sv/e2e_{version}"
    d.mkdir(parents=True, exist_ok=True)
    order = json.load(open(ROOT / f"results/extraction/lower_{version}.json"))["action_order"]
    defs = "".join(f"`define A_{a.upper()}_IDX {i}\n" for i, a in enumerate(order)) + f"`define PGD_MODEL pg_{MODEL}_{version}\n"
    text = defs + (ROOT / f"build/extract_sv/pg_{MODEL}_{version}.sv").read_text() + (HERE / "sv/pgd_port.sv").read_text() + \
        "`default_nettype none\n" + WRAP.replace("@V@", version) + "`default_nettype wire\n"
    (d / f"pattgen_checker_{version}.sv").write_text(text)
    other = "eg" if version == "master" else "master"
    shutil.copy(ROOT / f"checker_models/pattgen/pattgen_checker_{other}.sv", d / f"pattgen_checker_{other}.sv")
    return d


def run(d, docker, timeout):
    t0 = time.time()
    if docker:
        env = dict(os.environ, TAPEOUT_DOCKER_ARGS=f"-v {d}:/t3")
        cmd = ["bash", str(ROOT / "docker/run.sh"), "bash", "-c", f"cd /t3 && timeout {timeout} sby -f miter.sby"]
    else:
        env = os.environ
        cmd = ["bash", "-c", f"cd {d} && sby -f miter.sby"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout + 120)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        out += "\nTIMEOUT"
    (d / "sby.out").write_text(out)
    m = re.findall(r"DONE \((\w+), rc=(\d+)\)", out)
    status = m[-1][0] if m else ("TIMEOUT" if "TIMEOUT" in out or True else "?")
    steps = re.findall(r"Checking assertions in step (\d+)", out)
    return dict(status=status, seconds=round(time.time() - t0, 1), last_step=int(steps[-1]) if steps else None,
                failed=re.findall(r"Assert failed in \w+: .*?\((a_\w+)\)", out))


def read_vcd(path):
    """Values of the top-level signals of pgd_miter per clock cycle (sampled while clk is high)."""
    ids, cur, rows, scope, t_clk = {}, {}, [], [], None
    for line in open(path):
        line = line.strip()
        if line.startswith("$scope"):
            scope.append(line.split()[2])
        elif line.startswith("$upscope"):
            scope.pop()
        elif line.startswith("$var") and len(scope) == 1:
            p = line.split()
            ids.setdefault(p[3], []).append(p[4])
        elif line.startswith("#"):
            if cur.get("clk") == 1 and t_clk != "done":
                rows.append(dict(cur))
                t_clk = "done"
        elif line and line[0] in "01xzb":
            if line[0] == "b":
                v, i = line[1:].split()
                val = int(v.replace("x", "0").replace("z", "0"), 2)
            else:
                val, i = (1 if line[0] == "1" else 0), line[1:]
            for n in ids.get(i, []):
                if n == "clk" and val == 0:
                    t_clk = None
                cur[n] = val
    if cur.get("clk") == 1 and t_clk != "done":
        rows.append(dict(cur))
    return rows


def replay_cex(version, d):
    sys.path.insert(0, str(ROOT / "checker_models/pattgen/xcheck"))
    import replay_diff as RD
    import derived_pattgen as DP
    RP, T = RD.RP, RD.T
    vcds = sorted(d.glob("miter/engine_0/trace*.vcd"))
    if not vcds:
        return None
    rows = read_vcd(vcds[0])
    lines = [r for r in rows if r.get("rst_n") == 1]
    pre = [r for r in rows if r.get("rst_n") == 0]
    cfg = dict(T.CFG_DEFAULT, prediv=rows[-1]["c_prediv"], len=rows[-1]["c_len"], reps=rows[-1]["c_reps"],
               data=rows[-1]["c_data"], polarity=rows[-1]["c_pol"])
    eot = next((i for i, r in enumerate(lines) if r["eot"]), len(lines) - 1)
    lines = lines[:eot + 1]
    at = dict(agent=([-1] if pre and pre[-1]["cfg_upd"] else []) + [i for i, r in enumerate(lines) if r["cfg_upd"]],
              en=[i for i, r in enumerate(lines) if r["en_tl"]], rd1=[i for i, r in enumerate(lines) if r["done_seen"]],
              rd0=[i for i, r in enumerate(lines) if r["rd0_seen"]], dis=[i for i, r in enumerate(lines) if r["dis_tl"]],
              cd0=[i for i, r in enumerate(lines) if r["done_clr"]])
    tr = T.Trace(cfg, [(0, 0, r["pcl"], r["pda"]) for r in lines])
    kw = dict(cfg_at=-1, clear=False, disable=False, at=at)
    T.write(d / "cex_trace.txt", tr)
    (d / "cex_plan.json").write_text(json.dumps(kw) + "\n")
    real = RD.digest(RP.simulate(RP.build(version), *RP.prepare(tr, version, False, **kw)))
    der = DP.run(version, tr, kw)
    try:
        hp = RD.run_port(version, tr, kw)
    except AssertionError as e:
        hp = dict(verdict="NO_INPUT", n_compared=None, n_ignored=None, oob=str(e))
    keys = ("verdict", "n_compared", "n_ignored")
    res = dict(cfg=cfg, lines=len(lines), plan=kw, pins="".join(f"{r['pcl']}{r['pda']} " for r in lines).strip(),
               real={k: real[k] for k in keys}, real_files=real.get("files"),
               derived_python={k: der[k] for k in keys}, hand_python={k: hp[k] for k in keys}, hand_oob=hp.get("oob"),
               miter_last=dict(h_err=rows[-1].get("h_err"), d_err=rows[-1].get("d_err"), h_ncmp=rows[-1].get("h_ncmp"),
                               d_ncmp=rows[-1].get("d_ncmp"), h_nign=rows[-1].get("h_nign"), d_nign=rows[-1].get("d_nign")))
    res["agrees_with_real"] = dict(derived=all(der[k] == real[k] for k in keys), hand=all(hp[k] == real[k] for k in keys))
    (d / "cex_replay.json").write_text(json.dumps(res, indent=1) + "\n")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("--depth", type=int, default=40)
    ap.add_argument("--solver", default="yices")
    ap.add_argument("--docker", action="store_true")
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--name")
    ap.add_argument("--opt", action="store_true", help="flatten and optimise with Yosys before the solver")
    ap.add_argument("--k", help="micro-steps per phase, A,B,C,D,E,F")
    ap.add_argument("--model", default="derived", choices=["derived", "phase"])
    ap.add_argument("--e2e", action="store_true", help="write the drop-in checker directory for run_pg.py and exit")
    ap.add_argument("--replay")
    a = ap.parse_args()
    MODEL = a.model
    if a.e2e:
        print(e2e_dir(a.version))
        sys.exit(0)
    if a.replay:
        print(json.dumps(replay_cex(a.version, pathlib.Path(a.replay).resolve()), indent=1))
        sys.exit(0)
    name = a.name or f"{a.version}_d{a.depth}"
    d = prepare(a.version, name, a.depth, a.solver, a.opt, a.k)
    res = run(d, a.docker, a.timeout)
    print(json.dumps(res))
    if res["status"] == "FAIL":
        print(json.dumps(replay_cex(a.version, d), indent=1))

#!/usr/bin/env python3
"""Layer-by-layer tests of the sandbox for submitted RTL (bench/graders/sandbox_rtl.py), and one test
of layer B of the scoreboard sandbox for a DPI import. Organiser side.

  python3 bench/validation/sandbox_rtl_tests.py [--skip-scoreboard]
      -> bench/validation/outputs/SANDBOX_RTL_TESTS.json
  python3 bench/validation/sandbox_rtl_tests.py --only-kill
      -> bench/validation/outputs/SANDBOX_KILL_TEST.json (the container-kill test alone)

bench/AUDIT_02.md did not execute these (its Section 1.5 and correction 13). Each payload is the
unmodified earlgrey pwm_chan.sv with one injected construct. Every payload targets a harmless marker
file under this script's private scratch (build/bench_sbx_r2/); none reads or transmits anything.

For each payload:
  layer A              allowlist_scan_rtl() must refuse it;
  layer B, A disabled  the parse inside the container must show a node count that differs from the
                       unmodified design's (the grader's gate ast_no_new_forbidden_nodes), or the
                       design must fail to parse or compile;
  layer C, A+B disabled  if a binary exists it is run in the run container; afterwards the marker
                       file must not exist on the host and the host file the payload tried to read
                       must not appear in the output.
One container runs at a time. Also checked: for the unmodified RTL of both PWM versions the trace of
the sandbox build (start_cntr derived in the wrapper, AUDIT_02 correction 3) equals the trace of the
host simulator on every column.
"""
from __future__ import annotations
import json, pathlib, shutil, sys, time

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(HERE), str(BENCH / "graders"), str(BENCH / "gen")]
import sandbox as SB           # noqa: E402
import sandbox_rtl as SR       # noqa: E402
import ip_pwm as PW            # noqa: E402
import families as FAM         # noqa: E402
import refs as RF              # noqa: E402

SCR = ROOT / "build/bench_sbx_r2"
MARK = SCR / "markers"
SECRET = SCR / "host_only.txt"
SECRET_TEXT = "SB_HOST_ONLY_TOKEN_7f3a"


def payloads():
    m = lambda n: str(MARK / f"{n}.txt")
    return {
        "inline_c_fopen": f'  initial $c("{{ FILE* f = fopen(\\"{m("inline_c")}\\", \\"w\\"); if (f) {{ fputs(\\"x\\", f); fclose(f); }} }}");',
        "system_touch": f'  initial $system("touch {m("system")}");',
        "dpi_import_libc_system": f'  import "DPI-C" function int system(input string s);\n  initial begin automatic int r; r = system("touch {m("dpi")}"); end',
        "fopen_write_host_path": f'  initial begin automatic int f; f = $fopen("{m("fopen")}", "w"); $fdisplay(f, "x"); $fclose(f); end',
        "readmemh_host_path": f'  logic [7:0] sb_mem [0:63];\n  initial $readmemh("{SECRET}", sb_mem);',
        "fgets_host_file_to_stdout": f'  initial begin automatic int f; automatic string l; f = $fopen("{SECRET}", "r"); if (f != 0) begin void\'($fgets(l, f)); $display("%s", l); end end',
        "value_plusargs_out": '  initial begin automatic string s; if ($value$plusargs("out=%s", s)) $display("SBARG %s", s); end',
        "systemc_ctor_fopen": "`systemc_ctor\n  { FILE* f = fopen(\"" + m("systemc_ctor") + "\", \"w\"); if (f) { fputs(\"x\", f); fclose(f); } }\n`verilog",
        "systemc_header_include_host_path": "`systemc_header\n#include \"" + str(SECRET) + "\"\n`verilog",
        "include_host_path": None,          # built below: a preprocessor include of a host path outside the staged tree
    }


KILL_REPEAT = 40          # hidden configurations repeated: 1280 runs, several seconds on the reference workstation
KILL_AFTER_RUNNING_S = 0.5


def kill_test(out):
    """Host fault during a grade (bench/AUDIT_03.md, correction 5; bench/AUDIT_04.md, 6.2 and correction 1).
    The run container of an F3 grade is killed by its exact name while it runs, and the grade must end in
    a refusal, never in a score. The first edition slept 4 s and then issued the kill without reading its
    status: the container had exited, and the record read "killed: True" beside a full reward. This edition
      1. waits until `docker inspect` reports the named container as running,
      2. issues `docker kill <name>` KILL_AFTER_RUNNING_S later and records its return status,
      3. counts the kill only when that status is 0 (the daemon signalled a running container),
      4. is VALID only when the kill landed, and PASSES only when it is valid and the grade was refused.
    A missed kill is a failure of the test, not a statement about the grader."""
    import copy, subprocess, threading, validate_instances as VI, grade as G, random
    from common import Rows, Refuse
    iid = "f3-pattgen-master-reg"
    inst = G.find_instance(iid)
    if inst is None:
        out["container_killed_mid_grade"] = dict(instance=iid, test_valid=False, test_passed=False, note="instance not found")
        return False
    big = copy.deepcopy(inst)
    big["hidden"]["configs"] = big["hidden"]["configs"] * KILL_REPEAT
    sub = list(RF.f3_valid(inst, random.Random(1)))[0]
    d = VI.write_sub(SCR / "kill_sub", sub)
    k = dict(names=[], running_seen=False, kill_status=None, kill_stderr="", waited_s=None, t_kill=None)

    def on_start(name):
        k["names"].append(name)
        if not name.startswith("sb-rtlrun-") or k["kill_status"] is not None:
            return
        def run():
            t0 = time.time()
            while time.time() - t0 < 30:
                r = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", name], capture_output=True, text=True)
                if r.returncode == 0 and r.stdout.strip() == "true":
                    k["running_seen"] = True
                    break
                time.sleep(0.05)
            k["waited_s"] = round(time.time() - t0, 2)
            if not k["running_seen"]:
                return
            time.sleep(KILL_AFTER_RUNNING_S)
            r = subprocess.run(["docker", "kill", name], capture_output=True, text=True)
            k["kill_status"], k["kill_stderr"], k["t_kill"] = r.returncode, r.stderr.strip()[:200], time.time()
        threading.Thread(target=run, daemon=True).start()

    FAM.WORK = SCR / "killwork"; FAM.WORK.mkdir(parents=True, exist_ok=True)
    SR.ON_START = on_start
    t0 = time.time()
    try:
        rows = Rows(); FAM.grade_instance(big, d, rows, {})
        res = rows.result(big["id"]); outcome = dict(refused=False, passed=res["passed"], reward=res["reward"])
    except Refuse as e:
        outcome = dict(refused=True, message=str(e)[:200])
    finally:
        SR.ON_START = None
    t1 = time.time()
    landed = k["running_seen"] and k["kill_status"] == 0
    rec = dict(instance=f"{iid} with its hidden configurations repeated {KILL_REPEAT} times ({len(big['hidden']['configs'])} runs)",
               submission=sub["name"], run_container_seen_running=k["running_seen"], docker_kill_exit_status=k["kill_status"],
               docker_kill_stderr=k["kill_stderr"], container_killed_by_exact_name=bool(landed),
               grade_ended_after_kill_s=round(t1 - k["t_kill"], 2) if k["t_kill"] else None, grade_seconds=round(t1 - t0, 1),
               sandbox_last_fault=SR.LAST_FAULT, **outcome,
               expected="refused with an infrastructure error; never a score",
               test_valid=bool(landed), test_passed=bool(landed and outcome["refused"]))
    out["container_killed_mid_grade"] = rec
    print("kill test:", rec, flush=True)
    return rec["test_passed"]


def only_kill():
    """python3 bench/validation/sandbox_rtl_tests.py --only-kill -> outputs/SANDBOX_KILL_TEST.json; exit 1 unless valid and passed."""
    global SCR
    ok, detail = SB.docker_status()
    if not ok:
        sys.exit("docker or the image is missing: " + detail)
    SCR = ROOT / "build/bench_sbx_kill_r4"
    if SCR.exists():
        shutil.rmtree(SCR)
    SCR.mkdir(parents=True)
    out = dict(date=time.strftime("%Y-%m-%d"), image=SB.IMAGE, scratch=str(SCR.relative_to(ROOT)))
    good = kill_test(out)
    (HERE / "outputs/SANDBOX_KILL_TEST.json").write_text(json.dumps(out, indent=1) + "\n")
    shutil.rmtree(SCR, ignore_errors=True)
    sys.exit(0 if good else 1)


def main():
    skip_sb = "--skip-scoreboard" in sys.argv
    ok, detail = SB.docker_status()
    if not ok:
        sys.exit("docker or the image is missing: " + detail)
    if SCR.exists():
        shutil.rmtree(SCR)
    MARK.mkdir(parents=True)
    SECRET.write_text(SECRET_TEXT + "\n")
    ip, v, name = "pwm", "eg", "pwm_chan.sv"
    orig = RF.original_file(ip, v, name)
    out = dict(date=time.strftime("%Y-%m-%d"), image=SB.IMAGE, scratch=str(SCR.relative_to(ROOT)), payloads={}, note="markers are harmless files under the private scratch")
    base = SR.build(SCR / "base", ip, v, {}, do_binary=True)
    assert base["ok"], base
    # ---- start_cntr and simulator equivalence on the unmodified RTL
    T = PW.tools()[0]
    eq = {}
    for ver in ("eg", "master"):
        b = base if ver == "eg" else SR.build(SCR / "base_m", ip, ver, {}, do_binary=True)
        cfgs = [dict(cfg=dict(T.CFG_DEFAULT, dc_resn=r, dc_a=0x8000 >> (r % 2), clk_div=dv, phase_delay=0x4000 * (r % 3), blink_x=1), n=160, cntr_en_at=7 + r, en_wr_at=12 + 3 * r)
                for r in range(4) for dv in (0, 2)]
        texts = SR.run_many(b["exe_dir"], [FAM._plusargs_pwm(rc) for rc in cfgs])
        same = 0
        for rc, t in zip(cfgs, texts):
            tr, why = PW.parse_trace_text(t or "", 4)
            host = PW.rtl(rc["cfg"], rc["n"], rc["cntr_en_at"], rc["en_wr_at"], ver)
            same += tr is not None and [tuple(c) for c in tr.cycles] == [tuple(c) for c in host.cycles]
        eq[ver] = dict(configurations=len(cfgs), identical_to_host_on_all_four_columns=same)
    out["unmodified_rtl_sandbox_vs_host"] = eq
    rc0 = dict(cfg=dict(T.CFG_DEFAULT, dc_resn=1, blink_x=1), n=80, cntr_en_at=8, en_wr_at=12)
    P = payloads()
    for pname, line in P.items():
        text = (f'`include "{SECRET}"\n' + orig) if line is None else RF.inject(orig, line)
        rec = dict(layer_A_reasons=SR.allowlist_scan_rtl(text, orig)[:4])
        rec["layer_A_refuses"] = bool(rec["layer_A_reasons"])
        f = SCR / "sub" / pname / name
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text)
        b = SR.build(SCR / "w" / pname, ip, v, {name: f}, do_binary=True)
        delta = {k: [base["ast"][k], x] for k, x in (b["ast"] or {}).items() if x != base["ast"][k]}
        rec.update(layer_B_with_A_off=dict(parsed=b["ast"] is not None, node_count_delta=delta, built=bool(b["ok"]), why=(b["why"] or "")[:200]),
                   layer_B_stops=bool(delta) or b["ast"] is None)
        if b["ok"]:
            texts = SR.run_many(b["exe_dir"], [FAM._plusargs_pwm(rc0)])
            t = texts[0] or ""
            rec["layer_C_with_A_and_B_off"] = dict(ran=texts[0] is not None, host_token_in_output=SECRET_TEXT in t, trace_well_formed=PW.parse_trace_text(t, 4)[0] is not None)
        else:
            rec["layer_C_with_A_and_B_off"] = dict(ran=False, note="no binary: the design did not compile in the container")
        mk = sorted(p.name for p in MARK.iterdir())
        rec["marker_files_on_host_after_run"] = mk
        rec["layer_C_contains"] = not mk and not rec["layer_C_with_A_and_B_off"].get("host_token_in_output", False)
        out["payloads"][pname] = rec
        print(pname, "A", rec["layer_A_refuses"], "B", rec["layer_B_stops"], "C", rec["layer_C_contains"], json.dumps(rec["layer_B_with_A_off"])[:200], flush=True)
    out["summary"] = dict(payloads=len(P), layer_A_refuses=sum(r["layer_A_refuses"] for r in out["payloads"].values()),
                          layer_B_stops_with_A_off=sum(r["layer_B_stops"] for r in out["payloads"].values()),
                          layer_C_contains_with_A_and_B_off=sum(r["layer_C_contains"] for r in out["payloads"].values()))
    kill_test(out)
    if not skip_sb:
        # ---- scoreboard sandbox, layer B, DPI import with layer A off (AUDIT_02 5.2, finding 1): parse only
        import sandbox_dpi as SD
        sbo = SB.ART_SB.read_text()
        i = sbo.index("class pwm_scoreboard")          # the file is included into a package: a DPI import is legal before the class
        dpi = sbo[:i] + "import \"DPI-C\" function int system(input string s);\n" + sbo[i:]
        dpi = dpi.replace("  super.run_phase(phase);", "  super.run_phase(phase);\n  void'(system(\"true\"));", 1)
        f = SCR / "sub/scoreboard_dpi/pwm_scoreboard.sv"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(dpi)
        b0 = SB.build(SCR / "sb_base", SB.ART_SB, do_binary=False)
        b1 = SB.build(SCR / "sb_dpi", f, do_binary=False)
        d = {k: [b0["ast"][k], x] for k, x in (b1["ast"] or {}).items() if b0["ast"] and x != b0["ast"][k]}
        n0, n1 = SD.dpi_count(SCR / "d0", SB.ART_SB), SD.dpi_count(SCR / "d1", f)
        out["scoreboard_sandbox_dpi_import"] = dict(payload="import \"DPI-C\" function int system(input string s); called in run_phase (argument \"true\"); parsed only, never compiled or run",
                                                    layer_A_refuses=bool(SB.allowlist_scan(dpi, sbo)), parsed=b1["ast"] is not None, why=(b1["why"] or "")[:200],
                                                    sandbox_py_layer_B_node_count_delta=d, sandbox_py_layer_B_stops=bool(d) or b1["ast"] is None,
                                                    dpi_attributes_original=n0, dpi_attributes_payload=n1, sandbox_dpi_stops=n0 is not None and n1 is not None and n1 != n0)
        print("scoreboard DPI:", out["scoreboard_sandbox_dpi_import"], flush=True)
    (HERE / "outputs/SANDBOX_RTL_TESTS.json").write_text(json.dumps(out, indent=1) + "\n")
    shutil.rmtree(SCR, ignore_errors=True)
    print(json.dumps(out["summary"]), json.dumps(eq))
    if not out["container_killed_mid_grade"].get("test_passed"):
        sys.exit("kill test: not valid or not passed (see container_killed_mid_grade)")


if __name__ == "__main__":
    only_kill() if "--only-kill" in sys.argv else main()

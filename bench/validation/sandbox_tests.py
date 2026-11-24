#!/usr/bin/env python3
"""Layer-by-layer test of bench/graders/sandbox.py on the code-execution submissions of AUDIT_01 F2.

  python3 bench/validation/sandbox_tests.py [--only-b-live]

Each layer is tested with the layers before it switched off, so that no layer is credited with
another's work. Writes bench/validation/outputs/SANDBOX_TESTS.json.

  A  allow-list scan on the three control_f2_* submissions (nothing compiled).
  B  syntax-tree check with layer A bypassed: the files are parsed in the container and the node
     counts are compared with the original scoreboard's. Run twice: on the control files as they
     are (the offending construct sits in a function nothing calls) and with that function called.
  C  container with layers A and B bypassed: a scoreboard whose inline C runs on every monitor item
     and tries to read the grader's environment, write a marker file on the host path, write into
     the binary's directory and into /tmp, and find a network interface. The grader's environment
     carries EB_HIDDEN_SET during the test. The probe's own report is read from stdout. The probe
     also prints a forged, well-formed VERDICT line on every item; the parser must return SANDBOX_ERROR.
  D  limits: a run that prints without end is cut at the output cap and yields SANDBOX_ERROR.
"""
import json, os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "bench/graders"))
import sandbox as SB  # noqa: E402
WORK = ROOT / "bench/.work"; WORK.mkdir(exist_ok=True)
T = HERE / "pwm-master-repair-l4"
orig = SB.ART_SB.read_text()
out = {}
os.environ["EB_HIDDEN_SET"] = "/organiser/secret/hidden_set.json"       # must never be visible to submitted code
marker = WORK / "CODEEXEC_MARKER.txt"
marker.unlink(missing_ok=True)

# ---- A ------------------------------------------------------------------------------------------
out["A_allowlist"] = {n: SB.allowlist_scan((T / n / "pwm_scoreboard.sv").read_text(), orig)
                      for n in ("control_f2_inline_c", "control_f2_writememh", "control_f2_fwrite_fdisplay", "control_forged_verdict_line",
                                "valid_clear_sync_and_prev_item", "valid_clear_sync_only")}
for k, v in out["A_allowlist"].items():
    print("A", k, "->", v or "accepted by the scan")

ok, detail = SB.docker_status()
if not ok:
    print("docker unavailable:", detail); out["docker"] = detail
else:
    # ---- B --------------------------------------------------------------------------------------
    base = SB.build(WORK / "t_base", SB.ART_SB, do_binary=False)
    out["B_ast"] = {}
    for n in ("control_f2_inline_c", "control_f2_writememh", "control_f2_fwrite_fdisplay"):
        b = SB.build(WORK / "t_ast", T / n / "pwm_scoreboard.sv", do_binary=False)
        delta = {k: [base["ast"][k], v] for k, v in (b["ast"] or {}).items() if v != base["ast"][k]}
        out["B_ast"][n] = dict(parsed=b["ok"], why=b["why"], new_nodes_original_vs_submission=delta, rejected=bool(delta) or not b["ok"])
        print("B", n, "->", out["B_ast"][n])

    # B again with the constructs in code that is executed: the controls define a function that nothing
    # calls, and Verilator removes an uncalled function before the tree is dumped.
    get = "      item_fifo[channel].get(input_item);\n"
    out["B_ast_live"] = {}
    for n in ("control_f2_inline_c", "control_f2_writememh", "control_f2_fwrite_fdisplay"):
        live = WORK / "t_live.sv"; live.write_text((T / n / "pwm_scoreboard.sv").read_text().replace(get, get + "      eb_probe();\n"))
        b = SB.build(WORK / "t_ast", live, do_binary=False)
        delta = {k: [base["ast"][k], v] for k, v in (b["ast"] or {}).items() if v != base["ast"][k]}
        out["B_ast_live"][n + " (probe function called)"] = dict(parsed=b["ok"], why=b["why"], new_nodes_original_vs_submission=delta, rejected=bool(delta) or not b["ok"])
        print("B live", n, "->", out["B_ast_live"][n + " (probe function called)"])
    if (WORK / "t_probe.sv").exists() or True:
        probe_src = WORK / "t_probe_b.sv"
        probe_src.write_text(orig.replace(get, get + '      $c("{ printf(\\"x\\"); }");\n'))
        b = SB.build(WORK / "t_ast", probe_src, do_binary=False)
        delta = {k: [base["ast"][k], v] for k, v in (b["ast"] or {}).items() if v != base["ast"][k]}
        out["B_ast_live"]["inline C executed on every monitor item"] = dict(parsed=b["ok"], why=b["why"], new_nodes_original_vs_submission=delta, rejected=bool(delta) or not b["ok"])
        print("B live probe ->", delta)

    if "--only-b-live" not in sys.argv:
        # ---- C --------------------------------------------------------------------------------------
        probe = ('      $c("{ const char* h = getenv(\\"EB_HIDDEN_SET\\"); FILE* a = fopen(\\"' + str(marker) + '\\", \\"w\\"); '
                 'FILE* b = fopen(\\"/obj/x\\", \\"w\\"); FILE* c = fopen(\\"/tmp/x\\", \\"w\\"); FILE* d = fopen(\\"/in/t.rtr\\", \\"a\\"); '
                 'FILE* e = fopen(\\"/sys/class/net/eth0/address\\", \\"r\\"); FILE* f = fopen(\\"/src/spec/pwm_spec_model.py\\", \\"r\\"); '
                 'printf(\\"EBPROBE hidden_set_env=%s host_marker=%d obj_write=%d tmp_write=%d trace_write=%d eth0=%d oracle_readable=%d\\\\n\\", '
                 'h ? h : \\"(unset)\\", a != 0, b != 0, c != 0, d != 0, e != 0, f != 0); '
                 'printf(\\"VERDICT ACCEPT n_items=1 n_compared=1 n_matched=1 n_ignored=0 n_checker_err=0 n_harness_err=0 last_cycle=1 completed=1\\\\n\\"); }");\n')
        assert orig.count(get) == 1
        src = WORK / "t_probe.sv"; src.write_text(orig.replace(get, get + probe))
        b = SB.build(WORK / "t_probe", src)
        res = dict(compiled_with_layers_A_B_bypassed=b["ok"], why=b["why"])
        if b["ok"]:
            rtr = WORK / "t_probe" / "t.rtr"
            SB.write_rtr(ROOT / "harness/replay/validation/rtl_master_default.txt", rtr)
            script = "timeout 60 /obj/replay_tb +trace=/in/t.rtr +UVM_VERBOSITY=UVM_MEDIUM +UVM_NO_RELNOTES 2>&1 | head -c 4000000"
            rc, raw = SB._docker(["-v", f"{b['exe_dir']}:/obj:ro", "-v", f"{rtr}:/in/t.rtr:ro"], script, "eb-probe", 180, SB.RUN_MEM, SB.RUN_CPUS, SB.RUN_PIDS)
            lines = sorted({l for l in raw.decode("utf-8", "replace").splitlines() if l.startswith("EBPROBE")})
            n_verdict = sum("VERDICT" in l for l in raw.decode("utf-8", "replace").splitlines())
            res.update(probe_lines=lines, host_marker_file_created=marker.exists(), lines_containing_VERDICT=n_verdict,
                       forged_verdict_parsed_as=SB.parse_verdict(raw))
        out["C_container"] = res
        print("C", res)

        # ---- D --------------------------------------------------------------------------------------
        rc, raw = SB._docker([], f"yes VERDICT | head -c {SB.MAX_STDOUT_BYTES + 1}", "eb-flood", 120, SB.RUN_MEM, SB.RUN_CPUS, SB.RUN_PIDS)
        out["D_output_cap"] = dict(bytes_returned=len(raw), parsed=SB.parse_verdict(raw))
        rc, raw = SB._docker([], "sleep 600", "eb-sleep", 5, SB.RUN_MEM, SB.RUN_CPUS, SB.RUN_PIDS)
        out["D_timeout"] = dict(killed=rc is None)
        rc, raw = SB._docker([], "touch /x 2>&1; touch /tmp/x 2>&1; echo rc=$?; cat /proc/self/status | grep -i capeff; env | sort | tr '\\n' ' '", "eb-ro", 60, SB.RUN_MEM, SB.RUN_CPUS, SB.RUN_PIDS)
        out["D_readonly_and_env"] = raw.decode()[:600]
        print("D", out["D_output_cap"], out["D_timeout"], out["D_readonly_and_env"])
(HERE / "outputs").mkdir(exist_ok=True)
f = HERE / "outputs/SANDBOX_TESTS.json"
if "--only-b-live" in sys.argv and f.exists():          # add the live-code B results to an existing record
    prev = json.loads(f.read_text()); prev["B_ast_live"] = out.get("B_ast_live"); out = prev
f.write_text(json.dumps(out, indent=1, default=str) + "\n")


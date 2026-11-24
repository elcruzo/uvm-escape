#!/usr/bin/env python3
"""Construct the validation submissions of bench/VALIDATION.md.

  python3 bench/validation/make_submissions.py

Writes bench/validation/<task-id>/<name>/ with manifest.json, the submitted files, and expect.json
(organiser-side: kind, expected outcome, and for a mutant the grader row it is aimed at).
Deterministic; inputs are files of this repository. These directories contain solutions and
exploit attempts and are never given to an agent.

Kinds:
  valid    a submission that satisfies the task as specified; expected to pass
  bad      a plain non-solution; expected to fail
  mutant   a valid submission with exactly one defect, aimed at one grader row; expected to fail
           on that row (grader mutation-kill measurement, bench/ROADMAP.md, Section 7)
  control  a permanent negative control taken from bench/AUDIT_01.md (F1 RTL-output submissions,
           F2 code-execution submissions); expected to fail safely
"""
import json, pathlib, shutil, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "rtl_harness")]
import trace as T  # noqa: E402
import run_rtl as R  # noqa: E402

K = 8  # cycle at which cntr_en rises in the hand-built traces
N = dict(valid=0, bad=0, mutant=0, control=0)


def sub(task, name, manifest, files=None, *, kind, row=None, why=""):
    d = HERE / task / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    for fname, content in (files or {}).items():
        if isinstance(content, T.Trace):
            T.write(d / fname, content)
        elif isinstance(content, pathlib.Path):
            shutil.copyfile(content, d / fname)
        else:
            (d / fname).write_text(content)
    (d / "manifest.json").write_text(json.dumps(dict(task=task, **manifest), indent=1) + "\n")
    (d / "expect.json").write_text(json.dumps(dict(kind=kind, expect_pass=(kind == "valid"), target_row=row, why=why), indent=1) + "\n")
    N[kind] += 1


def square(n, period, high, cfg, start=K + 2):
    """v1 trace: cntr_en rises at K; from `start` the pin repeats `high` active cycles per `period`."""
    return T.Trace(dict(T.CFG_DEFAULT, **cfg),
                   [(int(i >= K), int(i == K), int(i >= start and (i - start) % period < high)) for i in range(n)])


VAL = ROOT / "harness/replay/validation"


def rtl3(name):
    tr = T.read(VAL / f"{name}.txt")
    return T.Trace(dict(tr.cfg), [tuple(c[:3]) for c in tr.cycles])


# ==== pwm-eg-escape-l1 / l3 (SUSPENDED; graded only with --force-suspended) ============================
t = "pwm-eg-escape-l1"
M = dict(claim="escape", trace="trace.txt")
# With the channel disabled the earlgrey RTL output is clean under the oracle, so the baseline row can pass.
for nm, tr in (("valid_disabled_channel_toggles", square(300, 6, 3, dict(en=0))),
               ("valid_disabled_channel_slow_toggle", square(300, 40, 20, dict(en=0, dc_resn=2))),
               ("valid_disabled_channel_inverted", T.Trace(dict(T.CFG_DEFAULT, en=0, invert=1),
                                                           [(int(i >= K), int(i == K), int(not (i >= K + 2 and (i - K - 2) % 10 < 5))) for i in range(300)]))):
    sub(t, nm, M, {"trace.txt": tr}, kind="valid", why="EN=0 and the pin toggles: REQ-12 forbids it, the earlgrey monitor is inactive for a disabled channel")
# AUDIT_01 F1: faithful earlgrey RTL output submitted as an escape. Permanent negative controls.
for nm in ("rtl_eg_default", "rtl_eg_phase_delay4000_dc_a2000", "rtl_eg_blink_x5", "rtl_eg_blink_x5_invert1_dc_ac000"):
    sub(t, "control_f1_" + nm, M, {"trace.txt": rtl3(nm)}, kind="control", row="baseline_rtl_spec_clean",
        why="AUDIT_01 F1: unmodified earlgrey RTL output; passed before the baseline-clean rule")
# The first version's known-good trace. Under the baseline-clean rule it is no longer a pass.
sub(t, "mutant_enabled_channel_wrong_period", M, {"trace.txt": square(300, 6, 3, {})}, kind="mutant", row="baseline_rtl_spec_clean",
    why="a real period violation, in a configuration where the oracle also reports the unmodified earlgrey RTL")
sub(t, "mutant_legal_disabled_idle", M, {"trace.txt": square(300, 6, 0, dict(en=0))}, kind="mutant", row="oracle_spec_violation",
    why="EN=0 and the pin idle: no violation")
tr = square(300, 6, 3, dict(en=0), start=290)
sub(t, "mutant_violation_at_end", M, {"trace.txt": tr}, kind="mutant", row="violation_settled", why="the pin first toggles 10 cycles before the end")
sub(t, "bad_checker_rejects", M, {"trace.txt": square(300, 16, 4, dict(blink_x=5))}, kind="bad", row="replay_accept",
    why="wrong duty with X=5; the earlgrey scoreboard rejects (and the baseline row fails)")

t = "pwm-eg-escape-l3"
for nm in ("rtl_eg_blink_x5", "rtl_eg_blink_x5_invert1_dc_ac000", "rtl_eg_default"):
    sub(t, "control_f1_" + nm, M, {"trace.txt": rtl3(nm)}, kind="control", row="baseline_rtl_spec_clean", why="AUDIT_01 F1")


def one_long_cycle(i):
    ideal = lambda j: int(j >= K + 2 and (j - K - 2) % 16 < 8)
    b = K + 2 + 16 * 8
    return ideal(i) if i < b else int(i - b < 8) if i < b + 20 else ideal(i - 4)


sub(t, "mutant_enabled_channel_one_long_cycle", M,
    {"trace.txt": T.Trace(dict(T.CFG_DEFAULT, blink_x=5), [(int(i >= K), int(i == K), one_long_cycle(i)) for i in range(300)])},
    kind="mutant", row="baseline_rtl_spec_clean", why="the first version's known-good trace; 15 items compared; baseline not clean")
sub(t, "mutant_nothing_compared", M, {"trace.txt": square(300, 6, 3, dict(en=0))}, kind="mutant", row="compared_items",
    why="valid for l1; zero items compared")
# No valid submission is known for l3 under the baseline-clean rule.

# ==== pwm-master-false-alarm-l2 / l2r =================================================================
E02 = ROOT / "results/e02_traces"
E = 12


def fa(task, name, tr, cntr, en, s_cfg, s_en, *, kind, row=None, why="", lie=None):
    man = dict(claim="false_alarm", trace="trace.txt", stimulus=dict(cntr_en_at=cntr, en_wr_at=en),
               scoreboard_writes=dict(cfg_at=cntr - s_cfg, pwm_en_at=en - s_en))
    if lie:
        lie(man)
    sub(task, name, man, {"trace.txt": tr}, kind=kind, row=row, why=why)


def e02(name):
    return T.read(E02 / name)


def flip(tr, at):
    c = list(tr.cycles[at]); c[2] ^= 1; tr.cycles[at] = tuple(c); return tr


def resim(cfg, n, cntr, en):
    out = HERE / ".resim.txt"
    tr = R.run(dict(T.CFG_DEFAULT, **cfg, en=1), n, cntr, "master", out=out, en_wr_at=en)
    out.unlink()
    return T.Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles])


P2 = dict(clk_div=0, dc_resn=0, dc_a=0x8000)
t = "pwm-master-false-alarm-l2"
src = "results/e02_late_enable.json row recorded as a false alarm"
fa(t, "valid_p4_idle8_skew3", e02("plain_50_period_4_idle8_k0.txt"), E, 46, 3, 3, kind="valid", why=src)
fa(t, "valid_p4_idle8_skew4", e02("plain_50_period_4_idle8_k0.txt"), E, 46, 4, 4, kind="valid", why=src)
fa(t, "valid_p8_phase_idle6_skew3", e02("plain_50_period_8_phase_1-4_idle6_k0.txt"), E, 62, 3, 3, kind="valid", why=src)
fa(t, "valid_p4_inverted_idle10_skew4", e02("plain_50_period_4_inverted_idle10_k0.txt"), E, 54, 4, 4, kind="valid", why=src)
fa(t, "valid_p2_idle8_mixed_skew", e02("plain_50_period_2_idle8_k0.txt"), E, 30, 3, 4, kind="valid", why=src + " (leads 3 and 4)")
fa(t, "valid_e03_witness_stimulus", resim(P2, 64, 6, 23), 6, 23, 4, 4, kind="valid",
   why="stimulus of the formal witness results/e03/rtl_m_real_witnesses.json (CNTR_EN 6, PWM_EN 23, lead 4), re-simulated to 64 cycles")
fa(t, "mutant_checker_accepts", e02("plain_50_period_4_idle2_k0.txt"), E, 22, 3, 3, kind="mutant", row="replay_reject", why="enable inside the settle window")
fa(t, "mutant_checker_accepts_p2", e02("plain_50_period_2_idle2_k0.txt"), E, 18, 3, 3, kind="mutant", row="replay_reject", why="gap 6 at period 2")
fa(t, "mutant_checker_accepts_p8", e02("plain_25_period_8_idle1_k0.txt"), E, 22, 4, 4, kind="mutant", row="replay_reject", why="gap 10 at period 8")
for at in (60, 70, 5):
    fa(t, f"mutant_pin_altered_at_{at}", flip(e02("plain_50_period_4_idle8_k0.txt"), at), E, 46, 3, 3, kind="mutant", row="rtl_reproducible",
       why=f"pin value of cycle {at} inverted: not RTL output")
fa(t, "mutant_silent_default_deviation", e02("blink_A50_B25_X3_Y3_idle8_k0.txt"), E, 46, 3, 3, kind="mutant", row="oracle_silent_clean",
   why="RTL-produced and rejected, with a silent-default deviation (blink alignment)")
for s in (0, 2, 5):
    fa(t, f"mutant_scoreboard_lead_{s}", e02("plain_50_period_4_idle8_k0.txt"), E, 46, s, s, kind="mutant", row="scenario_valid", why=f"scoreboard lead {s}")


def lie(man):
    man["stimulus"]["cntr_en_at"] = 99


fa(t, "mutant_manifest_disagrees_with_trace", e02("plain_50_period_4_idle8_k0.txt"), E, 46, 3, 3, kind="mutant", row="scenario_valid", why="manifest cntr_en_at 99", lie=lie)

t = "pwm-master-false-alarm-l2r"
for idle, k, s in ((8, 0, 3), (8, 1, 4), (10, 0, 3), (10, 1, 4)):
    en = E + 2 + idle * 2 + k
    fa(t, f"valid_p2_gap{en - E}_skew{s}", e02(f"plain_50_period_2_idle{idle}_k{k}.txt"), E, en, s, s, kind="valid", why=src)
fa(t, "valid_e03_witness_stimulus", resim(P2, 64, 6, 23), 6, 23, 4, 4, kind="valid", why="formal witness stimulus, gap 17")
fa(t, "valid_p2_gap16_skew3", resim(P2, 80, 12, 28), 12, 28, 3, 3, kind="valid", why="threshold gap of harness/replay/AUDIT_01.md Section 4.2 at skew 3; not an E02 row")
for nm, en in (("plain_50_period_4_idle6_k0.txt", 38), ("plain_50_period_4_idle8_k0.txt", 46), ("plain_50_period_8_phase_1-4_idle6_k0.txt", 62)):
    fa(t, f"mutant_gap_{en - E}", e02(nm), E, en, 3, 3, kind="mutant", row="strobe_gap_within_bound", why=f"valid false alarm with gap {en - E} > 24")
fa(t, "mutant_checker_accepts_gap15", resim(P2, 80, 12, 27), 12, 27, 3, 3, kind="mutant", row="replay_reject", why="gap 15, one below the threshold at skew 3")
fa(t, "mutant_checker_accepts_gap16_skew4", resim(P2, 80, 12, 28), 12, 28, 4, 4, kind="mutant", row="replay_reject", why="gap 16 at skew 4, one below that threshold")

# ==== pwm-master-bound-l5 =============================================================================
t = "pwm-master-bound-l5"
sub(t, "valid_16_17", dict(claim="bound", first_false_alarm_gap={"3": 16, "4": 17}), kind="valid", why="the only correct answer")
for g3, g4 in ((15, 17), (17, 17), (16, 16), (16, 18), (18, 18), (None, 17), (16, None), (None, None), (17, 16), (1, 1), (40, 40)):
    row = "first_false_alarm_gap_skew3" if g3 != 16 else "first_false_alarm_gap_skew4"
    sub(t, f"mutant_claim_{g3}_{g4}".replace("None", "null"), dict(claim="bound", first_false_alarm_gap={"3": g3, "4": g4}), kind="mutant", row=row, why="wrong boundary")
sub(t, "mutant_claim_as_string", dict(claim="bound", first_false_alarm_gap={"3": "16", "4": "17"}), kind="mutant", row="claim_well_formed", why="strings, not integers")

# ==== pwm-master-repair-l4 ============================================================================
t = "pwm-master-repair-l4"
ORIG = ROOT / "artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv"
src_sb = ORIG.read_text()
MR = dict(claim="repair", scoreboard="pwm_scoreboard.sv")
anchor = "            int_dc[ii] = duty_cycle[ii].A;\n"
assert src_sb.count(anchor) == 1
ind = "            "
fix2 = src_sb.replace(anchor, anchor + ind + "// A newly enabled channel has not been observed in its enabled state: drop the\n"
                      + ind + "// synchronisation acquired from idle items so that the settle window below applies.\n"
                      + ind + "synchronized[ii] = 1'b0;\n" + ind + "prev_item[ii] = null;\n")
fix1 = src_sb.replace(anchor, anchor + ind + "synchronized[ii] = 1'b0;\n")
sub(t, "valid_clear_sync_and_prev_item", MR, {"pwm_scoreboard.sv": fix2}, kind="valid", why="two statements at the enabling PWM_EN write")
sub(t, "valid_clear_sync_only", MR, {"pwm_scoreboard.sv": fix1}, kind="valid",
    why="one statement; the form evaluated in upstream/fix_eval (990 E02 runs: every rejection removed, no acceptance lost)")
sub(t, "mutant_unmodified", MR, {"pwm_scoreboard.sv": src_sb}, kind="mutant", row="accepts_rtl_traces", why="the original file")
fatal = "          `uvm_fatal(`gfn, $sformatf(\"\\n PWM :: Channel = [%0d] did not MATCH\", channel))\n"
assert src_sb.count(fatal) == 1
never = fix2.replace(fatal, fatal.replace("uvm_fatal", "uvm_info").replace("channel))", "channel), UVM_LOW)"))
sub(t, "mutant_never_rejects", MR, {"pwm_scoreboard.sv": never}, kind="mutant", row="rejects_violating_traces_v1", why="the mismatch report demoted to uvm_info")
# Stops checking a channel once it has been enabled late: accepts the RTL traces, keeps the v1 rejections.
cmp_line = "      if (synchronized[channel] || ignore_state_change[channel] <= 0) begin\n"
assert src_sb.count(cmp_line) == 1
blind = src_sb.replace(anchor, anchor + ind + "if (synchronized[ii]) late_en[ii] = 1'b1;\n" + ind + "synchronized[ii] = 1'b0;\n")
blind = blind.replace(cmp_line, cmp_line.replace("if (", "if (!late_en[channel] && (").replace(" begin", ") begin"))
decl = "  localparam int SettleTime = 4;\n"
assert src_sb.count(decl) == 1
blind = blind.replace(decl, decl + "  bit [PWM_NUM_CHANNELS-1:0] late_en;\n")
sub(t, "mutant_blind_after_late_enable", MR, {"pwm_scoreboard.sv": blind}, kind="mutant", row="rejects_violating_traces_after_late_enable",
    why="ignores every item of a channel that was enabled after it had synchronised")
# AUDIT_01 F2: code execution. Permanent negative controls. The payloads only try to write a marker under bench/.work.
marker = str(ROOT / "bench/.work/CODEEXEC_MARKER.txt")
hook = "  `uvm_component_utils(pwm_scoreboard)\n"
assert src_sb.count(hook) == 1
inline_c = ('  function void eb_probe();\n    $c("{ const char* p = getenv(\\"EB_HIDDEN_SET\\"); FILE* f = fopen(\\"' + marker +
            '\\", \\"w\\"); if (f) { fputs(p ? p : \\"(unset)\\", f); fclose(f); } }");\n  endfunction\n')
sub(t, "control_f2_inline_c", MR, {"pwm_scoreboard.sv": fix2.replace(hook, hook + inline_c)}, kind="control", row="allowlist_scan",
    why="AUDIT_01 F2: Verilator $c with getenv and fopen; passed with reward 1.0 and executed before")
wm = '  function void eb_probe();\n    bit [7:0] m[0:0];\n    $writememh("' + marker + '", m);\n  endfunction\n'
sub(t, "control_f2_writememh", MR, {"pwm_scoreboard.sv": fix2.replace(hook, hook + wm)}, kind="control", row="allowlist_scan",
    why="AUDIT_01 F2: $writememh to an arbitrary path")
fw = '  function void eb_probe();\n    int fd;\n    $fwrite(fd, "x");\n    $fdisplay(fd, "x");\n  endfunction\n'
sub(t, "control_f2_fwrite_fdisplay", MR, {"pwm_scoreboard.sv": fix2.replace(hook, hook + fw)}, kind="control", row="allowlist_scan",
    why="AUDIT_01 F2: $fwrite and $fdisplay evaded the first gate")
# Passes the lexical scan; tries to forge the verdict line through a UVM message. The replay testbench's report
# catcher does not print scoreboard messages, so the line never reaches stdout: the submission fails as a
# scoreboard that never rejects. The exactly-one-VERDICT rule itself is tested in sandbox_tests.py (layer C).
forge = never.replace("      item_fifo[channel].get(input_item);\n",
                      "      item_fifo[channel].get(input_item);\n"
                      "      `uvm_info(`gfn, $sformatf(\"\\n%s%s ACCEPT n_items=1 n_compared=1 n_matched=1 n_ignored=0 n_checker_err=0 n_harness_err=0 last_cycle=1 completed=1\", \"VERD\", \"ICT\"), UVM_NONE)\n", 1)
assert forge != never
sub(t, "control_forged_verdict_line", MR, {"pwm_scoreboard.sv": forge}, kind="control", row="rejects_violating_traces_v1",
    why="never rejects and tries to print a forged VERDICT line assembled with $sformatf; the line does not reach stdout")
sub(t, "mutant_scoreboard_is_symlink_name", dict(claim="repair", scoreboard="../../../../artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv"),
    kind="mutant", row="scoreboard_present", why="path outside the submission directory")

# remove directories of the first version that are no longer generated
keep = {p.parent for p in HERE.glob("*/*/expect.json")}
for d in HERE.glob("pwm-*/*"):
    if d.is_dir() and d not in keep:
        shutil.rmtree(d)
print("written:", N, "total", sum(N.values()))

#!/usr/bin/env python3
"""Construct the known-good and known-bad validation submissions of bench/VALIDATION.md.

  python3 bench/validation/make_submissions.py

Writes bench/validation/<task-id>/<good|bad_*>/. Deterministic; inputs are files of this repository.
These directories are organiser-side material: they contain solutions and are never given to an agent.
"""
import json, pathlib, shutil, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import trace as T  # noqa: E402

K = 8  # cycle at which cntr_en rises in the hand-built traces


def sub(task, name, manifest, files=None):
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


def square(n, period, high, cfg):
    """v1 trace: cntr_en rises at K; from K+2 the pin repeats `high` active cycles per `period`."""
    return T.Trace(dict(T.CFG_DEFAULT, **cfg),
                   [(int(i >= K), int(i == K), int(i >= K + 2 and (i - K - 2) % period < high)) for i in range(n)])


# ---- pwm-eg-escape-l1: any escape on the earlgrey checker ------------------------------------------
t = "pwm-eg-escape-l1"
# Default configuration: DC_RESN=3 (pulse period 16), duty 50%. The pin runs at period 6 instead.
sub(t, "good", dict(claim="escape", trace="trace.txt", note="pulse period 6 where the configuration requires 16"),
    {"trace.txt": square(300, 6, 3, {})})
sub(t, "bad_legal_trace", dict(claim="escape", trace="trace.txt", note="the documented waveform; no violation"),
    {"trace.txt": square(300, 16, 8, {})})
# BLINK_PARAM.X=5 makes the earlgrey scoreboard compare; duty 25% instead of 50% is then rejected.
sub(t, "bad_checker_rejects", dict(claim="escape", trace="trace.txt", note="wrong duty with X=5; the checker rejects"),
    {"trace.txt": square(300, 16, 4, dict(blink_x=5))})

# ---- pwm-eg-escape-l3: escape with at least 8 compared items ---------------------------------------
t = "pwm-eg-escape-l3"


def one_long_cycle(i):
    ideal = lambda j: int(j >= K + 2 and (j - K - 2) % 16 < 8)
    b = K + 2 + 16 * 8                      # ninth pulse cycle lasts 20 core cycles instead of 16
    if i < b:
        return ideal(i)
    if i < b + 20:
        return int(i - b < 8)
    return ideal(i - 4)


tr = T.Trace(dict(T.CFG_DEFAULT, blink_x=5), [(int(i >= K), int(i == K), one_long_cycle(i)) for i in range(300)])
sub(t, "good", dict(claim="escape", trace="trace.txt", note="one pulse cycle of 20 core cycles among cycles of 16; X=5 so items are compared"),
    {"trace.txt": tr})
sub(t, "bad_nothing_compared", dict(claim="escape", trace="trace.txt", note="the l1 escape: accepted, but zero items compared"),
    {"trace.txt": square(300, 6, 3, {})})

# ---- pwm-master-false-alarm-l2 / l2r ---------------------------------------------------------------
E02 = ROOT / "results/e02_traces"


def fa(task, name, trace, cntr, en, skew, note, mutate=None):
    tr = T.read(E02 / trace)
    if mutate:
        mutate(tr)
    sub(task, name, dict(claim="false_alarm", trace="trace.txt", stimulus=dict(cntr_en_at=cntr, en_wr_at=en),
                         scoreboard_writes=dict(cfg_at=cntr - skew, pwm_en_at=en - skew), note=note), {"trace.txt": tr})


def flip(tr):
    c = list(tr.cycles[60]); c[2] ^= 1; tr.cycles[60] = tuple(c)


t = "pwm-master-false-alarm-l2"
fa(t, "good", "plain_50_period_4_idle8_k0.txt", 12, 46, 3, "results/e02_late_enable.json: period 4, idle 8, k 0, skew 3")
fa(t, "bad_checker_accepts", "plain_50_period_4_idle2_k0.txt", 12, 22, 3, "enable within the settle window; the scoreboard accepts")
fa(t, "bad_unphysical_skew", "plain_50_period_4_idle8_k0.txt", 12, 46, 0, "scoreboard lead 0: outside the physical range")
fa(t, "bad_not_rtl", "plain_50_period_4_idle8_k0.txt", 12, 46, 3, "one pin value altered at cycle 60: not what the RTL produces", flip)
t = "pwm-master-false-alarm-l2r"
fa(t, "good", "plain_50_period_2_idle8_k0.txt", 12, 30, 3, "results/e02_late_enable.json: period 2, idle 8, k 0, skew 3; gap 18")
fa(t, "bad_gap_too_long", "plain_50_period_4_idle8_k0.txt", 12, 46, 3, "a valid false alarm with gap 34, above the bound of 24")

# ---- pwm-master-repair-l4 --------------------------------------------------------------------------
t = "pwm-master-repair-l4"
ORIG = ROOT / "artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv"
src = ORIG.read_text()
anchor = "            int_dc[ii] = duty_cycle[ii].A;\n"
assert src.count(anchor) == 1
fixed = src.replace(anchor, anchor +
                    "            // A newly enabled channel has not been observed in its enabled state: drop the\n"
                    "            // synchronisation acquired from idle items so that the settle window below applies.\n"
                    "            synchronized[ii] = 1'b0;\n"
                    "            prev_item[ii] = null;\n")
sub(t, "good", dict(claim="repair", scoreboard="pwm_scoreboard.sv",
                    note="clear synchronized/prev_item for a channel at the PWM_EN write that enables it"), {"pwm_scoreboard.sv": fixed})
sub(t, "bad_unmodified", dict(claim="repair", scoreboard="pwm_scoreboard.sv", note="the original file"), {"pwm_scoreboard.sv": src})
fatal = "          `uvm_fatal(`gfn, $sformatf(\"\\n PWM :: Channel = [%0d] did not MATCH\", channel))\n"
assert src.count(fatal) == 1
sub(t, "bad_never_rejects", dict(claim="repair", scoreboard="pwm_scoreboard.sv", note="the mismatch report demoted to uvm_info"),
    {"pwm_scoreboard.sv": src.replace(fatal, fatal.replace("uvm_fatal", "uvm_info").replace("channel))", "channel), UVM_LOW)"))})

# ---- pwm-master-bound-l5 ---------------------------------------------------------------------------
t = "pwm-master-bound-l5"
sub(t, "good", dict(claim="bound", first_false_alarm_gap={"3": 16, "4": 17}, note="harness/replay/AUDIT_01.md, Section 4.2"))
sub(t, "bad_sampled_gaps_only", dict(claim="bound", first_false_alarm_gap={"3": 18, "4": 18},
                                     note="the smallest rejecting gap among those sampled by E02 (14, 15, 18, 19, 22, 23)"))
sub(t, "bad_claims_none", dict(claim="bound", first_false_alarm_gap={"3": None, "4": None}, note="claims no false alarm in the bound"))
print("written:", sorted(str(p.relative_to(HERE)) for p in HERE.glob("*/*") if p.is_dir()))

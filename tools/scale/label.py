"""Labelling rule of the ESCAPE corpus, revision 3 (docs/SCALE_PLAN.md, Section 5.4).

Revision 3 applies docs/AUDIT_SCALE_PILOT_02.md, Section 10: the accepted violations are split by
whether ANY violating line is carried by an item the real scoreboard compared and matched (C1),
not by the item that carries the first violation only; runs whose only deviation is a one-clock
delay of the pin at CLK_DIV >= 1 form the class M-SUBBEAT, which docs/AUDIT_E05.md, Section 2.2,
refuted as an escape class, and are outside every escape count (C4); accepted violations without
any monitor item are a label of their own (C11); a run whose trace depends on the value of an
uninitialised register is invalid (C5).

The rule is a pure function of one run record and of the baseline record. First match decides.

Baseline (design = "base"):
  excluded:<reason>           invalid | cfg_oob | replay_timeout | bench_timeout | scn_oob
  excluded:rtl_spec_violation specification violation under the calibrated oracle setting
  agreed_legal                real classes ACCEPT
  false_alarm_candidate       real classes REJECT, both oracle layers clean. A candidate, not a
                              result: nothing is established in the dvsim bench and the PWM oracle
                              revision is unaudited.
  rejected_unflagged          real classes REJECT, silent layer not clean

Mutant:
  excluded:invalid            x or z on an observed signal; simulation incomplete; harness error;
                              or the trace differs when a random value is deposited on a register
                              that is uninitialised at reset release (flag init_dependent)
  not_activated               trace identical to the baseline trace of the configuration
  excluded:cfg_oob | baseline_unclean | baseline_rejected | baseline_excluded | replay_timeout
  bench_timeout               the sequence's wait for a design event does not return (PATTGEN:
                              intr_done never rises); the bench fails the test by time-out
  seq_not_producible          the mutant makes the sequence-side actions unproducible
  agreed_legal                no specification violation, real classes ACCEPT
  rejected_unflagged          no specification violation, real classes REJECT
  m_subbeat                   specification violation flagged by the oracle; the pin equals the
                              baseline pin delayed by one clock at CLK_DIV >= 1 with the counter
                              start unchanged. Class M-SUBBEAT: NOT an escape and not a detection;
                              reported in its own class with the replay verdict.
  excluded:race_dependent     specification violation, race flag set (accepted or rejected)
  detected                    specification violation, real classes REJECT
  accepted_no_item            ACCEPT and the monitor published no item at all
  escape_matched              ACCEPT; PWM: a violating line is carried by an item the scoreboard
                              compared and matched. PATTGEN: the one item of the pattern was
                              compared and matched (the item does not carry the violation: the
                              violation lies in pin behaviour the monitor does not sample).
  escape_unmatched            ACCEPT; an item at or after the first violation was compared, and no
                              violating line is carried by a matched item (PWM only)
  accepted_uncompared         ACCEPT; no item at or after the first violation was compared
  excluded:compare_not_located  per-item decisions not consistent with the counters
"""
from __future__ import annotations

REVISION = 3
ESCAPES = ("escape_matched", "escape_unmatched")
ACCEPTED_OTHER = ("accepted_uncompared", "accepted_no_item")
FLAGGED = ESCAPES + ACCEPTED_OTHER + ("detected",)
LABELS = list(FLAGGED) + ["m_subbeat", "bench_timeout", "seq_not_producible", "rejected_unflagged",
                          "false_alarm_candidate", "agreed_legal", "not_activated"]


def base_label(r: dict) -> str:
    f = r["flags"]
    if r.get("invalid"):
        return "excluded:invalid"
    if f.get("cfg_oob"):
        return "excluded:cfg_oob"
    v = r["real"]["verdict"]
    if v == "TIMEOUT":
        return "excluded:replay_timeout"
    if v not in ("ACCEPT", "REJECT"):
        return "excluded:invalid"
    if f.get("bench_timeout"):
        return "excluded:bench_timeout"
    if f.get("scn_oob"):
        return "excluded:scn_oob"
    o = r["oracle"]
    if o["calibrated_req_ids"]:
        return "excluded:rtl_spec_violation"
    if v == "ACCEPT":
        return "agreed_legal"
    return "false_alarm_candidate" if not o["silent_viol"] else "rejected_unflagged"


def label(r: dict, base: dict | None) -> str:
    if r["design"] == "base":
        return base_label(r)
    f = r["flags"]
    if r.get("invalid") or f.get("init_dependent"):
        return "excluded:invalid"
    if not r["activated"]:
        return "not_activated"
    if f.get("cfg_oob"):
        return "excluded:cfg_oob"
    bl = base_label(base)
    if bl != "agreed_legal":
        return {"excluded:rtl_spec_violation": "excluded:baseline_unclean", "false_alarm_candidate": "excluded:baseline_rejected",
                "rejected_unflagged": "excluded:baseline_rejected"}.get(bl, "excluded:baseline_excluded")
    v = r["real"]["verdict"]
    if v == "TIMEOUT":
        return "excluded:replay_timeout"
    if v not in ("ACCEPT", "REJECT"):
        return "excluded:invalid"
    if f.get("bench_timeout"):
        return "bench_timeout"
    if f.get("scn_oob"):
        return "seq_not_producible"
    o = r["oracle"]
    if not o["spec_viol"]:
        return "agreed_legal" if v == "ACCEPT" else "rejected_unflagged"
    if f.get("subbeat"):
        return "m_subbeat"
    if f.get("race"):
        return "excluded:race_dependent"
    if v == "REJECT":
        return "detected"
    if not (r["real"].get("n_items") or 0):
        return "accepted_no_item"
    c = r.get("covering")
    if c is None:
        return "excluded:compare_not_located"
    if c == "none_compared":
        return "accepted_uncompared"
    m = r.get("matched_violation")
    if m is None:                       # PATTGEN: one item per pattern, compared and matched
        return "escape_matched"
    return "escape_matched" if m else "escape_unmatched"

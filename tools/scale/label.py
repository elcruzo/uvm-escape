"""Labelling rule of the ESCAPE corpus, revision 2 (docs/SCALE_PLAN.md, Section 5.4).

Revision 2 applies the corrections of docs/AUDIT_SCALE_PILOT.md, Section 11: bench time-outs and
out-of-order sequences caused by a mutant are labels of their own (R2); the race rule is applied
to detections as well as to acceptances (R3); `escape` is split by the disposition of the item
that carries the violation (R5).

The rule is a pure function of one run record and of the baseline record (unmodified RTL, same
version, same configuration and schedule). The first matching row decides.

Baseline (design = "base"):
  excluded:<reason>           invalid | cfg_oob | replay_timeout | bench_timeout | scn_oob
  excluded:rtl_spec_violation specification violation under the calibrated oracle setting
  agreed_legal                real classes ACCEPT
  false_alarm                 real classes REJECT, both oracle layers clean (silent layer read under
                              the calibrated setting)
  rejected_unflagged          real classes REJECT, silent layer not clean

Mutant:
  excluded:invalid            x or z on an observed signal, simulation incomplete, harness error
  not_activated               trace identical to the baseline trace of the configuration
  excluded:cfg_oob
  excluded:baseline_unclean | baseline_rejected | baseline_excluded
  excluded:replay_timeout     the replay process timed out
  bench_timeout               the sequence's wait for a design event does not return within the
                              trace (PATTGEN: intr_done never rises). In the bench the test ends by
                              time-out and fails (docs/AUDIT_E06.md, class E6): a detection by the
                              bench, not by the scoreboard. The oracle verdict is stored beside it.
  seq_not_producible          the mutant makes the sequence-side actions fall in an order the
                              sequence cannot produce (replay planner: sequence_order_ok = false);
                              the scoreboard verdict of such a replay is not a bench verdict.
  agreed_legal                no specification violation, real classes ACCEPT
  rejected_unflagged          no specification violation, real classes REJECT
  excluded:race_dependent     specification violation, race flag set (accepted or rejected)
  detected                    specification violation, real classes REJECT
  escape_covering             ACCEPT; the item that carries the first violation was compared
  escape_later                ACCEPT; the carrying item was ignored and a later item was compared
  accepted_uncompared         ACCEPT; no item at or after the violation was compared
  excluded:compare_not_located  per-item decisions not consistent with the counters
"""
from __future__ import annotations

LABELS = ["escape_covering", "escape_later", "accepted_uncompared", "detected", "bench_timeout", "seq_not_producible",
          "rejected_unflagged", "false_alarm", "agreed_legal", "not_activated"]
ESCAPES = ("escape_covering", "escape_later")
FLAGGED = ("escape_covering", "escape_later", "accepted_uncompared", "detected")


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
    return "false_alarm" if not o["silent_viol"] else "rejected_unflagged"


def label(r: dict, base: dict | None) -> str:
    if r["design"] == "base":
        return base_label(r)
    f = r["flags"]
    if r.get("invalid"):
        return "excluded:invalid"
    if not r["activated"]:
        return "not_activated"
    if f.get("cfg_oob"):
        return "excluded:cfg_oob"
    bl = base_label(base)
    if bl != "agreed_legal":
        return {"excluded:rtl_spec_violation": "excluded:baseline_unclean", "false_alarm": "excluded:baseline_rejected",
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
    if f.get("race"):
        return "excluded:race_dependent"
    if v == "REJECT":
        return "detected"
    c = r.get("covering")
    if c is None:
        return "excluded:compare_not_located"
    return {"covering_compared": "escape_covering", "later_compared": "escape_later", "none_compared": "accepted_uncompared"}[c]

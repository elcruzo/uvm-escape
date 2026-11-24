"""Labelling rule of the ESCAPE corpus (docs/SCALE_PLAN.md, item 4).

The rule is a pure function of one run record and of the baseline record (unmodified RTL, same
version, same configuration and schedule). It encodes the conditions the audits enforce
(docs/AUDIT_E04.md, docs/AUDIT_E05.md, docs/AUDIT_E06.md; docs/RESULTS_E05.md 3.7.2;
docs/RESULTS_E06.md 3.0 and 3.4.1).

Labels:
  escape               mutant; trace differs from the baseline; specification-layer violation under
                       the default reading (every parameter set of the version); baseline
                       specification-clean (calibrated setting) and accepted by the real classes;
                       real classes ACCEPT; a compared item at or after the first violation; not
                       race-dependent.
  accepted_uncompared  as escape, except that no compared item lies at or after the first
                       violation (the checker did not look). Reported separately, never as escape.
  detected             mutant; violation as above; baseline valid; real classes REJECT.
  rejected_unflagged   real classes REJECT a trace on which the specification layer is clean and
                       which is not a false alarm: a mutant trace (the output is not that of the
                       real RTL), or a baseline trace with a silent-layer deviation.
  false_alarm          unmodified RTL; both oracle layers clean; real classes REJECT.
  agreed_legal         specification layer clean and real classes ACCEPT (baseline or activated
                       mutant).
  not_activated        mutant; trace identical to the baseline trace of the configuration.
  excluded:<reason>    invalid (x or z on an observed signal, simulation incomplete, harness error) |
                       timeout (replay time-out, or the sequence's wait for a design event does not
                       return within the trace: the bench ends by test time-out) | cfg_oob | scn_oob | race_dependent | baseline_unclean |
                       baseline_rejected | baseline_excluded | compare_not_located | rtl_spec_violation
Order of the tests: the first matching row decides.
"""
from __future__ import annotations

LABELS = ["escape", "accepted_uncompared", "detected", "rejected_unflagged", "false_alarm", "agreed_legal",
          "not_activated"]
EXCLUSIONS = ["invalid", "timeout", "cfg_oob", "scn_oob", "race_dependent", "baseline_unclean", "baseline_rejected",
              "baseline_excluded", "compare_not_located", "rtl_spec_violation"]


def _own_exclusion(r):
    if r.get("invalid"):
        return "invalid"
    if r["flags"].get("cfg_oob"):
        return "cfg_oob"
    v = r["real"]["verdict"]
    if v == "TIMEOUT" or r["flags"].get("timeout"):
        return "timeout"
    if v not in ("ACCEPT", "REJECT"):
        return "invalid"
    if r["flags"].get("scn_oob"):
        return "scn_oob"
    return None


def label(r: dict, base: dict | None) -> str:
    """r: run record with keys design, activated, invalid, flags, oracle, real, cmp_at_or_after_viol.
    base: the baseline record of the same configuration (None when r is the baseline)."""
    ex = _own_exclusion(r)
    if r["design"] == "base":
        if ex:
            return "excluded:" + ex
        o, v = r["oracle"], r["real"]["verdict"]
        if o["calibrated_req_ids"]:
            return "excluded:rtl_spec_violation"
        if v == "ACCEPT":
            return "agreed_legal"
        return "false_alarm" if not o["silent_viol"] else "rejected_unflagged"
    if r.get("invalid"):
        return "excluded:invalid"
    if not r["activated"]:
        return "not_activated"
    if ex:
        return "excluded:" + ex
    bl = label(base, None)
    if bl == "excluded:rtl_spec_violation":
        return "excluded:baseline_unclean"
    if bl in ("false_alarm", "rejected_unflagged"):
        return "excluded:baseline_rejected"
    if bl != "agreed_legal":
        return "excluded:baseline_excluded"
    o, v = r["oracle"], r["real"]["verdict"]
    if not o["spec_viol"]:
        return "agreed_legal" if v == "ACCEPT" else "rejected_unflagged"
    if v == "REJECT":
        return "detected"
    if r["flags"].get("race"):
        return "excluded:race_dependent"
    c = r.get("cmp_at_or_after_viol")
    if c is None:
        return "excluded:compare_not_located"
    return "escape" if c else "accepted_uncompared"

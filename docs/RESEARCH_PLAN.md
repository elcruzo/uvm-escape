# Research plan — Active Formal Checker Conformance

## Question
Given a production UVM checker (monitor + scoreboard) and an *independently* formalised
specification, can bounded formal search generate traces — including traces no regression produces —
on which the checker is

* **unsound**: accepts a spec-violating trace (a *scoreboard escape*), or
* **incomplete**: rejects a spec-legal trace (a false alarm)?

## Positioning vs. prior art
*Verify the Verifier* (arXiv:2611.26588v1, 19 Nov 2026) uses an LLM to cross-check **existing passing
regression traces** of 4 OpenTitan IPs against the documentation, turns each anomaly into
assertions, and uses JasperGold to qualify them (counterexample on the mutant, non-vacuous proof
on the reference RTL). Each counterexample is replayed as a directed UVM test. On a benchmark of
68 candidate escapes built from BugGen mutants it confirms 41 (PWM 15/24, PATTGEN 8/16,
SPI Host 14/16, CSRNG 4/12) and reproduces 36 in simulation with the scoreboard passing
(verified against the paper text, `docs/PRIOR_ART_VERIFIED.md`). Its stated scope limit:
"Activating a non-activated mutant would require new stimulus, which is outside the scope of this
work: the framework inspects the regression tests the team already runs." Its off-regression
traces are counterexamples to anomaly-derived assertions on a supplied mutant. Our contribution
is the complement: the checker itself is the artifact under verification, its acceptance set is
searched exhaustively within a bound against a fixed oracle, and the search does not start from
a mutant or from a regression trace.

Differentiation that survives the verified reading:

1. The checker is modelled formally and is itself the object of search; the prior art has no
   formal model of the scoreboard.
2. No mutant is required: the search ranges over all pin behaviours within the bound, not over
   counterexamples to assertions on a supplied mutant.
3. Both directions are searched: acceptance of forbidden behaviour and rejection of permitted
   behaviour; the prior art addresses the first only.
4. A search that finds nothing yields a bounded guarantee for the stated configuration space.
5. The oracle is fixed in advance and audited, not generated per anomaly by an LLM.

Under item 2, the production of traces outside the regression is NOT by itself a point of
novelty, because the prior art also produces off-regression directed tests.

## Platforms
| Priority | Platform | Role |
|---|---|---|
| 1 | OpenTitan PWM | primary benchmark |
| 2 | OpenTitan SPI Host / PATTGEN / CSRNG | generalisation; same IPs as prior art |
| 3 | FeSens openTPU | secondary accelerator case study |
| – | UCSB OpenTPU | excluded for now |

## Method (PWM, v1)
Product machine per channel, all synthesizable SV, checked with SymbiYosys BMC:

```
            free inputs: static config, cntr_en rise time, start_cntr, pwm pin (per cycle)
                 │
     ┌───────────┴────────────┐
 spec oracle (docs only)   checker model (faithful port of monitor+scoreboard)
     │ spec_viol               │ chk_err
     └──────────┬──────────────┘
      unsound: spec_viol ∧ ¬chk_err    incomplete: chk_err ∧ ¬spec_viol
```

Fidelity chain (each link MUST be checked before a result is claimed; none is established yet —
see docs/SELF_REVIEW_01.md):
1. Spec oracle ⇐ documentation only. This makes it independent of the *checker*; it is not
   independent of the *design* (docs were written by the RTL authors), and the agent's brief was
   written by someone who had read the RTL (SELF_REVIEW_01 M1).
2. Spec oracle vs. real RTL: the RTL should be legal; disagreements are triaged as RTL bug vs. spec ambiguity.
3. Checker port vs. the **real, unmodified** UVM monitor/scoreboard classes (replay engine).
4. Every formal counterexample is replayed through the real UVM classes and through the oracle.
5. Escapes are then *realised*: an RTL mutant that produces the counterexample and passes the
   real checker.

## Two checker versions (natural experiment)
* `earlgrey_1.0.0` — commit lowRISC/opentitan@5f6c2406 on the earlgrey_1.0.0 release *branch*
  (not a tag). The prior-art paper cites it as "release tag earlgrey_1.0.0, commit 5f6c2406"
  (its reference [13]; verified). Its
  scoreboard only compares items whose period matches the prediction and whose active/inactive
  counts are non-zero (the paper: "skips pulses with 0% and 100% duty cycles, and silently
  discards any pulse whose period differs from the expected one"). Its `phase` field
  is compared but is computed from the period on both sides, so PHASE_DELAY is never checked.
* `master` (lowRISC/opentitan@d19cc6e4) — scoreboard rewritten Dec 2024–Jan 2025; it now compares
  phase and does not filter on period. The paper's PWM ground truth therefore does **not** describe
  current master. Open question: what residual gaps does master have?

Early structural observation (hypothesis, to be tested): on master the monitor's time reference is
the DUT-internal `clr_phase_cntr` (dv/tb.sv:61), and the monitor's clk_div/resolution/invert come
from the sequence, not the DUT. A fault that shifts the DUT's counter start and output together
moves the checker's reference with the fault (oracle anchoring).

## Success criteria for the PWM benchmark
| Criterion | Pass |
|---|---|
| Known earlgrey defects rediscovered automatically | counterexamples for period-filter and 0%/100% skip |
| Off-regression | counterexample trace not produced by any regression vseq configuration |
| Replay-confirmed | real UVM classes ACCEPT (escape) / REJECT (false alarm) the trace |
| Oracle-confirmed | docs-only oracle flags violation (escape) / no violation (false alarm) |
| Realised | RTL mutant reproduces the escape end-to-end |
| Master | either new escapes found, or bounded proof of no escape within stated bounds/config space |

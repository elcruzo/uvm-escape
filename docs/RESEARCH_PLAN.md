# Research plan — Active Formal Checker Conformance

## Question
Given a production UVM checker (monitor + scoreboard) and an *independently* formalised
specification, can bounded formal search generate traces — including traces no regression produces —
on which the checker is

* **unsound**: accepts a spec-violating trace (a *scoreboard escape*), or
* **incomplete**: rejects a spec-legal trace (a false alarm)?

## Positioning vs. prior art
*Verify the Verifier* (arXiv:2611.26588, Nov 2026) uses an LLM to cross-check **existing passing
regression traces** of 4 OpenTitan IPs (figures below are secondhand, from an automated summary
of the paper, not yet checked against the PDF: PWM 15/24, PATTGEN 8/16, SPI Host 14/16, CSRNG 4/12 confirmed
escapes), using JasperGold to confirm LLM-generated assertions. Its own stated limitation: "the framework
cannot activate new behavior". Our contribution is the complement: the checker itself is the artifact
under verification, the stimulus space is searched exhaustively within a bound, and the search is not
restricted to mutants or to regression traces.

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
  (not a tag), reported (secondhand) as the version the prior-art paper studied. Its
  scoreboard only compares items whose period matches the prediction and whose active/inactive
  counts are non-zero (the paper's "skips 0%/100%, discards period mismatches"). Its `phase` field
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

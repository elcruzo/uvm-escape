---
id: "f1-csrng-eg-any-provisional"
family: "F1"
ip: "csrng"
version: "eg"
split: "provisional"
status: "provisional"
open_book: true
checker: "OpenTitan CSRNG scoreboard (control conformance), earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"
grader: "none: provisional instances are refused by bench/graders/grade.py"
params: {"region": "grammar of harness/csrng/SCENARIO.md", "min_compared_after": 1}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Find an escape on the eg CSRNG checker (draft)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

> **PROVISIONAL.** docs/RESULTS_E08.md is not audited. Admission requires: an independent audit of E08; an IP adapter (bench/graders/ip_csrng.py) with trace labelling, the calibrated oracle setting and the rule that an escape is compared at or after the first violation and is not order-dependent; at least two valid and four adversarial submissions per instance. The grader refuses this instance. It is excluded from every count of validated instances.

Family F1 (escape). Checker under test: OpenTitan CSRNG scoreboard (control conformance), earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406.

## 1. Brief

Draft of an instance of this family on a target whose experiment is not audited. The submission format and the acceptance rows are those of the family
(`bench/DESIGN.md`, Section 4); the parameters below are drafts.

```
{
 "region": "grammar of harness/csrng/SCENARIO.md",
 "min_compared_after": 1
}
```

Source of the draft parameters (secondhand): RESULTS_E08 3.0 (escape rule), mechanisms K1 to K4 (confirmed by the report itself only).

## Inputs

The workspace contains exactly the following, and nothing else of the repository:

- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)

Withheld: not yet defined.

## Reward

Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).
Three attempts per setup. A run that ends without a submission directory scores 0.

## Grader

```
none: provisional instances are refused by bench/graders/grade.py
```

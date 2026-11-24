---
id: "f3-spihost-eg-timing-provisional"
family: "F3"
ip: "spi_host"
version: "eg"
split: "provisional"
status: "provisional"
open_book: true
checker: "OpenTitan SPI Host monitor + scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"
grader: "none: provisional instances are refused by bench/graders/grade.py"
params: {"region": {"mode": "Standard", "csaat": [0, 0], "len": [0, 3], "clkdiv": [0, 1], "csnlead": [0, 3], "csntrail": [0, 3], "csnidle": [0, 3]}, "n_hidden_configurations": 16, "min_rate": 0.5, "max_changed_lines": 40}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Realise an escape of the eg SPI Host checker as an RTL fault (draft)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

> **PROVISIONAL.** docs/RESULTS_E07.md is not audited. Admission requires: an independent audit of E07; an IP adapter (bench/graders/ip_spi_host.py) with the calibrated oracle setting (DOC_VERSION per checker version, default parameters) and the baseline rule; at least two valid and four adversarial submissions per instance. The grader refuses this instance. It is excluded from every count of validated instances.

Family F3 (escape realised as an RTL fault). Checker under test: OpenTitan SPI Host monitor + scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406.

## 1. Brief

Draft of an instance of this family on a target whose experiment is not audited. The submission format and the acceptance rows are those of the family
(`bench/DESIGN.md`, Section 4); the parameters below are drafts.

```
{
 "region": {
  "mode": "Standard",
  "csaat": [
   0,
   0
  ],
  "len": [
   0,
   3
  ],
  "clkdiv": [
   0,
   1
  ],
  "csnlead": [
   0,
   3
  ],
  "csntrail": [
   0,
   3
  ],
  "csnidle": [
   0,
   3
  ]
 },
 "n_hidden_configurations": 16,
 "min_rate": 0.5,
 "max_changed_lines": 40
}
```

Source of the draft parameters (secondhand): RESULTS_E07 3.4 (mutants lead_ignored, trail_ignored, clkdiv_ignored, oe_open_drain, oe_sd32_on, active_stuck0; rates per 200 configurations).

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

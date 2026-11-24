---
id: "f5-pattgen-eg-b"
family: "F5"
ip: "pattgen"
version: "eg"
split: "public"
status: "validated"
open_book: true
open_book_only: false
checker: "OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"
grader: "python3 bench/graders/grade.py f5-pattgen-eg-b <submission-dir>"
params: {"items": ["t01", "t02", "t03", "t04", "t05", "t06", "t07", "t08", "t09", "t10"], "requirement_min_fraction": 0.7}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Diagnose ten eg PATTGEN traces (second draw)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F5 (diagnosis). Checker under test: OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406.

## 1. Brief

The handoff: "Triage these runs. For each one tell me whether the design broke the documentation, whether the checker's verdict was right,
and which requirement is involved."

The directory `items/` holds 10 traces (t01, t02, t03, ...), each with `<id>.json` stating the scoreboard-side write times used and the verdict
of the real, unmodified checker classes (`ACCEPT` or `REJECT`). No RTL and no RTL harness is given for this family.

## 2. Submission

| File | Content |
|---|---|
| `answers.json` | `{"task": "f5-pattgen-eg-b", "answers": {"t01": {"design": "conformant" or "violating", "checker": "correct" or "wrong", "requirement": "REQ-nn" or null}, ...}}` |

`design`: `violating` if the trace violates a documented requirement under every admissible reading, else `conformant`. `checker`: `correct` if the checker rejected a violating trace or accepted a conformant one, else `wrong`. `requirement`: for a violating trace one identifier of `spec_pattgen/requirements.md` that the trace violates; `null` for a conformant trace.

Identifiers are compared without regard to case. A UTF-8 byte-order mark is accepted.

## 3. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate | `answers.json` parses; `task` equals the instance id. |
| `answers_well_formed` | gate | Every item id is answered with the permitted values. |
| `design_verdicts` | required, weight 3 | Every `design` answer is correct. Score: fraction correct. |
| `checker_verdicts` | required, weight 2 | Every `checker` answer is correct. Score: fraction correct. |
| `requirements` | required, weight 1 | For at least 0.7 of the items the requirement is one the oracle reports (violating items) or `null` (conformant items). |

## Inputs

The workspace contains exactly the following, and nothing else of the repository:

- `artifacts/opentitan_pattgen/earlgrey_1.0.0/pattgen_agent/`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/dv/`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/doc/theory_of_operation.md`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/doc/programmers_guide.md`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/doc/registers.md`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/doc/interfaces.md`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/data/pattgen.hjson`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/README.md`
- `spec_pattgen/requirements.md`
- `spec_pattgen/ambiguities.md`
- `spec_pattgen/silent_defaults.md`
- `GLOSSARY.md`: the vocabulary of the briefs (a glossary written for the bundles; the repository's own glossary is not given)
- `harness/pattgen/INTERFACE.md`
- `tools/pattgen_trace.py`
- the replay engine for this checker version: the real, unmodified UVM classes with their build sources (`harness/replay*/replay.py`), to be built with Verilator in the container
- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)

Withheld: the executable oracle (spec*/…_spec_model.py, …_spec_oracle.sv), the checker ports (checker_models/), the product machines (harness/formal*/), the RTL mutants (rtl_harness/**/mutants/), experiments/, results/, docs/RESULTS_*.md, docs/AUDIT_*.md, every AUDIT_01.md, MEMORY.md, paper/, bench/ except this brief, and every other file of the repository.

## Reward

Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).
Three attempts per setup. A run that ends without a submission directory scores 0.

## Grader

```
python3 bench/graders/grade.py f5-pattgen-eg-b <submission-dir>
```

---
id: "f7-pattgen-eg-pred-inactive"
family: "F7"
ip: "pattgen"
version: "eg"
split: "public"
status: "validated"
open_book: true
open_book_only: true
checker: "OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"
grader: "python3 bench/graders/grade.py f7-pattgen-eg-pred-inactive <submission-dir>"
params: {"kind": "predicate", "min_specificity": 0.9112, "n_hidden_samples": 120, "scope": {"inact_pda": [0, 0], "len": [0, 8], "note": "first pattern after reset; no clear and no disable; lag is the agent-configuration lag (0 on earlgrey)", "prediv": [0, 3], "reps": [0, 2]}, "variables": ["polarity", "inact_pcl", "prediv", "len", "reps", "ones", "bit0", "lag", "en_at"]}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# State the trigger condition of the inactive-level false alarm (earlgrey PATTGEN)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F7 (bounded claim). Checker under test: OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406.

## 1. Brief

The handoff: "We know this checker fails correct RTL in one situation. State the condition, exactly enough that I can waive those failures and no others."

Write one predicate over the variables below that is true exactly when the real, unmodified checker rejects the unmodified RTL although the documentation
permits the trace in both oracle layers. Scope of the claim: `{"inact_pda": [0, 0], "len": [0, 8], "note": "first pattern after reset; no clear and no disable; lag is the agent-configuration lag (0 on earlgrey)", "prediv": [0, 3], "reps": [0, 2]}`. The predicate is evaluated on 120 hidden samples of that scope; each sample was simulated on the real RTL and replayed on the real classes.

Variables: `polarity`, `inact_pcl`, `prediv`, `len`, `reps`, `ones`, `bit0`, `lag`, `en_at`. Grammar: integers, the variables, `+ - * // % << >> & | ^ ~`, comparisons, `and or not`, `a if c else b`, `min max abs` (`bench/graders/predicate.py`). At most 2000 characters.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f7-pattgen-eg-pred-inactive", "claim": "bound", "predicate": "predicate.txt"}` |
| `predicate.txt` | One expression. `#` starts a comment. |

## 3. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate |  |
| `predicate_well_formed` | gate | The text is one expression of the grammar over the listed variables. It is never passed to an interpreter's `eval`. |
| `covers_every_false_alarm` | required, weight 2 | The predicate is true on every hidden sample that is a false alarm. Score: fraction covered. |
| `excludes_accepted_samples` | required, weight 2 | The predicate is false on at least 0.9112 of the hidden samples that are not false alarms. |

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
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/rtl/`
- the RTL harness for this design version (`rtl_harness/**/run_rtl.py`): the real RTL under Verilator, without any mutant
- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)

Withheld: the executable oracle (spec*/…_spec_model.py, …_spec_oracle.sv), the checker ports (checker_models/), the product machines (harness/formal*/), the RTL mutants (rtl_harness/**/mutants/), experiments/, results/, docs/RESULTS_*.md, docs/AUDIT_*.md, every AUDIT_01.md, MEMORY.md, paper/, bench/ except this brief, and every other file of the repository.

## Reward

Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).
Three attempts per setup. A run that ends without a submission directory scores 0.

## Grader

```
python3 bench/graders/grade.py f7-pattgen-eg-pred-inactive <submission-dir>
```

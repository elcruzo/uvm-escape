# Can CVDP supply designs for ScoreboardBench?

Date: 2026-12-20. Work dir: `the assessment work directory (`$WORK`, outside the repository)/` (42 MB total).

Evidence labels:
- **verified**: I ran it here, and the log is cited.
- **hypothesis**: my inference, not proven.
- **secondhand**: from a third-party page or data file that I did not reproduce.

## 1. Versions, licences, redistribution

| Item | Value | Label |
|---|---|---|
| Dataset | `nvidia/cvdp-benchmark-dataset` on HF, revision **`5b807d945f6a99aa645f7e43a64a2115e281b4bf`** (lastModified 2026-07-21). Not gated, not private. Files used: the `cvdp_v1.1.0_*.jsonl` files (~17 MB), plus LICENSE, NOTICE, README and CHANGELOG. I skipped the 1.4 GB `agentic_heavy_*_public/*.bundle` git bundles. | verified (`logs/hf_api.json`, `logs/hf_tree.json`) |
| Harness | `github.com/NVlabs/cvdp_benchmark`, HEAD **`b78edfa428e055dfd9795bb81e8e53792f603588`** (2026-12-03, "Finalize v1.2.2 release metadata"). Shallow clone in `src/harness/`. | verified |
| Dataset licence | HF card says `license: other`. The LICENSE file reads: *"This dataset contains content under multiple licenses: Third-party code-derived datapoints and public Git context bundles may be governed by additional or different open-source license terms from their upstream source repositories."* The sections are **"Dataset Non-Code (CC BY 4.0 License)"** and **"Dataset Code (Apache License 2.0)"**, Copyright 2025 NVIDIA Corporation. NOTICE: *"The datapoints in this dataset are licensed under CC BY 4.0 except for code. … Original code is licensed under Apache License 2.0."* NOTICE then lists the derived datapoints with their upstream licences. These are MIT, Apache-2.0, BSD-2/3, SHL-0.51 and BSD-3-Clause-Clear. Two are **"License not specified"**: `cvdp_copilot_vga_controller` (vanhunteradams.com) and `cvdp_copilot_32_bit_Brent_Kung_PP_adder` (github faizaan22). | verified (`src/hf/LICENSE`, `src/hf/NOTICE`) |
| Harness licence | Apache License 2.0, "Copyright 2025 NVIDIA Corporation". The harness NOTICE says `example_dataset/` is CC BY 4.0 (non-code) and Apache-2.0 (code). | verified |
| Redistribution inside another benchmark | **Allowed**, including commercial use, for NVIDIA-original datapoints. Conditions: CC BY 4.0 attribution (credit, link to the licence, say what changed, no implied endorsement), and Apache-2.0 §4 (include the licence and NOTICE, and mark modified files). **Avoid the two "License not specified" families.** Carry upstream licences for third-party-derived ones, and note that SHL-0.51 applies to the cv32e40p, cva6 and pulpino bundles. The "commercial / no_commercial" split in file names refers to **EDA tools** (Cadence Xcelium needed), **not licence terms** (harness README: "Requires commercial EDA tools (Cadence Xcelium)"). This is a plain reading of the licence texts, not legal advice. | verified (texts); interpretation is mine |
| Solutions | The public HF data **withholds reference solutions** (`output`/`patch` are empty in all 749 code-generation rows; harness README: "excluded the reference solutions … to help mitigate data contamination"). Only 5 datapoints ship with solutions, in `src/harness/example_dataset/*_with_solutions.jsonl`. | verified (`logs/inventory.txt`: "solutions present 123" = only the 123 comprehension rows) |

## 2. Category inventory (v1.1.0 public: 872 rows)

Counts come from `scripts/inventory.py` → `logs/inventory.txt`. Checker material comes from `scripts/checker_census.py` → `logs/checker_census.txt`. Category names are from the paper (arXiv 2506.14074v1, Table 1).

| cid | Name | Rows | Checker language / grading | Simulator |
|---|---|---|---|---|
| 002 | RTL code completion | 94 | cocotb (Python) test in harness, 94/94 | Icarus |
| 003 | Spec-to-RTL | 122 | cocotb 122/122 | Icarus (4 Xcelium) |
| 004 | RTL modification | 87 | cocotb 87/87 | Icarus (1 Xcelium) |
| 005 | Spec-to-RTL, module reuse (agentic) | 32 | cocotb 31/32 | mostly Icarus |
| 006 / 008 / 009 / 010 | Comprehension (RTL↔spec, TB↔test plan, Q&A RTL, Q&A TB) | 34 / 29 / 34 / 26 | Text answers, BLEU/LLM-judge scoring, no checker. cid008/010 contexts contain SV testbenches (21 and 18 look self-checking). | n/a |
| 007 | Lint/QoR improvement | 40 | cocotb 40/40 (plus lint/synth) | Icarus (10 Xcelium) |
| **012** | **TB stimulus generation** | 91 | Model writes SV stimulus. Graded by **Xcelium coverage** (`coverage.cmd`). Reference RTL is in the harness for 85/91. | **Xcelium only** |
| **013** | **TB checker generation** | 78 | Model writes an **SV checker** into the given stimulus TB. `process.py` runs `xrun` on the reference RTL (must pass) and on **`-define BUG_i` mutants** (each must fail). There are **373 mutants** across the 78 designs. The reference checker is **not** shipped. 56/78 provide a stimulus-only TB. | **Xcelium only** |
| **014** | **Assertion generation** | 102 | Model adds SVA to the RTL/TB. Graded by a cocotb harness running on Xcelium, with coverage. The reference RTL is in the context (94/102). | **Xcelium only** |
| **016** | **Debugging / bug fix** | 103 | Buggy RTL in context plus a cocotb checker in the harness (101/103). The fix is withheld. | Icarus (3 Xcelium) |

Other facts:
- **UVM:** zero rows contain UVM. The only 4 `uvm_` hits are a commented-out `# import uvm_pkg::*` inside cocotb files (verified, `logs/checker_census.txt`).
- **SVA** appears in 11 rows.
- Every executable "real checker" in CVDP is therefore either a **cocotb Python test** (577 rows across cid002/3/4/5/7/14/16; 456 of them run on Icarus without Xcelium) or an Xcelium coverage/mutant script (cid012/013). None is a UVM scoreboard.

**Problems with a usable "real checker" (unmodified checker + spec + an RTL known to pass):**
- **Directly usable today: 5.** These are the example datapoints with solutions, of which 3 are cocotb/Icarus problems. I used 2 of them below.
- For the other ~453 cocotb/Icarus rows, a passing RTL must be **reconstructed**. For cid016, apply the fix. For cid007, the context RTL is the functional reference for the checker (hypothesis: I did not run any cid007 row). For cid003, write one.
- cid013 is different: it ships the reference RTL, the spec, a stimulus TB and 373 mutants, but **no reference checker**. I verified that `cvdp_copilot_32_bit_Brent_Kung_PP_adder_0007` compiles with Icarus 13 for all 10 `BUG_i` defines alongside its stimulus-only TB, and that TB has no checks.

## 3. Checker runs: reference, escapes, false alarms, negative controls

**Method.** `scripts/run_cvdp_checker.sh` copies `harness/src/*` **unchanged** and logs SHA-256 hashes of the files. It sets the `.env` variables, points `VERILOG_SOURCES` at the candidate RTL, and runs `pytest test_runner.py`. This is the same command the docker-compose "direct" service runs. The environment is cocotb 2.0.1 and pytest 8.3.2 (venv), with Icarus 13, which matches the CVDP v1.1.0 tool pins.

Separately, `scripts/run_oracle.sh` runs an **independent spec oracle** I wrote from each problem's spec (`scripts/oracles/*.sv`). It drives random stimulus at negedge (race-free) and checks the spec rules. `scripts/reproduce_all.sh` re-runs everything and writes `logs/summary.txt`; per-run logs are in `logs/<name>.log` and `logs/oracle_<name>.log`.

### P1 `cvdp_agentic_fixed_arbiter_0001` (cid003, spec `docs/specification.md`, CVDP reference RTL)

| RTL (`rtl/`) | CVDP checker | Spec oracle | Finding | Label |
|---|---|---|---|---|
| `arbiter_ref.sv` (CVDP solution) | PASS | **VIOLATING**: multi-hot grant 1532/5000; async reset 115 | **The reference itself escapes.** It does `grant <= priority_override`, so a multi-bit override gives a multi-hot grant (spec: "only **one bit** is set"). It also uses `posedge reset` (spec: "Active-high **synchronous** reset"). | verified |
| `arbiter_neg_gross.sv` (grant = req) | **FAIL** (TC2) | VIOLATING | Negative control: caught. | verified |
| `arbiter_esc_index.sv` (grant_index stuck at 3) | PASS | VIOLATING: bad index 4606 | Escape. `grant_index` is only checked in TC1, whose expected value is 3. | verified |
| `arbiter_esc_valid.sv` (valid = \|req) | PASS | VIOLATING: bad valid 6 | Escape. An override with req=0 is never tested with a valid check. | verified |
| `arbiter_ref_syncreset.sv` (reference with only the reset made synchronous, per spec) | **FAIL** (TC8 "Grant should be zero after reset") | async-reset rule now clean | **False alarm.** TC8 reads `grant` right after `RisingEdge`, before the synchronous clear lands, so the checker effectively requires the async reset that the spec forbids. | verified |
| `arbiter_spec.sv` / `arbiter_spec_v2.sv` (my spec-faithful versions) | **FAIL** (TC3 / TC8) | **CONFORMING** (0 violations) | **False alarm.** Spec-conforming RTL is rejected. v2 fails only at TC8 (reset). v1 also fails TC3 even though, with stimulus away from clock edges, it is cycle-identical to v2 after the first clock (`logs/arbiter_spec_v1_v2_equivalence.log`: the only mismatch is t=20 X-initialisation). | verified (verdicts) |

The TC3 failure mechanism is a hypothesis: the checker writes inputs and samples outputs in the same timestep as the clock edge (`Timer(10)` on a 10 ns clock), so the verdict depends on scheduling order. `arbiter_ref_combstage.sv` passes, so this does not trigger for every combinational stage.

### P2 `cvdp_copilot_lfsr_0001` (cid003, spec in prompt, CVDP reference RTL)

| RTL | CVDP checker | Oracle | Finding | Label |
|---|---|---|---|---|
| `lfsr_ref.sv` (CVDP solution) | PASS (3/3 tests) | CONFORMING | Reference is good. | verified |
| `lfsr_neg_gross.sv` (rotate, no taps) | **FAIL** (3/3) | VIOLATING | Negative control: caught. | verified |
| `lfsr_esc_freeze.sv` (correct for 4 steps, then frozen) | PASS (4 runs, random seeds) | VIOLATING: not maximal 6/6; bad next state 1776 | Escape of the "maximal length (2^8−1)" requirement. The checker only checks one transition. Its period check compares `first_value = dut.lfsr_out` with `last_value = dut.lfsr_out`, which are the **same handle object**, so the check is vacuous. | verified (escape); the mechanism comes from reading the code |
| `lfsr_esc_syncreset.sv` | PASS (4 runs) | VIOLATING: reset not async 7/7 | Escape. The spec requires an asynchronous active-low reset, but the checker holds reset across clock edges. | verified |

### P3 `cvdp_agentic_axis_broadcaster_0001` (cid016, AXI-Stream 1→3 broadcast, spec/bug report in prompt)

CVDP withholds the fixed RTL, so `rtl/axis_fix.sv` is my reconstruction (a skid buffer).

| RTL | CVDP checker | Oracle | Finding | Label |
|---|---|---|---|---|
| `axis_buggy_cvdp.sv` (CVDP's shipped buggy RTL) | **FAIL** (expects 0x5A) | VIOLATING: 438 order/loss errors | Negative control: the actual bug is caught. The failure message itself crashes (`dut.m_axis_tdata` does not exist), but the test still fails. | verified |
| `axis_fix.sv` (my reconstruction) | PASS | CONFORMING (1572 beats, 0 errors) | A usable reference. | verified (it is mine, not NVIDIA's) |
| `axis_esc_overwrite.sv` (tready always 1, skid overwritten on a ≥2-cycle stall) | PASS | VIOLATING: **972 of 2649 beats lost** | Escape of the **same data-loss bug class** the problem is about. The checker only exercises a 1-cycle stall. | verified |
| `axis_esc_validstuck.sv` (tvalid sticky-high) | PASS | VIOLATING: 197 phantom/duplicate beats | Escape. The checker never checks that tvalid deasserts. | verified |

**Summary of section 3.** All 3 checkers accept spec-violating RTL (7 escapes). The arbiter checker also **rejects spec-legal RTL** (2 false alarms). All 3 catch a gross fault. These checkers are short directed tests of 3 to 9 checks, so escapes are trivial to find. That makes them poor targets for a difficulty-calibrated benchmark (hypothesis).

## 4. Fit judgement

**Recommendation: (a) as the primary use, with (c) as a secondary use. Do not use (b).**

- **(b) Target CVDP checkers directly: no.**
  - They are cocotb directed tests, not UVM scoreboards. There is no monitor/predictor/scoreboard structure, no transaction-level comparison and no register model.
  - Escapes are shallow: un-checked outputs, vacuous asserts, single scenarios. That makes ScoreboardBench easy for the wrong reason.
  - At least one reference RTL is itself spec-violating, so "replay on the real checker" would grade against a buggy reference.
  - The spec-legal false-alarm channel exists, but it is partly due to simulator scheduling races. That is noise, not scoreboard reasoning.
- **(a) Designs plus specs, to which we add UVM checkers: yes, the best fit.**
  - **cid013** is the gem: 78 designs with written spec/test plan, reference RTL, a stimulus TB and **373 known-bad `BUG_i` mutants**. That is exactly the escape/false-alarm ground truth an independent spec oracle needs. It compiles with Icarus. Grading as shipped needs Xcelium, but we would not use their grader.
  - cid012 (85 reference RTLs plus specs) and cid014 (94 RTLs) add more designs.
  - Caveats:
    - Designs are small: mostly single-module, 0.3–15 kB.
    - Specs are often thin and sometimes self-contradictory (arbiter: sync vs async reset).
    - Few are bus protocols of OpenTitan-PWM/PATTGEN complexity.
    - Each design needs spec review and licence filtering (see section 1).
    - The agentic_heavy bundles (corundum, verilog-axi/axis/pcie, caliptra) are richer protocol designs, but I did not download them (1.4 GB, mostly SoomRV at 1.03 GB).
- **(c) Calibration: yes.** Report each model's CVDP score (LBC-bench, below) next to its ScoreboardBench score.
- **Contamination: matters for (b) and (c), less for (a).**
  - CVDP has been public on HF and GitHub since June 2025, harness and cocotb tests included. It is very likely in late-2026 training data (hypothesis).
  - Models may have memorised the cocotb checkers' blind spots or the problems' reference RTL. Solutions were withheld from HF, but models can still have seen derived variants.
  - Under (a) the checker is new, written by us, and the target is the escape relative to our UVM scoreboard, so memorising CVDP RTL helps little.
  - Under (c), treat CVDP scores as a possibly inflated capability prior.
  - Under (a), also note that the BUG_i mutants are public, so do not reuse them verbatim as hidden escapes. Use them as oracle validation and seed our own mutants.

## 5. Leaderboard (all **secondhand**)

- **Mercor** URL: not retried (it returned 403 earlier).
- **Si2 LBC-bench** (the official CVDP leaderboard, named in the NVlabs README):
  - https://lbc-bench.si2.org is JS-rendered, so the page fetch showed no rows.
  - Its data file is public without login: `github.com/si2org/lbc-bench.github.io` @ `0ac27bbebd2d8cf222cc97f998664f6977cdf20c` (pushed 2026-11-07), `data/leaderboards.json`. Raw copy in `src/lbc/`, dump in `logs/lbc_leaderboard_dump.txt`.
- **No entries exist for Claude Fable 5.2, GPT-6.3 Astra or Gemini 4 Carbon** (grep found none).
- The newest frontier entries (code-generation-limited-context, CVDP v1.1.0, "resolved_oss" = %):

| Model | resolved_oss | Date |
|---|---|---|
| Gemini 3.1 Pro Preview | 64.42 | 2026-05-10 |
| GPT-5.6 Sol | 62.94 | 2026-07-26 |
| Claude Fable 5 | 61.93 | 2026-07-26 |
| DeepSeek v4 Pro xhigh | 49.34 | 2026-07-12 |

- Heavy-context: Claude Opus 4.8 (Claude Code, xhigh) 70.67 oss / 63.0 full (2026-07-23).

## 6. Blockers and open items

- **No Xcelium.** I could not run cid012/013/014 as graded by CVDP. Their RTL and mutants run under Icarus.
- **Reference solutions withheld** for all but 5 datapoints. A passing RTL must be reconstructed for each cocotb problem, as I did for the AXI-S broadcaster.
- **Heavy bundles not fetched** (disk budget).
- **No HF login or gate** was needed. Nothing was committed, pushed or posted.
- **Not done:** a cid007 run, and a census of spec quality across cid013.

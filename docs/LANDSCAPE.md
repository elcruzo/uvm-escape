# Landscape record: work similar to uvm-escape

Project: uvm-escape (Tapeout Labs). First run: 2026-11-23. Status: first edition; 66 entries.

## Contents

1. Purpose and method
2. Summary table
3. Entries by category
4. Closest neighbours
5. Gaps
6. Implications for a benchmark from this project
7. Change log

## 1. Purpose and method

### 1.1 Purpose

This document is a dated record of published and announced work that is similar to this project
in one of two respects:

1. The research line: a hardware verification checker (UVM monitor and scoreboard) treated as
   the artifact under test and searched for escapes and false alarms against a
   documentation-only oracle (`docs/RESEARCH_PLAN.md`, `docs/RESULTS_E02.md`).
2. The planned public benchmark for coding agents, in the manner of TapeoutBench v0.1
   (entry A01).

The record covers 2024-01 to 2026-11-23, with emphasis on 2026. It is a search record, not a
survey: an item that this search did not return is absent, and its absence is not evidence that
it does not exist.

### 1.2 Method

| Item | Value |
|---|---|
| Date of run | 2026-11-23 |
| Queries | 48, listed verbatim in `tools/landscape_queries.txt` |
| Search engine | The WebSearch tool, mode "standard" (results restricted to the United States index) |
| Primary-source access | `curl` with a browser User-Agent; arXiv metadata and abstracts through `https://export.arxiv.org/api/query?id_list=...`; arXiv full text through `https://arxiv.org/html/<id>`; PDFs converted with `pdftotext` |
| Local copies | Not kept in the repository. The pages were read from a scratch directory outside the repository |

### 1.3 Verification status

Every entry carries one status.

| Status | Meaning |
|---|---|
| VERIFIED (full text) | The primary page or the paper's HTML/PDF text was fetched and read or searched for the stated facts. |
| VERIFIED (abstract) | The primary abstract (arXiv API record or conference page) was read. Statements are limited to what the abstract says. |
| VERIFIED (page) | A primary web page, README or product page was fetched and read. |
| UNVERIFIED | Seen only in a search-result summary or in secondary reporting. The reason is given in the entry. |

Rules applied:

1. Text in quotation marks was read directly in the fetched primary source (or, where stated, in
   a named secondary article that was itself fetched). Search-result summaries are never quoted.
2. Figures in an UNVERIFIED entry are reported figures and are marked as such.
3. Relation to `AGENTS.md` Section 3.1: every statement in this document about other people's
   work carries the repository label *secondhand*. VERIFIED here means "the source was read",
   not "reproduced in this repository".
4. The entry for arXiv:2611.26588 (B01) rests on `docs/PRIOR_ART_VERIFIED.md`, which records a
   line-by-line reading of that paper.

### 1.4 Entry format

Each entry records: name; authors or organisation; date; URL; description; grading (tool
re-execution, model judgement or self-report); scale; relation to this project (overlap,
complementary, competing, or baseline to compare against); status.

### 1.5 Limits of this run

1. Not searched: IEEE Xplore, ACM Digital Library, Google Scholar, patent databases, LinkedIn,
   non-English sources.
2. Not opened: the DVCon U.S. 2026 proceedings index (`https://dvcon-proceedings.org/event_year/y2026/`),
   the DAC 2026 and ICCAD 2026 programmes.
3. Blocked on fetch (bot challenge or stub page): `cadence.com`, `semiwiki.com`, `vmblog.com`,
   `doria.fi`. Entries that depend on them are UNVERIFIED.
4. Full texts were searched by keyword, not read sequentially. Two pages were read at length:
   TapeoutBench v0.1 (A01; all prose, not the per-trial reward listing) and Build-A-Chip-Bench
   (A02; through the results table, the findings section by keyword).

### 1.6 Refresh procedure

1. Re-run every query in `tools/landscape_queries.txt`, in order, with the same tool and mode.
   Add new queries at the end of the file; do not edit or remove existing lines.
2. For each result not yet in this document, fetch the primary source and add an entry with the
   next free identifier in its category.
3. For each existing entry, re-fetch the URL. Update the status, the version (arXiv `vN`,
   benchmark release) and any changed figure. Record the old value in the change log.
4. Re-check every UNVERIFIED entry; promote it when the primary source can be read.
5. Never delete an entry. An entry that is replaced or withdrawn is marked
   `SUPERSEDED (by <id>, <date>)` in its status line and stays in place.
6. Re-derive Sections 2, 4, 5 and 6 from the entries.
7. Append a dated item to Section 7. State the number of entries added, changed and superseded.

## 2. Summary table

One row per entry, sorted by relevance to this project (most relevant first). Abbreviations:
TR = tool re-execution; MJ = model judgement; SR = self-report; V = VERIFIED; U = UNVERIFIED.

| # | ID | Name | Organisation | Date | Grading | Scale | Relation | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | B01 | Verify the Verifier | Texas A&M | 2026-11-19 | TR (JasperGold, Xcelium) | 4 IPs, 68 candidate escapes | Overlap | V full text |
| 2 | B03 | Beyond Mutation Coverage | Yu-Hui Huang (NeurIPS 2026 workshop) | 2026 | TR (differential oracle) | 690 LLM outputs, RTLLM v2.0 | Overlap | V abstract |
| 3 | B02 | GateTruth | Meet Bhadra | 2026-08-12 | TR | 68-task suite; 46 RTLLM designs audited | Overlap | V abstract, page |
| 4 | B06 | MCY | YosysHQ | date not read | TR (formal equivalence + testbench) | Tool | Baseline | V page |
| 5 | B07 | Certitude / Testbench Quality Assurance | Synopsys | product | TR | Tool | Baseline | V page (thin) |
| 6 | A03 | CVDP | NVIDIA | 2025-06-17 | TR; MJ for comprehension | 783 problems, 13 categories | Competing (benchmark) | V full text |
| 7 | A01 | TapeoutBench v0.1 | Simra AI | 2026-09-12 | TR | 13 tasks, 14 setups, 182 trials | Baseline (format) | V full text |
| 8 | A02 | Build-A-Chip-Bench | ChipAgents, NVIDIA | 2026-10 | TR (hidden VIP) | Task count not stated; 5 models | Baseline (format) | V full text |
| 9 | A19 | Kumar seeded-bug audit of agent sign-off | Vikash Kumar (independent) | 2026-11-02 (article) | SR via press | 25 designs, 806 bugs, 3 models | Complementary | U |
| 10 | B04 | From FIPS to FPGA with LLM Agents | Lucid Motors, EYL | 2026-11-19 | TR (mutants, formal) | 3 modules, 399 mutants | Complementary | V abstract |
| 11 | A12 | HierSVA | Nie et al. | 2026-06-09 | TR (formal) | 342 modules; 28 module-bug pairs; 12 LLMs | Complementary | V abstract |
| 12 | A11 | AssertLLM2 | HKUST (Xie group) | 2026-05-26 | TR (formal, mutation) | 83 designs, 13 categories | Complementary | V abstract |
| 13 | B05 | BugGen | Jasper et al. (authors shared with B01) | 2025-06-12 | TR (regression) | 500 bugs, 5 OpenTitan IPs | Complementary | V abstract |
| 14 | B08 | SIMT lockstep UVM environment with injection-qualified checkers | Moussa et al. | 2026-09-10 | TR (fault injection) | 1 DUT (Vortex) | Complementary | V abstract, passages |
| 15 | C01 | Verilator UVM support | Antmicro, CHIPS Alliance, Verilator | 2025-10-28; 2026-03-30 | n/a | Tooling | Complementary (enabler) | V page |
| 16 | C02 | Forbench | Yang et al. | 2026-08-02 | TR | Tool | Complementary | V abstract |
| 17 | C03 | CIRCT-based open verification stack | Normal Computing | 2026-03-02 | SR | 2,968 commits | Complementary (enabler) | V page |
| 18 | A20 | MooresLab Verification Collateral Benchmark | MooresLabAI | date not read | Rubric (method not read) | Not read | Competing (benchmark) | U |
| 19 | A14 | HWE-Bench | Cui et al. | 2026-04-16 | TR (native regressions) | 417 tasks, 6 repositories | Baseline (format) | V full text |
| 20 | A21 | Long-Horizon Analog Design Bench | Analog Design Bench Team | 2026-09-27 | TR (hidden benches) | 50 tasks, 2,250 attempts | Baseline (format) | V full text |
| 21 | A22 | AnalogLayoutWorld | NovaSilicon Team | 2026-11-12 | TR | 40 tasks, 13 configurations | Baseline (format) | V full text |
| 22 | A23 | ICLayout-Bench | Li et al. | 2026-11-08 | TR | 165 tasks (92 public, 73 private) | Baseline (format) | V full text |
| 23 | A13 | FIXME | Wan et al. | 2025-07-06 | TR + expert review | 180 tasks (arXiv v1) | Complementary | V abstract |
| 24 | A15 | VerifLLMBench | U. Minnesota, Synopsys | date not read (DVCon) | TR (build, coverage, lint) | "relatively simple" designs | Complementary | V first page |
| 25 | A16 | UVM^2 benchmark | Ye et al. | 2025-04-28 | TR (coverage) | Designs up to 1.6K lines | Complementary | V abstract |
| 26 | A17 | LLM4Cov / CVDP-ECov | Zhang et al. | 2026-02-18 | TR (simulator coverage) | Adapted from CVDP | Complementary | V abstract |
| 27 | A18 | GRPO-SMu test-plan benchmark | Kochar et al. | 2026-01-12 | TR (golden pass, mutant detection) | Not in abstract | Complementary | V abstract |
| 28 | B09 | Independent data-integrity verification | V. K. K. Vedantam | 2026-10-15 | TR | 3 designs | Complementary | V abstract |
| 29 | B12 | Survey on LLM-integrated hardware DV | Zheng et al. | 2026-10-06 | n/a | Survey | Complementary | V abstract, passages |
| 30 | B10 | SoK: oracles, guidance, input generation in hardware fuzzing | Abarajithan et al. | 2026-09-23 | n/a | 52 fuzzers | Complementary | V abstract |
| 31 | B11 | SoK: ARCUS | Murali et al. | 2026-08-25 | n/a | SoK | Complementary | V abstract |
| 32 | B13 | STG structured testbench generation | Huang et al. | 2026-06-11 | TR | Not in abstract | Complementary | V abstract |
| 33 | B14 | CorrectBench | Qiu et al. | 2024-11-13 | TR | Not in abstract | Complementary | V abstract |
| 34 | A04 | VerilogEval v2 | NVIDIA, Cornell | 2024-08-20 | TR (simulation) | 156 problems (reported) | Baseline (saturated) | V abstract, README |
| 35 | A05 | RTLLM v2.0 | HKUST | v1 2023-08-10 | TR (simulation, synthesis) | 50 designs | Baseline (saturated) | V README |
| 36 | A06 | ChipBench | UCSD, Columbia (reported) | 2026-01-29 | TR | 44 modules, 89 debug cases, 132 reference-model samples | Complementary | V full text |
| 37 | A07 | RealBench | Jin et al. | 2025-07-22 | TR (testbench + formal checker) | Not in abstract | Complementary | V abstract |
| 38 | A08 | RTL-BenchLS | HKUST (Xie group) | 2026-06-08 | TR (formal equivalence) | >10,000 designs, 8 LLMs | Complementary | V abstract |
| 39 | A09 | NotSoTiny | Ghorab et al. | 2025-12-23 | TR (formal equivalence) | "hundreds" of designs | Baseline (contamination method) | V full text |
| 40 | A10 | FVEval | UC Berkeley, NVIDIA (reported) | 2024-10-15 | TR (formal) | 3 sub-tasks | Complementary | V abstract |
| 41 | A24 | SGAnalog | Li, Ding | 2026-10-02 | TR | 273 designs; 66 + 17 tasks | Baseline (contamination method) | V full text |
| 42 | A25 | AnalogPortBench | Rajabi et al. | 2026-10-21 | TR (simulation) | 54 tasks, 6 LLMs | Baseline (format) | V abstract |
| 43 | A26 | SVA Generator depth-stratified benchmark | Fu et al. | 2026-04-13 | TR (formal equivalence) | 4 depth tiers | Complementary | V abstract |
| 44 | D01 | ChipAgents | ChipAgents | 2026 | SR + A02 | Company | Competing (benchmark) | V page |
| 45 | D03 | Synopsys DV Agent | Synopsys | 2026-09-10 | SR | 2 demonstration designs | Complementary | V page |
| 46 | D02 | Cadence ChipStack AI Super Agent | Cadence | 2026-02 (reported) | SR | Customer cases (reported) | Complementary | U |
| 47 | D04 | Siemens Questa One Agentic Toolkit | Siemens | 2026-02 (reported) | SR | Product | Complementary | U |
| 48 | D05 | Bronco AI | Bronco AI | founded 2023 | SR | Company | Complementary | V page |
| 49 | D06 | MooresLabAI | MooresLabAI | 2026 | SR + A20 | Company | Competing (benchmark) | V page |
| 50 | D07 | Design Conductor | Verkor | 2026-02-06 | SR | 1 CPU | Complementary | V abstract |
| 51 | D08 | HORIZON | Yu et al. | 2026-06-26 | TR (benchmarks) | 4 suites | Complementary (saturation evidence) | V abstract |
| 52 | D09 | UCAgent | Wang et al. | 2026-03-26 | TR (coverage) | 3 named modules | Complementary | V abstract |
| 53 | D10 | UVMarvel | Ye et al. | 2026-05-06 | TR (coverage) | Not in abstract | Complementary | V abstract |
| 54 | D11 | HAVEN | Meng et al. | 2026-04-30 | TR (coverage) | 19 IP designs | Complementary | V abstract |
| 55 | D12 | Agentic Python UVM framework | Vikash Kumar | 2026-11-12 | TR + SR | 1 bridge, 4 protocol families | Complementary | V abstract |
| 56 | D13 | Spec2Cov; token-allocation study | Lowe et al.; Patel et al. | 2026-04-17 | TR (coverage) | 26 designs | Complementary | V abstract |
| 57 | D14 | MARVEL | Collini et al. | 2025-05-17 | Manual triage | 1 SoC, 51 reports | Complementary | V abstract |
| 58 | D15 | ProofLoop | Mashnoor, Kamali, Azar | 2026-04-25 | TR (JasperGold) | FVEval Design2SVA | Complementary | V abstract |
| 59 | D16 | Agentic coverage closure for formal | Pothireddypalli et al. | 2026-03-03 | TR | Not in abstract | Complementary | V abstract |
| 60 | D17 | Tesfay thesis on agentic testbench generation | Reported: Univ. of Jyväskylä | 2026 (reported) | Reported: mutants | Reported: 10 mutants per design | Complementary | U |
| 61 | E01 | VeriBugBench-v1.0 | Meng et al. | 2026-09-16 | TR | 2,608 instances, 45 projects | Complementary (dataset) | V abstract |
| 62 | E02 | HWFixBench | Kansas State, USTC | 2025 | TR | 500 PRs, 1,481 fixes, 12 projects | Complementary (dataset) | V first page |
| 63 | E03 | EquivSVA | FNU Aditi | 2026-09-22 | TR (formal) | 120 families, 480 RTL, 914 properties, 360 mutants | Complementary (dataset) | V abstract |
| 64 | E04 | UVLLM error dataset | Hu et al. | 2024-11-25 | TR | Reported: 331 instances | Complementary (dataset) | V abstract; size U |
| 65 | E05 | OpenTitan bug-characteristics study | Ah-kiow, Tan | 2024-02-01 | Manual classification | OpenTitan bug reports | Complementary (dataset) | V abstract |
| 66 | E06 | CirFix | Ahmad et al. (reported) | 2022 (reported) | TR | Reported: 32 scenarios | Complementary (dataset) | U |

Counts: A 26, B 14, C 3, D 17, E 6 (66 entries; 60 VERIFIED at some depth, 6 UNVERIFIED).
Section 3.5.2 cross-references a further 9 datasets that are described under A and B.

## 3. Entries by category

### 3.1 Category A: benchmarks for LLMs and agents on chip design or verification

#### A01. TapeoutBench v0.1

- **Organisation.** Simra AI (Berlin; the page states "two people").
- **Date.** 2026-09-12 (changelog on the page).
- **URL.** https://tapeoutbench.simratech.com/v0.1/
- **Description.** Thirteen analog, mixed-signal and digital tapeout tasks on IHP SG13G2 and
  sky130, in six activities: circuit design (4), layout repair (4), layout routing (2), layout
  creation from schematic (1), mixed-signal integration and repair (1), digital implementation
  and verification (1). Fourteen setups (scaffold, model, reasoning effort). The best setup
  passed 11 of 13. The page states: "we do not yet claim any of these thirteen tasks is hard."
- **Grading.** Tool re-execution. "A task passes when the design the agent leaves behind, re-run
  with the same tools on our side, meets every acceptance row. No model grades anything here."
  A partial-credit reward in [0, 1] is computed per required row from the worst-corner margin;
  a pass requires every required row. "Acceptance rows are the public ones in the brief: v0.1
  has no hidden requirements."
- **Scale.** 13 tasks; 14 setups; "One attempt per setup per task"; 182 selected trials; "No
  error bars." Runner: Harbor 0.22.0. Exclusions are itemised (environment faults 296, host
  contention 109, discarded later attempts 105). Cost per task is reported per setup ($0.10 to
  $7.92) from "a per-model price table fixed for the campaign".
- **Stated limits and plans.** "We have not established how difficult these tasks are for
  experienced engineers". "The next release will run three attempts per task, replace tasks that
  nearly every setup passes, and add an engineer's signoff to the evaluation." Contamination:
  a canary string is published on the page, and "DeepSeek may retain and train on these public
  benchmark inputs; later scores from this vendor will be labeled contaminated."
- **Relation.** Baseline for format. No task concerns a verification checker; one task is
  digital.
- **Status.** VERIFIED (full text), 2026-11-23.

#### A02. Build-A-Chip-Bench

- **Organisation.** ChipAgents (authors Surya Gunukula, Jerry Yicheng Wang, Kexun Zhang), "with
  contributions from NVIDIA to the benchmark suite and scoring rubric".
- **Date.** "Published October 2026".
- **URL.** https://chipagents.ai/research/build-a-chip-bench
- **Description.** Each task runs from a workload specification to a GDS layout with
  open-source tools and an open-source PDK (the example task uses Verilator, OpenROAD and
  Nangate45). The page reports the best agent at 65% hard-gate pass and an overall score of
  16.6% (Claude Fable 5.1), with five models, all run through OpenCode. The page also states
  that CVDP "plateaued at around 65–70% pass@3" and that ChipBench rose "from 30.7% at release
  to 90.6% today".
- **Grading.** Tool re-execution in three containers. "Hidden test vectors and a hidden VIP run
  in a separate container that the agent can send requests to but cannot inspect. The grader
  runs in a third container the agent has no access to". Score = mean over tasks of
  (functional pass) x (GDS pass) x (PPA versus constraint). A reference design per task
  calibrates the constraints. The example task card lists "Deliberate mutants that the tests
  must catch" among the agent's deliverables.
- **Scale.** The number of tasks is not stated on the page. All reported percentages are
  multiples of 5%. Runs are long: a figure caption refers to "the first 36 hours of a 72-hour
  run". Attempts per task, cost and a contamination policy are not stated on the page.
- **Relation.** Baseline for format (hidden verification IP, separate grader container). The
  hidden VIP is itself a checker whose soundness the benchmark assumes.
- **Status.** VERIFIED (full text), 2026-11-23.

#### A03. CVDP (Comprehensive Verilog Design Problems)

- **Organisation.** NVIDIA (Pinckney, Deng, Ho, Tsai, Liu, Zhou, Khailany, Ren).
- **Date.** 2025-06-17 (arXiv v1). Repository README refers to "CVDP v1.1.0".
- **URL.** https://arxiv.org/abs/2506.14074 ; https://github.com/NVlabs/cvdp_benchmark
- **Description.** "783 problems across 13 task categories, covering RTL generation,
  verification, debugging, specification alignment, and technical Q&A", in non-agentic and
  agentic (Dockerised) formats. Problems were written by "approximately 35 hardware engineers
  with more than 4 years of Verilog and verification experience". The verification categories
  are testbench stimulus generation (cid12), testbench checker generation (cid13) and assertion
  generation (cid14); the paper reports that models "particularly struggle" with these.
- **Grading.** Tool re-execution for code tasks (open-source simulation image with cocotb,
  Icarus Verilog and Yosys per the README); "Some tasks (cid12–14) require commercial tools,
  currently Cadence Xcelium". Comprehension tasks are "assessed via BLEU and LLM-based judging".
  An LLM judge is also used for dataset quality filtering.
- **Scale.** 783 problems; pass@1 estimated over repeated samples (the README examples use
  `-n 5`). Best aggregate pass@1 at publication: 34%. The README states that twenty datapoints
  were omitted from the public release. The README states that the Silicon Integration
  Initiative (Si2) is adopting CVDP in its LLM Benchmarking Coalition.
- **Relation.** Competing as a benchmark: cid13 is the nearest published task type to "write a
  checker". It asks the model to generate a checker; it does not ask whether an existing
  checker is sound or complete. External statements on its condition: A02 reports a plateau;
  B02 states that a mutation audit of CVDP "is structurally impossible: its public release
  withholds reference solutions".
- **Status.** VERIFIED (full text searched; README read), 2026-11-23.

#### A04. VerilogEval v2

- **Organisation.** NVIDIA and Cornell (Pinckney, Batten, Liu, Ren, Khailany).
- **Date.** 2024-08-20 (arXiv v1), v2 2025-02-03.
- **URL.** https://arxiv.org/abs/2408.11053 ; https://github.com/NVlabs/verilog-eval
- **Description.** Revision of VerilogEval with specification-to-RTL tasks, in-context
  examples and automatic failure classification. GPT-4o reached "a 63% pass rate on
  specification-to-RTL tasks" at publication.
- **Grading.** Tool re-execution (simulation against a testbench). The README reports "Pass@1
  with number of samples n=1 ... and n=20".
- **Scale.** 156 problems (figure from a later paper's comparison table, not read in the
  primary source).
- **Relation.** Baseline that reviewers regard as saturated (D08 reports 100% completion).
  No verification-quality content.
- **Status.** VERIFIED (abstract; README).

#### A05. RTLLM v2.0

- **Organisation.** HKUST (Lu, Liu, Zhang, Xie).
- **Date.** v1 arXiv 2023-08-10; v2.0 release date not read.
- **URL.** https://github.com/hkust-zhiyao/RTLLM ; https://arxiv.org/abs/2308.05345
- **Description.** Specification-to-RTL benchmark with three goals (syntax, functionality,
  design quality). The README states that v2.0 expands "the number of designs to **50**".
- **Grading.** Tool re-execution (simulation with the supplied testbench; synthesis for PPA).
- **Scale.** 50 designs.
- **Relation.** Baseline. It is the object of the two testbench audits B02 and B03, which
  report that its testbenches both accept wrong designs and reject correct ones.
- **Status.** VERIFIED (README; v1 abstract).

#### A06. ChipBench

- **Organisation.** Yu, Zhou, Lin, Zhang, Ye, Cui, Pan, Zhao et al. (UCSD and Columbia per
  secondary reporting; affiliation not read).
- **Date.** 2026-01-29.
- **URL.** https://arxiv.org/abs/2601.21448 ; https://github.com/zhongkaiyu/ChipBench
- **Description.** Three tasks: Verilog generation, debugging and reference-model generation.
  "44 realistic modules with complex hierarchical structures, 89 systematic debugging cases,
  and 132 reference model samples across Python, SystemC, and CXXRTL." At publication the best
  model reached 30.74% on generation and 13.33% on Python reference models.
- **Grading.** Tool re-execution; generated reference models are compared with golden Verilog.
- **Scale.** 44 + 89 + 132 items. Debugging cases are made "By manually injecting these errors".
- **Relation.** Complementary. Reference-model generation is the nearest task to "write the
  oracle"; no task examines an existing checker. A02 reports ChipBench at 90.6% in 2026-09.
- **Status.** VERIFIED (full text searched).

#### A07. RealBench

- **Organisation.** Jin, Huang, Li, Cheng, Zhao, Zheng, Zhu, Xing et al.
- **Date.** 2025-07-22.
- **URL.** https://arxiv.org/abs/2507.16200 ; https://github.com/IPRC-DIP/RealBench
- **Description.** IP-level Verilog generation from "real-world open-source IP designs" with
  "100% line coverage testbenches and a formal checker". o1-preview: 13.3% pass@1 module-level,
  0% system-level.
- **Grading.** Tool re-execution (simulation and formal check).
- **Scale.** Not in the abstract.
- **Relation.** Complementary. It combines a testbench with a formal checker to reduce wrong
  verdicts; it does not study the verdict errors.
- **Status.** VERIFIED (abstract).

#### A08. RTL-BenchLS

- **Organisation.** Wang, Liu, Fang, Wu, Zhu, Xie (HKUST).
- **Date.** 2026-06-08.
- **URL.** https://arxiv.org/abs/2606.08976
- **Description.** "over 10,000 formally verified Verilog designs" and three reasoning tasks
  (round-trip, masked-content, repository-issue). "All tasks are verified through formal
  equivalence checking without any manual testbenches."
- **Grading.** Tool re-execution (formal equivalence).
- **Scale.** >10,000 designs; 8 LLMs; best results 23%, 28%, 12% on the three tasks.
- **Relation.** Complementary. It removes the testbench from grading, which removes the checker
  problem instead of measuring it.
- **Status.** VERIFIED (abstract).

#### A09. NotSoTiny

- **Organisation.** Ghorab, Parisi, Gutierrez, Alberti-Binimelis, Moreto, Garcia-Gasulla,
  Kestor.
- **Date.** 2025-12-23.
- **URL.** https://arxiv.org/abs/2512.20823
- **Description.** RTL completion tasks built from Tiny Tapeout community designs, refreshed
  with each shuttle. The paper states that "syntax checks and testbenches substantially
  overestimate model performance" and grades with equivalence checking.
- **Grading.** Tool re-execution (formal equivalence).
- **Scale.** "hundreds of actual hardware designs"; exact count not extracted.
- **Contamination handling.** Periodic refresh; Min-K% probability analysis.
- **Relation.** Baseline for contamination method.
- **Status.** VERIFIED (full text searched).

#### A10. FVEval

- **Organisation.** Kang, Liu, Bany Hamad, Suhaib, Ren (UC Berkeley and NVIDIA per secondary
  reporting).
- **Date.** 2024-10-15.
- **URL.** https://arxiv.org/abs/2410.23299 ; https://github.com/NVlabs/FVEval
- **Description.** "the first comprehensive benchmark and evaluation framework for
  characterizing LLM performance in tasks pertaining to FV", with three sub-tasks from
  natural-language-to-SVA to design-to-SVA.
- **Grading.** Tool re-execution with a formal tool (reported as JasperGold; not read in the
  primary text).
- **Scale.** Three sub-benchmarks; sizes not in the abstract.
- **Relation.** Complementary: assertion generation, not checker analysis.
- **Status.** VERIFIED (abstract).

#### A11. AssertLLM2

- **Organisation.** Wu, Fang, Wang, Li, Guo, Xie (HKUST).
- **Date.** 2026-05-26.
- **URL.** https://arxiv.org/abs/2605.27472
- **Description.** "83 real-world designs across 13 functional categories", each with a
  specification, golden RTL and "systematically mutated buggy RTL variants". Two settings:
  bug-prevention and bug-hunting. The abstract claims to be "the first benchmark to explicitly
  use buggy RTL as input to evaluate bug-detection capability".
- **Grading.** Tool re-execution: "syntactic validity, formal provability, coverage, and
  mutation-based bug detection".
- **Scale.** 83 designs.
- **Relation.** Complementary. Its mutation-based scoring of generated assertions is the same
  soundness question this project asks of a human-written scoreboard.
- **Status.** VERIFIED (abstract).

#### A12. HierSVA

- **Organisation.** Nie, Zhu, Zhang, Zeng, Wang, Zhang, Wang, C.-J. Richard Shi.
- **Date.** 2026-06-09.
- **URL.** https://arxiv.org/abs/2606.13706
- **Description.** Pipeline, dataset and benchmark for assertion generation on hierarchical RTL
  (BaseJump STL). Six metric axes: "syntax correctness, assertion proof success rate, vacuity,
  specification faithfulness, mutation coverage, and formal core coverage". Reported: assertion
  sets "flag buggy RTL with 0.87 recall, but 40% of predicted-buggy outcomes are false
  positives on correct RTL".
- **Grading.** Tool re-execution (formal).
- **Scale.** 342 modules; "a deep subset of 28 module-bug pairs"; 12 LLMs.
- **Relation.** Complementary, and the only A entry found that reports both error directions
  of a generated checker (missed faults and false positives on correct RTL).
- **Status.** VERIFIED (abstract).

#### A13. FIXME

- **Organisation.** Wan, Su, Wang, Chen, Wong, Xing, Feng, Wang et al.
- **Date.** 2025-07-06 (arXiv v1). An AAAI 2026 version is reported with 747 tasks in five
  subsets; that version was not read.
- **URL.** https://arxiv.org/abs/2507.04276 ; https://github.com/ChatDesignVerification/FIXME
- **Description.** "end-to-end, multi-model, and open-source evaluation framework for assessing
  LLM performance in hardware functional verification", with "a structured three-level
  difficulty hierarchy spanning six verification sub-domains and 180 diverse tasks".
- **Grading.** Tool re-execution with expert-guided dataset construction; details not read.
- **Scale.** 180 tasks (v1).
- **Relation.** Complementary: the model produces verification collateral; the benchmark does
  not audit existing collateral.
- **Status.** VERIFIED (abstract of v1). AAAI figures UNVERIFIED (search summary).

#### A14. HWE-Bench

- **Organisation.** Cui, Hou, Luo, Yin, Liang.
- **Date.** 2026-04-16 (v3 2026-05-05).
- **URL.** https://arxiv.org/abs/2604.14709
- **Description.** "417 task instances derived from real historical bug-fix pull requests
  across six major open-source projects" (reported as OpenTitan, Caliptra, XiangShan, Ibex,
  CVA6, Rocket Chip). Seven LLMs, four agent frameworks; best 70.7%. The paper notes that "a
  bug fix commonly propagates across design logic, parameterization or configuration, and
  verification components such as testbenches, scoreboards, or UVM infrastructure."
- **Grading.** Tool re-execution: "the pipeline runs the test on the base commit (expecting
  FAIL), applies the ground-truth patch, and re-runs the test (expecting PASS)"; the agent's
  patch then receives "a binary PASS/FAIL signal".
- **Scale.** 417 tasks. Cost reported: "from $0.10 per task (DeepSeek V3.2) to $1.81 (GPT-5.4
  xhigh)".
- **Relation.** Baseline for format (repository-level, containerised, native regressions,
  cost reporting). It includes OpenTitan. Its grading trusts the project regression as oracle.
- **Status.** VERIFIED (full text searched).

#### A15. VerifLLMBench

- **Organisation.** Murthy, Sapatnekar, Sartori (University of Minnesota); Nelson (Synopsys).
- **Date.** DVCon paper; year not read.
- **URL.** https://dvcon-proceedings.org/wp-content/uploads/1059.pdf
- **Description.** "a benchmark and methodology to evaluate the effectiveness of UVM testbench
  generation", MIT-licensed. The paper states that "the designs used to demonstrate coverage
  metrics are relatively simple".
- **Grading.** Tool re-execution: "build success rates, coverage metrics, and lint errors and
  warnings". No bug-detection measure appears on the first page.
- **Scale.** Not read beyond the first page.
- **Relation.** Complementary. It grades generated UVM testbenches by coverage, the metric that
  this project's subject matter shows to be insufficient.
- **Status.** VERIFIED (first page of the PDF).

#### A16. UVM^2 benchmark

- **Organisation.** Ye, Hu, Xu, Pan, Chen, Zhou, Zhao, Fang et al.
- **Date.** 2025-04-28 (v4 2026-04-07).
- **URL.** https://arxiv.org/abs/2504.19959
- **Description.** LLM framework that generates UVM testbenches and refines them with coverage
  feedback, with "a benchmark suite comprising Register Transfer Level (RTL) designs of up to
  1.6K lines of code". Average code and function coverage 87.44% and 89.58%.
- **Grading.** Tool re-execution (coverage).
- **Scale.** Reported as 10 designs (search summary; not in the abstract).
- **Relation.** Complementary; coverage-graded.
- **Status.** VERIFIED (abstract).

#### A17. LLM4Cov and CVDP-ECov

- **Organisation.** Zhang, Yu, Ho, Ren, Khailany, Zhao.
- **Date.** 2026-02-18 (v3 2026-05-29).
- **URL.** https://arxiv.org/abs/2602.16953
- **Description.** Offline agent-learning framework for high-coverage testbench generation; "a
  reality-aligned benchmark adapted from an existing verification suite through a revised
  evaluation protocol" (CVDP-ECov). A 4B-parameter model reaches "69.2% pass rate and 90.4%
  average coverage".
- **Grading.** Tool re-execution ("deterministic evaluators"; simulator coverage).
- **Scale.** Not in the abstract.
- **Relation.** Complementary; coverage-graded.
- **Status.** VERIFIED (abstract).

#### A18. GRPO with State Mutations (test-plan benchmark)

- **Organisation.** Kochar, Pinckney, Liu, Ho, Deng, Ren, Khailany.
- **Date.** 2026-01-12.
- **URL.** https://arxiv.org/abs/2601.07593
- **Description.** Benchmark and training method for stimulus and test-plan generation. Frontier
  models "achieve only 15.7-21.7% success rates on generating stimuli that pass golden RTL
  designs"; the trained 7B model reaches "a 33.3% golden test pass rate and a 13.9% mutation
  detection rate".
- **Grading.** Tool re-execution (golden-design pass; mutant detection).
- **Scale.** Not in the abstract.
- **Relation.** Complementary. It grades generated tests in both directions (pass on golden,
  fail on mutant), which is the soundness and completeness pair applied to generated tests.
- **Status.** VERIFIED (abstract).

#### A19. Kumar audit of agent sign-off on seeded bugs

- **Organisation.** Vikash Kumar (described in the article as senior verification architect at
  Arm; the work is described as independent). Reported by Brian Bailey, Semiconductor
  Engineering.
- **Date.** Article dated 2026-11-02.
- **URL.** https://semiengineering.com/putting-ai-to-the-test/
- **Description.** As reported in the article: 25 hand-coded designs with 806 hand-seeded
  functional bugs; three models were told to verify each design and report when confident. The
  article quotes: "Claude Opus 5 detected 79.2% of seeded defects, GPT-5.4 detected 76.2%, and
  GLM-5.2 detected 62.8%" and "All three models reached 100% of their self-defined verification
  goals and declared sign-off despite remaining functional defects." The article states that
  "The RTL has never been made public" and that each model was run three times.
- **Grading.** Detection against a known seeded set; the mechanism (tool or manual) is not
  stated in the article.
- **Scale.** 25 designs; 806 bugs; 3 models; 3 runs each.
- **Relation.** Complementary. It measures escapes of agent-built verification environments;
  this project measures escapes of a human-built one. It is the nearest item found to "an
  agent benchmark about verification quality".
- **Status.** UNVERIFIED. Reason: no primary report was located; all figures come from the
  trade-press article, which was fetched and read.

#### A20. MooresLab Verification Collateral Benchmark

- **Organisation.** MooresLabAI (Austin, Texas).
- **Date.** Not read.
- **URL.** https://benchmark.mooreslab.ai/
- **Description.** The page metadata reads: "Build a testbench. Get it scored. Climb the
  leaderboard. Build the verification collateral you would ship for a standard IP block, and
  have it rated against a published rubric, with evidence down to the file and line." The
  application has routes named samples, leaderboard, contest, scorecard and methodology.
- **Grading.** A "published rubric"; whether the rubric is applied by tools or by a model was
  not read.
- **Scale.** Not read.
- **Relation.** Competing as a benchmark of verification collateral. It must be read in full
  before a benchmark from this project is positioned.
- **Status.** UNVERIFIED. Reason: the site is rendered client-side; only the HTML metadata was
  read.

#### A21. Long-Horizon Analog Design Bench

- **Organisation.** "Analog Design Bench Team".
- **Date.** 2026-09-27.
- **URL.** https://arxiv.org/abs/2609.33356
- **Description.** "a long-horizon agentic benchmark of 50 transistor-level design tasks
  contributed by 17 chip designers". Full-specification pass rates from 8.0% to 78.0%.
- **Grading.** Tool re-execution by "an isolated verifier". "The implementation of the grading
  benches remains hidden, while the specifications they evaluate are fully disclosed." The
  verifier "rejects prohibited idealized shortcuts".
- **Scale.** 50 tasks; "15 agent configurations across 2,250 two-hour attempts" (three
  attempts per task per configuration). Metrics: "Pass@1 ... pass@3 ... R1/R2/R3 ...
  SpecScore". Cost, output tokens and turns are reported as per-attempt means. Task curation:
  "More than twenty designers proposed 100+ tasks", with trial runs on six configurations "to
  exclude easily solved tasks". The paper notes that "Releasing the verifier supports
  reproducibility but also exposes it to future agents, creating a potential source of
  benchmark contamination."
- **Relation.** Baseline for format; the most complete methods section found in category A.
- **Status.** VERIFIED (full text searched).

#### A22. AnalogLayoutWorld

- **Organisation.** "NovaSilicon Team".
- **Date.** 2026-11-12.
- **URL.** https://arxiv.org/abs/2611.16991
- **Description.** "an open-source agent benchmark with 40 expert-reviewed tasks for end-to-end
  layout generation from fixed transistor-level netlists". "91.1% of attempts produce GDS
  layouts, but only 23.0% satisfy the benchmark's acceptance criteria." It cites TapeoutBench
  v0.1 (per a search summary of its reference list).
- **Grading.** Tool re-execution ("independent physical and post-layout electrical
  verification"); tasks ship "public simulation testbenches".
- **Scale.** 40 tasks; 13 model-harness configurations; "three independent trials per task";
  three-hour agent budget. The authors also evaluate their own agent system.
- **Relation.** Baseline for format.
- **Status.** VERIFIED (full text searched).

#### A23. ICLayout-Bench

- **Organisation.** Li, Ma, Weng, Zou, Du, Hao, Zhao, Li et al.
- **Date.** 2026-11-08.
- **URL.** https://arxiv.org/abs/2611.12982
- **Description.** Agents construct GDSII layouts from transistor-level netlists; layouts are
  "evaluated using physical verification, parasitic extraction, and post-layout simulation".
- **Grading.** Tool re-execution; pass gates, then a 100-point score.
- **Scale.** "The inventory contains 165 tasks, divided into 92 public and 73 private tasks";
  13 PDKs. Experiments: "22 configurations spanning seven models on 21 public and 19 private
  tasks". Private tasks "come from tapeout-validated designs" and use commercial flows. Cost
  per task and a token-to-score ratio are reported.
- **Relation.** Baseline for format (public/private split).
- **Status.** VERIFIED (full text searched).

#### A24. SGAnalog

- **Organisation.** Yueting Li, Weihang Ding.
- **Date.** 2026-10-02.
- **URL.** https://arxiv.org/abs/2610.03934
- **Description.** Benchmark from open-source circuits "associated with Tiny Tapeout
  manufacturing shuttles"; tasks are schematic-to-netlist transcription and device sizing.
- **Grading.** Tool re-execution (graph isomorphism; simulation against author testbenches).
  "The scorer is deterministic".
- **Scale.** "273 topologically distinct top-level designs"; 66 transcription tasks; 17 sizing
  tasks; seven models.
- **Contamination handling.** "Commit dates support model-specific training-cutoff analysis";
  "Every released netlist carries the BIG-bench canary as an ignored SPICE comment"; the paper
  adds that "The canary marks generated artifacts; it cannot protect upstream sources that were
  already public."
- **Relation.** Baseline for contamination method. This project's sources (OpenTitan) are
  likewise already public.
- **Status.** VERIFIED (full text searched).

#### A25. AnalogPortBench

- **Organisation.** Rajabi, Moussa, Saxena, Yang, Patnaik.
- **Date.** 2026-10-21.
- **URL.** https://arxiv.org/abs/2610.33088
- **Description.** "a benchmark of 54 tasks for porting ten circuits ... to the open-source
  SKY130 PDK", including infeasible specifications that the model should recognise.
- **Grading.** Tool re-execution (simulation; reference designs "verified at five process
  corners").
- **Scale.** 54 tasks; six LLMs at two reasoning levels.
- **Relation.** Baseline for format. The infeasible-task idea corresponds to a benchmark task
  whose correct answer is "this checker has no escape within the bound".
- **Status.** VERIFIED (abstract).

#### A26. SVA Generator depth-stratified benchmark

- **Organisation.** Fu, Wang, Ren, Zhang, Yang, Liu, Wang.
- **Date.** 2026-04-13.
- **URL.** https://arxiv.org/abs/2604.11044
- **Description.** Natural-language-to-SVA benchmark "stratified by AST depth" that uses
  "formal property equivalence checking ... by checking mutual implication between the
  generated and reference properties".
- **Grading.** Tool re-execution (formal equivalence).
- **Scale.** Depth tiers D1 to D4; sizes not in the abstract.
- **Relation.** Complementary. Mutual implication against a reference is the property-level
  form of this project's two queries.
- **Status.** VERIFIED (abstract).

### 3.2 Category B: quality of verification environments

#### B01. Verify the Verifier

- **Organisation.** Sanchez Villalobos, Quinn, Tyagi, Luu, Houngninou (Texas A&M University).
- **Date.** 2026-11-19 (arXiv v1).
- **URL.** https://arxiv.org/abs/2611.26588
- **Description.** An LLM cross-checks traces of passing regressions of four OpenTitan IPs
  (PWM, PATTGEN, SPI Host, CSRNG) against the documentation, writes assertions for each
  anomaly, and qualifies them formally. "Of 564 bugs inserted into four OpenTitan IPs, 68 are
  candidate scoreboard escapes"; "The framework confirmed 41 as scoreboard escapes". The full
  record is `docs/PRIOR_ART_VERIFIED.md`.
- **Grading.** Tool re-execution: JasperGold 2024.09 (counterexample on the mutant, non-vacuous
  proof on the reference RTL) and Xcelium replay of a directed UVM test; 36 of 41 reproduced.
- **Scale.** 4 IPs; 564 inserted bugs; 68 candidate escapes; one framework run per mutant; one
  seed per regression test. No artifact release is announced.
- **Relation.** Overlap. Same IPs, same term ("scoreboard escape"), same documentation-as-
  specification stance. Differences are stated in Section 4.1.
- **Status.** VERIFIED (full text; `docs/PRIOR_ART_VERIFIED.md`). Abstract re-read through the
  arXiv API on 2026-11-23.

#### B02. GateTruth

- **Organisation.** Meet Bhadra (sole author).
- **Date.** 2026-08-12.
- **URL.** https://arxiv.org/abs/2608.12635 ; https://github.com/meetbhadra701-cloud/GateTruth
- **Description.** "a mutation-testing engine and methodology for auditing RTL benchmark
  testbench rigor". Applied to the author's own suite ("46 of 60 Track A testbenches kill at
  least 95% of injected mutants") and to RTLLM v2.0 ("of 46 auditable designs, 72% fall below
  the 95% floor ... and three score 0% outright"). The abstract reports "a Goodhart effect on
  testbenches revised to pass this gate" and that a 4096-token output cap "silently truncated
  three of seven evaluated models".
- **Grading.** Tool re-execution. The reference suite gates on lint (Verilator), simulation
  against hidden vectors (Icarus, cocotb) and formal properties (SymbiYosys), then scores PPA
  (Yosys, OpenSTA, sky130). The README states: "The human reference scores **66.67 by
  construction**".
- **Scale.** 68 tasks (60 generation, 8 agentic repair); 7 models; 46 RTLLM designs audited.
- **Relation.** Overlap in question (is the checker trustworthy?), on benchmark testbenches
  rather than UVM scoreboards, by mutation rather than formal search, in the escape direction
  only. It sets a reporting norm that a benchmark from this project will be held to.
- **Status.** VERIFIED (abstract; README).

#### B03. Beyond Mutation Coverage: Auditing Verdict Reliability in RTL Generation Benchmarks

- **Organisation.** Yu-Hui Huang. Poster, NeurIPS 2026 Workshop "AI for Chip Design".
- **Date.** 2026 (workshop date not read).
- **URL.** https://neurips.cc/virtual/2026/161622
- **Description.** The abstract states that the relationship between testbench adequacy and
  verdict errors, "including both erroneous candidates that are accepted and correct candidates
  that are rejected", is underexplored. The author reproduces the RTLLM v2.0 mutation audit and
  builds "an independent reference-differential oracle to evaluate 690 outputs from two
  open-weight LLMs". Findings: wrong designs pass the official testbench ("14.5% of accepted
  candidates"), and "positional interface assumptions reject behaviorally correct candidates
  even for tasks with a perfect mutation score". Two failure modes are named: "vacuous
  execution and positional binding".
- **Grading.** Tool re-execution against a reference-differential oracle.
- **Scale.** 690 outputs; 2 LLMs; RTLLM v2.0.
- **Relation.** Overlap. It is the only item found that frames checker error in both
  directions (false accept and false reject) against an independent oracle. Its checkers are
  benchmark testbenches, its oracle is a reference design, and its traces come from LLM
  outputs, not from search.
- **Status.** VERIFIED (abstract on the conference page). The paper and the released artifacts
  were not located.

#### B04. From FIPS to FPGA with LLM Agents

- **Organisation.** Park, Kim, Kim, Cho, Cha (Lucid Motors and EYL Inc. per Semiconductor
  Engineering).
- **Date.** 2026-11-19.
- **URL.** https://arxiv.org/abs/2611.25339
- **Description.** A verification-gated agent workflow "in which a gate counts only if shown
  able to fail on negative controls and fault mutants". Audit result: "existing simulation
  gates kill only 76% of 399 tool-selected netlist mutants".
- **Grading.** Tool re-execution (netlist mutants, flaw replays, formal checks).
- **Scale.** Three RTL modules; 399 mutants.
- **Relation.** Complementary: qualification of agent-written checks by author-independent
  mutants.
- **Status.** VERIFIED (abstract; the abstract was also read as reproduced by Semiconductor
  Engineering on 2026-11-23).

#### B05. BugGen

- **Organisation.** Jasper, Luu, Pan, Tyagi, Quinn, Hu, Houngninou (four authors shared with B01;
  affiliation not read).
- **Date.** 2025-06-12.
- **URL.** https://arxiv.org/abs/2506.10501
- **Description.** Multi-agent LLM pipeline that inserts and validates functional RTL bugs.
  "Evaluated across five OpenTitan IP blocks, BugGen produced 500 unique bugs with 94%
  functional accuracy"; it "identified 104 previously undetected bugs in OpenTitan
  regressions"; it is compared against Certitude.
- **Grading.** Tool re-execution (regression detectability).
- **Scale.** 500 bugs; 5 IPs.
- **Relation.** Complementary. It is the mutant source of B01. This project's "realised
  escape" step produces a mutant from a counterexample, the reverse order.
- **Status.** VERIFIED (abstract).

#### B06. MCY (Mutation Cover with Yosys)

- **Organisation.** YosysHQ.
- **Date.** Not read (documentation, "latest").
- **URL.** https://mcy.readthedocs.io/en/latest/
- **Description.** "MCY is a new tool to help digital designers and project managers understand
  and improve testbench coverage." It mutates a synthesised netlist and uses formal equivalence
  to decide which mutations matter, then reports which of those the testbench detects.
- **Grading.** Tool re-execution (formal equivalence check plus the user's testbench).
- **Scale.** Tool.
- **Relation.** Baseline. It is the open-source mutation qualifier a reviewer will ask to see
  run on the same scoreboard. B01 does not cite it (`docs/PRIOR_ART_VERIFIED.md`, Section 3.8).
- **Status.** VERIFIED (page).

#### B07. Certitude and Synopsys Testbench Quality Assurance

- **Organisation.** Synopsys (Certitude originated at Certess). Practice paper: David Brownell,
  Analog Devices, "Who's Watching the Watchmen? The Time has Come to Objectively Measure the
  Quality of Your Verification Environment" (DVCon; year not read).
- **Date.** Commercial product; no 2026 release note found in this search.
- **URL.** https://www.synopsys.com/verification/simulation/testbench-quality-assurance.html ;
  https://dvcon-proceedings.org/wp-content/uploads/whos-watching-the-watchmen-the-time-has-come-to-objectively-measure-the-quality-of-your-verification-environment.pdf
- **Description.** Mutation-based functional qualification. The product page lists a
  "Verification improvement mode" and a "Metric mode" that "objectively measures the overall
  quality of your verification environment". The Brownell paper states that "bugs in the
  testbench code are as dangerous as bugs in the RTL".
- **Grading.** Tool re-execution (regression per fault).
- **Scale.** Tool.
- **Relation.** Baseline. It grades a testbench by faults it misses, from a fault list, in the
  escape direction only.
- **Status.** VERIFIED (page; first page of the paper). The product page yielded little text.

#### B08. SIMT-aware lockstep verification for an open-source RISC-V GPGPU

- **Organisation.** Moussa, Ibrahim, Sudky, Fawzy, Nabil, Sayed, Hassan, Yoon.
- **Date.** 2026-09-10.
- **URL.** https://arxiv.org/abs/2609.13311
- **Description.** A UVM 1.2 environment for Vortex that "renders verdicts via two
  injection-qualified checkers: a bidirectional end-state scoreboard and a per-instruction,
  per-lane lockstep comparator". The checking found defects "on both sides of the comparison",
  including "a reference-model fetch bug found by the lockstep itself". The paper describes
  "Mutation-based qualification of checkers" as "established practice".
- **Grading.** Tool re-execution (fault-injection guards that must fail on injection).
- **Scale.** One DUT.
- **Relation.** Complementary: checker qualification by injection, practised by the
  environment's own authors.
- **Status.** VERIFIED (abstract; three passages of the full text).

#### B09. Independent data-integrity verification for LLM-driven coverage closure

- **Organisation.** Venkata Krishna Kumar Vedantam.
- **Date.** 2026-10-15.
- **URL.** https://arxiv.org/abs/2610.21570
- **Description.** A coverage-closure agent in which "data integrity is checked by scoreboards
  that are separate from the model". "A reactive scoreboard monitor ... also found a
  clock-domain-crossing bug in the author's own stimulus code." The abstract lists its own
  weaknesses: "three designs, no baseline, no ablation".
- **Grading.** Tool re-execution (cocotb-coverage reports; scoreboards).
- **Scale.** Three designs.
- **Relation.** Complementary: independence of the checker from the generator.
- **Status.** VERIFIED (abstract).

#### B10. SoK: You Find What You Seek

- **Organisation.** Abarajithan, Ma, Tirelli, Meza, Restuccia, Sturton, Kastner.
- **Date.** 2026-09-23.
- **URL.** https://arxiv.org/abs/2609.27300
- **Description.** Analysis of "52 fuzzers across RTL/IP, CPU, NoC, and SoC designs" that
  "frames verification as a bounded search ... defined by its objective, oracle, guidance,
  input generation, target abstraction, and budget". "Consequently, a campaign only uncovers
  failures it can effectively reach, recognize, and prioritize".
- **Grading.** Not applicable (systematisation).
- **Scale.** 52 fuzzers.
- **Relation.** Complementary. It supplies vocabulary for the oracle problem that a reviewer
  from the security community will use.
- **Status.** VERIFIED (abstract).

#### B11. SoK: ARCUS

- **Organisation.** Murali, Saravanan, Sai Manoj P D, Venkat.
- **Date.** 2026-08-25.
- **URL.** https://arxiv.org/abs/2608.23933
- **Description.** Analysis of hardware fuzzing across ISA, microarchitecture and RTL. It names
  "reliable and scalable golden reference models" among unmet needs.
- **Grading.** Not applicable.
- **Scale.** Not in the abstract.
- **Relation.** Complementary (reference-model trust).
- **Status.** VERIFIED (abstract).

#### B12. A Survey on LLM-Integrated Hardware Design Verification

- **Organisation.** Zheng, Imperial, Nadimi, Kong.
- **Date.** 2026-10-06.
- **URL.** https://arxiv.org/abs/2610.10580
- **Description.** Survey of LLM-assisted functional verification. The abstract states: "tool
  acceptance alone does not establish verification correctness, since assertions, tests,
  repairs, or proofs may satisfy available checks without faithfully capturing the complete
  design intent." The body states: "A stronger benchmark asks whether the testbench drives
  meaningful scenarios, reaches structural and functional coverage targets, detects injected
  bugs or RTL mutants, and avoids false passes."
- **Grading.** Not applicable.
- **Scale.** Survey.
- **Relation.** Complementary. It states the reviewer expectation for testbench benchmarks.
  Whether it covers B01 (published six weeks later) is excluded by date.
- **Status.** VERIFIED (abstract; passages).

#### B13. STG: Structured Testbench Generation

- **Organisation.** Huang, Kao, Deng, Hsin, Hsieh, Liang, Tsou, Chen et al.
- **Date.** 2026-06-11.
- **URL.** https://arxiv.org/abs/2606.12983
- **Description.** Deterministic testbench generation from design structure; it "reduces
  false-pass verdicts on incorrect DUTs" and "helps identify errors in RTL generation
  benchmarks by exposing faulty benchmark testbenches".
- **Grading.** Tool re-execution.
- **Scale.** Not in the abstract.
- **Relation.** Complementary (false-pass rate of testbenches as a measured quantity).
- **Status.** VERIFIED (abstract).

#### B14. CorrectBench

- **Organisation.** Qiu, Zhang, Drechsler, Schlichtmann, Li.
- **Date.** 2024-11-13.
- **URL.** https://arxiv.org/abs/2411.08510
- **Description.** LLM testbench generation "with functional self-validation and
  self-correction"; it "can validate the correctness of the generated testbenches with a
  success rate of 88.85%".
- **Grading.** Tool re-execution.
- **Scale.** Not in the abstract.
- **Relation.** Complementary (validation of a testbench without a golden design).
- **Status.** VERIFIED (abstract).

#### B15. Measuring the Checker: Mutation Analysis for GPU-Kernel Benchmark Oracles

- **Organisation.** Mingzhe Du and three co-authors (names not read).
- **Date.** 2026-09-02 (arXiv v1, per the listing summary).
- **URL.** https://arxiv.org/abs/2609.22220
- **Description.** Reported to apply mutation analysis to the correctness checkers of a GPU-kernel benchmark, with a released artifact (KernelBench-M).
- **Grading.** Tool re-execution (reported).
- **Scale.** Reported: 188 problems, about 10,000 mutants (not read).
- **Relation.** Adjacent: grades the checker of a benchmark by mutation, as `docs/RESULTS_E12.md` grades a UVM checker by checker mutation.
- **Status.** UNVERIFIED (seen in a search-engine summary on 2026-12-20; not opened; nothing here is a quotation, L1 and L15).

#### B16. Beyond Coverage and Mutation: A Blind-Spot Analysis of LLM-Generated Unit Tests

- **Organisation.** Not read.
- **Date.** 2026-10 (arXiv number 2610.32548).
- **URL.** https://arxiv.org/abs/2610.32548
- **Description.** Reported to define an oracle-strength measure that perturbs return values and exceptions to test whether assertions notice.
- **Grading.** Tool re-execution (reported).
- **Scale.** Not read.
- **Relation.** Adjacent (software): oracle adequacy separate from coverage.
- **Status.** UNVERIFIED (seen in a search-engine summary on 2026-12-20; not opened; nothing here is a quotation, L1 and L15).

#### B17. Oracles That Cannot Fail: Anchoring and the Expectation That Moves With the Fault

- **Organisation.** Not read.
- **Date.** 2026-08 (arXiv number 2608.17214).
- **URL.** https://arxiv.org/abs/2608.17214
- **Description.** Only the title was seen. The title names the mechanism of E11 Finding B (an expectation that follows the observed behaviour); whether the paper describes the same mechanism is not established.
- **Grading.** Not read.
- **Scale.** Not read.
- **Relation.** Possible overlap with E11, Section 3.3; to be read before any comparison is written.
- **Status.** UNVERIFIED (seen in a search-engine summary on 2026-12-20; not opened; nothing here is a quotation, L1 and L15).

#### B18. LLM-Based Test Oracles: Source-of-Authority Taxonomy, a systematic literature review

- **Organisation.** Not read.
- **Date.** 2026-07 (arXiv number 2607.05031).
- **URL.** https://arxiv.org/abs/2607.05031
- **Description.** Reported to find that few LLM-oracle studies measure oracle quality by mutation killing.
- **Grading.** Literature review.
- **Scale.** Not read.
- **Relation.** Context for the oracle-independence argument.
- **Status.** UNVERIFIED (seen in a search-engine summary on 2026-12-20; not opened; nothing here is a quotation, L1 and L15).

#### B19. Practitioner reports of transaction-handle reuse in UVM analysis paths

- **Organisation.** Verification Academy forum threads; DVCon scoreboarding papers.
- **Date.** various.
- **URL.** https://verificationacademy.com/forums/uvm/analysistlmfifo-only-gets-latest-trans
- **Description.** Forum threads report the symptom that every queued item shows the last transaction when a producer writes one reused handle, and recommend cloning. Reported as a common beginner error.
- **Grading.** Practitioner reports.
- **Scale.** Not applicable.
- **Relation.** Prior record of the pattern behind E11 Finding B; no record found of its masking of dropped results.
- **Status.** UNVERIFIED (seen in a search-engine summary on 2026-12-20; not opened; nothing here is a quotation, L1 and L15).

### 3.3 Category C: formal analysis of testbench code; UVM on open-source simulators

#### C01. UVM support in Verilator

- **Organisation.** Antmicro; CHIPS Alliance; the Verilator project.
- **Date.** Antmicro post "Support for upstream UVM 2017 in Verilator", 2025-10-28. CHIPS
  Alliance SV Tools Project launch, 2026-03-30.
- **URL.** https://antmicro.com/blog/2025/10/support-for-upstream-uvm-2017-in-verilator ;
  https://github.com/verilator/uvm ;
  https://www.chipsalliance.org/news/sv-tools-project-launch/
- **Description.** Verilator runs the upstream UVM 2017 library as of the Antmicro post. The
  `verilator/uvm` repository carries the Accellera "IEEE 1800.2-2020" library (the README gives the kit version as "1800.2 2020.3.1"), with a note that the implementation "deviates from the 1800.2-2020
  standard". The SV Tools Project groups "the sv-tests suite, the Verible toolkit, the Synlig
  SV synthesis tool" and related tools for "SystemVerilog/UVM codebases".
- **Grading.** Not applicable.
- **Scale.** Tooling.
- **Relation.** Complementary, as the enabler of this project's replay engine
  (`docs/RESULTS_E02.md`, Section 2). No published use of Verilator to run OpenTitan block-level
  UVM scoreboards was found in this search.
- **Status.** VERIFIED (pages). A 2026 statement of full UVM 2020 or full constrained-random
  support in a Verilator release note was not found.

#### C02. Forbench

- **Organisation.** Yang, Che, Zheng, Hu, Zhang.
- **Date.** 2026-08-02.
- **URL.** https://arxiv.org/abs/2608.01045
- **Description.** "a word-level symbolic simulation framework that retains the familiar
  execution semantics of simulation but augments it with solver-backed symbolic signals and
  state transitions", with a Python (cocotb-like) interface.
- **Grading.** Tool re-execution.
- **Scale.** Tool.
- **Relation.** Complementary. It makes the stimulus symbolic and leaves the testbench's checks
  as written; it analyses the design through the testbench, not the testbench's checker
  against a specification. UVM is not mentioned in the passages read.
- **Status.** VERIFIED (abstract; passages).

#### C03. CIRCT-based open-source verification stack

- **Organisation.** Normal Computing (post by Thomas Ahle).
- **Date.** 2026-03-02.
- **URL.** https://normalcomputing.com/blog/building-an-open-source-verilog-simulator-with-ai-580k-lines-in-43-days
- **Description.** "we used AI Agents to land 2,968 commits on a CIRCT fork — adding a full
  event-driven simulator, VPI/cocotb integration, UVM runtime support, bounded model checking,
  logic equivalence checking, and mutation testing."
- **Grading.** Self-report (engineering account).
- **Scale.** 2,968 commits in 43 days.
- **Relation.** Complementary, as a second open-source route to UVM execution and to bounded
  model checking in one tool chain.
- **Status.** VERIFIED (page; opening sections).

Not found in this search for category C: a formal semantics or formalisation of UVM constructs
(phasing, TLM ports, analysis FIFOs); model checking or symbolic execution applied to UVM
scoreboard or monitor code; a published synthesizable port of a production UVM scoreboard.
Queries 7, 18, 33, 40, 44 and 45 of `tools/landscape_queries.txt` address these topics.

#### C04. Open-Source LLM-Driven Formal Verification: A Multi-Agent Pipeline for RTL Repair

- **Organisation.** Not read.
- **Date.** 2026-07 (arXiv number 2607.28877).
- **URL.** https://arxiv.org/abs/2607.28877
- **Description.** Reported to have an LLM write a typed intermediate representation from which a compiler emits SystemVerilog assertions, with Yosys, SymbiYosys and Z3 in the loop.
- **Grading.** Tool re-execution (reported).
- **Scale.** Not read.
- **Relation.** Candidate method for generating checker ports with the toolchain of this project (`docs/SELF_REVIEW_03.md`, Section 3).
- **Status.** UNVERIFIED (seen in a search-engine summary on 2026-12-20; not opened; nothing here is a quotation, L1 and L15).

### 3.4 Category D: companies and projects building AI agents for design verification

#### D01. ChipAgents

- **Organisation.** ChipAgents.
- **Date.** 2026.
- **URL.** https://chipagents.ai/research/build-a-chip-bench
- **Description.** Vendor of agentic chip-design software and author of A02. Its research page
  lists a November 2026 item titled "The Current Open RTL Benchmarks Are Finished" (title read
  in the site navigation; the item was not opened). Reported funding and deployment figures
  come from trade press and were not verified.
- **Grading.** Self-report, plus the tool-graded A02.
- **Scale.** Company.
- **Relation.** Competing as a benchmark publisher with a commercial interest in the result.
- **Status.** VERIFIED (page) for the benchmark; company figures UNVERIFIED.

#### D02. Cadence ChipStack AI Super Agent

- **Organisation.** Cadence.
- **Date.** Reported launch 2026-02.
- **URL.** https://www.cadence.com/en_US/home/company/newsroom/press-releases/pr/2026/cadence-unleashes-chipstack-ai-super-agent-pioneering-a-new.html
- **Description.** Reported as an agentic system for front-end design and verification that
  includes formal plan and SVA generation proven with Jasper. Reported customer figures (for
  example at Tenstorrent and Altera) are vendor statements.
- **Grading.** Self-report.
- **Scale.** Customer cases.
- **Relation.** Complementary.
- **Status.** UNVERIFIED. Reason: `cadence.com` returned a stub page to `curl`; content known
  from search summaries only.

#### D03. Synopsys Design Verification Agent

- **Organisation.** Synopsys (blog by Anand Thiruvengadam).
- **Date.** 2026-09-10.
- **URL.** https://www.synopsys.com/blogs/chip-design/agentic-ai-drives-verification-closure-thermal-analysis.html
- **Description.** "The verification team provides DV Agent with the design specification, the
  RTL code, the existing test repository, and the coverage targets. The agent then builds a
  verification plan, generates testbenches, runs regression ... closes coverage, and resolves
  test failures in one autonomous flow." Demonstration: "an IP design with roughly 12,000 lines
  of RTL code, DV Agent improves functional coverage by 12% and code coverage by 26%".
- **Grading.** Self-report; coverage metrics only.
- **Scale.** Two demonstration designs.
- **Relation.** Complementary. The reported success measure is coverage.
- **Status.** VERIFIED (page).

#### D04. Siemens Questa One Agentic Toolkit

- **Organisation.** Siemens.
- **Date.** Reported 2026-02-27.
- **URL.** https://news.siemens.com/ (regional pages; none fetched)
- **Description.** As described by Tom's Hardware (fetched): the toolkit "has five separate
  agents: RTL Code Agent, Lint Agent, CDC Agent, Verification Planning Agent, and Debug Agent."
- **Grading.** Self-report.
- **Scale.** Product.
- **Relation.** Complementary.
- **Status.** UNVERIFIED. Reason: the Siemens primary page was not fetched; the quotation is
  from the Tom's Hardware article
  (https://www.tomshardware.com/tech-industry/semiconductors/the-state-of-agentic-ai-in-chip-design-tools-in-2026-cadence-synopsys-and-siemens-all-pitch-autonomous-engineers).

#### D05. Bronco AI

- **Organisation.** Bronco AI (Y Combinator Summer 2023, San Francisco).
- **Date.** Founded 2023.
- **URL.** https://www.ycombinator.com/companies/bronco-ai
- **Description.** "Our mission is to build AI silicon verification engineers that find bugs,
  drive functional coverage, and help companies ship working chips on time."
- **Grading.** Self-report. No public evaluation was found.
- **Scale.** Company.
- **Relation.** Complementary.
- **Status.** VERIFIED (page).

#### D06. MooresLabAI

- **Organisation.** MooresLabAI (Austin, Texas).
- **Date.** 2026.
- **URL.** https://www.mooreslab.ai/
- **Description.** Products MooreIP ("Automate the full IP development lifecycle, from spec to
  signoff") and MooreSoC. The home page states: "Deployed at 15+ chip companies worldwide."
  The site links to the benchmark in entry A20.
- **Grading.** Self-report; A20 for the benchmark.
- **Scale.** Company.
- **Relation.** Competing as a publisher of a verification-collateral benchmark.
- **Status.** VERIFIED (page).

#### D07. Design Conductor

- **Organisation.** "The Verkor Team" (Krishna, Krishna, Chin).
- **Date.** 2026-02-06.
- **URL.** https://arxiv.org/abs/2603.08716
- **Description.** "an autonomous agent which applies the capabilities of frontier models to
  build semiconductors end-to-end"; a RISC-V CPU from "a 219-word requirements document" to
  GDSII in 12 hours, including the agent's own testbench.
- **Grading.** Self-report (timing and CoreMark figures).
- **Scale.** One CPU family.
- **Relation.** Complementary. The agent verifies its own design with its own testbench.
- **Status.** VERIFIED (abstract).

#### D08. HORIZON

- **Organisation.** Yu, Deng, Pinckney, Khailany.
- **Date.** 2026-06-26.
- **URL.** https://arxiv.org/abs/2606.28279
- **Description.** A self-evolving agent harness evaluated "on ChipBench, RTLLM, Verilog-Eval,
  and nine CVDP categories, achieving 100% benchmark completion across all suites". The
  authors add: "we do not claim that agentic AI for hardware design is solved: these benchmarks
  are controlled proxies".
- **Grading.** Tool re-execution through the benchmarks' own evaluators.
- **Scale.** Four suites.
- **Relation.** Complementary, as evidence that the public RTL suites no longer separate
  agents. Which nine CVDP categories were used was not read.
- **Status.** VERIFIED (abstract).

#### D09. UCAgent

- **Organisation.** Wang, Yao, Pi, Li, Song, Wang, Xie, Wang et al.
- **Date.** 2026-03-26.
- **URL.** https://arxiv.org/abs/2603.25768
- **Description.** "an end-to-end agent that automates hardware block-level functional
  verification" in "a pure Python verification environment using Picker and Toffee", with "a
  configurable 31-stage fine-grained verification workflow ... where each stage is verified by
  an automated checker".
- **Grading.** Tool re-execution (coverage: "up to 98.5% code coverage and up to 100%
  functional coverage").
- **Scale.** UART, FPU and integer divider are named.
- **Relation.** Complementary.
- **Status.** VERIFIED (abstract).

#### D10. UVMarvel

- **Organisation.** Ye, Pan, Liu, Hu, Zhou, Xu, Fang, Wang et al.
- **Date.** 2026-05-06.
- **URL.** https://arxiv.org/abs/2605.04704
- **Description.** LLM framework that builds "subsystem-level UVM testbenches across mainstream
  bus protocols", with "an average code coverage of 95.65%".
- **Grading.** Tool re-execution (coverage).
- **Scale.** Not in the abstract.
- **Relation.** Complementary.
- **Status.** VERIFIED (abstract).

#### D11. HAVEN

- **Organisation.** Meng, Lu, Lin, Yeh, Wu, Wu.
- **Date.** 2026-04-30.
- **URL.** https://arxiv.org/abs/2604.27643
- **Description.** Template- and DSL-based UVM testbench synthesis that keeps the LLM from
  writing HDL directly. "100% compilation success, 90.6% code coverage, and 87.9% functional
  coverage on average".
- **Grading.** Tool re-execution (coverage).
- **Scale.** "19 open-source IP designs spanning three interface protocols".
- **Relation.** Complementary.
- **Status.** VERIFIED (abstract).

#### D12. Agentic Python framework for UVM testbench synthesis

- **Organisation.** Vikash Kumar (the same author name as A19).
- **Date.** 2026-11-12.
- **URL.** https://arxiv.org/abs/2611.16202
- **Description.** Generates protocol-aware UVM testbenches from a JSON "Verification
  Manifest". On an AHB-to-APB bridge the abstract reports "96.8% functional coverage" and a
  bring-up speedup of 4.7 times.
  "The generated scoreboard independently identified a critical RTL functional fault that the
  manual baseline missed entirely."
- **Grading.** Tool re-execution (coverage) and self-reported effort figures.
- **Scale.** One bridge in depth; four protocol families.
- **Relation.** Complementary. A generated scoreboard is compared with a manual one on one
  fault.
- **Status.** VERIFIED (abstract).

#### D13. Spec2Cov and the token-allocation study

- **Organisation.** Lowe, Hilaneh, Babbit, Gopalan, Chhabria, Arora (Spec2Cov); Patel,
  Chhabria, Arora (token allocation).
- **Date.** 2026-04-17 (both).
- **URL.** https://arxiv.org/abs/2604.15606 ; https://arxiv.org/abs/2604.15657
- **Description.** Spec2Cov generates stimulus from specifications for code-coverage closure:
  "Across 26 designs ... including problems from the CVDP benchmark suite ... achieving 100%
  coverage on simpler designs and up to 49% on more complex designs." The companion study
  classifies coverage holes and tracks token usage in six categories.
- **Grading.** Tool re-execution (simulator coverage).
- **Scale.** 26 designs.
- **Relation.** Complementary. The token-accounting scheme is a model for cost reporting.
- **Status.** VERIFIED (abstracts).

#### D14. MARVEL

- **Organisation.** Collini, Ahmad, Ah-kiow, Karri.
- **Date.** 2025-05-17 (v3 2026-02-23).
- **URL.** https://arxiv.org/abs/2505.11963
- **Description.** Multi-agent framework for security bug finding on "a known buggy SoC based
  on OpenTitan from the Hack@DATE competition". "of the 51 issues reported by MARVEL, 19 are
  valid security vulnerabilities, 14 are concrete warnings, and 18 are hallucinated reports."
- **Grading.** Manual triage of reports against known bugs.
- **Scale.** One SoC; 51 reports.
- **Relation.** Complementary. Its three-way report classification is a model for reporting
  agent findings that include false alarms.
- **Status.** VERIFIED (abstract).

#### D15. ProofLoop

- **Organisation.** Mashnoor, Kamali, Azar.
- **Date.** 2026-04-25.
- **URL.** https://arxiv.org/abs/2604.23100
- **Description.** "a tool-augmented ReAct agent that generates SVA from natural-language
  specifications using a solver-in-the-loop approach" with JasperGold; "93.7% syntax
  correctness and 82.0% functional correctness" on FVEval Design2SVA.
- **Grading.** Tool re-execution (JasperGold).
- **Scale.** FVEval Design2SVA.
- **Relation.** Complementary.
- **Status.** VERIFIED (abstract).

#### D16. Agentic AI-based coverage closure for formal verification

- **Organisation.** Pothireddypalli, Raman, Gadde, Kumar.
- **Date.** 2026-03-03.
- **URL.** https://arxiv.org/abs/2603.03147
- **Description.** Agentic workflow that analyses formal coverage, identifies gaps and
  generates properties, on "open-source and internal designs".
- **Grading.** Tool re-execution (formal coverage).
- **Scale.** Not in the abstract.
- **Relation.** Complementary.
- **Status.** VERIFIED (abstract).

#### D17. Tesfay thesis on agentic testbench generation

- **Organisation.** Reported: University of Jyväskylä (thesis, 2026).
- **Date.** Reported 2026.
- **URL.** https://www.doria.fi/handle/10024/195816
- **Description.** Reported: agentic LLM testbench generation for industrial IP, with each
  generated environment scored against a production testbench and ten mutants per design.
- **Grading.** Reported: mutant detection.
- **Scale.** Reported: ten mutants per design.
- **Relation.** Complementary (mutant-graded comparison of generated and production
  testbenches).
- **Status.** UNVERIFIED. Reason: the repository page returned a bot challenge; content known
  from a search summary only.

#### D18. Autonomous verification agents of the three EDA vendors (2026)

- **Organisation.** Synopsys, Cadence, Siemens EDA.
- **Date.** 2026-02 to 2026-07 (reported).
- **URL.** https://mindpattern.ai/s/cross-category-all-three-eda-incumbents-shipped-long-running-autonomous-agents-in-the-same-week
- **Description.** Secondary news reports that each vendor shipped agents that generate testbenches, test plans and verification code. Vendor figures are the vendors' own.
- **Grading.** Self-report (vendors).
- **Scale.** Products.
- **Relation.** Context: generated scoreboards are a growing population of checkers to be audited.
- **Status.** UNVERIFIED (seen in a search-engine summary on 2026-12-20; not opened; nothing here is a quotation, L1 and L15).

### 3.5 Category E: datasets

#### 3.5.1 Entries

#### E01. VeriBugBench-v1.0

- **Organisation.** Meng, Feng, Zhao, Zhang, Lei, Mao, Wu.
- **Date.** 2026-09-16.
- **URL.** https://arxiv.org/abs/2609.18022
- **Description.** Framework for building RTL debugging benchmarks: a mutation library that
  maps "repair patterns observed in RTL bug-fix histories to 19 executable inverse operators",
  with LLM-enhanced testbenches.
- **Grading.** Tool re-execution (execution-based retention).
- **Scale.** "45 open-source projects yields VeriBugBench-v1.0, with 2,608 executable
  single-fault instances". Mean project-level fault observability rose "from 36.01% to 39.54%".
- **Relation.** Complementary. The observability figures state how weak the projects' own
  testbenches are.
- **Status.** VERIFIED (abstract).

#### E02. HWFixBench

- **Organisation.** Fu, Li, Jin, Guo (Kansas State University; University of Science and
  Technology of China).
- **Date.** 2025.
- **URL.** https://par.nsf.gov/servlets/purl/10631598
- **Description.** Benchmark "derived from 500 pull requests and 1,481 bug fixes across 12
  widely-used open-source hardware projects", with "full hardware simulation support".
- **Grading.** Tool re-execution.
- **Scale.** 500 pull requests; 1,481 fixes; 12 projects.
- **Relation.** Complementary (real-bug corpus).
- **Status.** VERIFIED (first page of the PDF).

#### E03. EquivSVA

- **Organisation.** FNU Aditi.
- **Date.** 2026-09-22.
- **URL.** https://arxiv.org/abs/2609.26751 ; https://github.com/aditigupta96/EquivSVA
- **Description.** Dataset organised by behaviour family: four structurally distinct RTL
  implementations of the same behaviour, shared gold properties, three mutants.
- **Grading.** Tool re-execution: "a fixed 17-job validation suite covering RTL equivalence,
  gold-property proofs, property reachability, mutant distinguishability, and gold-property
  checks on mutants".
- **Scale.** "120 behavior families across 12 categories, 480 reference RTL implementations,
  914 gold properties, and 360 mutants". (Quotations from this abstract are given with its
  line-break hyphens removed.)
- **Relation.** Complementary. It tests whether a property depends on externally observable
  behaviour or on one implementation, which is the oracle-anchoring concern of
  `docs/RESEARCH_PLAN.md`.
- **Status.** VERIFIED (abstract).

#### E04. UVLLM error dataset

- **Organisation.** Hu, Ye, Xu, Sun, Zhang, Jiao, Pan, Zhou et al.
- **Date.** 2024-11-25.
- **URL.** https://arxiv.org/abs/2411.16238
- **Description.** UVM-based framework for testing and repairing RTL, with a benchmark of
  erroneous RTL. "a syntax error fix rate of 86.99% and a functional error fix rate of 71.92%".
- **Grading.** Tool re-execution.
- **Scale.** Reported as 331 code instances (search summary; not in the abstract).
- **Relation.** Complementary.
- **Status.** VERIFIED (abstract); dataset size UNVERIFIED.

#### E05. Hardware security bug characteristics in OpenTitan

- **Organisation.** Ah-kiow, Tan.
- **Date.** 2024-02-01.
- **URL.** https://arxiv.org/abs/2402.00684
- **Description.** Manual classification of OpenTitan bug reports and fixes. "53% of the bugs
  in OpenTitan have potential security implications and ... 55% of all bug fixes modify only
  one file."
- **Grading.** Manual classification.
- **Scale.** Count of bugs not in the abstract.
- **Relation.** Complementary (source of real OpenTitan bugs for realised escapes).
- **Status.** VERIFIED (abstract).

#### E06. CirFix

- **Organisation.** Reported: Ahmad et al., 2022.
- **Date.** Reported 2022.
- **URL.** Not fetched.
- **Description.** Reported: executable RTL repair scenarios, each with a failing testbench.
- **Grading.** Tool re-execution.
- **Scale.** Reported: 32 scenarios.
- **Relation.** Complementary.
- **Status.** UNVERIFIED. Reason: known only from citations in A14 and from a search summary.

#### 3.5.2 Datasets described under other categories

| Entry | Corpus | Size | Publicly released |
|---|---|---|---|
| B05 BugGen | LLM-inserted RTL bugs in OpenTitan IPs | 500 bugs, 5 IPs | Not read |
| B01 Verify the Verifier | Candidate scoreboard escapes | 68 (41 confirmed) | No release announced |
| A14 HWE-Bench | Real bug-fix pull requests | 417 tasks, 6 repositories | Stated as benchmark |
| A11 AssertLLM2 | Designs with mutated buggy variants | 83 designs | "open-source benchmark" |
| A12 HierSVA-DS | Modules with reference SVA | 342 modules; 28 module-bug pairs | Yes (anonymous links in abstract) |
| A06 ChipBench | Manually injected debugging cases | 89 cases | Yes |
| A08 RTL-BenchLS | Formally verified designs | >10,000 | Reported open-source; not read |
| A24 SGAnalog | Tiny Tapeout analog designs | 273 designs | Yes, with canary |
| A19 Kumar audit | Hand-seeded bugs | 806 bugs, 25 designs | No ("never been made public") |

Not found in this search for category E: a public corpus of UVM environments; a public corpus
of regression traces; a public set of labelled scoreboard or monitor defects.

### 3.6 Seen and not entered

These items appeared in results and were judged not similar, or were not opened. They are
listed so that a refresh does not re-evaluate them from nothing.

| Item | URL | Reason |
|---|---|---|
| PDAgent-Bench | https://arxiv.org/abs/2606.17253 | Physical design; 353 problems including conceptual questions. Abstract read. |
| Floorplanning agent evaluation (Nova-Silicon) | https://arxiv.org/abs/2611.12048 | One industrial design; physical design only. Abstract read. |
| ASIC-Agent-Bench | https://arxiv.org/abs/2508.15940 | Agent system paper; benchmark is secondary. Abstract read. |
| Synthesis-in-the-loop evaluation | https://arxiv.org/abs/2603.11287 | Re-scoring of VerilogEval and RTLLM by synthesis quality. Abstract read. |
| TuRTLe | https://arxiv.org/abs/2504.01986 | Aggregation of existing RTL benchmarks. Abstract read. |
| RTL-BenchMT | https://arxiv.org/abs/2605.15537 | Agentic maintenance of RTL benchmarks (flawed and overfitted cases). Abstract read; candidate for entry at the next refresh. |
| SpecLoop, SpecAlign | arXiv:2603.02895, arXiv:2605.25181 | Specification consistency for RTL and SVA. Not opened. |
| AutoVeriFix | arXiv:2509.08416 | Reports a false-positive rate of generated testbenches. Not opened. |
| GoldenFuzz (NDSS 2026) | Not fetched | CPU fuzzing with a golden reference model. Not opened. |
| SemiWiki article on LLM-generated testbenches that compile but do not verify (title from the URL) | https://semiwiki.com/chiplet/366969-why-your-llm-generated-testbench-compiles-but-doesnt-verify-the-verification-gap-problem | Blocked on fetch. Not opened. |
| DVCon regression-triage submission 53 | https://dvcon-proceedings.org/wp-content/uploads/submission_53.pdf | Triage, not checker quality. Not opened. |

## 4. Closest neighbours

The five items a reviewer is most likely to set beside this project. "This project" denotes
the method of `docs/RESEARCH_PLAN.md` and the result of `docs/RESULTS_E02.md`. The state of
this project on 2026-11-23 is: one false-alarm class replay-confirmed on the unmodified UVM
classes and under independent audit; the formal search (SymbiYosys BMC over the product
machine) is specified and in progress; no formal counterexample has been reported yet.

### 4.1 Verify the Verifier (B01)

| They do; this project does not | This project does; they do not |
|---|---|
| Evaluate four IPs (PWM, PATTGEN, SPI Host, CSRNG). | Model the monitor and scoreboard formally and make the checker the object of search. |
| Confirm 41 escapes, each tied to an RTL mutant, and reproduce 36 in the native UVM bench on Xcelium. | Search without a supplied mutant and without a regression trace as the starting point. |
| Run the native dvsim bench, with a selected set of functional tests, on a commercial simulator. | Search the rejection direction (false alarms); E02 reports 99 replay-confirmed false alarms in 640 runs. |
| Use an LLM to detect anomalies in passing traces and to write assertions. | Fix one audited, documentation-only oracle in advance. |
| Report a measured false-positive rate of the generated assertions (86 of 167 fail on the reference RTL). | Examine current OpenTitan `master` as well as `earlgrey_1.0.0`. |
| | Use an open-source tool chain (Verilator, SymbiYosys). |

Open in both: neither has published an artifact as of 2026-11-23.

### 4.2 Beyond Mutation Coverage (B03)

| They do; this project does not | This project does; they do not |
|---|---|
| Measure both verdict-error directions on a published population: 690 LLM-generated designs against RTLLM v2.0 testbenches. | Target production UVM monitors and scoreboards rather than benchmark testbenches. |
| Relate verdict errors to mutation score, and show that a perfect mutation score does not exclude false rejections. | Derive the oracle from documentation, not from a reference design. |
| Name two general failure modes (vacuous execution, positional binding). | Generate the traces by search rather than take them from model outputs. |
| Release evaluation artifacts (stated in the abstract). | Replay each finding on the real, unmodified checker classes. |

Consequence: the two-direction framing (wrongly accepted and wrongly rejected) is published
for benchmark testbenches. It is not a point of novelty by itself.

### 4.3 MCY and Certitude (B06, B07)

| They do; this project does not | This project does; they do not |
|---|---|
| Work on any design with a self-checking testbench, with no specification model. | Detect false alarms; mutation qualification cannot, because every mutant is a wrong design. |
| Produce a coverage figure over a fault population. | Judge behaviours against the specification, including behaviours of the unmutated design that the specification forbids. |
| Scale to full regressions (at one regression per fault). | Give a bounded guarantee when the search finds nothing. |
| Have two decades of industrial use (Certitude). | Find escapes that no fault in the mutation operator set produces. |

Consequence: a reviewer will ask for an MCY run on the same scoreboard as a baseline. This is
not done.

### 4.4 GateTruth (B02)

| They do; this project does not | This project does; they do not |
|---|---|
| Publish a benchmark with a leaderboard, a pinned open-source flow and a mutation-kill certificate per testbench. | Analyse UVM class-based checkers. |
| Audit an external, widely used benchmark (RTLLM v2.0) with the same engine. | Use formal search and a specification oracle. |
| Report a measurement artefact of their own harness (output-token cap) and a Goodhart effect. | Cover the false-alarm direction. |

Consequence: a benchmark from this project will be asked for the mutation-kill rate of its
own graders.

### 4.5 CVDP, verification categories cid12 to cid14 (A03)

| They do; this project does not | This project does; they do not |
|---|---|
| Provide 783 expert-written problems with agentic packaging, used as the reference suite by NVIDIA and adopted by Si2. | Ask whether a given checker is sound and complete; cid13 asks for a new checker. |
| Cover checker generation, stimulus generation and assertion generation as graded tasks. | Run on open-source simulators; cid12 to cid14 require Xcelium. |
| Report per-category failure analysis. | Ground tasks in a production repository (OpenTitan) with documentation as the only specification. |

Runners-up: HierSVA (A12), which reports both error directions for generated assertions;
TapeoutBench (A01) and Build-A-Chip-Bench (A02), which are the format models and not
neighbours in subject matter; the Kumar audit (A19), which is unverified.

## 5. Gaps

Each item is stated as "not found in this search". None is a claim that the work does not
exist. Section 1.5 lists what was not searched.

| # | Not found in this search | Nearest entries found |
|---|---|---|
| G1 | A formal model (synthesizable port or other formalisation) of a production UVM scoreboard or monitor, used as the object of model checking. | B01 (formal on RTL only), C02 (symbolic stimulus) |
| G2 | A search for false alarms of a production UVM checker: correct, specification-legal behaviour that the checker rejects. | B03 (benchmark testbenches), A12 (generated assertions) |
| G3 | Bounded proof that a checker has no escape within a stated configuration space. | None |
| G4 | A benchmark for agents whose task is to find a defect in an existing, human-written checker, graded by replay on the real checker. | A03 cid13 (generate a checker), A19 (agent verifies RTL), A20 (unverified) |
| G5 | A formal semantics or formalisation of UVM constructs (phasing, TLM, analysis ports) for verification tools. | None |
| G6 | Replay of formal counterexamples on unmodified UVM classes with an open-source simulator. | B01 (Xcelium), C01 (enabler) |
| G7 | A public corpus of UVM environments, of regression traces, or of labelled scoreboard defects. | B01 (68 candidates, not released) |
| G8 | A tool-graded UVM-level benchmark that runs on open-source tools only. | A03 (needs Xcelium), A15 (not read beyond page 1) |
| G9 | A measured human baseline (time or pass rate of engineers on the same tasks) in any category-A benchmark. | B02 (human reference by construction), A21 (designers author tasks) |
| G10 | An independent, tool-graded public evaluation of any commercial DV agent (D02 to D06). | A02 (vendor-authored), D03 (coverage on vendor designs) |

The most consequential gap for this project is G4 combined with G2: no entry found poses the
checker itself as the task, in either error direction.

## 6. Implications for a benchmark from this project

### 6.1 How the category-A entries report their methods

| Entry | Tasks | Attempts per task | Acceptance criteria | Contamination handling | Human baseline | Cost reporting |
|---|---|---|---|---|---|---|
| A01 TapeoutBench v0.1 | 13 | 1 (3 announced for the next release) | Public; "no hidden requirements" | Canary string; vendor-specific contamination label | "not established" | $ per task per setup, fixed price table |
| A02 Build-A-Chip-Bench | Not stated | Not stated | Hidden vectors and hidden VIP; separate grader container | Not stated | Reference design calibrates constraints | Not stated; run time up to 72 h shown |
| A03 CVDP | 783 | pass@1 over repeated samples | Harness released; 20 datapoints withheld | Not read | Authored by about 35 engineers; no measured baseline | Not read |
| A14 HWE-Bench | 417 | Not read | Project-native tests; FAIL-to-PASS validated | Not read | None read | $0.10 to $1.81 per task |
| A21 Long-Horizon Analog Design Bench | 50 | 3 (pass@1, pass@3, R1 to R3) | Public specification; hidden grading benches | Notes the risk of releasing the verifier | Tasks from 17 designers; easy tasks removed by trial runs | Per-attempt cost, tokens, turns |
| A22 AnalogLayoutWorld | 40 | 3 | Public simulation testbenches; independent verification | Not read | Expert-reviewed tasks | Time cost discussed |
| A23 ICLayout-Bench | 165 (40 evaluated) | Not read | 92 public and 73 private tasks | Private split | None read | Cost per task; token-to-score ratio |
| A24 SGAnalog | 66 + 17 | Not read | Deterministic scorer | Commit-date analysis; BIG-bench canary | Human reference design per sizing task | Not read |
| A09 NotSoTiny | "hundreds" | Not read | Formal equivalence | Periodic refresh; Min-K% analysis | None read | Not read |
| B02 GateTruth suite | 68 | Single-shot (Track A) | Hidden vectors; formal properties; mutation-kill certificate | Not read | Human reference = 66.67 by construction | "Cost does not track quality" (README) |

### 6.2 What a reviewer will expect

1. **Number of tasks.** The agent benchmarks of 2026 that grade by tool re-execution carry 13
   (A01), 40 (A22), 50 (A21), 68 (B02) and 165 (A23) tasks. A01 states that 13 tasks permit no
   separation of the top setups ("not separable on this data"). A first release below about 40
   tasks will be read as a pilot. With one IP (PWM) and two checker versions, the present
   material supports a pilot only; SPI Host, PATTGEN and CSRNG are needed for scale.
2. **Attempts per task.** Three attempts is the emerging norm (A21, A22; announced for A01).
   Report pass@1 and pass@3 and the per-rollout rates. A19 and B02 both report that single runs
   reorder models.
3. **Hidden versus public acceptance criteria.** The entries split: public criteria (A01),
   public specification with hidden graders (A21, A02), public and private task sets (A23).
   For this project the natural design is a public specification (the IP documentation) and a
   hidden oracle and hidden replay harness. B02's remark on CVDP shows the price of hiding
   references: outsiders cannot audit the grader. State which parts are hidden and why.
4. **Grader qualification.** After B02, B03 and B13, a benchmark whose subject is checker
   quality will be asked for evidence about its own checkers: mutation-kill rate of each
   grader, false-reject rate on known-correct submissions, and a vacuity check. B03 shows that
   a perfect mutation score does not exclude false rejections. This project's own fidelity
   chain (`docs/RESEARCH_PLAN.md`) is the corresponding evidence and should be published per
   task.
5. **Both error directions in scoring.** A12, A18 and B03 score in two directions. A task
   "find an escape" needs a paired control in which the correct answer is "none within the
   bound", in the manner of the infeasible tasks of A25; otherwise an agent that always
   reports a defect is rewarded. D14's three-way classification (valid, warning, hallucinated)
   is a usable report format.
6. **Contamination handling.** The observed measures are a canary string (A01, A24), dated
   sources with training-cutoff analysis (A24), periodic refresh (A09), a private split (A23)
   and labelling of vendors that train on inputs (A01). OpenTitan is public and widely
   trained on; B01 names training exposure as a threat. A24 states the limit plainly: a canary
   "cannot protect upstream sources that were already public". Tasks built on checker versions
   or mutations that postdate model cutoffs, and a private split, are the available answers.
7. **Human baselines.** No category-A entry reports a measured human baseline. A01 states the
   absence as a limitation and announces "an engineer's signoff". A measured baseline (time for
   a verification engineer to find a known escape) would be new in this set and is feasible at
   pilot scale.
8. **Cost reporting.** Dollars per task from a fixed price table (A01), per-attempt cost,
   tokens and turns (A21), cost per task and token-to-score ratio (A23), and per-task API cost
   (A14) are reported. D13 reports tokens by category. Report cost per task and per attempt,
   the price table and its date.
9. **Run accounting.** A01 itemises excluded and re-run trials and names the runner and its
   version. A21 announces release of all trajectories and verdicts. Publish the same.
10. **Tool chain.** A01, A02 and B02 use open-source tools only; A03 needs Xcelium for its
    verification categories. An open-source UVM replay (C01) is a differentiator and also a
    fidelity risk that reviewers will probe; `docs/RESULTS_E02.md` Section 5 item 4 already
    records it as not established.
11. **Difficulty claims.** A01 declines to claim that its tasks are hard, and A21 removes
    tasks that trial configurations solve. D08 and A02 report saturation of the earlier RTL
    suites. State difficulty as measured pass rates, not as an expectation.
12. **Independence.** A02 and A20 are published by vendors of the agents they rank; A22 and
    A21 also evaluate the authors' own systems. State any such interest. This project evaluates
    no agent of its own at present.

## 7. Change log

| Date | Change |
|---|---|
| 2026-11-23 | First edition. 48 queries run (`tools/landscape_queries.txt`). 66 entries added: A 26, B 14, C 3, D 17, E 6; 60 VERIFIED at some depth, 6 UNVERIFIED (A19, A20, D02, D04, D17, E06). Partially unverified fields inside VERIFIED entries: A13 (AAAI figures), A16 and E04 (dataset sizes), A04 (problem count), D01 (company figures). No entry superseded. Sources blocked on fetch: cadence.com, semiwiki.com, vmblog.com, doria.fi. |
| 2026-12-20 | Seven entries added from four standard and four extended web searches (E11/E12 session): B15 to B19, C04, D18, each UNVERIFIED (search summary only). Summary table of Section 2 not extended; no entry superseded. |

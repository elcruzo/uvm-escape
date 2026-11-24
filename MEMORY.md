# MEMORY.md: project memory and decision log

Durable knowledge for agents and maintainers: what was decided and why, what has gone wrong
before, and what is still open. Entries are dated. This file is versioned; it is the single
project memory. Evidence labels (verified / secondhand / hypothesis) follow `AGENTS.md`,
Section 3.1.

Last updated: 2026-11-23.

## 1. State of the project

| Date | State |
|---|---|
| 2026-11-23 | Artifacts pinned for two OpenTitan PWM versions. Real `pwm_core` simulates under Verilator for both. `scripts/setup.sh` verified in an empty directory. Self-review 01 complete. Spec oracle, checker models and replay engine in progress. No conformance result. Superseded by the next row on 2026-11-23. |
| 2026-11-23 (second entry) | Delivered: oracle revision 2 (two verdict layers), checker ports, replay engine on the real UVM classes, container image, product machines `conf_top2` and `conf_rtl`. Results recorded: E01 (calibration against the master RTL), E02 (false alarm of the master scoreboard; audit verdict CONFIRMED WITH QUALIFICATION: reduced environment, trigger condition `G >= 5P + 3 + skew`, nearly unreachable by the regression, not reproduced in the full dvsim bench), E03 (formal search reaches the E02 class unguided, also at scoreboard lead 3 to 4). Benchmark design with six validated tasks; paper draft; upstream issue drafted, not filed. In progress: E04, E05, PATTGEN, audit of the benchmark grader. Not started: SPI Host, CSRNG, openTPU, agent evaluation, large-scale campaign. Sources: `README.md`, Section 4; `docs/RESULTS_E01.md` to `RESULTS_E03.md`. |

## 2. Decisions

| # | Date | Decision | Reason |
|---|---|---|---|
| D1 | 2026-11-23 | OpenTitan is the primary platform; PWM is the first IP. | Production-quality open UVM environment with public documentation; PWM is small enough for a single-channel product machine; it is one of the IPs studied by the prior art (arXiv:2611.26588), which allows comparison. |
| D2 | 2026-11-23 | OpenTitan SPI Host, PATTGEN and CSRNG follow PWM. | Generalisation on the same IPs as the prior art. Order fixed by D25 on 2026-11-23: PATTGEN first. |
| D3 | 2026-11-23 | FeSens openTPU is a secondary case study, after the OpenTitan IPs. | An accelerator design from outside the OpenTitan methodology tests whether the method transfers. |
| D4 | 2026-11-23 | UCSB OpenTPU is excluded for now. | Recorded in `docs/RESEARCH_PLAN.md` as excluded; the plan does not state a reason. |
| D5 | 2026-11-23 | Two PWM versions are studied: `earlgrey_1.0.0` (`lowRISC/opentitan@5f6c2406`) and `master` (`@d19cc6e4`). | Natural experiment. The scoreboard was rewritten between them (2024-12 to 2025-01). The earlier version is the one the prior art cites ("release tag earlgrey_1.0.0, commit 5f6c2406", its reference [13]; verified), so known defects serve as a rediscovery test; the later version is the open question. |
| D6 | 2026-11-23 | The spec oracle is derived from documentation only. Access list: `AGENTS.md`, Section 3.3. | Independence from the checker. A disagreement between two artifacts with a common source proves nothing. |
| D7 | 2026-11-23 | Conformance is defined at trace level: the same per-cycle trace is given to the oracle and to the checker, and their sticky verdicts (`spec_viol`, `chk_err`) are compared. | A trace is the one object that the formal product machine, the RTL simulation and the real UVM classes can all consume, which makes replay possible. |
| D8 | 2026-11-23 | All formal models are single-channel synthesizable SystemVerilog with one shared port list (`harness/INTERFACE.md`). | Composability in one SBY product machine with open-source tools. |
| D9 | 2026-11-23 | Scenario v1 (configuration and `PWM_EN` written before `CNTR_EN`, then static) is kept but labelled "config-before-enable"; scenario v2 (free `PWM_EN` time) is required before any claim about master. | Self-review 01, E2: no regression sequence uses the v1 write order. Scenario v2 adopted: D21 on 2026-11-23. |
| D10 | 2026-11-23 | One sampling convention binds all components: trace line *i* holds values during cycle *i*. | Self-review 01, U5: three components could each be self-consistent and mutually off by one. |
| D11 | 2026-11-23 | A candidate becomes a result only after replay through the real UVM classes; an escape is then realised with an RTL mutant. | Fidelity chain, `docs/RESEARCH_PLAN.md`. Guards against artifacts of the checker port. |
| D12 | 2026-11-23 | Every subagent deliverable is reviewed by an independent checker; reviews of earlier work are committed as `docs/SELF_REVIEW_NN.md`. | Self-review 01, M7: three agents were launched against an interface that contained two defects. |
| D13 | 2026-11-23 | Open-source toolchain only: Yosys, SymbiYosys, Z3, Verilator. | Reproducibility by anyone. |
| D14 | 2026-11-23 | Project name proposed: `uvm-escape`. Repository rename pending with the lead. | `docs/NAMING.md`. Superseded by D17 on 2026-11-23. |
| D15 | 2026-11-23 | No top-level licence file yet; Apache-2.0 suggested. Decision belongs to the owner. | `README.md`, Section 12. Superseded by D18 on 2026-11-23. |
| D16 | 2026-11-23 | Documentation follows the writing standard of `AGENTS.md`, Section 9; session reports follow `docs/REPORT_TEMPLATE.md`. | Owner's requirement. |
| D17 | 2026-11-23 | The repository is renamed to `uvm-escape`; the remote is `https://github.com/elcruzo/uvm-escape.git`. Organisation: Tapeout Labs. | `docs/NAMING.md`, Sections 3 and 6; `git remote -v`. Supersedes D14. |
| D18 | 2026-11-23 | Licence of the original material: Apache-2.0 (`LICENSE`, `NOTICE`, commit `6e230b3`). | Same licence as the vendored OpenTitan sources; owner's decision. Supersedes D15; closes Q8. |
| D19 | 2026-11-23 | Author of record: Ayomide Caleb Adekoya (`CITATION.cff`, `NOTICE`, commit `1f32e9e`). | Owner's decision. Closes Q9. |
| D20 | 2026-11-23 | The oracle has two verdict layers (revision 2): `spec_viol` for a violation under every admissible reading of the documentation, `silent_viol` for a deviation from a default adopted where the documentation is silent. Only the first is a violation. A false alarm must be clean in both. | `spec/AUDIT_01.md`, Section 4: revision 1 conflated documented requirements with class-S defaults. `docs/RESULTS_E01.md`, Section 5. |
| D21 | 2026-11-23 | Scenario v2 is the scenario of record for master: free `PWM_EN` time after `CNTR_EN`, free scoreboard lead over each register write. Product machine `conf_top2`. | D9; every regression sequence enables the channel after the counter (P2). |
| D22 | 2026-11-23 | The completeness query is posed with the real RTL in the loop (`conf_rtl`): the unmodified master `pwm_core`, translated by sv2v, drives the pin, so every witness of `c_reject` is a rejection of unmodified RTL. | A free pin yields rejections of traces no design produces; with the RTL in the loop a witness needs no separate realisation step. `docs/RESULTS_E03.md`, Section 2. |
| D23 | 2026-11-23 | The benchmark is named ScoreboardBench, by Tapeout Labs. Files, task identifiers and the prefix `EB_` are not renamed. | The working title "EscapeBench" collides with an existing LLM benchmark; a GitHub repository search on 2026-11-23 found no repository named ScoreboardBench. `bench/NAMING.md`. |
| D24 | 2026-11-23 | Move 1: closure on one scoreboard. The PWM scoreboards are searched in both directions until each reached cover is assigned to a replay-confirmed class and the remaining search ends in an unreached cover with a stated bound (E04 incomplete direction, E05 unsound direction). | Route to a defensible contribution: one false-alarm class on one IP is a single observation; an enumeration of classes with a bounded guarantee is a result about the checker. `docs/RESULTS_E03.md`, Section 6; lead's instruction of 2026-11-23. |
| D25 | 2026-11-23 | Move 2: head-to-head on the four IPs of the prior art (PWM, PATTGEN, SPI Host, CSRNG). PATTGEN is next. | Comparison with arXiv:2611.26588 on its own IPs; PATTGEN has the lowest porting effort and reuses the PWM harness shape (`docs/TARGET_SURVEY.md`, Section 6). Lead's instruction of 2026-11-23. |
| D26 | 2026-11-23 | The upstream issue for the E02 false alarm is drafted and not filed. Filing waits for a public reproducer. | The draft contains the placeholder `REPRODUCER_LINK`; the full bench was not run; upstream may classify the behaviour as a known limitation. `upstream/CHECKLIST.md`, Sections 1 and 4. |
| D27 | 2026-11-23 | Every sentence that states the E02 finding carries the audit's qualification in the same sentence. | `harness/replay/AUDIT_01.md`, Section 6; `paper/README.md`, Section 3, rule 4; `AGENTS.md`, Section 3.1, rule 6. |
| D28 | 2026-11-23 | Novelty claims are deferred until the paper of *Beyond Mutation Coverage* (LANDSCAPE B03) and the MooresLab benchmark (LANDSCAPE A20) have been read in full. | The two-direction framing is published for benchmark testbenches (B03); the landscape record is a search record, not a survey. `docs/LANDSCAPE.md`, Sections 1.1, 4.2. |

## 3. Known pitfalls

| # | Pitfall | Label | Source |
|---|---|---|---|
| P1 | `earlgrey_1.0.0` is a release **branch**, not a tag. No tag of that name exists. The pinned commit `5f6c2406` is on that branch, 424 commits behind its head as of 2026-11-23. | verified | SELF_REVIEW_01 E1; `PROVENANCE.txt` |
| P2 | Every master regression sequence writes `PWM_EN=1` **after** the counter is enabled. A scenario that enables the channel first lies outside the regression's write order. Use `--en-wr-at` greater than `--cntr-en-at` to reproduce the regression order. | verified | SELF_REVIEW_01 E2 |
| P3 | The figures from arXiv:2611.26588 (escape counts, tools, commit studied) match the paper text. The quotation "cannot activate new behavior" does not occur in the paper; it came from an automated summary. Do not quote it. The paper also produces off-regression traces (formal counterexamples replayed as directed UVM tests), so it is not confined to regression traces. | verified | `docs/PRIOR_ART_VERIFIED.md` |
| P4 | `DC_RESN=15` is never exercised with output checking by either regression: the functional sequences randomise `DC_RESN` in 0..14 or use the constant 1. CSR tests may write 15 without checking outputs. | verified | SELF_REVIEW_01 U2 |
| P5 | The master PWM IP is an ipgen template (`hw/ip_templates/pwm`). The RTL in use is rendered by `scripts/setup.sh`; five rendered files were diffed against ipgen output, the remainder were not. | verified | `PROVENANCE.txt` |
| P6 | The earlgrey scoreboard compares a `phase` field that both the monitor and the scoreboard compute from the period by the same formula; `PHASE_DELAY` enters neither side. | verified by reading (`pwm_monitor.sv:59-61`, `pwm_scoreboard.sv:436`); not yet replayed | SELF_REVIEW_01 E4 |
| P7 | The master and earlgrey documentation differ in one semantic line (`0<d<T` against `0≤d≤T`). Evaluate earlgrey 0%/100% duty verdicts against the earlgrey text. | verified | SELF_REVIEW_01 M2 |
| P8 | The oracle is independent of the checker, not of the design. Spec/RTL agreement is weak evidence. | verified | SELF_REVIEW_01 M1 |
| P9 | An RTL behaviour observed only under the v1 write order is an off-regression behaviour of unknown specification status. It is not a finding. | verified | SELF_REVIEW_01 E3 |
| P10 | `run_rtl.py` builds with `-Wno-fatal -Wno-WIDTH -Wno-UNOPTFLAT`. `make lint` runs `-Wall` and reports four known warnings in `rtl_harness/`. | verified (`make lint`, 2026-11-23) | SELF_REVIEW_01 M5 |
| P11 | The wrapper issues the five channel-register writes on consecutive core-clock cycles, faster than the real TL-UL plus CDC path. Only their order and the `PWM_EN` time are meaningful. | verified | `rtl_harness/pwm_rtl_wrap.sv` header |
| P12 | `sby` has no releases. Record its commit with any published result. | verified | `scripts/setup.sh` |
| P13 | `third_party/uvm/` and `third_party/regtool-venv/` exist on the reference workstation and are not created by `scripts/setup.sh`. The replay engine and the benchmark grader depend on them; a clean clone cannot rebuild either. The same holds for `third_party/opentitan_master_pattgen/` and `third_party/opentitan_eg_pattgen/`. | verified (2026-11-23) | directory listing; `bench/STATUS.md`, Section 4, item 4 |
| P14 | A 404 from the GitHub API is evidence. E1 arose from seeing a 404 for the tag and proceeding regardless. | verified | SELF_REVIEW_01 E1 |
| P15 | The interactive shell wraps `gh`; scripts use `command gh`. | verified | lead's instructions |
| P16 | Free disk on the reference workstation is about 5 GB. Superseded by P37 on 2026-11-23. | verified (2026-11-23) | `df -h .` |
| P17 | Never present text from a web-summary tool as a verbatim quotation; quote only from text read directly. A fabricated quotation ("cannot activate new behavior") entered three documents this way. | verified (2026-11-23) | `docs/PRIOR_ART_VERIFIED.md`; SELF_REVIEW_01 U4 |
| P18 | Yosys does not resolve hierarchical references. `start_cntr` was obtained through one, was left undriven, and was chosen by the solver; the first two E03 witnesses were artefacts and were discarded. `run_conf.sh` now aborts (exit 2) on "has no driver" or "implicitly declared". A run with such a wire is void. | verified | `docs/RESULTS_E03.md`, Section 4; `harness/formal/run_conf.sh` |
| P19 | The Yosys SystemVerilog front end does not accept the packed-struct register interface of `pwm_core`. `conf_rtl` uses an sv2v translation; `rtl_harness/check_sv2v.py` checks it against the Verilator simulation of the original sources (200 of 200 configurations identical). The container image has no sv2v; the translation runs on the host. | verified | `docs/RESULTS_E03.md`, Section 3; `run_conf.sh` header |
| P20 | A harness artefact can pass for a disagreement: in the first E01 run, 90 of 138 disagreements under order v2 came from the RTL harness writing `INVERT` late while the oracle treats it as static. The flag `--chan-wr-at` was replaced by `--en-wr-at`. | verified | `docs/RESULTS_E01.md`, Section 4 |
| P21 | An oracle default adopted where the documentation is silent turns silence into a violation: with `CHECK_IDLE=1` the oracle reported REQ-14 in 164 of 400 v1 runs on correct RTL. Specification-silent behaviour is reported in the silent layer, never as a violation. | verified | `docs/RESULTS_E01.md`, Section 3.3, finding 5; `spec/AUDIT_01.md`, Section 4.1 |
| P22 | A trace is a specification violation only if it violates the oracle under every admissible reading (A-07, A-08/A-21, A-09). The unmodified RTL departs from the revision-1 default reading on each of these. | verified | `docs/RESULTS_E01.md`, Sections 3.2 and 5 |
| P23 | The realistic scoreboard lead (skew) over a register write is 3 to 4 core cycles (`prim_reg_cdc`; 4 with `+cdc_instrumentation_enabled=1`). Leads 0 to 2 are sensitivity points outside the physical range. In the first E02 dataset 66 of 99 false alarms were at leads 0 to 2. The value 3 to 4 is derived from source reading, not simulated. | verified by reading | `harness/replay/AUDIT_01.md`, Sections 4.1 and 6; `docs/RESULTS_E02.md`, Section 2.3 |
| P24 | The governing variable of the E02 class is the number of monitor items processed before the enabling write, not the number of idle pulse cycles. Trigger condition: `G >= 5P + 3 + skew`. It is necessary (0 rejections in 627 runs outside it) and not sufficient (116 of 363 runs inside it are accepted); a rejection also requires an observable pulse. | verified | `docs/RESULTS_E02.md`, Section 3.2 |
| P25 | A finding can be real in the checker and unreachable by the regression. Every configuration of the first E02 dataset required a write-to-write gap the bench cannot produce; only pulse period 2 is reachable, at about 5e-5 per seed (an order-of-magnitude figure from source reading). Reachability is assessed before a finding is described as regression-relevant. | verified by reading | `harness/replay/AUDIT_01.md`, Sections 4.3 and 4.4 |
| P26 | The replay environment is reduced: real UVM, `dv_base_*`, RAL and checker classes; stubbed `cip_base_pkg`, `tl_agent_pkg`, `csr_utils_pkg`, `clk_rst_if`, `pwm_env_cfg`, `pwm_env_cov`; `pwm_core` driven at `reg2hw` without `pwm_reg_top`; one channel; one `PWM_EN` write. The staggered-enable path of `pwm_phase_vseq` cannot be exercised. | verified | `docs/RESULTS_E02.md`, Sections 2.1, 2.2, 8 |
| P27 | The replay testbench holds `rst_n` low from time 0, so the scoreboard's reset branch runs there; by reading, it does not run in a single-reset run of the real bench. The ports and the original differ at `dc_a == dc_b == 0x7fff` (the register reset default). The point is excluded or modelled before a witness at that value is used. Not executed on a simulator with the unmodified `clk_rst_if`. | verified by reading; not executed | `checker_models/AUDIT_01.md`, D1; `checker_models/FIDELITY.md`, Section 3.1 |
| P28 | An ACCEPT with `n_compared = 0` is vacuous. In `harness/replay/validation/RESULTS.txt` several blink and heartbeat runs compare 0 items and accept a perturbed trace; the rows labelled `ESCAPE` there are replay verdicts, not oracle-validated or audited escapes. | verified | `harness/replay/validation/RESULTS.txt`; `bench/VALIDATION.md`, Section 9, item 4 |
| P29 | The oracle reports specification-layer findings on 13 of 14 unperturbed earlgrey RTL traces (v1 order) and on 0 of 14 master traces. The cause is not established. No escape or false alarm on the earlgrey checker is reported before the oracle is calibrated against the earlgrey RTL. | verified observation; untriaged | `bench/VALIDATION.md`, Section 9; `docs/RESULTS_E01.md`, Section 6 |
| P30 | The stored E01 result files predate oracle revision 2, and revision 2 has no recorded independent audit; `spec/AUDIT_01.md` examined revision 1. | verified | `paper/README.md`, Section 7, item 4; `bench/STATUS.md`, Section 4, item 7 |
| P31 | The equivalence test between `pwm_spec_oracle.sv` and `pwm_spec_model.py` shows that two implementations by one author agree. It is not evidence that either agrees with the documentation. | verified | `spec/AUDIT_01.md`, Section 6.5 |
| P32 | `theory_of_operation.md` line 136 is self-referential as written. It is quoted in full with the reading stated; the permission to enable a channel while the counter runs rests on lines 135, 137 and 170-171. | verified | `docs/RESULTS_E02.md`, Section 5.1; `harness/replay/AUDIT_01.md`, Section 6 |
| P33 | The rendered `pwm_scoreboard.sv` differs from the upstream template by 17 substitutions on 17 lines. `harness/replay/AUDIT_01.md` and `docs/RESULTS_E02.md` state 14. | verified | `upstream/CHECKLIST.md`, Section 5, item 2 |
| P34 | The suggested one-line upstream fix removes every rejection of the E02 dataset, and in blink mode it does so because nothing is compared after a late enable, not because the pulses are checked. | verified | `upstream/CHECKLIST.md`, Section 3 |
| P35 | Upstream knows the limitation class: `pwm_scoreboard.sv:25-28`, `pwm_base_vseq.sv:207-209`, PRs #25718 and #25815. The E02 behaviour may be classified upstream as a known bench limitation. | verified by reading | `docs/RESULTS_E02.md`, Section 5.2; `upstream/CHECKLIST.md`, Section 2 |
| P36 | The two-direction framing (wrongly accepted, wrongly rejected) is published for benchmark testbenches in *Beyond Mutation Coverage*. It is not a point of novelty by itself. The production of off-regression traces is not one either. | secondhand for B03 (abstract read); verified for arXiv:2611.26588 | `docs/LANDSCAPE.md`, Section 4.2; `docs/PRIOR_ART_VERIFIED.md`, Section 5.1 |
| P37 | Free disk on the reference workstation: 19 GiB, 96% of the volume in use. `build/` 388 MB, `third_party/` 112 MB, `.venv/` 28 MB. | verified (2026-11-23) | `df -h .`, `du -sh` |
| P38 | `build/formal/` is shared by all formal jobs. Each job uses a unique `<name>`; two jobs with one name overwrite each other's `.sby` and `.out`. | verified | `harness/formal/run_conf.sh` |
| P39 | The container image is `linux/arm64` only, and host and container hold independent `build/` trees. | verified | `docker/README.md`, Section 7 |
| P40 | "EscapeBench" is the name of an existing LLM benchmark (`qiancheng0/EscapeBench`). The former working title still occurs in `bench/*.md`, `bench/graders/grade.py` (prefix `EB_`) and `paper/main.tex`. | verified | `docs/NAMING.md`, Section 5; `bench/NAMING.md`, Section 6 |
| P41 | A shell script edited while a job started from it is running fails at the edited region: bash reads a script as it executes it. A 22-minute `run_conf.sh` job reached both covers and then exited 2 with a syntax error at line 65 after the file was modified by concurrent work. Copy the script, or do not edit it, while jobs run. | verified (2026-11-23) | `README.md`, Section 5.6 |

## 4. Open questions

| # | Question | Label | What would settle it |
|---|---|---|---|
| Q1 | What residual gaps does the master scoreboard have? | partly settled: one false-alarm class, with qualification (E02, E03). Open for further classes and for the unsound direction. | E04 and E05 (Q11, Q12). |
| Q2 | On master, the monitor's time reference is the DUT-internal `clr_phase_cntr` (`dv/tb.sv:61`), and its `clk_div`, resolution and invert values come from the sequence. Does a fault that shifts the counter start and the output together pass the checker (oracle anchoring)? | hypothesis | A mutant with that fault, replayed through the real UVM classes. The oracle does not judge `start_cntr` (REQ-25 is off). |
| Q3 | Are the three earlgrey defects (period filter, 0%/100% skip, phase computed from period) rediscovered automatically by the formal search? | open | E05: counterexamples for each, replay-confirmed, after the earlgrey calibration (Q13). |
| Q4 | Do the figures attributed to arXiv:2611.26588 match the paper? | closed: the figures match; one quotation was not in the text | `docs/PRIOR_ART_VERIFIED.md` |
| Q5 | Do the spec oracle, the checker models and the replay engine each obey the sampling convention? | partly settled: ports and real classes agree on 1390 of 1390 trace-runs (`checker_models/AUDIT_01.md`, Section 5); each E03 witness agrees across RTL re-simulation, Python port, oracle and replay. No audit states the convention check as a separate finding. | An explicit check per component against `harness/INTERFACE.md`. |
| Q6 | Is the behaviour of the pin before `CNTR_EN` rises (v1 order) specified? | closed 2026-11-23: specification-silent (silent default S-01) | `spec/AUDIT_01.md`, Section 4.1; `docs/RESULTS_E01.md`, finding 5 |
| Q7 | How are multi-channel behaviour and mid-run register writes brought into scope? | open | Extension of the replay engine to several channels and several `PWM_EN` writes (`docs/RESULTS_E02.md`, Section 9, item 2). |
| Q8 | Which licence applies to the original material? | closed 2026-11-23: Apache-2.0 | D18 |
| Q9 | Who are the authors for `CITATION.cff`? | closed 2026-11-23: Ayomide Caleb Adekoya | D19 |
| Q10 | Is the oracle access list of `AGENTS.md` Section 3.3 identical to the brief the oracle agent actually received? | open | Lead compares the two. `spec/INDEPENDENCE_LOG.md` records the exposures that occurred. |
| Q11 | After the late-enable class is excluded, does the master scoreboard reject the real RTL in a second class, or is the cover unreached within the bound? | open (E04 in progress) | `conf_rtl` with `X_LATE_EN`; each witness replayed; an unreached cover recorded with depth and configuration space. |
| Q12 | Does either PWM scoreboard accept a trace that violates the specification layer under scenario v2? | open (E05 in progress) | `harness/formal/run_unsound.sh`; each witness replayed and independently audited. |
| Q13 | Why does the oracle report on 13 of 14 unperturbed earlgrey RTL traces? | open | E01 on the earlgrey RTL against the earlgrey documentation; triage of each finding. |
| Q14 | Does the full OpenTitan bench exhibit the E02 failure at pulse period 2 with a directed `CFG`-to-`PWM_EN` gap of 16 core cycles or more? | open | A dvsim run on a commercial simulator; none is available. |
| Q15 | Does upstream classify the E02 behaviour as a defect or as a known bench limitation? | open | The upstream report, once filed (D26). |
| Q16 | Does the staggered-enable path of `pwm_phase_vseq` (`sync_start=0`) trigger the same mechanism? | hypothesis (audit estimate by reading: 2e-4 to 8e-4 per staggered seed at period 2) | Q7, then replay. |
| Q17 | Does oracle revision 2 pass an independent audit, and does E01 hold on revision 2? | open | A second audit of `spec/`; re-run of `experiments/e01_rtl_vs_oracle.py`. |
| Q18 | Does the scoreboard's reset branch run at time 0 in the real bench (audit finding D1)? | open; established by reading only | A run with the unmodified `clk_rst_if`. |
| Q19 | Do the two unread items (LANDSCAPE B03 full paper, A20) cover the ground of this project? | open | Read both; then revisit D28. |
| Q20 | What does a mutation-qualification baseline (MCY) report on the same scoreboard? | open; not done | An MCY run (`docs/LANDSCAPE.md`, Section 4.3). |
| Q21 | Is the repository made public, or is the reproducer published separately? | owner decision | `upstream/CHECKLIST.md`, Section 1, item 1. |
| Q22 | Does the PATTGEN method transfer: is the PATTGEN oracle calibrated, the port audited, and the replay engine validated? | open (in progress) | Deliverables under the PATTGEN directories, each with an independent audit. |
| Q23 | Does the benchmark grader pass its independent audit? | open (in progress) | `bench/AUDIT_01.md`. |

## 5. How to update this file

1. Update in the same session, and the same commit, as the work that changes the facts.
2. Append; do not delete. A superseded entry keeps its row and gains "Superseded by Dn / Pn on
   YYYY-MM-DD".
3. One row per fact. Each row has a date or a source, and pitfalls and open questions carry an
   evidence label.
4. Record decisions with their reasons. A decision without a reason is recorded as "reason not
   stated".
5. Move a question from Section 4 to Section 2 or 3 when it is settled, citing the evidence.
6. Update "Last updated" and add a row to Section 1 when the project state changes.
7. Session narratives belong in reports (`docs/REPORT_TEMPLATE.md`) and self-reviews, not here.

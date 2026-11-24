# MEMORY.md: project memory and decision log

Durable knowledge for agents and maintainers: what was decided and why, what has gone wrong
before, and what is still open. Entries are dated. This file is versioned; it is the single
project memory. Evidence labels (verified / secondhand / hypothesis) follow `AGENTS.md`,
Section 3.1.

Last updated: 2026-11-23.

## 1. State of the project

| Date | State |
|---|---|
| 2026-11-23 | Artifacts pinned for two OpenTitan PWM versions. Real `pwm_core` simulates under Verilator for both. `scripts/setup.sh` verified in an empty directory. Self-review 01 complete. Spec oracle, checker models and replay engine in progress. No conformance result. |

## 2. Decisions

| # | Date | Decision | Reason |
|---|---|---|---|
| D1 | 2026-11-23 | OpenTitan is the primary platform; PWM is the first IP. | Production-quality open UVM environment with public documentation; PWM is small enough for a single-channel product machine; it is one of the IPs studied by the prior art (arXiv:2611.26588), which allows comparison. |
| D2 | 2026-11-23 | OpenTitan SPI Host, PATTGEN and CSRNG follow PWM. | Generalisation on the same IPs as the prior art. |
| D3 | 2026-11-23 | FeSens openTPU is a secondary case study, after the OpenTitan IPs. | An accelerator design from outside the OpenTitan methodology tests whether the method transfers. |
| D4 | 2026-11-23 | UCSB OpenTPU is excluded for now. | Recorded in `docs/RESEARCH_PLAN.md` as excluded; the plan does not state a reason. |
| D5 | 2026-11-23 | Two PWM versions are studied: `earlgrey_1.0.0` (`lowRISC/opentitan@5f6c2406`) and `master` (`@d19cc6e4`). | Natural experiment. The scoreboard was rewritten between them (2024-12 to 2025-01). The earlier version is the one the prior art cites ("release tag earlgrey_1.0.0, commit 5f6c2406", its reference [13]; verified), so known defects serve as a rediscovery test; the later version is the open question. |
| D6 | 2026-11-23 | The spec oracle is derived from documentation only. Access list: `AGENTS.md`, Section 3.3. | Independence from the checker. A disagreement between two artifacts with a common source proves nothing. |
| D7 | 2026-11-23 | Conformance is defined at trace level: the same per-cycle trace is given to the oracle and to the checker, and their sticky verdicts (`spec_viol`, `chk_err`) are compared. | A trace is the one object that the formal product machine, the RTL simulation and the real UVM classes can all consume, which makes replay possible. |
| D8 | 2026-11-23 | All formal models are single-channel synthesizable SystemVerilog with one shared port list (`harness/INTERFACE.md`). | Composability in one SBY product machine with open-source tools. |
| D9 | 2026-11-23 | Scenario v1 (configuration and `PWM_EN` written before `CNTR_EN`, then static) is kept but labelled "config-before-enable"; scenario v2 (free `PWM_EN` time) is required before any claim about master. | Self-review 01, E2: no regression sequence uses the v1 write order. |
| D10 | 2026-11-23 | One sampling convention binds all components: trace line *i* holds values during cycle *i*. | Self-review 01, U5: three components could each be self-consistent and mutually off by one. |
| D11 | 2026-11-23 | A candidate becomes a result only after replay through the real UVM classes; an escape is then realised with an RTL mutant. | Fidelity chain, `docs/RESEARCH_PLAN.md`. Guards against artifacts of the checker port. |
| D12 | 2026-11-23 | Every subagent deliverable is reviewed by an independent checker; reviews of earlier work are committed as `docs/SELF_REVIEW_NN.md`. | Self-review 01, M7: three agents were launched against an interface that contained two defects. |
| D13 | 2026-11-23 | Open-source toolchain only: Yosys, SymbiYosys, Z3, Verilator. | Reproducibility by anyone. |
| D14 | 2026-11-23 | Project name proposed: `uvm-escape`. Repository rename pending with the lead. | `docs/NAMING.md`. |
| D15 | 2026-11-23 | No top-level licence file yet; Apache-2.0 suggested. Decision belongs to the owner. | `README.md`, Section 12. |
| D16 | 2026-11-23 | Documentation follows the writing standard of `AGENTS.md`, Section 9; session reports follow `docs/REPORT_TEMPLATE.md`. | Owner's requirement. |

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
| P13 | `third_party/uvm/` and `third_party/regtool-venv/` exist on the reference workstation and are not created by `scripts/setup.sh`. | verified (2026-11-23) | directory listing |
| P14 | A 404 from the GitHub API is evidence. E1 arose from seeing a 404 for the tag and proceeding regardless. | verified | SELF_REVIEW_01 E1 |
| P15 | The interactive shell wraps `gh`; scripts use `command gh`. | verified | lead's instructions |
| P16 | Free disk on the reference workstation is about 5 GB. | verified (2026-11-23) | `df -h .` |
| P17 | Never present text from a web-summary tool as a verbatim quotation; quote only from text read directly. A fabricated quotation ("cannot activate new behavior") entered three documents this way. | verified (2026-11-23) | `docs/PRIOR_ART_VERIFIED.md`; SELF_REVIEW_01 U4 |

## 4. Open questions

| # | Question | Label | What would settle it |
|---|---|---|---|
| Q1 | What residual gaps does the master scoreboard have? | open | Product-machine queries under scenario v2, followed by replay. |
| Q2 | On master, the monitor's time reference is the DUT-internal `clr_phase_cntr` (`dv/tb.sv:61`), and its `clk_div`, resolution and invert values come from the sequence. Does a fault that shifts the counter start and the output together pass the checker (oracle anchoring)? | hypothesis | A mutant with that fault, replayed through the real UVM classes. |
| Q3 | Are the three earlgrey defects (period filter, 0%/100% skip, phase computed from period) rediscovered automatically by the formal search? | open | Counterexamples for each, replay-confirmed. |
| Q4 | Do the figures attributed to arXiv:2611.26588 match the paper? | closed: the figures match; one quotation was not in the text | `docs/PRIOR_ART_VERIFIED.md` |
| Q5 | Do the spec oracle, the checker models and the replay engine each obey the sampling convention? | open | Independent check of each deliverable against `harness/INTERFACE.md`. |
| Q6 | Is the behaviour of the pin before `CNTR_EN` rises (v1 order) specified? | open | Triage against the documentation as legal, illegal or unspecified. |
| Q7 | How are multi-channel behaviour and mid-run register writes brought into scope? | open | Scenario design after v2. |
| Q8 | Which licence applies to the original material? | owner decision | Owner adds `LICENSE`. |
| Q9 | Who are the authors for `CITATION.cff`? | owner decision | Owner fills the placeholder. |
| Q10 | Is the oracle access list of `AGENTS.md` Section 3.3 identical to the brief the oracle agent actually received? | open | Lead compares the two. |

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

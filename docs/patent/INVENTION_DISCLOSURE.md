# Invention disclosure: formal conformance checking of testbench checkers (project uvm-escape)

Date: 2026-11-24. Prepared by: agent (subagent of the lead), from the repository record.
Repository state: commit `b57fa12` (2026-11-24 07:38:09 -0500) plus the uncommitted working tree
as read between 07:15 and 07:45 -0500 on 2026-11-24. The repository changed while this document
was prepared: four commits were added (`47d58d8`, `1a68923`, `147fc46`, `b57fa12`) and other
agents were writing files. Not audited: no independent examiner has checked this document (`AGENTS.md`,
Section 3.4, rule 1).

**This document is not legal advice. It contains no legal claims and no draft of legal claims. It
states what was built, when, what is public, and what two searches found. It contains no opinion
on patentability, validity, infringement, inventorship or the effect of any disclosure. Those
are questions for a patent attorney (`docs/patent/QUESTIONS_FOR_COUNSEL.md`).**

## Contents

1. Conventions and limits of this document
2. Title options
3. Inventor, owner and contributors
4. Field and problem
5. Summary table of the nine concepts
6. Concept 1: real-design-in-the-loop search for false failures of a testbench checker
7. Concept 2: mutation-free escape search against a documentation-derived specification model
8. Concept 3: two-layer oracle with admissible readings and a silent-default layer
9. Concept 4: differential-replay validation of a checker port; replay as acceptance gate
10. Concept 5: per-requirement soundness matrix with vacuity, planted-defect and bound-adequacy controls
11. Concept 6: derivation or learning of a checker model from class-based testbench code
12. Concept 7: execution-based detection of dead or vacuous checks
13. Concept 8: tool-graded agent benchmark with baseline-clean and sandbox rules
14. Concept 9: multi-agent author and independent-auditor protocol with reading-rule isolation
15. Facts common to all concepts
16. Items not verified

## 1. Conventions and limits of this document

1. **Evidence labels** follow `AGENTS.md`, Section 3.1. A statement about a repository file,
   commit or command output is *verified* (checked on 2026-11-24 by the command or path given).
   A statement about a document outside the repository is *secondhand* and cites the search
   record that read it. A statement marked *hypothesis* names the test that decides it.
2. **Dates of first implementation** are the author dates of the first commit that contains the
   named file (`git log --diff-filter=A --date=iso`). A commit date is the time at which the lead
   committed the file. It is later than the time at which the file was written, and it is not a
   date of conception. No record of conception dates exists in the repository. The first commit
   of the repository is `751fe1b`, 2026-11-23 18:20:46 -0500; every committed file is therefore
   dated on or after that instant.
3. **Uncommitted files** have no commit date. For them the file modification time on the
   reference workstation is given (`stat`), which is weaker evidence than a commit.
4. **Search vocabulary.** The novelty search record (`docs/NOVELTY_SEARCH.md`, revision 2) uses
   the verdicts ANTICIPATED, PARTLY ANTICIPATED and NOT FOUND IN THIS SEARCH. They are that
   record's vocabulary for a comparison with the published literature (its Section 1.2). They
   are reported here as the record's findings. They are not legal terms in this document.
5. **File names.** `docs/PRIOR_ART_VERIFIED.md` and `docs/PRIOR_ART_CORRECTIONS.md` are file
   names of the repository. Their use here is a path reference and not a characterisation of
   any document.
6. **Identifiers of the two search records.** The patent-literature search
   (`docs/PATENT_SEARCH.md`, revision 2) names technical elements T1 to T7 and documents D01 to
   D22. The novelty search names candidate contributions C1 to C6. Section 5 maps them to the
   nine concepts of this document.
7. **Scope of the searches.** The patent-literature search covers the United States full-text
   collections and 22 queries on Google Patents. No non-US patent database was reached, and
   legal status was obtained for no document (`docs/PATENT_SEARCH.md`, header, items 1 and 2;
   `docs/AUDIT_PATENT_SEARCH.md`, Section 6, item 4). "Nothing found" is a statement about
   those searches.

## 2. Title options

| # | Title |
|---|---|
| 1 | Formal conformance checking of simulation testbench checkers against a documentation-derived specification model |
| 2 | Method and system for detecting false failures and missed violations of a hardware verification scoreboard by bounded model checking |
| 3 | Validated formal models of class-based testbench checkers, with replay on the original checker code as acceptance gate |
| 4 | Per-requirement soundness measurement of a hardware testbench checker |

The titles are descriptive working titles. None is a statement of what any filing would cover.

## 3. Inventor, owner and contributors

| Item | Fact | Evidence |
|---|---|---|
| Owner and named author | Ayomide Caleb Adekoya, Tapeout Labs. | verified: `NOTICE` line 2 ("Copyright 2026 Ayomide Caleb Adekoya (Tapeout Labs)"); `CITATION.cff` (authors); `paper/README.md` line 6; `upstream/ISSUE_FILED.md:176` ("Reported by Ayomide Caleb Adekoya"). |
| Legal form of Tapeout Labs; relation between the owner and Tapeout Labs | Not recorded in the repository. | Not verified. |
| Git identity of all commits | 72 commits, author and committer name `elcruzo`. | verified: `git log --format='%an \| %cn' \| sort \| uniq -c`. |
| Who carried out the implementation | AI agents directing tools, under the owner's direction. The repository assigns work to agent roles: "Oracle agent", "Checker-port agent", "Replay agent", "Toolchain agent", "Benchmark agent", "Paper agent", "Lead" (`AGENTS.md`, Section 7). Each results document and audit names an agent as author. The public issue states: "Disclosure: this analysis was carried out with AI assistance (Claude)." | verified: `AGENTS.md`, Section 7; headers of `docs/RESULTS_E04.md` to `docs/RESULTS_E08.md` and `docs/AUDIT_E04.md` to `docs/AUDIT_E06.md`; `upstream/ISSUE_FILED.md:174`. |
| Who carried out the audits | Separate AI agents that did not produce the audited artifact and received the artifact, not the author's conclusion (`AGENTS.md`, Section 3.4, rule 1). | verified: audit headers, for example `docs/AUDIT_E05.md` lines 3 to 7. |
| Who conceived each concept | Not recorded. The repository holds no record that attributes the conception of any concept to a person or to an agent (`docs/PATENT_SEARCH.md`, Section 2.3, item 3). | verified as an absence: no such file was found. |
| Record of the owner's instructions | The instructions the owner gave to the agents are not versioned in the repository. `upstream/FILED.md:8` records that the issue was filed "on the owner's instruction". | verified for the cited line; the absence is a finding of this document. |
| Other persons, employers, universities, funders | None is named in any file read. | Not established. |
| Service used | A hosted AI service. Its terms on the handling of the material were not read in either search (`docs/PATENT_SEARCH.md`, Section 2.3, item 8). | secondhand. |

Question for counsel, stated without opinion: inventorship where AI systems performed
implementation work under a person's direction, and which records of the person's contribution
should be assembled (`docs/patent/QUESTIONS_FOR_COUNSEL.md`, questions 6 and 7).

## 4. Field and problem

### 4.1 Field

Functional verification of digital hardware designs. Specifically: the checking components of a
simulation testbench written in class-based SystemVerilog with the Universal Verification
Methodology (UVM), namely the monitor, which converts pin activity into transaction items, and
the scoreboard, which compares the items with an expectation.

### 4.2 Problem

A simulation regression reports a pass when the checker raises no error. The report is correct
only if the checker is correct. A checker has two failure directions (`AGENTS.md`, Section 1):

| Direction | Definition | Name in the repository |
|---|---|---|
| The checker accepts behaviour that the specification forbids. | `spec_viol ∧ ¬chk_err` | Unsound checker; a scoreboard escape. |
| The checker rejects behaviour that the specification permits. | `chk_err ∧ ¬spec_viol` | Incomplete checker; a false alarm (false failure). |

Three obstacles stand between this definition and a search (verified by the files cited):

1. Class-based checker code is not synthesizable and is not accepted by an open-source model
   checker. The repository uses a hand-written synthesizable port (`checker_models/`).
2. A port can differ from the code it models. A counterexample found on the port is a candidate
   until the original code confirms it (`AGENTS.md`, Section 3.1, rule 1).
3. The specification is prose documentation. It is ambiguous in places and silent in others
   (`docs/RESULTS_E01.md`, Section 3.2: 142 disagreements between the documentation-derived
   oracle and the unmodified RTL, all attributed to five documented ambiguities).

### 4.3 Test subjects

OpenTitan (lowRISC), at two pinned commits: `master` `d19cc6e4` and `earlgrey_1.0.0` `5f6c2406`.
Blocks: PWM, PATTGEN, SPI Host, CSRNG. The vendored files are under `artifacts/` and are
Apache-2.0 material of lowRISC contributors (`NOTICE`). Tools: Yosys 0.71, SymbiYosys, Z3,
Yices, Verilator 5.050, sv2v 0.0.13, the Accellera UVM library (`AGENTS.md`, Section 4).

## 5. Summary table of the nine concepts

"Reduced to practice" is used here in the plain sense "implemented and run, with stored output".
It is not a legal conclusion.

| # | Concept | Search ids | State of implementation on 2026-11-24 | First commit (author date, -0500) | Public on 2026-11-24 |
|---|---|---|---|---|---|
| 1 | Real-design-in-the-loop search for false failures | T1, C1 | Implemented and run on PWM, PATTGEN, SPI Host. Results E03, E04, E06 (audited: E04, E06), E07 (draft, unaudited). | `a6036dc`, 2026-11-23 19:23:52 | In part: two sentences, one witness trace and its timing. The method is not public. |
| 2 | Mutation-free escape search | T2, C4 | Implemented and run on PWM, PATTGEN, SPI Host, CSRNG. Results E05, E06, E08 (audited and revised to the audits), E07 (draft, unaudited). | `62bb678`, 2026-11-23 19:12:30 (first machine); `3bb4ca7`, 21:33:19 (first replay-confirmed escapes) | No. One sentence states that a documentation-derived reference model exists. |
| 3 | Two-layer oracle with admissible readings | T3, C2 | Implemented for four blocks. PWM revision 1 audited; PATTGEN, SPI Host, CSRNG revision 1 audited; no audit of any revision 2. | `1cc546d`, 18:50:41 (oracle, one layer); `62bb678`, 19:12:30 (two layers) | No. One table row mentions behaviour "that the documentation leaves unspecified". |
| 4 | Differential-replay validation; replay gate | T4, C3 | Implemented for four blocks; audited for four blocks. | `1cc546d`, 18:50:41 (replay engine and rule); `39f946a`, 21:16:36 (PATTGEN differential script) | In part: the replay through the unmodified classes and the complete reduced environment for PWM `master`. The differential validation and the gate rule are not public. |
| 5 | Per-requirement soundness matrix | T6, C6 | Designed; one instantiation (PATTGEN) implemented and run; three stages reported, with no SOUND cell; no results document; not audited; uncommitted. Provisional. | Not committed. Earliest file time 2026-11-24 06:17:26 (`harness/formal_matrix/run_mx.py`). Predecessor (56-cell partition): `c1ddf2c`, 2026-11-23 23:16:01. | No. |
| 6 | Derivation or learning of a checker model | T5, C5 | Spike only: a mechanically derived executable Python model of the PATTGEN checker, validated by differential replay on 2,070 runs. No synthesizable or formal model has been derived. The learning route was run and rejected. Not audited. Provisional. | `47d58d8`, 2026-11-24 07:29:29 | No. |
| 7 | Execution-based detection of dead or vacuous checks | none (not searched) | Implemented as part of the replay engines and experiments; findings on SPI Host (E07, unaudited), PATTGEN (audited), PWM (audited). | `593fd91`, 2026-11-24 01:37:04 (SPI Host execution record); predecessors in Section 12.5 | In part. The issue states that the scoreboard compares 0 items in one configuration. The company site states the aim in one FAQ answer ("scoreboards that compared nothing", disabled assertions, implicit nets), without a method. The procedure is not public. |
| 8 | Tool-graded agent benchmark | T7 | Designed; six task specifications (four active, two suspended); grader implemented and validated; first grader audit verdict "not fit"; revision unaudited; no agent run. | `ad7c690`, 2026-11-23 19:59:01; `550bd06`, 23:03:19 (baseline-clean rule, sandbox) | No. A page for it is drafted in the company-site repository and is not deployed (Section 15, item 9). |
| 9 | Author and independent-auditor protocol with reading rules | none (not searched) | In use since the first documentation commit; 20 audit files committed. | `1cc546d`, 2026-11-23 18:50:41 | No. The issue states AI assistance and nothing about the protocol. |

## 6. Concept 1: real-design-in-the-loop search for false failures of a testbench checker

### 6.1 Technical description

A synthesizable model of the checker (monitor plus scoreboard) is composed with the unmodified
design and with a specification oracle in one transition system. A bounded model checker
searches for an input on which the checker model raises its error flag. Every such trace is, by
construction, an output of the real design. The oracle classifies it: if the oracle is silent in
both layers, the trace is a false-failure candidate; if the oracle also objects, the trace is a
discrepancy between design and documentation.

```
 free constants and events                       product machine (one clock)
 (configuration, write cycles, ──► unmodified RTL ──► pins ──┬──► checker port ──► chk_err
  scoreboard lead)                 (sv2v translation)        │
          │                                                  └──► spec oracle ──► spec_viol,
          └── register-write events as the scoreboard sees them ──► checker port   silent_viol
                                                                      │
 SymbiYosys: cover(chk_err)                      [c_reject]          ▼
             cover(chk_err ∧ ¬spec_viol ∧ ¬silent_viol, settled)  [c_reject_clean]
                                                                      │ witness
                                                                      ▼
        four checks: RTL re-simulation, Python port, oracle, real UVM classes (Concept 4)
```

### 6.2 Step list

| Step | Input | Computation | Output |
|---|---|---|---|
| 1 | Original SystemVerilog RTL | Translation to Verilog by sv2v; equivalence check by random co-simulation of translation and original (`rtl_harness/check_sv2v.py`) | Translated design; agreement count (200 of 200 configurations, `docs/RESULTS_E03.md`, Section 3) |
| 2 | Translated design, checker port, oracle | Composition in one module; the configuration, the cycles of the register writes and the scoreboard's lead over each write are unconstrained within assumed bounds (`harness/formal/conf_rtl.sv`, lines 100 to 110) | Product machine |
| 3 | Product machine, depth | Yosys elaboration; abort if any wire is undriven or implicitly declared (`harness/formal/run_conf.sh`; `AGENTS.md`, L2); SymbiYosys cover mode | For each cover: a witness trace, or "unreached at depth N" |
| 4 | Witness | Extraction of configuration, write times and per-cycle pins (`harness/formal/validate_rtl_witness.py`) | Trace file in the format of `harness/INTERFACE.md` |
| 5 | Trace | (a) re-simulation of the original RTL; (b) Python port; (c) Python oracle, both layers; (d) replay on the real, unmodified UVM classes | Classification: confirmed false alarm, design/documentation discrepancy, or artefact |
| 6 | Confirmed class | An assumption that excludes the class (`X_*` defines) is added; the search is repeated | A further class, or an unreached cover |
| 7 | Unreached cover | Vacuity covers (`c_vac_*`, `c_few`) and a planted-defect control at the same bounds | A bounded statement with its assumptions |

### 6.3 Variants implemented

| Variant | File | Verified by |
|---|---|---|
| PWM, scenario v2, real `pwm_core` and `pwm_chan` | `harness/formal/conf_rtl.sv` (297 lines) | `wc -l`; header comment |
| PATTGEN, real `pattgen_core` | `harness/formal_pattgen/pg_conf_rtl.sv` (248 lines) | `docs/RESULTS_E06.md`, Section 3.0 |
| SPI Host, real RTL with a device model, bmc mode with assertions instead of covers | `harness/formal_spi_host/sp_conf_rtl.sv` | `docs/RESULTS_E07.md`, Section 3.2.2 (draft) |
| Counterexample-guided exclusion of found classes | defines `X_LATE_EN`, `X_RESETDC`, `X_HTBT_EQ`, `X_SYNC_EXPIRED`, `X_SYNC_SHORT` in `conf_rtl.sv` | `docs/RESULTS_E04.md`, Section 7 |
| Oracle outside the machine (`NO_ORACLE`): the witness is classified afterwards | `conf_rtl.sv` header | header comment |
| Not implemented: CSRNG. No CSRNG RTL is in any formal machine. | - | `docs/RESULTS_E08.md`, status paragraph |

### 6.4 Best worked example

E03 (`docs/RESULTS_E03.md`; commit `29bcbf6`, 2026-11-23 19:28:29 -0500; realistic-lead run in
`6e230b3`, 19:33:28).

1. Machine: `conf_rtl`, checker `checker_models/pwm_checker_master.sv`, oracle
   `spec/pwm_spec_oracle.sv` revision 2, plain mode, pulse period 2, depth 40.
2. Result: `c_reject` reached at step 22 and `c_reject_clean` at step 28; solver wall time
   3 min 55 s. Two witnesses; both pass the four checks; the real classes raise `uvm_fatal`
   "did not MATCH" at cycle 20 (`results/e03/rtl_m_witnesses.json`).
3. With the scoreboard lead restricted to 3 to 4 core cycles: the same covers at the same steps
   (`results/e03/rtl_m_real_witnesses.json`).
4. The class found is the false alarm of E02: the master PWM scoreboard rejects a legal late
   enable, which is confirmed on the unmodified classes in a reduced environment, has the
   trigger condition `G >= 5P + 3 + skew`, is nearly unreachable by the regression and is not
   reproduced in the full dvsim bench (`harness/replay/AUDIT_01.md`, Section 6).
5. A first run produced two artefact witnesses from an undriven wire; they were discarded and
   the abort rule L2 was introduced (`docs/RESULTS_E03.md`, Section 4).

Further results: E04 (`c70016c`; revision 2 `7aefab9`): five trigger classes on the PWM master
scoreboard and bounded statements G1 to G5 for the port; E06 (`c1ddf2c`; revision 2 `476a162`):
two false-alarm classes and bounded statements G1 to G5 for PATTGEN.

### 6.5 Dates

| Event | Commit | Author date (-0500) |
|---|---|---|
| Product machine with a free pin and a query "the checker rejected and the oracle is silent" (`c_incomplete`), without the design | `62bb678` (`harness/formal/conf_top.sv`) | 2026-11-23 19:12:30 |
| First product machine with the real RTL in the loop (`conf_rtl.sv`), sv2v check, undriven-wire guard | `a6036dc` | 2026-11-23 19:23:52 |
| First result (E03) | `29bcbf6` | 2026-11-23 19:28:29 |

### 6.6 Public disclosure

Source: `docs/AUDIT_PATENT_SEARCH.md`, Section 3.3; `docs/PATENT_SEARCH.md`, Section 2.2, row T1.

| Public (issue `lowRISC/opentitan#32615` and gist, 2026-11-24T03:23Z) | Not public |
|---|---|
| The sentence "Bounded model checking of a formal port of this scoreboard and monitor against the unmodified `pwm_core`/`pwm_chan` RTL, searching for a rejection of the design. The port is our own re-implementation and is not part of the evidence below." (`upstream/ISSUE_FILED.md:106`) | The product machine: how port, RTL and write events are composed. |
| The sentence "This was found by analysis and confirmed by running the unmodified monitor and scoreboard classes in a reduced Verilator environment" (issue, line 7) | That the configuration, the write times and the scoreboard's lead are free variables of the search. Their values for one witness are public. |
| One counterexample, `formal_witness_p2.txt`, described as "Counterexample of a bounded model check, cut off at 22 cycles", with its configuration, the cycles of both register updates, the cycles at which the scoreboard is given `CFG` and `PWM_EN`, and the 3 to 4 cycle lead (`upstream/repro/README.md`, lines 51 to 63) | The cover and assume statements; the oracle inside the machine; the classification of a rejection by the oracle. |
| The result: the false-alarm mechanism, its trigger condition, a one-line change | Counterexample-guided exclusion; vacuity and planted-defect controls; the abort on undriven wires; the tools (SymbiYosys, Yosys, sv2v and the solvers are named in no public text); the port itself; every bounded statement; the PATTGEN and SPI Host machines. |

### 6.7 Closest documents in the two search records

| Document | Source of the entry | What the concept as built does differently (technical difference only) |
|---|---|---|
| Agarwal and Gupta, DVCon U.S. 2010 | `docs/AUDIT_NOVELTY_SEARCH.md`, Sections 2.1 and 2.2 (read in full by the audit) | In the paper the scoreboard is hidden from the formal engines and runs in the simulator on engine-generated stimulus. Here the checker model is inside the model the solver reasons about, and the search target is the checker's rejection. |
| Chi and Chen, DVCon U.S. 2010 | same, Section 2.1 | Same separation in the paper ("cannot be compiled into a formal model"). Here a synthesizable port replaces the class code inside the formal model. |
| Jahangirova et al., ISSTA 2016 | `docs/NOVELTY_SEARCH.md`, Section 3.1, row 3 | The paper searches executions of a software program with a test generator and a human judges correctness. Here a model checker searches a hardware design and an executable oracle classifies the witness. |
| US 7,797,123 B2 (D12, Synopsys) | `docs/PATENT_SEARCH.md`, Sections 3.12 and 4 | The document converts class-based constrained-random stimulus into assume properties for a formal tool. Here the object converted is the checking side, and the search is for its rejection of the design. |
| US 2024/0419880 A1 (D01, IBM) | `docs/PATENT_SEARCH.md`, Sections 3.1 and 4 | The document evaluates testbench coverage by mutating gates. Here no gate is mutated in the search; the unmodified design drives the checker model. |
| US 11,526,643 B1 (D18, Amazon) | `docs/PATENT_SEARCH.md`, Section 4, row T1 | The record states that it shares one step with the exclusion loop. The record does not describe a checker model composed with the design. |

Search findings. Novelty record and audit: verdict PARTLY ANTICIPATED for C1; not found in that
search: a formal model of a class-based UVM monitor and scoreboard inside the model the solver
reasons about, composed with unmodified RTL; a search whose target is the checker's rejection
with an independent oracle classifying the witness (`docs/NOVELTY_SEARCH.md`, Section 3.1).
Patent record and audit: no document found that discloses or claims model checking a formal
model of a simulation checker against the unmodified design to find a false failure; this is a
statement about the queries run (`docs/AUDIT_PATENT_SEARCH.md`, Section 4).

### 6.8 Known limitations (from the audits)

1. Every bounded statement is about the port composed with the translated RTL, not about the
   real classes; transfer rests on sampled agreement (`docs/RESULTS_E04.md`, Section 7).
2. The claim of a closure of the false-alarm direction was refuted by the audit and withdrawn
   (`docs/AUDIT_E04.md`, summary verdict; `docs/RESULTS_E04.md`, Section 4).
3. The assumptions that exclude a class are broader than the class (`docs/RESULTS_E04.md`,
   Section 7, table of defines).
4. Bounds are small: PWM `CLK_DIV <= 1`, `DC_RESN <= 1`, depths 40 to 69; PATTGEN `PREDIV <= 3`,
   `LEN <= 3`, `REPS <= 1`, depth 47 to 63; SPI Host one stage pair at depth 94.
5. One clock, one channel, static configuration; the register block and its clock-domain
   crossing are not in the PWM machine; the scoreboard lead of 3 to 4 cycles comes from source
   reading (`docs/RESULTS_E02.md`, Section 2.3, item 4).
6. No result is reproduced in the full OpenTitan dvsim bench. No commercial simulator was
   available.
7. E03 has no experiment audit. E07 is a draft and is not audited.

## 7. Concept 2: mutation-free escape search against a documentation-derived specification model

### 7.1 Technical description

The checker model and the specification oracle are composed without the design. The pins are
free inputs of the model checker. The search is for a trace that the oracle reports as a
specification violation and that the checker model accepts after it has had the opportunity to
compare. No design fault is injected to produce the trace. Design mutants are used afterwards,
in simulation, to show that a design fault can produce a trace of a found class.

```
 free pins (one value per cycle) ──┬──► checker port ──► chk_err, n_compared, monitor state
 free configuration and            │
 sequence-side events ─────────────┼──► spec oracle  ──► spec_viol, req_viol, silent_viol
                                   │
 SymbiYosys: cover(spec_viol ∧ ¬chk_err ∧ compared ≥ k ∧ settled)        [escape]
             one cover per cell of a partition fixed before the search
                                   │ witness
                                   ▼
   Python port accepts; Python oracle reports a violation; the unmodified RTL in the same
   configuration is specification-clean; the real UVM classes ACCEPT with n_compared ≥ 1
                                   │
                                   ▼
   RTL mutant that produces a trace of the class; acceptance rate by simulation and replay
```

### 7.2 Step list

| Step | Input | Computation | Output |
|---|---|---|---|
| 1 | Documentation of the block | Oracle written from documentation only (Concepts 3 and 9) | Synthesizable oracle and Python model |
| 2 | Unmodified RTL of the version | Calibration: the oracle judges traces of the real design (`AGENTS.md`, L4) | Disagreement table; an oracle that does not reject the real design in its specification layer |
| 3 | Checker port, oracle | Composition with free pins; assumptions on configuration bounds and the order of sequence events | Product machine |
| 4 | Product machine, depth | Cover query "violation reported, checker has compared and has not rejected" | Witness or unreached cover |
| 5 | Witness | Validation chain of Section 7.1 | Confirmed escape, or candidate discarded |
| 6 | Confirmed class | Exclusion define, or one cover per cell; repeat | Class table |
| 7 | Class | A single-statement RTL mutant; 100 to 200 random configurations simulated and replayed | Acceptance count per mutant |

### 7.3 Variants implemented

| Variant | File | Record |
|---|---|---|
| PWM, scenario v1, both queries in one machine | `harness/formal/conf_top.sv` (171 lines) | commit `62bb678` |
| PWM, scenario v2, exclusion defines, two oracle instances | `harness/formal/conf_top2.sv` (335 lines); `harness/formal/run_unsound.sh` | `docs/RESULTS_E05.md` |
| PATTGEN, 56 cells (requirement group of the first violation times monitor state), one cover per cell | `harness/formal_pattgen/pg_conf_free.sv` (455 lines) | `docs/RESULTS_E06.md`, Section 3.3.1 |
| SPI Host, one cell per requirement | `harness/formal_spi_host/sp_conf_free.sv` | `docs/RESULTS_E07.md`, Section 3.3.2 (draft) |
| CSRNG, oracle times port, generated data abstracted to tags | `harness/formal_csrng/cs_conf_free.sv` | `docs/RESULTS_E08.md`, Section 3.3.3; audit `docs/AUDIT_E08.md` (commit `147fc46`: 8 confirmed, 9 confirmed with qualification, 4 refuted); revision 2 in commit `b57fa12` |
| Planted checker defect as control: a copy of the port with one comparison removed | `build/formal_pattgen/ctl_models/` (not versioned) | `docs/RESULTS_E06.md`, Section 3.3.4 |

### 7.4 Best worked example

E06, PATTGEN (`docs/RESULTS_E06.md` revision 2, commit `476a162`; audit `docs/AUDIT_E06.md`,
commit `072ab7a`).

1. Calibration: 1200 configurations of the unmodified RTL show no violation (stored); the audit
   confirmed 280 and 60 further configurations (`docs/AUDIT_E06.md`, Section 8, item 1).
2. Search on `pg_conf_free`; every escape lies in one of 56 cells; witnesses replayed on the
   real classes.
3. Surviving findings (audit Section 8): the pre-divider check of the monitor is dead code and a
   design whose `pcl` half period is one cycle too long is accepted in 100 of 100
   regression-range configurations per version; a design that sends the pattern one time too
   often is accepted in 100 of 100; the time of the done interrupt is not checked.
4. Audit verdicts: 2 classes confirmed, 7 confirmed with qualification, 1 refuted; five
   mechanisms, not eight classes; the enumeration is not closed.
5. The audit re-executed 154 stored witnesses of 16 stages; all reproduce the stored verdict.

Second example: E05, PWM (`3bb4ca7`; revision 2 `6c501b2`; audit `b7e3111`): earlgrey, seven
mechanisms in nine trigger regions (five confirmed, four with qualification); master, one class
confirmed, five with qualification, one refuted.

### 7.5 Dates

| Event | Commit | Author date (-0500) |
|---|---|---|
| First machine with the query `c_unsound` (`conf_top.sv`) | `62bb678` | 2026-11-23 19:12:30 |
| Scenario-v2 machine (`conf_top2.sv`) | `a6036dc` | 2026-11-23 19:23:52 |
| First replay-confirmed escapes and RTL mutants (E05) | `3bb4ca7` | 2026-11-23 21:33:19 |
| PATTGEN machine with the cell partition (E06) | `c1ddf2c` | 2026-11-23 23:16:01 |

### 7.6 Public disclosure

| Public | Not public |
|---|---|
| "a reference model that we wrote from the documentation reports no specification violation in any of them" (`upstream/ISSUE_FILED.md:112`): the existence of a documentation-derived reference model used to classify traces. | The composition of checker model and specification model in one formal query; the search direction "accepted by the checker, forbidden by the specification"; free pins; the cell partition; the mutant realisation step; every escape result of E05 to E08. |

Source: `docs/AUDIT_PATENT_SEARCH.md`, Section 3.3, row "T2, T3".

### 7.7 Closest documents in the two search records

| Document | Source of the entry | What the concept as built does differently |
|---|---|---|
| Adler et al., "CompMon", DVCon U.S. 2011 | `docs/AUDIT_NOVELTY_SEARCH.md`, Sections 3.1 and 3.2 (read in full) | CompMon is a synthesizable SVA rule monitor given to the formal tool directly and checked against two lists of hand-written properties. Here the checker is class-based code with a predictor, reached through a validated port, and the reference is one executable oracle that returns a verdict on every trace. |
| Scaria, Sood, Seligman, DVCon U.S. 2018 | `docs/NOVELTY_SEARCH.md`, Section 3.4, row 2 (read in full) | The paper checks the escape direction by fault injection into an RTL model. Here the escape search injects no fault; the pins are free. |
| Sanchez Villalobos et al., arXiv:2611.26588v1 (submitted 2026-11-19) | `docs/PRIOR_ART_VERIFIED.md`, rows C2 to C17 | The paper inserts bugs into the RTL, cross-checks passing regression traces with a language model and qualifies assertions with a commercial formal tool. Here no bug is inserted for the search and the scoreboard itself is a formal object. |
| Cerisier et al., DVCon Europe 2018 | `docs/AUDIT_NOVELTY_SEARCH.md`, Section 4.5 | Directed simulation of a UVM verification IP against an error-injecting behavioural model. Here the traces are obtained by formal search. |
| US 8,166,430 B2 and US 7,571,398 B2 (D03, OneSpin) | `docs/PATENT_SEARCH.md`, Sections 3.3 and 4 | The documents determine the completeness of a set of formal properties without mutation. Here the object is a simulation scoreboard and monitor, compared with a separately derived specification model. |
| US 8,359,559 B2 (D02), US 10,592,624 B2 (D07), US 2010/0057424 A1 family (D10), US 8,990,746 B1 (D06), US 9,443,044 B2 (D09), US 2025/0190117 A1 (D11) | `docs/PATENT_SEARCH.md`, Section 4, row T2 | Each operates by design mutation or fault injection. The search of this concept uses none. The project's later use of RTL mutants (planted-defect controls; the simulation campaigns) is the point at which the record marks D01, D07 and D10 "possibly — an attorney must construe". |

Search findings. Novelty record: C4 PARTLY ANTICIPATED; four differences from CompMon are
listed (`docs/NOVELTY_SEARCH.md`, Section 3.4, table "What CompMon defeats, and what differs").
Patent record: nothing found that discloses composing a checker model with an independently
derived specification model and searching free behaviours for "accepted and forbidden".

### 7.8 Known limitations (from the audits)

1. No bounded statement exists for the escape direction in E05 (`docs/AUDIT_E05.md`, Section 7,
   item 8). The exclusion chain cannot support one: the cells were cells of the checker's own
   state and the exclusions removed traces (`docs/DESIGN_SOUNDNESS_MATRIX.md`, Section 2).
2. The PATTGEN residual cover restated unreached covers and is not a closure result
   (`docs/AUDIT_E06.md`, Section 3.3).
3. Classes were not all found unguided: in E06, E07 and E08 the classes were written hypotheses
   before the search (claims-not-available lists of each results document).
4. Measured acceptance rates are not regression escape rates.
5. After the first violation the pins of a witness are unconstrained; a witness is evidence for
   a cell and not an illustration of a design fault (`docs/RESULTS_E06.md`, Section 3.3.4).
6. E07 is not audited. E08 was audited on 2026-11-24 (`docs/AUDIT_E08.md`, commit `147fc46`): the
   property "bench-silent" is not established for any class and the statement "no false alarm"
   is not supported. Revision 2 of `docs/RESULTS_E08.md` (commit `b57fa12`, 07:38:09) withdraws
   "bench-silent" and restates the bounded statements; it was not read for this document beyond
   its header. E08 contains no CSRNG RTL in a formal machine.
7. All acceptance results are from reduced replay environments.

## 8. Concept 3: two-layer oracle with admissible readings and a silent-default layer

### 8.1 Technical description

The specification oracle is a synthesizable monitor written from the documentation. Where the
prose admits several readings, each reading is an explicit hypothesis that the oracle tracks in
parallel. The oracle has two verdict outputs:

| Output | Raised when |
|---|---|
| `spec_viol`, with `req_viol` naming the requirement | The observed behaviour contradicts every reading that is still alive. |
| `silent_viol`, with `silent_id` naming the default | The behaviour deviates from the default reading at a point where the documentation is silent, and no specification violation is reported in that cycle. A deviation never sets `spec_viol`. |

A parameter `STRICT = 1` makes the default reading the only reading. The oracle also outputs the
expected pin value and a flag that states whether the pin is determined under all live readings.

```
 documentation (prose, figures, register description)
        │  author reads documentation only (Concept 9)
        ▼
 requirements.md  (REQ-nn: forced / reasonable reading / interpretation)
 ambiguities.md   (A-nn: the readings each ambiguous sentence admits)
 silent_defaults.md (S-nn: the default adopted where the text is silent)
        │
        ▼
 oracle:   hypothesis h0 ─┐
           hypothesis h1 ─┤  each: alive / dead
           ...           ─┤
           hypothesis hk ─┘
             all dead ───────────────► spec_viol = 1, req_viol = union over the last readings
             h0 dead, some alive ────► silent_viol = 1, silent_id = dimensions in which the
                                       survivors differ from h0
 pins, configuration ──► [oracle] ──► spec_viol, req_viol, silent_viol, silent_id,
                                      exp_*, exp_valid, cfg_oob
```

### 8.2 Step list

| Step | Input | Computation | Output |
|---|---|---|---|
| 1 | Documentation files of the access list | Extraction of numbered requirements, each classified forced, reasonable reading or interpretation | `requirements.md` |
| 2 | Ambiguous or silent passages | One entry per ambiguity with its admissible readings; one default per silent point with the reason for the silence | `ambiguities.md`, `silent_defaults.md` |
| 3 | The three lists | Synthesizable oracle with one hypothesis per combination of readings, and a Python model; equivalence test between the two | `*_spec_oracle.sv`, `*_spec_model.py`, `test_oracle_equiv.py` |
| 4 | Unmodified RTL traces | Calibration (E01, and per block) | Disagreements attributed to ambiguities; revisions of the oracle |
| 5 | Independent audit | Audit against the documentation; rule "no undocumented bound reaches `spec_viol`" | Revision 2 |

### 8.3 Variants implemented

| Block | Files | Requirements; layers | Audit |
|---|---|---|---|
| PWM | `spec/` | Revision 2: two layers; hypotheses differ in dwell, alignment and latency (`spec/silent_defaults.md`, items 1.1 to 1.4; defaults S-01 to S-07) | `spec/AUDIT_01.md` (revision 1); none of revision 2 |
| PATTGEN | `spec_pattgen/` | REQ-01 to REQ-15 in the specification layer, S-01 to S-12; one hypothesis per start latency; parameters `LAT_OPEN`, `STRICT`, `DOC_VERSION` (`spec_pattgen/pattgen_spec_oracle.sv`, lines 1 to 50) | `spec_pattgen/AUDIT_01.md` (revision 1) |
| SPI Host | `spec_spi_host/` | 19 requirements (commit message `b5c917d`) | `spec_spi_host/AUDIT_01.md` (revision 1) |
| CSRNG | `spec_csrng/` | 26 requirements, control conformance (commit message `43ad49c`) | `spec_csrng/AUDIT_01.md` (revision 1) |

### 8.4 Best worked example

PWM (`docs/RESULTS_E01.md`, commit `1cc546d`; two layers in `62bb678`).

1. Revision 1 of the oracle, with one layer, disagreed with the unmodified master RTL in 61 of
   400 runs in the regression write order and 81 of 400 in the other order. All 142
   disagreements were attributed to five documented ambiguities; none indicated an RTL defect.
2. Consequence recorded in the same document (Section 5): a trace is reported as a violation
   only if it violates the oracle under every admissible reading; violations that exist only
   under one default are reported in a separate class.
3. Revision 2 implements this as two outputs. In E02, 30 of the 247 rejections of the scoreboard
   coincide with a silent-default deviation (blink alignment, S-04/S-05) and are reported
   separately from the 217 false alarms (`docs/RESULTS_E02.md`, Section 3.1).

### 8.5 Dates

| Event | Commit | Author date (-0500) |
|---|---|---|
| Oracle revision 1 with `ambiguities.md`; rule "violation under every admissible reading" stated in `docs/RESULTS_E01.md`, Section 5 | `1cc546d` | 2026-11-23 18:50:41 |
| Two verdict layers; `spec/silent_defaults.md` (`silent_viol` occurs 0 times in the oracle of `1cc546d` and 4 times in that of `62bb678`) | `62bb678` | 2026-11-23 19:12:30 |
| PATTGEN oracle, two layers | `0907876`; revision 2 `15b8e2c` | 2026-11-23 20:04:30; 20:41:29 |

### 8.6 Public disclosure

| Public | Not public |
|---|---|
| One row of the fix-evaluation table: "Rejected; blink mode; our reference model flags blink alignment that the documentation leaves unspecified" (`upstream/ISSUE_FILED.md:153`). It shows that the reference model reports behaviour on which the documentation is silent as a category of its own. | Two verdict layers as a design; several hypotheses evaluated in parallel; the rule that a violation requires every surviving hypothesis to be contradicted; `silent_id`; the list of silent defaults; `STRICT`; the oracle source. |

Source: `docs/AUDIT_PATENT_SEARCH.md`, Section 3.3, row "T2, T3" (confirmed).

### 8.7 Closest documents in the two search records

| Document | Source of the entry | What the concept as built does differently |
|---|---|---|
| Barnett, Nachmanson, Schulte, MSR-TR-2001-56 | `docs/NOVELTY_SEARCH.md`, Section 3.2, row 1; `docs/AUDIT_NOVELTY_SEARCH.md`, Section 4.1 | The set of permitted behaviours comes from deliberate non-determinism of a formal model, for software components. Here the set is an enumeration of readings of ambiguous prose, and a second output reports silence. |
| ETSI ES 201 873-1 (TTCN-3) | `docs/NOVELTY_SEARCH.md`, Section 3.2, row 2 | One ordered verdict with an inconclusive value assigned per test case by the test writer. Here two parallel outputs are computed by the oracle on every cycle. |
| Bauer, Leucker, Schallhart, TOSEM 2011 | same, row 3 | The third truth value arises from an incomplete observation. Here the second layer arises from an incomplete specification text. |
| Claessen, FMCAD 2007 (abstract only) | same, paragraph after the table | Distinguishes intended from unintended underspecification for lists of formal properties. Here the object is prose documentation and the output is a verdict channel of a checker-conformance query. |
| CompMon 2011 | same, row 5 | Ambiguities found are removed by changing the specification, which its authors own. Here the documentation is a third party's and is kept unchanged; the readings are tracked. |
| US 2023/0148108 A1 (D16, Graf Research) | `docs/PATENT_SEARCH.md`, Sections 3.16 and 4, row T3 | Generates verification statements from a natural-language description and treats ambiguity as something to resolve. Here ambiguity is kept as a set of parallel hypotheses, and silence is a separate output. The record marks D16 "possibly" for the generation of verification statements from documentation. |

Search findings. Novelty record: C2 PARTLY ANTICIPATED; not found: an oracle for hardware IP
documentation that enumerates readings as explicit hypotheses, raises a violation only when all
are contradicted, and reports deviation from a default on a second output that never sets the
first. Patent record: nothing found for the two layers.

### 8.8 Known limitations (from the audits)

1. No revision 2 of any oracle has an independent audit (`AGENTS.md`, Section 7, row `spec/`;
   `docs/RESULTS_E07.md`, status paragraph).
2. The oracle is independent of the checker; it is not independent of the design: the
   documentation was written by the RTL authors (`AGENTS.md`, Section 3.3, known weakness M1).
3. The attribution `req_viol` is a union over the readings alive at the violation; it does not
   identify one violated requirement (`docs/DESIGN_SOUNDNESS_MATRIX.md`, Section 6.3).
4. The first audits found undocumented bounds enforced as violations; they were moved to the
   silent layer (`spec/AUDIT_01.md`, Section 4; commit messages `15b8e2c`, `6c36c4f`).
5. E01 was measured before oracle revision 2 and has not been repeated on it.

## 9. Concept 4: differential-replay validation of a checker port; replay as acceptance gate

### 9.1 Technical description

Two mechanisms.

1. **Replay engine.** The original, unmodified monitor and scoreboard classes are compiled with
   an open-source simulator (Verilator) and the Accellera UVM library in a reduced environment
   in which the bus agent, the base scoreboard and the sequences are stubs. A testbench drives
   the pins from a trace file and delivers the register accesses at chosen cycles. The engine
   reports the verdict, the number of compared and ignored items and the first report. The
   build aborts unless each original file was read exactly once from the stated location.
2. **Differential validation and gate.** The hand-written port (SystemVerilog and Python) is run
   on the same traces as the replay engine and every compared quantity must agree. A formal
   witness is a result only after the replay engine reproduces the verdict.

```
 traces: RTL traces, perturbed traces, random pins, formal witnesses
     │
     ├──► replay engine: ORIGINAL classes + UVM library + stubs ──► verdict, items,
     │         (Verilator; file-integrity check at build)            n_compared, n_ignored,
     │                                                               first report
     ├──► Python port ──► the same quantities ──┐
     │                                          ├─ compare ──► agreement table;
     └──► SystemVerilog port (formal use) ──────┘              a disagreement is a port defect
            ▲            (SV port against Python port: cross-check on random traces)
            │
 formal witness ──► replay engine ──► verdict reproduced? ── yes ──► result
                                                           └ no ───► candidate discarded
```

### 9.2 Step list

| Step | Input | Computation | Output |
|---|---|---|---|
| 1 | Original class sources at the pinned commit | Build of the reduced environment; integrity check of the files read | Replay binary |
| 2 | Checker source | Port written by hand, line-by-line mapping and list of abstractions | `checker_models/.../FIDELITY.md` |
| 3 | Random and RTL-derived traces | SystemVerilog port against Python port, per step | Cross-check count |
| 4 | RTL traces, unchanged and perturbed | Python port against the replay engine: verdict, item count, `n_compared`, `n_ignored`, line of first report, every item | Differential table |
| 5 | Independent audit of port and engine | Corrections; repeat of step 4 | Audit file; revision |
| 6 | Each formal witness | Replay; for a false alarm also RTL re-simulation and oracle | Witness classification |

### 9.3 Variants implemented

| Block | Replay engine | Port | Differential evidence | Audits |
|---|---|---|---|---|
| PWM | `harness/replay/` | `checker_models/pwm_checker_*.sv`, `pwm_checker_model.py` | 0 disagreements on 84 witness traces, 3528 fresh traces and the audit's 2832 traces (`docs/RESULTS_E04.md`, Section 7, item 5; `docs/AUDIT_E04.md`, Section 1.2, row 8) | `harness/replay/AUDIT_01.md`; `checker_models/AUDIT_01.md` |
| PATTGEN | `harness/replay_pattgen/` (one three-line monitor patch for Verilator, documented) | `checker_models/pattgen/` | SV against Python: 100,000 of 100,000 runs; Python against the original classes: 540 of 540 in-scenario runs per version (`checker_models/pattgen/FIDELITY.md`, Sections 10.1 and 10.2) | `harness/replay_pattgen/AUDIT_01.md`; `checker_models/pattgen/AUDIT_01.md` |
| SPI Host | `harness/replay_spi_host/` | `checker_models/spi_host/` | "all in-scenario traces agree" (commit message `b2090aa`; not re-counted here) | both audited (`2e32138`) |
| CSRNG | `harness/replay_csrng/` (four documented patches; real DPI reference model) | `checker_models/csrng/` | "zero disagreements outside flagged runs" (commit message `5e1aa79`; not re-counted here) | both audited (`8cd1698`) |

### 9.4 Best worked example

PATTGEN port (`checker_models/pattgen/FIDELITY.md`; commits `3e5cf2c`, `550c2d4`, `39f946a`).

1. Revision 1 of the two ports agreed with each other and both missed a `pcl` edge on trace
   line 0, a shared misreading; the cross-check between the ports passed (FIDELITY, Section
   10.1, limit paragraph).
2. The independent audit found the defect (D1: 22 of 320 random traces per version;
   `docs/EXTRACTION_STUDY.md`, Section 1.2, citing `checker_models/pattgen/AUDIT_01.md`:138-183).
3. After correction the differential against the original classes gives 540 of 540 in-scenario
   runs in full agreement per version; the one class of disagreement (23 of 26 runs) is a
   monitor check the port excludes by decision and is kept measured.

This example shows the function of the differential against the original code: it detects a
misreading that two ports by one author share.

### 9.5 Dates

| Event | Commit | Author date (-0500) |
|---|---|---|
| PWM replay engine (`harness/replay/replay.py`), ports, and the rule "No result without replay" in `AGENTS.md` | `1cc546d` | 2026-11-23 18:50:41 |
| First replay-confirmed finding (E02); `harness/replay/validate.py` | `62bb678` | 2026-11-23 19:12:30 |
| Four-check witness validator (`validate_rtl_witness.py`) | `29bcbf6` | 2026-11-23 19:28:29 |
| PATTGEN replay engine | `f4e916a` | 2026-11-23 20:35:36 |
| PATTGEN differential script `replay_diff.py`, 540 of 540 per version | `39f946a` | 2026-11-23 21:16:36 |

### 9.6 Public disclosure

| Public | Not public |
|---|---|
| The replay of pin traces through the unmodified `pwm_monitor.sv`, `pwm_item.sv` and `pwm_scoreboard.sv` under Verilator with the Accellera UVM library in a reduced environment (`upstream/ISSUE_FILED.md`, lines 110 to 118). | The differential validation of the port against the real classes (cross-check of verdicts and item counts over many traces). |
| The complete source of that reduced environment for PWM `master`: gist files `replay_tb.sv`, the stand-in packages, `repro.py`, with build and run commands. 17 of 18 gist files are byte-identical to `upstream/repro/`. | The rule that replay is the acceptance gate for every witness; the four-check witness classification. |
| By example, that a formal counterexample is replayed through the real classes (`formal_witness_p2` is one of the two replayed traces). | The ports (no file of `checker_models/` is in the gist); the Python port; the re-simulation check against the original RTL as a witness check. |
| The statement that the port "is not part of the evidence". The repository paths of each gist file (table "Origin" of the gist `README.md`). | The PATTGEN, SPI Host and CSRNG replay engines; the file-integrity check; the audits. |

Source: `docs/AUDIT_PATENT_SEARCH.md`, Section 3.3, row T4 (confirmed).

### 9.7 Closest documents in the two search records

| Document | Source of the entry | What the concept as built does differently |
|---|---|---|
| arXiv:2611.26588v1 | `docs/NOVELTY_SEARCH.md`, Section 3.3, row 1 | The paper replays each formal counterexample to an RTL assertion as a directed test in the full bench and reports a rate. Here the counterexample comes from a model of the scoreboard, the model is validated against the classes, and replay is a pass/fail gate per witness. The paper's replay runs in the full bench on a commercial simulator; this project's runs in a reduced environment. |
| Agarwal and Gupta 2010 | same, row 2 | Formal traces are replayed into the simulator to validate the formal constraint model. Here the replay validates a formal model of the checker. |
| Clarke et al., CAV 2000 (not read; bibliographic level) | same, row 3 | General principle of checking an abstract counterexample against the concrete system. Here the abstract model is a hand-written port and the concrete system is UVM class code in a simulator. |
| US 2013/0024178 A1 (D14) | `docs/PATENT_SEARCH.md`, Sections 3.14 and 4; `docs/AUDIT_PATENT_SEARCH.md`, Section 2 | Playback of recorded signals into simulated verification components (published claims 1, 2, 16). Here the replay is combined with a differential comparison against a formal port and gates formal counterexamples. Marked "possibly — an attorney must construe". |
| US 9,009,635 B1 (D15, Cadence) | same | Cross-tool differential check of user-supplied assertions between a simulator and a formal tool. Here the compared artefact is a port of scoreboard and monitor code against the original classes. Marked "possibly — an attorney must construe". |
| US 2026/0080138 A1 (D17, ChipStack), claim 11 as published | `docs/PATENT_SEARCH.md`, Section 3.17 | Correction of verification code by a language model. In the project, agents write and correct the ports and the correction is accepted only by differential replay. Marked "possibly — an attorney must construe". |

Search findings. Novelty record: the replay half alone is ANTICIPATED (arXiv:2611.26588;
Agarwal and Gupta 2010); the validated-port half is NOT FOUND IN THIS SEARCH
(`docs/AUDIT_NOVELTY_SEARCH.md`, Section 8.3, row C3). Patent record: the replay mechanism
alone is disclosed (D14, 2011); nothing found discloses the combination.

### 9.8 Known limitations (from the audits)

1. The replay environment is reduced: no TL-UL traffic, stubs for `cip_base_pkg`,
   `tl_agent_pkg`, `csr_utils_pkg`, sequences replaced by a testbench (`docs/RESULTS_E02.md`,
   Section 2.2). Nothing is reproduced in the dvsim bench.
2. Agreement is on sampled traces; it is not a proof of equivalence of port and classes.
3. The PWM start-up state of the port and of the replay engine was corrected after the audits (`checker_models/AUDIT_01.md`, finding D1; commit `e9fdc18`).
4. Same-time-step event order differs between simulators; SPI Host and CSRNG verdicts on
   race-flagged traces are not counted (`docs/RESULTS_E07.md`, Section 3.3.5).
5. The SystemVerilog ports are tied to the classes through the Python port, not directly
   (`checker_models/pattgen/FIDELITY.md`, Section 10.2, limit 5).
6. Three engines apply documented patches to original files: PATTGEN one three-line monitor
   patch; SPI Host the patch files under `harness/replay_spi_host/patches/`; CSRNG four patches,
   which its audit judged behaviour-preserving in the slice (commit message `8cd1698`).

## 10. Concept 5: per-requirement soundness matrix with vacuity, planted-defect and bound-adequacy controls

**Provisional.** Source: `docs/DESIGN_SOUNDNESS_MATRIX.md` (status "Not audited"; uncommitted;
file time 2026-11-24 07:15:21 -0500) and `results/e09/` (uncommitted; files written until
07:18:25 while this document was prepared). The design document cites `docs/RESULTS_E09.md`,
which does not exist. The work was in progress by another agent on the date of this document.

### 10.1 Technical description

For one checker port, one oracle and one bounded trace space, the space of specification
violations is partitioned into cells that are defined on the specification side only (no cell
condition reads a checker signal). Each cell receives one of four verdicts.

| Verdict | Meaning | Evidence required |
|---|---|---|
| SOUND within bounds | No trace of the cell is accepted by the port. | Unreached escape cover in a completed run, plus the controls below. |
| ESCAPE | A trace of the cell is accepted. | A witness confirmed on the real classes. |
| EMPTY | The bounded space contains no trace of the cell. | Unreached vacuity cover. |
| NOT DECIDED | Timeout, void run, or outside scope. | The reason. |

Cells: tier A, "the first violation is attributed to requirement R"; tier P, "the trace violates
the specification for the real configuration and is clean for a twin oracle whose configuration
differs in exactly one documented parameter", with three nested reading levels (P, PQ, PD).

Controls: (1) vacuity: the same cover without "the checker does not reject" must be reached, and
its witness must be rejected by the real classes; (2) planted defect: a copy of the port with
one check removed must make the escape cover reachable, which names the check the soundness
rests on; (3) bound adequacy: the depth is derived from the longest path to the checker's last
decision, a cover "test not ended at the last step" must be unreached, and a clean accepted
trace at the largest configuration must be reached.

```
 free pins, free configuration c, free selector msel
        ├──► checker port K ───────────────► chk_err (latched at the opportunity point)
        ├──► oracle O(c), most permissive ──► spec_viol, req_viol[R]
        └──► twin oracle O(c'), c' = c with one parameter X changed ──► clean?
 per cell C (specification-side predicate only):
        e_C = cover(escape ∧ C)         v_C = cover(opportunity ∧ C)
 controls:  c_long unreached; c_clean_max reached; planted-defect copies of K
        │
        ▼
 e_C reached, witness confirmed on the real classes ........ ESCAPE
 e_C unreached (run DONE), v_C reached, controls pass ...... SOUND within bounds
 e_C and v_C unreached ..................................... EMPTY
 otherwise ................................................. NOT DECIDED
```

### 10.2 Step list

The recipe is `docs/DESIGN_SOUNDNESS_MATRIX.md`, Section 11 (eight steps): list requirements and
parameters; write the sequence side; instantiate the oracle twice; define the opportunity to
object; generate `e_C` and `v_C` for every cell from one table; bound the space and derive the
depth; run and validate; report the matrix with the bounds in every row.

### 10.3 Variants implemented

| Variant | Files | State |
|---|---|---|
| PATTGEN | `harness/formal_matrix/pg_matrix.sv` (generated by `gen_pg_matrix.py` from `pg_matrix.sv.in`), `run_mx.py`, `validate_mx.py`, `make_controls.py`; driver `experiments/e09_matrix.py` | Implemented and run. Uncommitted. |
| PWM | `harness/formal_matrix/pwm_matrix.sv`, `gen_pwm_matrix.py`, `run_pwm.py`, `validate_pwm_mx.py`; `experiments/e09_pwm.py` | Files exist (file times 06:46 to 06:48). The design document states "Not implemented" for PWM (its Section 12.2). No PWM result was found. State not established. |
| Summary metric | "soundness coverage at level L", reported per level and never as one number (design, Section 10) | Defined. No value is recorded. |

### 10.4 Best worked example

Two snapshots of `results/e09/tables.md` were read (verified: `stat`, and the counts table of
the file). The file is generated by `experiments/e09_matrix.py report` and was rewritten while
this document was prepared.

1. Snapshot of 07:15:03 -0500: one stage, `mx_e_full` (PATTGEN, earlgrey checker, `PREDIV <= 1`,
   `LEN <= 1`, `REPS <= 1`, depth 36), status DONE, wall time 1569 s; `c_long` unreached,
   `c_clean_max` reached at step 28. Tools: Yices 2.8.0, SymbiYosys v0.71-7-gb21f778, image
   `tapeout-toolchain:20261123` (`results/e09/provenance.json`, with SHA-256 of every input).
2. Snapshot of 07:35:20 -0500: three stages, all DONE at depth 36: `mx_m_full` (1998.3 s),
   `mx_m_reg` (1209.8 s, inactive levels 0), `mx_e_full` (1569.0 s). Witness kinds: 61, 53 and
   60 confirmed escapes; 31, 30 and 34 detected; 2 control witnesses each.
3. Counts table of the second snapshot, per space and tier (SOUND, ESCAPE, EMPTY, NOT DECIDED):

   | Space | A | AN | AQ | P | PQ | PD |
   |---|---|---|---|---|---|---|
   | `m_full` | 0, 13, 2, 0 | 0, 12, 3, 0 | 0, 12, 3, 0 | 0, 23, 1, 0 | 0, 23, 1, 0 | 0, 22, 2, 0 |
   | `m_reg` | 0, 13, 2, 0 | 0, 12, 3, 0 | 0, 12, 3, 0 | 0, 21, 3, 0 | 0, 21, 3, 0 | 0, 17, 4, 3 |
   | `e_full` | 0, 13, 2, 0 | 0, 13, 2, 0 | 0, 12, 3, 0 | 0, 23, 1, 0 | 0, 23, 1, 0 | 0, 21, 3, 0 |

4. **No cell has the verdict SOUND in either snapshot.** The vacuity and planted-defect controls
   of a SOUND cell have therefore not been exercised in a recorded result. The table "Controls
   of the SOUND cells" of the file is empty.
5. Every listed escape witness of the first snapshot is accepted by the real classes with
   `n_compared` = 1. Files `results/e09/summary.md` and `summary.json` and a fourth stage file
   (`mx_e_reg.json`) appeared later and were not read.

Predecessor with audited results: the vacuity and planted-defect controls of the bounded
statements of E04 and E06 (`docs/RESULTS_E04.md`, Section 7; `docs/RESULTS_E06.md`, Sections
3.2.3 and 3.3.4), and the 56-cell partition of E06, which the audit showed cannot support a
guarantee because one axis is the checker's own state.

### 10.5 Dates

| Event | Evidence | Date (-0500) |
|---|---|---|
| Vacuity covers and planted-defect control for an unreached cover (E04) | commit `c70016c` | 2026-11-23 22:35:59 |
| Partition of escapes into 56 cells, one cover per cell (E06) | commit `c1ddf2c` | 2026-11-23 23:16:01 |
| Matrix prototype files | not committed; file times | 2026-11-24 06:17:26 (`run_mx.py`) to 06:44:48 (`pg_matrix.sv`) |
| Design document | not committed; file time | 2026-11-24 07:15:21 |
| First stage result | not committed; `results/e09/stages/mx_e_full.json` | 2026-11-24 07:11:25 |
| Tables with three stages | not committed; `results/e09/tables.md` | 2026-11-24 07:35:20 |

### 10.6 Public disclosure

Nothing. No per-requirement matrix, partition or metric is in any public text
(`docs/AUDIT_PATENT_SEARCH.md`, Section 3.3, row "T5, T6, T7"). The issue gives sweep counts
(990 runs) and a frequency estimate for one failure class.

### 10.7 Closest documents in the two search records

| Document | Source of the entry | What the concept as designed does differently |
|---|---|---|
| Basu et al., DATE 2004 | `docs/NOVELTY_SEARCH.md`, Section 3.6, row 1 (both pages read by the audit) | Decides implication between two sets of formal temporal properties. Here one side is a simulation scoreboard and the result per cell is a detection decision on violating traces. |
| Scaria et al., DVCon U.S. 2018 | same, row 2 | A formal detection decision per injected design fault for synthesizable assertion sets. Here the rows are documented requirements and parameters, and no fault is injected. |
| Cerisier et al., DVCon Europe 2018 | same, row 3 | A requirement-indexed detection plan for a UVM checker carried out by directed simulation tests. Here each cell is decided by a bounded search over all traces of the cell. |
| US 8,359,559 B2 (D02, SpringSoft) | `docs/PATENT_SEARCH.md`, Sections 3.2 and 4, row T6 | Checker sensitivity computed as a probability over design behaviours. Here the cell verdict is a reachability result per requirement. Marked "possibly — an attorney must construe" for the per-fault acceptance counts of E06. |
| US 8,166,430 B2 (D03, OneSpin) | same | A quality factor of a set of properties. Marked "possibly — an attorney must construe". |
| D01, D04, D05, D19, D18 | `docs/PATENT_SEARCH.md`, Section 4, row T6 | Formal coverage per gate, assignment, signal or proof core, or coverage enumerated from an architectural specification. Here the index is the documentation requirement and the object is a simulation checker. |

Search findings. Novelty record: C6 PARTLY ANTICIPATED; "No contribution claim for C6 is
available until a result exists and is audited" (`docs/NOVELTY_SEARCH.md`, Section 3.6). Patent
record: nothing found discloses a metric per documentation requirement obtained by formal
search against a specification oracle.

### 10.8 Known limitations

1. Not audited. No results document. Uncommitted. The snapshot can change.
2. Neither snapshot contains a SOUND cell: every decided cell is ESCAPE or EMPTY.
3. The matrix is a property of the triple (port, oracle, space); it is not a statement about
   the real classes beyond the port's sampled fidelity (design, Section 9).
4. The space of the reported stages is the smallest corner (`PREDIV <= 1`, `LEN <= 1`,
   `REPS <= 1`).
5. Race-dependent traces are removed by assumption (`NORACE`).

## 11. Concept 6: derivation or learning of a checker model from class-based testbench code

**Provisional.** Source: `docs/EXTRACTION_STUDY.md` (825 lines; status: "design study with a
working spike; not audited"), committed with `tools/extract/` and `results/extraction/` in
`47d58d8` (2026-11-24 07:29:29 -0500), after both search records were written. No independent
examination exists (the study's Section 7, item 11).

### 11.1 Technical description

Two routes were tried on the PATTGEN checker.

1. **Translation route.** The simulator front end (Verilator) emits the elaborated syntax tree
   of the same class sources that the replay engine compiles. A translator turns every function
   reachable from named entry points into a Python generator; event controls, waits, delays and
   forks become suspension points served by a small scheduling kernel; calls into the UVM
   library are routed to hand-written stubs. The derived model is validated by the differential
   replay of Concept 4 and by a record of which original statements the test set executes.
2. **Learning route.** Active automata learning (L* and KV, Moore machines) of the checker's
   accept/reject behaviour, with the hand port, the derived model or the replay of the real
   classes as membership oracle.

```
 original class sources (as compiled by the replay engine)
        │ Verilator: elaborated syntax tree (JSON)
        ▼
 translator (sv2py.py): entry points ──► reachable functions ──► Python generators
        │                         boundary: UVM library, base register classes ──► stubs (rt.py)
        ▼
 derived executable model + kernel (rules K1 to K5, two wake-up orders)
        │
        ├──► differential test against the replay engine on RTL and perturbed traces
        │        per run: verdict, items, n_compared, n_ignored, first-report line
        ├──► statement coverage of the original classes reached by the test set
        └──► state enumeration by fingerprinting ──► bounded exhaustive comparison with
             other models; transition-cover words replayed on the real classes

 learning route:  alphabet + bound supplied by the user ──► L* / KV learner ──► automaton
                  membership oracle: hand port | derived model | replay of the real classes
```

### 11.2 Step list (translation route)

| Step | Command | Output |
|---|---|---|
| 1 | `.venv/bin/python tools/extract/dump_ast.py master` | Elaborated tree, 82 MB (not versioned) |
| 2 | `.venv/bin/python tools/extract/sv2py.py master` | `build/extract_ast/gen_master.py`, 2,147 generated lines (not versioned); statistics in `results/extraction/translate_master.json` |
| 3 | `.venv/bin/python tools/extract/derived_pattgen.py <trace> --version master` | Verdict record for one trace |
| 4 | `.venv/bin/python tools/extract/diff_derived.py --cov --tag fidelity_set` | `results/extraction/diff_master_fidelity_set.json` |

Source: `docs/EXTRACTION_STUDY.md`, Section 5.2.1. The commands were not re-run for this
document.

### 11.3 How far the concept is reduced to practice

| Item | State | Evidence (study section) |
|---|---|---|
| Mechanically derived executable model of the monitor, scoreboard, item and configuration classes | Done for PATTGEN `master`: 66 functions, 784 statements, 33 suspension points, 0 functions untranslated. Earlgrey: 849 statements in 64 functions. | 5.2.4; 6.1, item 2 |
| Agreement with the real classes | 2,070 of 2,070 runs agree in every compared quantity (master: a 570-run fidelity set and 930 fresh runs; earlgrey: 570 runs), under both wake-up orders. The hand port agrees on 547 and 907 of the master sets; the difference is a monitor check that the hand port excludes by decision. | 5.2.5 |
| Second version without an edit | Not achieved. Earlgrey passes only after five additions to the translator and stubs; the study's own test T4 "fails as of this date". | 5.2.7, item 2 |
| Hand-written parts | Translator 818 + 85 lines; kernel and value helpers 107 + 228 lines; UVM-library stubs 290 lines for 57 call targets; an environment binding. | 5.2.4 |
| **Synthesizable or formal transition-system model derived automatically** | **Not done.** "No synthesizable SystemVerilog was generated, Yosys and SymbiYosys were not run on anything derived, and the formal flow of the project cannot use the spike's output as it stands." It is stage 1 of a staged plan with a go/no-go test (T1 to T5). | 5.2.7, item 1; 6.3 |
| Explicit states of the derived model | Enumeration by fingerprinting on one small scenario: 9,004 raw states at the limit, complete to word length 16, **not converged**. The soundness of the fingerprint is an assumption of the script. | 5.6 |
| Learning route | Tried on the smallest scenario (2-bit pattern, one configuration, 9-letter alphabet). Five models learned from the hand port (75 to 137 states, up to 778,683 oracle runs) all terminated regularly and "All five models are wrong"; the two largest pass 200,000 random conformance words. Learning from the real classes: 8,265 replays in 818 s, not terminated, 98.7 % agreement on 1,500 fresh words. The study's recommendation: learning is not to be attempted as a source of models for formal use. | 5.3; 6.4, item 1 |
| Model checking of the simulator's generated C++ | Inspection only; "no feasibility evidence". | 5.5; 6.1, item 4 |
| Other blocks (PWM, SPI Host, CSRNG) | Not done; stages 2 and 3 of the plan. | 6.3 |
| Audit | None. | status line |

Summary in one sentence: a mechanically derived *executable* model of one checker exists and is
validated by replay; a mechanically derived *formal* model does not exist; the learning route
was run and its result is negative.

### 11.4 Dates

| Event | Evidence | Date (-0500) |
|---|---|---|
| Novelty search record lists C5 as "Planned. Not built." | commit `68c03fd` | 2026-11-24 06:39:54 |
| Patent search record, revision 2, records the prototype as read in its file headers only | commit `652cd0f` | 2026-11-24 06:55:36 |
| Earliest file time seen before the commit (`tools/extract/dump_ast.py`) | `stat`, read at 07:20 | 2026-11-24 06:14:36 |
| First commit of the study, the tools and the results | commit `47d58d8` | 2026-11-24 07:29:29 |

### 11.5 Public disclosure

Nothing. The public issue calls the port "our own re-implementation"
(`upstream/ISSUE_FILED.md:106`). No derivation procedure is in any public text.

### 11.6 Closest documents in the two search records

| Document | Source of the entry | What the spike does differently |
|---|---|---|
| US 7,257,802 B2, US 2005/0144585 A1, US 7,260,798 B2 (D22, Mentor Graphics; priority 2003-12-29) | `docs/AUDIT_PATENT_SEARCH.md`, Section 4; `docs/PATENT_SEARCH.md`, Section 3.22 | Transforms behavioural (not class-based) testbench code, checker included, into synthesizable finite state machines for a reconfigurable hardware platform. The spike translates class-based UVM code into an executable Python model and validates it by replay; it produces no synthesizable model. |
| US 7,797,123 B2 (D12, Synopsys) | `docs/PATENT_SEARCH.md`, Section 3.12 | Converts class-based constrained-random stimulus into assume properties. The spike translates the checking side. |
| US 2013/0024178 A1 (D14), claims 14 and 18 to 20 as published | `docs/AUDIT_PATENT_SEARCH.md`, Section 2 | A synthesizable behavioural model of an active verification component built during playback. The spike models a passive component (monitor and scoreboard) from its source text and is not synthesizable. |
| Automata-learning documents (D21: US 6,526,544 B1, US 7,685,547 B1, US 10,970,449 B2) | `docs/PATENT_SEARCH.md`, Section 3.21 | Automata learning for black-box checking, for assumptions and for abstract models. The learning route learned the accept/reject behaviour of a testbench checker and was rejected by the study. US 7,685,547 B1 is marked "possibly — an attorney must construe". |
| Cimatti et al., FMCAD 2010 | `docs/NOVELTY_SEARCH.md`, Section 3.5, row 1 | Translates SystemC to a software model checker's input and excludes dynamic objects, arrays and pointers. The spike handles SystemVerilog classes, queues and forks, into an executable model only. |
| van der Schoot et al., DVCon U.S. 2011 | same, row 3 | States that scoreboards remain in the simulator in testbench acceleration. |
| Normal Computing, CIRCT-based stack (`docs/LANDSCAPE.md`, C03) | same, row 5 | Open item of the record: whether its bounded model checker accepts class-based code was not read. |

Search findings. Novelty record: C5 PARTLY ANTICIPATED for SystemC and behavioural testbenches,
NOT FOUND IN THIS SEARCH for UVM classes; the record was written when C5 was not built and
states "No contribution claim about it is available". Patent record: not found in any document
read: translating class-based scoreboard or monitor code into a formal model, or learning an
automaton of a checker's accept/reject behaviour. Both records predate the committed study; the
study's own Section 4 ("Related tools and literature") lists further entries that are in
neither search record and were not examined for this document.

### 11.7 Known limitations

All items of the study's Section 5.2.7: an executable model, not a transition system; a second
version needed edits; code paths for error injection, reset after line 0 and channel 1 never
executed; the kernel misses an event whose value returns within one process run; 2-state values;
the tree is that of the patched monitor; the UVM stubs are a second hand port. The study states
what the derivation is not: "a proof of semantic equivalence" (its Section 6.2). Effort figures
of the staged plan are labelled hypotheses. Not audited.

## 12. Concept 7: execution-based detection of dead or vacuous checks

### 12.1 Technical description

A check of a testbench is *dead* when it can never report, and *vacuous* when it executes and
cannot fail. The repository finds such checks by running the original checker code on traces of
the unmodified design and on perturbed traces, and by counting: how many items the checker
compared, how many it ignored, how often an assertion's clock toggled, what value an
intermediate quantity took. A finding is then confirmed by a control in which the check is
changed to its apparently intended form and run on the unmodified design.

```
 original checker code in the replay engine (Concept 4)
        │  inputs: recordings of the unmodified RTL; perturbed traces that violate the
        │          property the check names
        ▼
 observation per run:  verdict; n_compared; n_ignored; reports of each bound assertion;
                       toggle count of each assertion clock; instrumented operands
        │
        ├─ a check that never reports on violating traces, with a live antecedent ─► candidate
        ├─ n_compared = 0 on an accepted trace ─────────────────────────────────────► vacuous acceptance
        └─ lint of the build: implicit or undriven nets on sampled ports ───────────► candidate
        ▼
 control: the same check with the suspected defect removed (consistent time units; disable
          condition inverted; clock connected) run on the unmodified RTL
        ▼
 classification: vacuous | dead | never evaluated | sticky | misreporting;
                 and whether the intended form would reject the real design
```

### 12.2 Step list

| Step | Input | Computation | Output |
|---|---|---|---|
| 1 | Original monitor, scoreboard and bound assertion modules | Build in the replay engine with a fixed time unit; the build aborts if a checker file sets its own | Replay binary; lint messages on implicit nets |
| 2 | Recordings of the unmodified RTL | Replay; count reports per check, compared and ignored items, clock toggles | Baseline counts |
| 3 | Perturbed traces that violate what the check names | Replay | Checks that stay silent |
| 4 | Suspect check | Instrumentation of operands (for example start time, end time, divisor, quotient) | Cause |
| 5 | Control build with the suspected defect removed | Replay on the same recordings; port parameter for the intended form; one formal stage | Whether the intended check rejects the real design |

### 12.3 Variants implemented

| Variant | Finding | Record |
|---|---|---|
| Time-unit mismatch | SPI Host `master`, `check_csn_lead`: `$time` values in nanoseconds divided by a half period in picoseconds; the quotient is 0 in 224 instrumented evaluations; traces with a lead of 4 and of 16 lines are accepted; the bench time unit is `1ns/1ps` at both commits. Control with consistent units: 31 of 60 recordings of the unmodified RTL rejected. | `docs/RESULTS_E07.md`, Section 3.5, D1 (draft, unaudited); `harness/replay_spi_host/SETTLED.md`, Q9; `harness/replay_spi_host/AUDIT_01.md`, Section 6 |
| Disabled assertions | SPI Host `master`: two properties written `disable iff (rst_ni)` with an active-low reset; 0 reports in 3274 replays. Control with the disable removed: reports on 60 of 60 recordings of the unmodified RTL. | same, D2 |
| Undriven sampled net | SPI Host `earlgrey`: assertion instances connected to `sck_o`, an implicit undriven net; the checker clock changes once while `cio_sck_o` changes 130 times. | same, D3 |
| Dead configuration flag | PATTGEN: the monitor's pre-divider check is guarded by `chk_prediv`, which no block-level file sets. | `docs/AUDIT_E06.md`, Section 8, item 2 (audited) |
| Nothing compared | PWM `earlgrey`: in six of nine escape regions nothing is compared; PWM `master`: with blink enabled and `X <= 3`, `Y <= 3` no item is compared. | `docs/AUDIT_E05.md`, Section 7, items 2 and 4 (audited) |
| Sticky flag; misreporting message | SPI Host `master`, D4 and D5. | `docs/RESULTS_E07.md`, Section 3.5 |
| Guard on the formal run itself | A formal run with an undriven or implicitly declared wire is void (`run_conf.sh` exits 2). This guards the project's own harness, not the checker under test. | `AGENTS.md`, L2; commit `a6036dc` |

### 12.4 Best worked example

SPI Host D1 (table row 1 above). It is the best example because the finding is confirmed by
four independent observations (engine verdict, instrumented operands, a `$time` probe, the
upstream time-unit setting) and because the control shows a second fact: with the units made
consistent the check rejects the unmodified RTL in every configuration with `CPHA` = 0, so the
check cannot be repaired by the change its text suggests. Status: draft, not audited as an
experiment; the replay-engine audit (`harness/replay_spi_host/AUDIT_01.md`, commit `2e32138`)
reproduced the instrumented quotient.

### 12.5 Dates

| Event | Commit | Author date (-0500) |
|---|---|---|
| Checker ports output `n_compared` and `n_ignored` (`AGENTS.md`, Section 7) | `1cc546d` | 2026-11-23 18:50:41 |
| PATTGEN replay engine records `chk_prediv` (3 occurrences in its README) | `f4e916a` | 2026-11-23 20:35:36 |
| E05: regions in which nothing is compared | `3bb4ca7` | 2026-11-23 21:33:19 |
| SPI Host replay engine with the execution record `SETTLED.md` (question Q9 present, 6 occurrences) and the dead-assertion rows of its README | `593fd91` | 2026-11-24 01:37:04 |
| Bench time unit verified as `1ns/1ps` at both commits | `a6ab1f3` | 2026-11-24 03:11:55 |
| Table "dead and vacuous checks" (Experiment E of E07) | `d41e9e3` | 2026-11-24 06:01:54 |

### 12.6 Public disclosure

Neither search record examined this concept; the patent audit's element table has no row for it.
Neither search record examined the company site. The following was established for this
document by reading the filed texts and by three unauthenticated requests to the site.

| Public | Not public |
|---|---|
| The issue states that the evaluation counts compared items per run ("number of compared items unchanged in every run", "exactly 4 fewer items compared per run"; `upstream/ISSUE_FILED.md`, lines 154 to 155). | The procedure of Section 12.1 as a method. |
| The issue states that in one blink configuration the unmodified scoreboard compares no item: "0 items compared in 115 of 115 such runs; `ignore_state_change` appears to be re-armed at line 571 in every blink phase before it reaches zero" (line 162). | The SPI Host findings D1 to D5; the PATTGEN dead flag; the PWM regions in which nothing is compared; the controls with the intended form of a check. |
| The follow-up comment states an initialisation observation: "`duty_cycle` has no initialiser (line 50), the reset branch of `compare_trans` that sets `0x7fff` (lines 422-423) appears not to execute in a single-reset run" (`upstream/COMMENT_01_FILED.md`, item 4). | Instrumentation, toggle counts, lint of implicit nets, time-unit control builds. |
| The company site `https://tapeoutlabs.com/faq` serves, as a statement of what the company's product looks for: "Tapeout looks for assertions that pass vacuously because their trigger never happens, covergroups that were never sampled, scoreboards that compared nothing, config_db lookups that silently fell back to defaults, objections that ended a test early and assertions someone disabled while debugging." and, in another answer, "Implicit nets from a mistyped port name". Verified by an unauthenticated request on 2026-11-24T12:33Z. The text is in the company-site repository since its commit `16f75b9` (2026-09-28 22:48:22 -0400). The date on which it was first served publicly is not established. | The site names kinds of dead or vacuous checks as an aim. It states no procedure, no execution on original checker code, no control with an intended form, and no finding. |
| The company site `https://tapeoutlabs.com/benchmarks` lists an evaluation "Vacuous — Did the passing test check anything? Assertions that can’t fire, checks against the wrong signal and coverage that counts without looking." with the status "Coming soon" (verified 2026-11-24T12:33Z). | No task, grader or result of such an evaluation. |

### 12.7 Closest documents in the two search records

No query of either search was directed at this concept. Entries that touch it:

| Document | Source of the entry | Relation |
|---|---|---|
| Cerisier et al., DVCon Europe 2018 | `docs/NOVELTY_SEARCH.md`, Section 3.4, row 5 | Reports "Some assertions were found to be not called in all the cases of the error they were checking", found by directed qualification tests of a UVM verification IP. The concept as built counts executions and operands of the original checks on recordings of the unmodified design and runs a control with the intended form. |
| Agarwal and Gupta 2010 | `docs/AUDIT_NOVELTY_SEARCH.md`, Section 2.1 | Dead-code detection of the design and detection of over-constrained formal environments with a hybrid tool. The object here is the checker's own checks. |
| US 8,612,905 B1 | `docs/AUDIT_PATENT_SEARCH.md`, Section 4 (lead; not opened in a primary source; title as returned by a search tool) | Vacuity detection for over-constrained formal environments. Not read. |
| arXiv:2611.26588v1 | `docs/PRIOR_ART_VERIFIED.md`, row C17 | States scoreboard blind spots of the same blocks. The record contains no statement that the paper reports a time-unit mismatch, an inverted disable or an undriven assertion clock (`docs/RESULTS_E07.md`, Section 3.8, claim 11). |
| Huang, "Beyond Mutation Coverage", NeurIPS 2026 workshop poster | `docs/LANDSCAPE.md`, entry B03 (abstract only; full text not obtained, `docs/NOVELTY_SEARCH.md`, Section 2.3) | The abstract names "vacuous execution" as a failure mode of benchmark testbenches for generated RTL, measured against a reference design. How it is detected is not known from the abstract. The object here is the checks of a production UVM bench, examined by execution of the original code with a control. |
| MooresLab Verification Collateral Benchmark | `docs/NOVELTY_SEARCH.md`, Section 2.1 | Its rubric judges submitted collateral by a model that reads the source; the record states that no tool executes the submission. Here the finding comes from execution. |

Not established: what the patent and non-patent literature contains on dead-check and vacuity
detection in simulation testbenches. This is a gap of both search records.

### 12.8 Known limitations

1. E07 is a draft and is not audited as an experiment; the working copy of `docs/RESULTS_E07.md`
   differs from the committed copy (`git diff --stat`: 260 insertions, 16 deletions).
2. D4 (sticky stall flag) is not reachable in the slice; no escape claim rests on it.
3. Findings are in a 2-state simulator and a reduced environment; D1 holds upstream by the
   time-unit setting read through the GitHub API by the coordinator (secondhand within the
   repository: `docs/RESULTS_E07.md`, Section 3.0, table row on the time unit).
4. The concept has no design document of its own; it is recorded as experiment sections and
   engine notes.

## 13. Concept 8: tool-graded agent benchmark with baseline-clean and sandbox rules

### 13.1 Technical description

A benchmark for coding agents (working name ScoreboardBench; file prefix `EB_`). A task gives
the agent the real UVM checker sources, the documentation of the block and open-source tools,
and asks for one artefact: an escape trace, a false-alarm stimulus, a bound with a claim of
non-existence below it, or a repaired scoreboard. The grader is deterministic code that
re-executes the real UVM classes, the oracle and the real RTL. No model grades anything and no
value in a submission manifest is trusted.

Two rules were added after the first grader audit found two critical defects.

| Rule | Content | Implementation |
|---|---|---|
| G0, baseline-clean | An escape submission passes only if the oracle's specification layer reports a requirement on the submitted trace and the unmodified RTL, re-simulated by the grader in the same configuration with the same write times, is specification-clean under the same parameters. | Row `baseline_rtl_spec_clean` of `bench/graders/grade.py`; permanent negative controls. |
| Sandbox | A submitted scoreboard is untrusted code: an allow-list scan, a syntax-tree check against new forbidden nodes, a container per build and per trace with no network, a read-only file system and no organiser material, resource limits; the submission influences its grade only through one verdict line per trace. | `bench/graders/sandbox.py`, four layers, each tested with the earlier layers off (`bench/validation/sandbox_tests.py`). |

```
 task brief + checker sources + documentation + tools ──► agent (free method, container)
                                                             │ submission directory:
                                                             ▼ manifest + trace | claim | source
 grader (deterministic):
   escape:       oracle spec layer reports ─┐
                 real classes ACCEPT ───────┼─► rows ─► pass / fail, reward
                 G0: unmodified RTL, same configuration, is specification-clean ─┘
   false alarm:  stimulus re-simulated on the unmodified RTL, compared cycle by cycle;
                 oracle clean in both layers; real classes REJECT
   repair:       submitted scoreboard ─► sandbox (4 layers) ─► replay on public acceptance sets
   bound:        integer claim checked against stored boundary evidence
```

### 13.2 Step list

| Step | Input | Computation | Output |
|---|---|---|---|
| 1 | Task identifier, submission directory | `bench/graders/grade.py`; exit 0 or 1 when a verdict is reached, 2 when not | Row table |
| 2 | Submitted trace or stimulus | Re-simulation of the unmodified RTL; replay on the real classes; oracle, default parameters only | Rows `rtl_reproducible`, `oracle_spec_violation`, `oracle_spec_clean`, `oracle_silent_clean`, `baseline_rtl_spec_clean` |
| 3 | Submitted scoreboard (repair) | Sandbox build and one run per trace | Verdict line per trace |
| 4 | Rows | Pass criterion and reward (`bench/DESIGN.md`, Sections 6.4, 6.5) | Result |

### 13.3 Variants implemented

Six task specifications in `bench/tasks/`: `pwm-eg-escape-l1`, `pwm-eg-escape-l3` (both
suspended; the grader refuses them), `pwm-master-false-alarm-l2`, `pwm-master-false-alarm-l2r`,
`pwm-master-repair-l4` (sandbox only), `pwm-master-bound-l5` (`bench/DESIGN.md`, Section 4.3).
Families for PATTGEN, SPI Host and CSRNG are designed and not gradable (its Section 14).

### 13.4 Best worked example

The grader audit and the response (`bench/AUDIT_01.md`, commit `3e9a8dc`; `bench/STATUS.md`,
commit `550bd06`).

1. F1: the output of the unmodified earlgrey RTL passed both earlgrey escape tasks. Response:
   both tasks suspended; rule G0 made binding and implemented.
2. F2: a submitted scoreboard executed native code during grading. Response: the blacklist was
   replaced by the four-layer sandbox.
3. The audit's F1 and F2 submissions now fail, each for the stated reason
   (`bench/STATUS.md`, table of what was checked).

### 13.5 Dates

| Event | Commit | Author date (-0500) |
|---|---|---|
| Benchmark design, six tasks, single grader entry point | `ad7c690` | 2026-11-23 19:59:01 |
| Grader audit: not fit, two critical exploits | `3e9a8dc` | 2026-11-23 20:13:43 |
| Baseline-clean rule, sandbox (`bench/graders/sandbox.py`), grader self-audit, roadmap | `550bd06` | 2026-11-23 23:03:19 |

### 13.6 Public disclosure

Nothing about this benchmark. No benchmark task or grader of the project is in the issue, the
comment or the gist (`docs/AUDIT_PATENT_SEARCH.md`, Section 3.3). The company site's benchmarks
page does not contain the word "ScoreboardBench" (verified 2026-11-24T12:33Z); it describes the
company's evaluation programme in general terms, including the rule that results are decided by
tools. A draft page `/benchmarks/scoreboardbench` exists in the working tree of the company-site
repository and is not deployed: the URL returns HTTP 404 (Section 15, item 9). Note for the
owner: `README.md:493` states "The six answers are public in this repository"; the repository
is private (Section 15, item 1), so the answers are not public.

### 13.7 Closest documents in the two search records

| Document | Source of the entry | What the benchmark as designed does differently |
|---|---|---|
| TapeoutBench v0.1, Simra AI, September 2026 | `bench/DESIGN.md`, Section 2 (the design names it as its reference and adopts seven listed properties, among them tool re-execution and no model grading) | The task object here is a verification checker (find an escape, a false alarm, a bound, or repair it), and the grader re-executes the real UVM classes and a documentation oracle, with rule G0. The content of the reference benchmark beyond the adopted properties is not recorded. |
| MooresLab Verification Collateral Benchmark | `docs/NOVELTY_SEARCH.md`, Section 2.1 (site text read 2026-11-24) | Grades submitted verification collateral by model judgement of the source text; the record states that no tool executes the submission. Here a deterministic grader executes the real checker and the real RTL. |
| US 2026/0080137 A1 and US 2026/0080138 A1 (D17, ChipStack) | `docs/PATENT_SEARCH.md`, Section 3.17 | Generation and correction of verification code with language models. Neither published claim recites a benchmark, a grader or the evaluation of an agent (record's plain-word reading). |
| `docs/LANDSCAPE.md` (66 entries on agent benchmarks and related work) | commit `8cb7891` | Not summarised here; entries carry their own verification status. |

Search findings. Patent record: nothing found for T7; applications on AI-agent evaluation filed
since mid-2025 are largely unpublished on the search date (`docs/PATENT_SEARCH.md`, Section 4,
row T7). The novelty search has no candidate for the benchmark.

### 13.8 Known limitations

1. Not release-ready. The first graders were judged not fit; the revision is unaudited
   (`bench/STATUS.md`, Section 1).
2. No agent, model, scaffold or engineer has attempted any task. No result exists.
3. No hidden acceptance sets. Two of six tasks are suspended.
4. The sandbox was tested against the audit's cases and layer by layer; not against a wider
   attacker (`bench/STATUS.md`).
5. The name ScoreboardBench replaced "EscapeBench", which collides with an existing benchmark
   (`bench/NAMING.md`).

## 14. Concept 9: multi-agent author and independent-auditor protocol with reading-rule isolation

### 14.1 Technical description

The work is divided among AI agents with fixed roles, and two controls are applied.

1. **Reading-rule isolation.** The agent that writes the specification oracle receives an exact
   list of files it may read (documentation of the block, register description, the shared
   interface document, process files) and an exact list of files it may not read (RTL, DV
   environment, monitor, test plans, checker ports, replay engine, results, audits, plans and
   memory). Every exposure to a forbidden source is recorded in an independence log beside the
   oracle. Directories under construction carry "do not read" for other agents until handed over
   for audit.
2. **Author and independent auditor.** Every deliverable is examined by a separate agent that
   did not produce it and that receives the artifact, not the author's conclusion. The audit is
   adversarial where stated (it attempts to refute each class), re-executes stored evidence, and
   is committed beside the deliverable as `AUDIT_NN.md` with a verdict from a fixed vocabulary.
   The author then issues a revision that lists each correction; an earlier error is never
   silently removed.

```
 lead ──► brief with access list and ownership table ──► author agent ──► deliverable
                                                              │
                                 (oracle author: MAY-read list / MAY-NOT-read list;
                                  exposures written to INDEPENDENCE_LOG.md)
                                                              ▼
 lead ──► artifact only (not the author's conclusion) ──► auditor agent
                                                              │ re-execution, source reading,
                                                              ▼ attempt to refute
                                        AUDIT_NN.md: verdict + required corrections
                                                              │
                                                              ▼
                        author: revision 2, section "Corrections to earlier claims"
                                                              │
                                                              ▼
                               lead commits; status tables and memory updated
```

### 14.2 Step list

| Step | Input | Computation | Output |
|---|---|---|---|
| 1 | Task | Brief containing the access list (oracle work) and the ownership table | Assignment |
| 2 | Permitted sources | Author produces the deliverable; three evidence labels on every statement | Deliverable; independence log |
| 3 | Deliverable | Independent audit by re-execution and reading | Audit file with verdict |
| 4 | Audit | Corrections in place, each recorded | Revision |
| 5 | Formal witness | Replay gate (Concept 4) before it is reported | Result |

### 14.3 Variants implemented

| Variant | Evidence |
|---|---|
| Access lists for the PWM and PATTGEN oracle authors | `AGENTS.md`, Section 3.3 |
| Independence logs | `spec/INDEPENDENCE_LOG.md`; `spec_pattgen/INDEPENDENCE_LOG.md` (lists files read, forbidden files not opened, and the directory listings that exposed file names) |
| Component audits | `spec/AUDIT_01.md`, `checker_models/AUDIT_01.md`, `harness/replay/AUDIT_01.md`, and the same three for PATTGEN, SPI Host and CSRNG (12 files) |
| Experiment audits (adversarial) | `docs/AUDIT_E04.md`, `docs/AUDIT_E05.md`, `docs/AUDIT_E06.md`, `docs/AUDIT_E08.md` |
| Audits of other deliverables | `bench/AUDIT_01.md`, `paper/AUDIT_01.md`, `docs/AUDIT_PATENT_SEARCH.md`, `docs/AUDIT_NOVELTY_SEARCH.md` |
| Self-review | `docs/SELF_REVIEW_01.md` (commit `e769300`) |
| Lessons adopted as binding rules | `AGENTS.md`, Section 3.5, L1 to L7 |

Count: 20 audit files (`AUDIT_01.md`, `AUDIT_E0n.md`, `AUDIT_*_SEARCH.md`) are committed at
`147fc46` (verified: `git ls-files | grep AUDIT`, excluding two JSON self-audit outputs of the
grader).

### 14.4 Best worked example

E04 (`docs/RESULTS_E04.md`, `docs/AUDIT_E04.md`).

1. The author's first revision (commit `c70016c`, 22:35:59) reported a "closure" of the
   false-alarm direction.
2. The adversarial audit (commit `d00e430`, 23:07:32), with 6672 sweep runs and 2832 port
   cross-checks, confirmed the five classes, refuted "closure" as worded, narrowed the
   guarantees, and found the regression estimate of one class too low by about two orders of
   magnitude.
3. Revision 2 (commit `7aefab9`, 2026-11-24 00:06:12) withdrew "closure", re-derived a trigger
   rule and verified it on 3500 runs, and kept revision 1 as a file.

Other outcomes of the protocol: the benchmark grader audit (two critical exploits); E05
(one class refuted); E06 (one class refuted, eight classes reduced to five mechanisms); E08
(four statements refuted); the patent and novelty search audits (13 and 14 corrections).

### 14.5 Dates

| Event | Commit | Author date (-0500) |
|---|---|---|
| First self-review | `e769300` | 2026-11-23 18:34:28 |
| `AGENTS.md` with Section 3.3 (MAY read / MAY NOT read lists), the rule "independent checker" and the first independent audit (`spec/AUDIT_01.md`) | `1cc546d` | 2026-11-23 18:50:41 |
| Independence log of the PWM oracle | `62bb678` | 2026-11-23 19:12:30 |
| First adversarial experiment audit (E05) | `b7e3111` | 2026-11-23 21:48:14 |

### 14.6 Public disclosure

Nothing about the protocol. The words "audit" and "independent" occur in no line of
`upstream/ISSUE_FILED.md`, `upstream/COMMENT_01_FILED.md` or `upstream/repro/README.md`
(verified: `grep -n -i 'audit\|independent'` returns nothing). Public: "Disclosure: this
analysis was carried out with AI assistance (Claude)" (`upstream/ISSUE_FILED.md:174`), and that
the sentence "a reference model that we wrote from the documentation reports no specification violation in any of them" (line 112).

### 14.7 Closest documents in the two search records

No query of either search was directed at this concept. Entries that touch it:

| Document | Source of the entry | Relation |
|---|---|---|
| CompMon 2011 | `docs/AUDIT_NOVELTY_SEARCH.md`, Section 3.3, item 1 | Its authors state that the formal check set is "an independent set from the set of compliance rules implemented in CompMon". The audit records as a remaining difference the derivation of the reference "by a party barred from the checker and the RTL (`AGENTS.md`, Section 3.3)". |
| arXiv:2611.26588v1 | `docs/PRIOR_ART_VERIFIED.md`, row C14 | Uses three language-model roles (cross-checker, generator, adversarial challenger) inside its framework. The record contains no statement of file-access lists or of audits of deliverables in that paper. |
| US 2026/0080137 A1 (D17) | `docs/PATENT_SEARCH.md`, Section 3.17 | A language model obtains a model of the circuit design from the design. In the project the oracle author may not read the RTL. |

Not established: what the literature contains on role separation and information barriers for
AI agents in verification work. This is a gap of both search records.

### 14.8 Known limitations

1. The isolation is a rule in a brief and a self-reported log. No technical enforcement (file
   permissions, separate file systems) is recorded.
2. Recorded exposures exist: the PATTGEN oracle author read `doc/checklist.md` by keyword search
   and saw directory listings with file names (`spec_pattgen/INDEPENDENCE_LOG.md`, items 1.1 and
   2.2).
3. The oracle is not independent of the design (Section 8.8, item 2).
4. Authors and auditors are instances of AI models; whether they share systematic errors is not
   measured. `checker_models/pattgen/FIDELITY.md`, Section 10.1, records one shared misreading
   by a single author that the differential against the real code, not a second reader, exposed.
5. E07, the soundness matrix, the extraction study, every oracle revision 2 and this document
   have no audit.

## 15. Facts common to all concepts

1. **Repository visibility.** `elcruzo/uvm-escape` is private. Verified 2026-11-24T12:21Z:
   `command gh repo view elcruzo/uvm-escape --json visibility,createdAt,pushedAt` returns
   `visibility` = PRIVATE, `createdAt` = 2026-11-23T21:15:08Z, `pushedAt` = 2026-11-24T12:02:10Z.
   Verified again 2026-11-24T12:42Z: PRIVATE, `pushedAt` = 2026-11-24T12:38:13Z.
2. **Public acts to date.** For the project: one gist, one issue, one comment, all by the
   account `elcruzo`, all on 2026-11-23 US Eastern time (2026-11-24 UTC). In addition the company
   site `https://tapeoutlabs.com` is publicly served and carries general statements that touch
   Concepts 7 and 8 (Sections 12.6 and 13.6). Details: `docs/patent/DISCLOSURE_TIMELINE.md`.
3. **Licence of the repository.** Apache License 2.0 (`LICENSE`, `NOTICE`; added in commit
   `6e230b3`). The repository is private, so the licence has not been offered to the public by
   publication of the repository. The gist carries no licence statement recorded in the files
   read (`docs/PATENT_SEARCH.md`, Section 5, question 21).
4. **Third-party publication close in time.** arXiv:2611.26588v1, by other authors, submitted
   2026-11-19 18:45:54 UTC (`docs/PRIOR_ART_VERIFIED.md`, row C2), on the same four OpenTitan
   blocks.
5. **Paper draft.** `paper/main.tex` (45 pages, second draft, commit `d6817b4`) describes
   Concepts 1, 2, 3, 4, 8 and 9 and results E01 to E06. "Not submitted anywhere"
   (`paper/README.md`, line 5).
6. **No result in the full bench.** Every statement about a checker's verdict is from a reduced
   replay environment.
7. **Stale status table.** `README.md`, Section 4, is dated 2026-11-23 and lists E04, E05 and
   PATTGEN as in progress and SPI Host and CSRNG as not started. The git history supersedes it.
8. **Company-site repository.** `/Users/elcruzo/Desktop/Tapeout/landing`, remote
   `elcruzo/tapeoutlabs-landing`, visibility PRIVATE, created 2026-07-05T04:09:39Z, last push
   2026-10-10T17:53:36Z (verified 2026-11-24 with `command gh repo view`). Its last commit is
   `fd73ab5`, 2026-10-10 13:52:21 -0400. The site it builds is served at
   `https://tapeoutlabs.com` (`app/_content/seo.ts:7`).
9. **Draft pages about this project in the company-site repository.** Its working tree holds
   uncommitted files written on 2026-11-24 between 07:26 and 07:32 -0500 by another agent:
   `app/_content/scoreboardbench.ts` (579 lines), `app/_content/scoreboardbench-v0.json`,
   `app/benchmarks/scoreboardbench/page.tsx` and `app/research/checking-the-checker/page.tsx`
   (described in the first file as "the technical report"). Neither page is deployed:
   `https://tapeoutlabs.com/benchmarks/scoreboardbench` and
   `https://tapeoutlabs.com/research/checking-the-checker` return HTTP 404 (verified
   2026-11-24T12:33Z). The draft text describes the product machine, the free pin and the real
   design in the loop, the two oracle layers with one hypothesis per combination of admissible
   readings, the hand-written port validated by differential replay, the replay gate, the
   baseline rule, the four sandbox layers and the audit protocol (keyword counts and lines 151
   to 155 and 440 to 458 of the first file, read at 07:35). It contains no text on the
   soundness matrix, on extraction or on dead and vacuous checks (0 matches each). Deployment
   of these drafts would be a public act (`docs/patent/DISCLOSURE_TIMELINE.md`, Section 6).
10. **Scale tooling in progress.** `tools/scale/` (untracked; file times 07:22 to 07:33) names a
   document `docs/SCALE_PLAN.md`, which does not exist on disk.

## 16. Items not verified

| # | Item | Reason |
|---|---|---|
| 1 | Conception dates and the person or agent who conceived each concept | No record exists in the repository. |
| 2 | The owner's instructions to the agents | Not versioned. |
| 3 | Counts quoted from results documents and audits (for example 540 of 540, 2832, 6672, 1,500) | Copied from the cited documents; the experiments were not re-run for this document. |
| 4 | SPI Host and CSRNG port differential counts | Taken from commit messages; the fidelity documents were not read. |
| 5 | State of the PWM matrix files | Files exist; the design document states "Not implemented"; content not examined. |
| 6 | Content of the 17 gist files other than `README.md` against the local copies | Taken from `docs/PATENT_SEARCH.md`, Section 2.1 ("17 of 18 files are byte-identical"); the audit compared `README.md` only. |
| 7 | Whether any further disclosure exists (talks, messages, posts, the company blog, social media, investor material) | Not established. Checked for this document: the account `elcruzo` on GitHub (the API lists two public gists, one of 2023 and unrelated by title, and one issue in `lowRISC/opentitan`); three pages and two text files of the company site (Sections 12.6, 13.6). Not checked: every other page of the site, its blog posts, its history of deployments, and anything outside these two places. |
| 7a | The date on which the company site first served the sentences quoted in Section 12.6 | Not established. The repository commit is of 2026-09-28; deployment records were not read. |
| 8 | Legal status of every patent document named | Not obtained by the search or its audit. |
| 9 | Non-US patent literature | No non-US database was reached. |
| 10 | Literature on Concepts 7 and 9 | Not searched. |

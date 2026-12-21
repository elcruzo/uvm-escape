# Self-review 03: gaps in the OpenTitan replay engines and ports, examined in the light of the E11 replay study

Date: 2026-12-20. Revision 2 (2026-12-20), after `docs/AUDIT_E11.md`; not re-audited.
Revision 1: 2026-12-20, commit `0155ac6`. Author: E11 agent (Claude Code), on the owner's
instruction. Scope: the three gaps found when the E11 results (`docs/RESULTS_E11.md`) were
compared with the replay engines and product machines of the four OpenTitan targets. E11 is a
guided replay study, not an application of the product-machine method (`docs/RESULTS_E11.md`,
Section 1). This is a first pass, not a review of E01 to E10 or of their audits. Verdict
vocabulary: `AGENTS.md`, Section 3.4. Revision 1 was audited in `docs/AUDIT_E11.md` (items C31 to
C39); every change from revision 1 is listed with its old and new wording in Section 5, and a
cell changed by a correction carries its K number.

## 1. The replay ends the run by harness, not by the test's objections

| Item | Content |
|---|---|
| Fact (verified) | The PWM replay drives the last trace line, waits one clock, calls `env.scoreboard.check_phase(uvm_check_phase::get())` directly and calls `$finish` (`harness/replay/common/replay_tb.sv:291-306`). The end of the run phase that the real test produces (objection drop, drain time, `phase_ready_to_end`) is not executed. The PATTGEN, SPI Host and CSRNG engines call `check_phase` and `$finish` the same way (`harness/replay_pattgen/common/replay_tb.sv:335-342`, `harness/replay_spi_host/common/replay_tb.sv:617-623`, `harness/replay_csrng/common/replay_tb.sv:583-585`; read for this revision, as in `docs/AUDIT_E11.md`, Section 3.7). (K11) |
| Fact (verified, qualified; K11) | Every OpenTitan scoreboard of the four targets, both versions, defines `check_phase` (`grep -c check_phase` on each `*_scoreboard.sv` under `artifacts/`: 2 to 4 occurrences). Where that `check_phase` contains end-of-test checks, they therefore run in the replay. The CSRNG `check_phase` contains no check: its body is `super.check_phase` and a TODO (`harness/replay_csrng/README.md:104`), so no end-of-test accounting runs in the CSRNG replay. |
| Gap | The time at which accounting runs is chosen by the harness. A class "the test ends before the last item is compared" is invisible to the replay. In E11 the last comparison executes in the time step in which the simulation ends (`docs/RESULTS_E11.md`, Section 3.4). |
| Status | hypothesis for the OpenTitan targets. Deciding test: for each target, compute the interval between the last monitor write and the objection drop of the regression's last sequence in the dvsim bench; an interval of zero clocks with a pending item is a candidate. |
| Verdict | UNVERIFIED (no OpenTitan run made). |

## 2. `ACCEPT` covers "compared and matched" and "compared nothing"

| Item | Content |
|---|---|
| Fact (verified) | The PWM engine returns `ACCEPT` when no checker error was raised, regardless of `n_items` and `n_compared` (`harness/replay/common/replay_tb.sv`, `final` block, verdict assignment). L16 (`INVALID` when a monitor observed nothing) is implemented by the CSRNG engine only (`harness/replay_csrng/README.md`, Section 7). |
| Mitigation already present (verified) | The engine prints `n_items` and `n_compared`; E05 separates the classes `UNOBSERVED` and `COMPARED`; E09 states "accepted with no item compared" explicitly; P46 records that the earlgrey scoreboard can compare nothing. |
| Gap | A consumer that reads only the verdict counts a run with `n_items = 0` as an acceptance, against L16. |
| Proposed change | A PWM, PATTGEN and SPI Host verdict `INVALID` when `n_items = 0`, and a reported field `vacuous = (n_compared = 0)`. The replay engines are closed to edits (`AGENTS.md`, Section 7.1); the change needs the lead and a re-validation. |
| Verdict | OK as recorded in the results documents; OVERSTATED as a bare verdict label. |

## 3. A port that does not model object lifetime, pairing and accounting cannot exhibit these defects; the per-trace query can express them (`gen_pairing.py:40`) (K9)

| Item | Content |
|---|---|
| Fact (verified) | The product machines search for one trace on which `spec_viol ∧ ¬chk_err` (or the converse) holds (`AGENTS.md`, Section 1). Object lifetime, the pairing order of queued items, count accounting and message severity enter only if the port author writes them into the port. The query itself can express defects of these kinds: the E11 escape query is per trace (`harness/formal_simpleadder/gen_pairing.py:40`) and expresses severity, drop masking and missing accounting once the model contains pairing and counts. (K9) |
| Fact (verified) | The SPI Host port models the aliasing of `plain_item` (written at the falling edge of `csb`, filled afterwards) explicitly (`checker_models/spi_host/FIDELITY.md:204-232`). The modelling is by hand; nothing in the method requires it on a new target. |
| E11 evidence (verified; K10) | The E11 defects are: severity (Finding A), handle reuse masking dropped results (Finding B), no end-of-test accounting (`docs/RESULTS_E11.md`, Sections 3.2 to 3.4). Extra results accepted is not a separate defect: `sev_sb` rejects the extra frames of mutant 7 (13 errors), so their acceptance is a consequence of Finding A and of the missing end-of-test check. |
| E11 evidence, model fidelity (K4) | The pairing model of `harness/formal_simpleadder/gen_pairing.py` makes these defects expressible. Its stored fidelity check (`cross_validate.py`, 42 of 42 runs) compares the environment with a Python re-implementation of the model, not with the SMT text; 14 of the 42 runs are `info` rows, where both sides are "no error" by construction, and only 2 runs discriminate the two pairings. The evidence adopted is a randomized check against the SMT text: 1800 of 1800 runs agree (300 random inputs, N = 4, six variants), and 85 of 85 (input, verdict) pairs in which the pairings predict different verdicts agree (secondhand: `docs/AUDIT_E11.md`, Section 3.4, item 5, and Appendix B; the script is not versioned in this repository). Scope: value faults and dropped frames under Verilator's schedule; not extra frames, reordering, X or other schedules. |
| Port statement (hypothesis; K10) | A faithful port of the E11 scoreboard under `AGENTS.md` rule 3.2.1 reproduces Finding A (its `compare()` raises no error, so `chk_err` is constant 0) and the missing end-of-test accounting. Handle reuse requires object lifetime in the port. Status: hypothesis until a port is written; deciding test: write the port and run the per-trace query on it. |
| Gap | On a new target the method finds these classes only if the port author anticipates them. |
| Proposed change | (a) A port checklist: for every analysis write, is the object created per item; is every queue checked empty at the end; is every mismatch raised at `UVM_ERROR` or above. (b) Transaction-level queries in the product machines: frame count equals operation count; pairing order. (c) A static scan of the UVM source for `type_id::create` outside the loop that writes the handle, and for `uvm_info` in a mismatch branch. |
| Verdict | VERIFIED as a gap of port modelling, not of the query; no OpenTitan defect of this group is claimed. |

## 4. Open items

1. Not checked: E01 to E10 and their audits in the light of these gaps.
2. Not run: any OpenTitan replay for item 1.
3. None of the proposed changes is implemented in the closed directories.
4. Revision 2 has no independent check. The port statement of item 3 is a hypothesis until a
   port of the E11 scoreboard is written.

## 5. Corrections to revision 1

Revision 1 is commit `0155ac6`. Each row gives the correction of `docs/AUDIT_E11.md`, Section 4
(K number), or the reason for a change that has no K number ("standing": the audit's existence).
Old wording is quoted from revision 1.

| # | K | Location | Old wording (revision 1) | New wording (revision 2) |
|---|---|---|---|---|
| 1 | K9 | Title | "Self-review 03: gaps of the method exposed by E11" | "Self-review 03: gaps in the OpenTitan replay engines and ports, examined in the light of the E11 replay study" |
| 2 | standing | Header | "Date: 2026-12-20. Author: …" (no revision, no audit standing) | "Revision 2 (2026-12-20), after `docs/AUDIT_E11.md`; not re-audited."; E11 described as a guided replay study; pointer to this section. |
| 3 | K11 | Item 1, first fact | (no citation of the other engines) | Adds that the PATTGEN, SPI Host and CSRNG engines call `check_phase` and `$finish` the same way, with their line ranges. |
| 4 | K11 | Item 1, second fact | "Fact (verified) … The end-of-test accounting itself therefore runs in the replay." | "Fact (verified, qualified) … Where that `check_phase` contains end-of-test checks, they therefore run in the replay. The CSRNG `check_phase` contains no check: its body is `super.check_phase` and a TODO (`harness/replay_csrng/README.md:104`), so no end-of-test accounting runs in the CSRNG replay." |
| 5 | K9 | Item 3, heading | "The per-trace query does not express transaction-level defects" | "A port that does not model object lifetime, pairing and accounting cannot exhibit these defects; the per-trace query can express them (`gen_pairing.py:40`)" |
| 6 | K9 | Item 3, first fact | (no statement on the query's expressiveness) | Adds: "The query itself can express defects of these kinds: the E11 escape query is per trace (`gen_pairing.py:40`) …" |
| 7 | K10 | Item 3, "E11 evidence" | "Every E11 defect is in this group: severity (Finding A), handle reuse masking dropped results (Finding B), no end-of-test accounting, extra results accepted (…). A port written from values alone reproduces none of them." | "The E11 defects are: severity (Finding A), handle reuse masking dropped results (Finding B), no end-of-test accounting (…). Extra results accepted is not a separate defect: …". New row "Port statement (hypothesis)": a faithful port reproduces Finding A and the missing accounting by rule 3.2.1; handle reuse requires object lifetime in the port; status hypothesis until a port is written. |
| 8 | K4 | Item 3, "E11 evidence" | "The pairing model of `harness/formal_simpleadder/gen_pairing.py` makes them expressible and agrees with the real classes in 42 of 42 runs." | New row "E11 evidence, model fidelity": composition of the 42-run check (Python re-implementation, 14 `info` rows, 2 discriminating runs); the randomized check against the SMT text adopted as the evidence (1800 of 1800, 85 of 85 discriminating pairs; `docs/AUDIT_E11.md`, Appendix B), with its scope. |
| 9 | K9 | Item 3, verdict | "VERIFIED as a gap of the method's scope; no OpenTitan defect of this group is claimed." | "VERIFIED as a gap of port modelling, not of the query; no OpenTitan defect of this group is claimed." |
| 10 | standing | Section 4, item 4 | (none) | "Revision 2 has no independent check. The port statement of item 3 is a hypothesis until a port of the E11 scoreboard is written." |
| 11 | standing | Section 5 | (none) | This section. |

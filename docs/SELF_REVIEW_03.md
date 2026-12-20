# Self-review 03: gaps of the method exposed by E11

Date: 2026-12-20. Author: E11 agent (Claude Code), on the owner's instruction. Scope: the three
gaps found when the E11 results (`docs/RESULTS_E11.md`) were compared with the replay engines
and product machines of the four OpenTitan targets. This is a first pass, not a review of E01 to
E10 or of their audits. Verdict vocabulary: `AGENTS.md`, Section 3.4.

## 1. The replay ends the run by harness, not by the test's objections

| Item | Content |
|---|---|
| Fact (verified) | The PWM replay drives the last trace line, waits one clock, calls `env.scoreboard.check_phase(uvm_check_phase::get())` directly and calls `$finish` (`harness/replay/common/replay_tb.sv:291-306`). The end of the run phase that the real test produces (objection drop, drain time, `phase_ready_to_end`) is not executed. |
| Fact (verified) | Every OpenTitan scoreboard of the four targets, both versions, defines `check_phase` (`grep -c check_phase` on each `*_scoreboard.sv` under `artifacts/`: 2 to 4 occurrences). The end-of-test accounting itself therefore runs in the replay. |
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

## 3. The per-trace query does not express transaction-level defects

| Item | Content |
|---|---|
| Fact (verified) | The product machines search for one trace on which `spec_viol ∧ ¬chk_err` (or the converse) holds (`AGENTS.md`, Section 1). Object lifetime, the pairing order of queued items, count accounting and message severity enter only if the port author writes them into the port. |
| Fact (verified) | The SPI Host port models the aliasing of `plain_item` (written at the falling edge of `csb`, filled afterwards) explicitly (`checker_models/spi_host/FIDELITY.md:204-232`). The modelling is by hand; nothing in the method requires it on a new target. |
| E11 evidence (verified) | Every E11 defect is in this group: severity (Finding A), handle reuse masking dropped results (Finding B), no end-of-test accounting, extra results accepted (`docs/RESULTS_E11.md`, Sections 3.2 to 3.4). A port written from values alone reproduces none of them. The pairing model of `harness/formal_simpleadder/gen_pairing.py` makes them expressible and agrees with the real classes in 42 of 42 runs. |
| Gap | On a new target the method finds these classes only if the port author anticipates them. |
| Proposed change | (a) A port checklist: for every analysis write, is the object created per item; is every queue checked empty at the end; is every mismatch raised at `UVM_ERROR` or above. (b) Transaction-level queries in the product machines: frame count equals operation count; pairing order. (c) A static scan of the UVM source for `type_id::create` outside the loop that writes the handle, and for `uvm_info` in a mismatch branch. |
| Verdict | VERIFIED as a gap of the method's scope; no OpenTitan defect of this group is claimed. |

## 4. Open items

1. Not checked: E01 to E10 and their audits in the light of these gaps.
2. Not run: any OpenTitan replay for item 1.
3. None of the proposed changes is implemented in the closed directories.

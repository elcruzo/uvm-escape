# SPI Host: effort estimate and recommendation

Date: 2026-11-24. Unit: agent working days, as in `docs/TARGET_SURVEY.md` Section 6 (S up to 3,
M 4 to 7, L 8 or more). All figures are estimates. The oracle author must not read this file.

## 1. Estimate per builder

| Builder | Deliverables | Estimate | Milestone order |
|---|---|---|---|
| Oracle (documentation only) | `requirements.md`, `ambiguities.md`, `silent_defaults.md`, synthesizable oracle, Python model, independence log, for both documentation versions | M: 4 to 6 days | M1 parameters first; the requirement set is the same for M2 and M3 |
| Checker port | `tools/spi_host_trace.py` (shared), earlgrey port, master port, Python twins, `FIDELITY.md`, cross-check of SV against Python | L: 7 to 10 days (earlgrey 2, master 5 to 8) | earlgrey first; master after Questions Q3, Q4, Q6, Q9 are answered |
| Replay engine and RTL harness | replay build for both versions, hand-made traces for Q1 to Q6 and Q9 to Q12, validation of `INTERFACE_CHECKER.md` Section 6.3; TL-driven RTL wrapper, trace writer, answers to Q7, Q8, Q13 | L: 7 to 10 days (replay 4 to 6, RTL harness 3 to 4) | replay skeleton and Q-traces first; RTL harness second |

The total is 18 to 26 days, against 8 to 12 estimated by the survey for the port, its twin, the
replay adaptation and the oracle together. The increase has three sources: two versions that
differ in structure (three threads against five); the bench glue that Verilator does not
compile; and the cycle-exact alignment of the real-time checks.

## 2. Hardest parts

### 2.1 Oracle

1. Timing requirements are stated in half periods of `SCK` against a waveform whose ticks are
   defined by a footnote; the clock-rate section and the register description state the period
   in different forms. The oracle must enumerate the readings and keep the specification layer
   to what holds under all of them.
2. The documentation gives minimum bounds for lead, trail and idle and no maximum, and gives no
   latency from a register write to the bus. Every completeness requirement ("the transaction is
   performed", "CSB is raised") is a liveness statement that the interface makes checkable only
   on the `eot` line.
3. Received data: the sampling instant depends on `CPHA` and `FULLCYC`; the oracle must state
   the RXDATA requirement so that it holds for every admissible instant under the device
   assumption.
4. The stall bits and `STATUS.ACTIVE` are design outputs with informal definitions.
5. The half of `theory_of_operation.md` after "Design Details" describes the implementation. Use
   of it is logged; it is the main exposure risk (`docs/SELF_REVIEW_01.md`, M1).

### 2.2 Checker port

1. `check_csaat` (`mS`:388-468): three racing threads, a loop whose first clock wait returns in
   the time step in which it starts (Question Q3), a stall branch that re-runs an iteration, and
   a final sample a quarter period later. The window has no slack against the unmodified RTL for
   `CPHA` = 0, so an error of one line in the port produces rejections of correct traces.
2. `check_csn_lead` (`mS`:133-186): the unit mismatch of H-1a must be reproduced, not repaired
   (`AGENTS.md` Section 3.2 rule 1), including the stale `end_time` of a CSB pulse without a start
   edge.
3. The byte loop of `compare_tx_trans`: one `wait_sck_edge` per byte followed by a wait for
   eight queued samples (`mS`:315-329), with the monitor filling a queue that is replaced at each
   falling edge of CSB. The port needs a sample queue with a defined depth (`cfg_oob` B3) and the
   exact replacement rule.
4. Thread start on master (`mS`:82-96) and the single TL-processing thread; both are fixed by
   the preamble in v1 and must be flagged, not modelled.
5. `n_ignored` has no counterpart in the scoreboard; its definition in
   `INTERFACE_CHECKER.md` Section 2 must be fixed with the replay builder, who implements the
   same count from the monitor's items.
6. Formal cost: depth 100 (M2) to 170 (M3) with free pins. Not measured. The largest earlier
   depth with a design in the loop is 47 cycles in 255 s (`docs/AUDIT_E04.md` Section 4.6).

### 2.3 Replay engine and RTL harness

1. The tri-state glue of `tb.sv` is rejected or mis-resolved by Verilator 5.050 (probes A, A2).
   The engine drives the resolved `sio`; this is a stub in the path of every pin sample and needs
   its own validation (`INTERFACE_CHECKER.md` Section 6.3 item 1).
2. `clk_rst_if` must keep the clocking block (`INTERFACE_CHECKER.md` Section 6.1). Reusing the
   stub of the earlier engines shifts the trail window by one line without any error message.
3. The time unit must be 1 ns in the scope of `spi_host_env_pkg` (Question Q9).
4. The backdoor read of `STATUS` is replaced by a task fed from the trace; `spi_host_fsm_if` and
   the coverage class are stubbed; the remainder of `spi_agent_pkg` (drivers, sequences with
   inline constraints) has not been compiled with Verilator (risk K13, fallback stated).
5. RAL generation for two register layouts (`COMMAND.LEN` at bits 24:5 on master and 8:0 on
   earlgrey; `CONFIGOPTS` register against multi-register).
6. RTL harness: TL-UL with command integrity for the unmodified top, the earlgrey `prim` and
   `tlul` sources fetched without touching the working tree, and an sv2v translation of the full
   IP for the later formal machine. The formal machine with the RTL is not part of the first
   delivery.

## 3. Risks that could invalidate the slice

| # | Risk | Detected by | Consequence |
|---|---|---|---|
| 1 | Q3 or Q6 answered differently by the UVM build than by the probes | replay Q-traces | Section 1.4 of `INTERFACE_CHECKER.md` changes; the port is written after the answer |
| 2 | The unmodified RTL stalls transiently in the slice (Q8) | RTL harness | R4 is dropped; the stall branch of C9 becomes part of the regression sub-slice |
| 3 | BMC at depth 100 does not finish | first M2 run | M2 runs with `CLKDIV` = 0 only and with `LEN` = 1 as an intermediate step; classes are confirmed at `LEN` = 3 by replay and simulation instead of by search |
| 4 | K13 fails and the replica of `spi_agent_pkg` is needed | first replay build | 1 day; the monitor file stays verbatim |

## 4. Recommendation

**Proceed with the three builders now, on scenario v1, with two conditions.**

1. The replay builder delivers the answers to Q3, Q4, Q6 and Q9 before the master port is
   written. The earlgrey port, the trace tool and the oracle do not depend on them and start at
   once.
2. Milestone M1 (`LEN` = 0, one command) is a bring-up step only. No finding is recorded before
   it is reproduced at M2 parameters with the gaps of `SCENARIO.md` Section 3.2.

Reasons against reducing the slice further:

1. The slice is already the smallest transaction the regression produces. Dropping `N_CMD` = 2
   removes one queue entry from the port and loses the idle check, the only timing check
   expected to agree with the documentation and therefore the control of the whole chain.
2. Dropping the master version would defer the hardest part without reducing it, and the
   earlgrey result alone restates a sentence of the prior art (`HYPOTHESES.md` Section 3).
3. The constructs that were doubtful are decided: the real-time delays, forks, clocking block
   and event controls run under Verilator 5.050; the two that fail (pull-up strengths, tri-state
   resolution) have a tested replacement.

Reasons for caution, stated as facts: no part of the chain has been executed on the real
classes; the depth figures are estimates; and the expected master findings rest on H-1a, which
is one experiment (the 12-line trace of H-1) away from being confirmed or refuted. That
experiment is the first to run once the replay engine builds.

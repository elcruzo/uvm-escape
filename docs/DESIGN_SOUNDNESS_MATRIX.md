# Design: the requirement-by-requirement soundness matrix

Date: 2026-11-24. Author: agent (experiment E09). Status: design, with one implemented
instantiation (PATTGEN, `harness/formal_matrix/pg_matrix.sv`) whose results are in
`docs/RESULTS_E09.md`, and one prototype that is not validated (PWM, Section 12.2). Not audited. Evidence labels follow `AGENTS.md`, Section 3.1; a statement of
this document that is not a definition is labelled.

## Contents

1. Purpose
2. Why the earlier queries gave no guarantee
3. Objects and notation
4. Cells: the partition by the specification
5. (a) Opportunity to object
6. (b) Oracle layers, admissible readings, violations in scope
7. (c) Minimality and refinement
8. (d) Controls and the verdict of a cell
9. (e) What the matrix does not show
10. Summary metric
11. Recipe for a new target
12. Instantiations

## 1. Purpose

The matrix answers, for one checker (monitor plus scoreboard), one documentation oracle and one
bounded trace space, the question: **which violations of which documented requirement does the
checker reject, and which does it accept?** Each cell of the matrix is one of

| Verdict | Meaning | Evidence required |
|---|---|---|
| SOUND within bounds | No trace of the cell, in the bounded space, is accepted by the checker port. | Unreached escape cover in a completed run, plus the four controls of Section 8. |
| ESCAPE | A trace of the cell is accepted. | A witness replayed on the real, unmodified UVM classes (Section 8.5). |
| EMPTY | The bounded space contains no trace of the cell. | Unreached vacuity cover. The cell says nothing about the checker. |
| NOT DECIDED | Timeout, or the cell is outside the scope of the oracle or of the port. | The reason. |

The matrix is a specification-grounded measure of checker coverage. It is not a proof that the
checker is sound, and it is not a statement about the real classes beyond the audited fidelity of
the port (Section 9).

## 2. Why the earlier queries gave no guarantee

| # | Defect of the earlier query | Source | Rule of this design that removes it |
|---|---|---|---|
| 1 | The escape classes were cells of the checker's own state (the scoreboard's handling of the covering item; the monitor state on the violating line). A chain that excludes every cell ends unreached whatever the checker does. | `docs/AUDIT_E05.md`, Section 3.2, item 1; `docs/AUDIT_E06.md`, Sections 3.2 and 3.3 | Rule C1 (Section 4.1): no cell condition reads a checker signal. |
| 2 | Exclusions were assumptions on the witness (`X_*`), and the oracle is sticky, so each exclusion removed every trace that begins with an excluded pattern. An unreached stage covered a space in which an escape was exhibited. | `docs/AUDIT_E05.md`, Section 3.2, items 2 and 3 | Nothing is excluded. Every cell is decided separately; a cell that is reachable is reported as ESCAPE, not assumed away. A SOUND cell quantifies over every trace of the cell. |
| 3 | A residual cover restated the unreached covers of the same stage. | `docs/AUDIT_E06.md`, Section 3.3 | No residual cover exists. The unit of the result is the cell. |
| 4 | Cells that are empty by construction were counted. | `docs/AUDIT_E06.md`, Section 3.2, item 3 | Every cell carries a vacuity cover with the same antecedent; an unreached vacuity cover gives EMPTY (Section 8.1). |
| 5 | The universal form was open: with free pins a trace need not end within the depth. | `docs/RESULTS_E06.md`, Section 3.3.4, `c_few` | The space is bounded so that every trace ends within the depth, and this is checked by a cover that must be unreached (Section 8.3). |

## 3. Objects and notation

| Symbol | Object |
|---|---|
| trace | One line per core-clock cycle after reset release (`AGENTS.md`, Section 6): the design's observable pins and the sequence-side events the checker receives. |
| configuration `c` | The static register values of the trace. |
| oracle `O(c)` | The documentation oracle of the target, instantiated with configuration `c`. `spec_viol` is a violation under every admissible reading; `req_viol[R]` is the attribution of the first violation; `silent_id` records deviations from the default reading (no violation). |
| checker port `K` | The audited synthesizable port of the monitor and scoreboard, unmodified. `chk_err` is its sticky verdict. |
| sequence side | The register writes, reads and the end of the test, generated in the product machine as the bench's sequence generates them, with bounded free lags. |
| space `Σ` | The set of traces of the product machine under its assumptions: configuration bounds, schedule bounds, pin assumptions (Section 8.4). The pins are free. |
| depth `D` | The SymbiYosys depth; steps `0 .. D-1`; step `s` is trace line `s - 1`. |

A property of a trace is *specification-side* if it is a function of the pins, the configuration,
the sequence-side events and the outputs of oracle instances. It is *checker-side* if it reads
any signal of `K`.

## 4. Cells: the partition by the specification

### 4.1 Rules

| Rule | Statement |
|---|---|
| C1 | A cell is a specification-side predicate. It reads no checker signal: no monitor state, no item, no compare count. |
| C2 | The cells and their sub-cells are listed before the run, with the documentation sentence or parameter each rests on. A cell is never defined from a witness. |
| C3 | Cells may overlap. No statement is derived from the union or the complement of cells; each cell is decided by its own pair of covers. |
| C4 | A cell is never removed from the space by an assumption. |

### 4.2 Tier A: attribution cells

Cell `A<R>`: the first specification violation of the trace is attributed to requirement `R`
(`req_viol[R]` at the first violation). Where the oracle's attribution is a union over the
readings alive at the violation (PATTGEN: `spec_pattgen/requirements.md`, 9.1; PWM:
`spec/requirements.md`, Section 7), `A<R>` reads "`R` is among the requirements the last surviving
readings needed". After the first violation the pins are free.

Tier A is the direct implementation of "the first violation is of `R`". Its limits are stated in
Section 6.3: the attribution is not exclusive, and a tier A cell contains every trace that
violates `R` first and does anything afterwards. A tier A cell is SOUND only if the checker
rejects all of them.

### 4.3 Tier P: single-parameter cells

"Only `R` is violated, and nothing else, on the whole trace" cannot be read from a sticky oracle
that freezes at the first violation. It is defined with a second oracle instance.

Cell `P_<X>`, for a documented parameter or event `X`:

1. the trace violates the specification for the real configuration `c` (`O(c)` reports
   `spec_viol` before the end-of-test line, under its most permissive setting); and
2. the whole trace, up to and including the end-of-test line, is specification-clean for the
   *twin* `O(c')`, where `c'` differs from `c` in `X` alone.

A trace of `P_<X>` is a legal behaviour of a design that implements the documentation and
misreads exactly one documented parameter: every deviation of the trace from the documentation
is a consequence of the one changed parameter. The cell is indexed by `X`, and the matrix lists
`X` under the requirement whose text introduces it. The oracle's attribution of the first
violation of such a trace may name another requirement, because the attribution is a union over
permissive readings (verified example, `results/e09/witnesses/mx_e_full_trace55.txt`: a design
that halves `PREDIV`, with `INACTIVE_LEVEL_PCL` = 1 and `POLARITY` = 0, is attributed to REQ-13
alone, because the oracle reads the faster clock as admissible levels of the latency interval and
then finds the done event early). The tier P cell does not depend on the attribution. A
requirement with no parameter or event of its own has no tier P cell and is reported in tier A
only.

Three nested reading levels of the twin give three cells (sub-partition by reading, Section 7):

| Cell | Twin condition | Meaning |
|---|---|---|
| `P_<X>` | twin `spec_viol` = 0 | Legal for `c'` under some admissible reading (latency, lag, settling, completion window). |
| `PQ_<X>` | and both pins are at the inactive levels of `c'` on every line before the enable | No settling transient before the enable. |
| `PD_<X>` | and the twin's silent layer is clean on every line (`SETTLE` = 0) | The default reading of `c'`, line by line. The pins are determined by `c'` and the enable line. |

`PD ⊆ PQ ⊆ P`. A SOUND statement for `P_<X>` is the strongest; a SOUND statement for `PD_<X>`
says that the checker catches the design that follows the default timing exactly and misreads
`X`. The twin runs with the bounded latency reading (`LAT_OPEN` = 0), because under the
untracked reading the oracle does not judge the pins and the twin condition would hold for
arbitrary pins.

### 4.4 Sub-cells

A sub-cell conjoins a cell with a predicate on a documented parameter: the direction of the
change (`X' < X`, `X' > X`), the value of a one-bit field, the value of another documented field
(polarity, inactive levels). Sub-cells that restrict the configuration space as a whole (for
example "inactive levels 0") are separate runs with the restriction as an assumption on the
configuration; this is a restriction of the space `Σ`, stated in the bounds, not an exclusion of
traces by their behaviour.

## 5. (a) Opportunity to object

### 5.1 Definition

`opp(trace)` holds when both conditions hold.

| # | Condition | Reason |
|---|---|---|
| O1 | The trace has reached the point at which the bench performs no further check: either the end of the test with the end-of-test checks applied, or a specification-side horizon after which the checker has had every item it will form from the violation (5.3). | A reachable escape is then not "not yet checked". |
| O2 | The first violation lies on a line strictly before that point. | The checker's last action precedes nothing it could have used. |

`opp` is specification-side and sequence-side. It does not require that the checker compared
anything: a test that ends with no item compared and no error is the checker's failure and stays
in the cell. The compare count of every witness is reported (Section 8.5), and a cover `c_nocmp`
reports whether an escape without a compare exists in the space.

An escape is `esc = opp ∧ ¬chk_err`, with `chk_err` taken after the end-of-test checks.

### 5.2 Checkers with an end of test (PATTGEN)

Item-formation rules (`pattgen_monitor.sv:46-77`, `pattgen_scoreboard.sv:204-211, 253-260,
73-79`; `checker_models/pattgen/FIDELITY.md`): the monitor samples one bit per selected `pcl` edge
from reset release, publishes one item when the sequence has read the done interrupt, the
scoreboard compares it once, and `check_phase` reports a non-empty expectation queue. After
`check_phase` nothing is checked.

`opp` for PATTGEN: the end-of-test event has occurred (the sequence has read the done interrupt,
cleared it, disabled the channel and ended the test; `check_phase` has run) and the first
violation precedes the end-of-test line. The test can only end through a done read, so the
compare, if any, and `check_phase` are both applied on every trace with `opp`.

Scope note. The scenario is one pattern on one channel. A violation after the item is published
is, in this scenario, never examined by the scoreboard; that is a property of the bench (no
check follows), and such a witness is an escape of the single-pattern test. Whether a second
pattern on the channel would reject it is outside the matrix (Section 9, item 3;
`docs/RESULTS_E06.md`, Section 3.4.2).

### 5.3 Checkers without an end-of-test decision (PWM)

The PWM monitor forms one item per pulse cycle and the scoreboard compares items as they arrive.
There is no final check. `opp` is defined by a specification-side horizon:

1. `opp` holds `H` complete pulse cycles after the violating line, where a pulse cycle is
   `2^(DC_RESN+1) (CLK_DIV+1)` core cycles (`spec/requirements.md`, REQ-01, REQ-03), counted by
   a counter in the product machine that reads the configuration only.
2. `H` is derived from the item-formation rules and the scoreboard's ignore windows, not guessed:
   `H = W + 3`, where `W` is the largest number of consecutive items the scoreboard may leave
   uncompared in the bounded configuration space (master, plain mode: `W` = 4, the window armed
   by the `PWM_EN` write, `pwm_scoreboard.sv:171, 375`), one cycle for the interval before the
   first activation, which the monitor swallows (`pwm_monitor.sv:165-168`), one for the item in
   progress at the violation and one for the item that follows the window.
3. Because a horizon does not close the future, a reachable escape cover at horizon `H` is an
   escape only for a violation that does not persist. For tier P cells the violation persists
   (every later pulse cycle is legal for `c'` and, for a parameter that changes the pulse,
   illegal for `c`), so "accepted for `H` pulse cycles" is evidence that the checker does not
   compare the affected field. The verdict of such a cell is ESCAPE only after the witness has
   been extended in replay to a multiple of `H` and is still accepted; otherwise it is NOT
   DECIDED.
4. Bound adequacy for a SOUND cell requires the bookkeeping cover "the horizon was reached with
   fewer than one compared item after the violation" to be reported; where it is reachable the
   SOUND statement is restricted to the sub-space in which it is unreachable (the lesson of
   `docs/AUDIT_E04.md`, Section 4.4). This cover reads a checker signal; it is a control, not a
   cell condition.

Status of 5.3: prototyped (Section 12.2), not validated. The prototype showed two defects of this
definition as first written, which are corrected here as requirements on a new implementation:
(i) the covers must read registered verdicts one step after the horizon step, so that every
verdict covers the same lines; (ii) the horizon must be counted from the later of the violating
line and the core-domain enable (the monitor's first activation), not from the scoreboard-side
write, which leads it and may precede the counter start: with the scoreboard-side base an
accepted trace with no compared item exists at `H` = 7 (`c_cmp0` reached, `docs/RESULTS_E09.md`,
Section 3.6).

## 6. (b) Oracle layers, admissible readings, violations in scope

### 6.1 Layers

| Layer | Use in the matrix |
|---|---|
| Specification layer (`spec_viol`, `req_viol`) | Defines the violation in condition 1 of every cell. Run at its most permissive setting (PATTGEN: `LAT_OPEN` = 1 and the default tolerances `PDA_LAG`, `END_MAX`, `DONE_EARLY`). A trace is in a cell only if it is illegal under every admitted reading. |
| Silent layer (`silent_viol`, `silent_id`) | Never a violation (`AGENTS.md`, L5). Used on the twin only, to define the default-reading sub-cell `PD`, and on the real oracle for the nominal-prefix sub-cell `AN`. |

A requirement that the oracle enforces only in the silent layer, or not at all, has no cell. It
is listed in the matrix as NOT DECIDED (outside the scope of the oracle).

### 6.2 Violations in scope

1. Tier A: every trace of the space whose first violation is attributed to `R`, whatever follows.
   This includes the smallest violations (one line, one pin) because nothing bounds the violation
   from below.
2. Tier P: every trace that is legal for the twin and illegal for the real configuration. The
   smallest in-scope violations are those of the nearest parameter values in the bounded space and
   those in which the changed parameter is visible on one line only (for example a data word that
   differs in one transmitted bit). A parameter change that is not visible (a data bit above the
   programmed length) yields a trace that is legal for `c` and is not in the cell.
3. A guarantee is stated for the permissive reading of the real configuration. A trace that is
   illegal only under the default reading (silent layer) is not in any cell.

### 6.3 Attribution is not establishment

The bits of `req_viol` name the requirements the last surviving readings needed. Tier A therefore
answers "first violation attributed to `R`", and two requirements that the oracle always
attributes together have identical tier A cells. The tier P cell is the cell that isolates a
requirement.

## 7. (c) Minimality and refinement

1. Every ESCAPE cell is reported with the configuration of its witness, the lines of its events
   and the trace file.
2. A reachable cell is refined along the chain `P → PQ → PD` (by reading), by the sub-cells on the
   changed parameter (4.4), and by configuration sub-spaces fixed in advance (PATTGEN: inactive
   levels 0, the only values the regression's scoreboard-enabled tests use,
   `pattgen_channel_cfg.sv:22-25`).
3. The refinement stops at the largest listed sub-cell that is SOUND, or at the smallest listed
   sub-cell if none is. The matrix shows the whole chain, so a SOUND sub-cell is always shown next
   to the ESCAPE of its parent.
4. Refinement predicates obey rule C1. Refining by a property of the witness's handling in the
   checker would reintroduce defect 1 of Section 2.
5. A SOUND sub-cell does not make its parent sound, and the union of SOUND sub-cells is not a
   statement about the requirement.

## 8. (d) Controls and the verdict of a cell

For a cell `C` the product machine contains `e_C: cover(esc ∧ C)` and `v_C: cover(opp ∧ C)`.

### 8.1 Vacuity

`v_C` is the escape cover without the conjunct "the checker does not reject". SOUND requires
`v_C` reached in the same run. `v_C` unreached gives EMPTY. For a SOUND cell the vacuity witness
is replayed and must be REJECTED by the real classes; this ties the statement to the classes at
one point of the cell.

### 8.2 Planted defect

A COPY of the checker port with one check removed is run at the same depth and bounds. SOUND for
`C` requires that at least one planted defect makes `e_C` reachable. The check whose removal
opens the cell is the check the soundness rests on, and it is recorded in the matrix. The files
under `checker_models/` are not modified.

### 8.3 Bound adequacy

1. The space is bounded so that every trace ends: the event that the end of the test waits for
   is assumed to occur by a stated line (PATTGEN: `intr_done` first rises on a line `<= DMAX`).
   This is a bound of the space and appears in every statement.
2. The longest path from that event to the checker's last decision is derived from the sequence
   model: PATTGEN end-of-test line `<= DMAX + done_lag_max + dis_gap_max + cd0_max + eot_max`;
   the covers are evaluated one step later; step `s` is line `s - 1`. Hence
   `D >= DMAX + (lag sum) + 3`.
3. `DMAX` covers the longest legal completion of the bounded configuration space under the
   twin's reading: `en_at_max + L_max + T_max - 1`, with `T_max = 2 (PREDIV_max+1)(LEN_max+1)
   (REPS_max+1)`, plus two lines.
4. The derivation is checked mechanically: `c_long: cover(step = D-1 ∧ test not ended)` must be
   unreached, and `c_clean_max` (a clean, compared, accepted trace at the largest configuration
   and the latest enable) must be reached.

### 8.4 Standing rules

| Rule | Implementation |
|---|---|
| No undriven or implicitly declared wire | The runner marks the run VOID (`run_mx.py`; `AGENTS.md`, L2). |
| Bookkeeping gated on reset release | Every register of the product machine is assigned while `rst_n` = 0; covers are under `if (rst_n)`. |
| `cfg_oob`, `scn_oob` | Assumed low for the port and for both oracles; reported as limits. |
| Race flags | Traces in which a pin changes on a line on which the monitor samples are removed by assumption (`NORACE`, default); reported as a limit. The assumption reads the pins and the configured polarity only. |
| Unreached only after completion | A cover counts as unreached only in a run that ended with status DONE. |
| One file revision | Every run of a matrix uses one revision of the product machine; its SHA-256 is recorded with the results. |

### 8.5 Witness of an ESCAPE cell

An ESCAPE verdict requires, for the witness cut at its end-of-test line:

1. the Python checker port accepts;
2. the Python oracle model reports a violation before the end-of-test line; for a tier P cell the
   Python model also finds the twin clean;
3. the unmodified RTL in the witness's configuration is specification-clean (baseline);
4. the real, unmodified classes ACCEPT, with the sequence order check passed;
5. the trace is not race-dependent.

The compare count of the replay is reported.

### 8.6 Verdict rule

| `e_C` | `v_C` | Controls | Verdict |
|---|---|---|---|
| reached | reached | witness confirmed (8.5) | ESCAPE |
| reached | reached | witness not confirmed | NOT DECIDED (candidate) |
| unreached, run DONE | reached | 8.1 to 8.4 all pass | SOUND within bounds |
| unreached, run DONE | reached | a control fails or is missing | NOT DECIDED |
| unreached | unreached | n/a | EMPTY |
| run TIMEOUT or VOID | n/a | n/a | NOT DECIDED |

## 9. (e) What the matrix does not show

1. Simultaneous violations. A tier P cell holds single-parameter traces; a trace that is legal
   for no single-parameter twin (two parameters misread, or a deviation no parameter describes)
   is in tier A cells only, where the pins after the first violation are free. A SOUND tier P
   cell says nothing about a design that misreads `X` and also deviates elsewhere.
2. Requirements outside the specification layer: requirements the oracle enforces only on the
   silent layer or lists as excluded.
3. Anything outside the port's audited scenario: PATTGEN one pattern, channel 0, configuration
   before line 0, one enable; no second pattern, no error injection, no reset inside the trace.
4. The real classes. A SOUND cell is a property of the port composed with the oracle. Transfer
   to the real classes rests on the port's audited fidelity (PATTGEN:
   `checker_models/pattgen/AUDIT_01.md`, 540 of 540 traces) and on the replayed vacuity witness.
   Nothing is reproduced in the dvsim bench.
5. Unbounded statements. Every SOUND cell holds for the stated configuration bounds, schedule
   bounds and `DMAX`. No induction is performed.
6. Race-dependent traces and configurations with `cfg_oob` or `scn_oob`.
7. Independence from the design. The oracle is independent of the checker, not of the design
   (`AGENTS.md`, Section 3.3). An oracle limit moves traces out of every cell: a behaviour the
   oracle does not judge (PATTGEN: a pin at a wrong constant level before the enable,
   `docs/AUDIT_E06.md`, Section 6.3) is a violation the matrix cannot see.
8. Completeness of the parameter list. The tier P cells are the documented parameters and events
   of the oracle's port list. A deviation that no listed parameter describes has no tier P cell.

## 10. Summary metric

For one target, version and space:

`soundness coverage at level L = (number of in-scope requirements with a SOUND cell at level L)
/ (number of in-scope requirements)`,

reported for `L` in {A, P, PQ, PD} and never as a single number. A requirement is in scope when
the oracle enforces it in the specification layer and its cell is not EMPTY. A requirement whose
only SOUND cells are sub-cells is counted separately as "partly sound", with the sub-cells named.
The metric is a property of the triple (port, oracle, space) and is not comparable across
spaces.

## 11. Recipe for a new target

1. List the requirements the oracle enforces in the specification layer and the bit of
   `req_viol` of each. List the documented parameters and events on the oracle's port list and the
   requirement that introduces each.
2. Write the sequence side of the product machine from the bench's sequence, with bounded free
   lags; copy it from the audited soundness machine of the target where one exists.
3. Instantiate the oracle twice: real configuration at the most permissive setting; twin with
   one parameter replaced, selected by a free constant `msel`, at the bounded-latency setting and
   with the silent layer defined from line 0.
4. Define `opp` from the item-formation rules (Section 5.2 or 5.3). Latch the oracle verdicts and
   `chk_err` at that point.
5. Generate, from one table, `e_C` and `v_C` for every cell and sub-cell (rule C1: the table
   contains no checker signal).
6. Bound the space, derive `D` (Section 8.3), add `c_long`, `c_clean_max`, `c_nocmp`.
7. Run. For every reached `e_C`: validate the witness (8.5). For every unreached `e_C` with
   reached `v_C`: replay the vacuity witness, run the planted-defect copies, read `c_long`.
8. Report the matrix with the bounds in every row, the metric of Section 10, and the limits of
   Section 9.

## 12. Instantiations

### 12.1 PATTGEN (implemented)

| Item | Value |
|---|---|
| Product machine | `harness/formal_matrix/pg_matrix.sv`, generated by `gen_pg_matrix.py` from `pg_matrix.sv.in` |
| Runner, validator, controls | `harness/formal_matrix/run_mx.py`, `validate_mx.py`, `make_controls.py`; driver `experiments/e09_matrix.py` |
| Tier A cells | `A01` .. `A15`; sub-cells `AN` (nominal prefix), `AQ` (quiet before the enable) |
| Tier P parameters | `PREDIV` (REQ-01), `POL` (REQ-02), `DATA` (REQ-03, REQ-04), `LEN` (REQ-05), `REPS` (REQ-06), `IPCL`, `IPDA` (REQ-07, REQ-08), `EARLY` (REQ-10: the pattern starts 1 or 2 lines before the enable), `NODIS` (REQ-12: the disable is ignored), `DONE` (REQ-13: `intr_done` masked in the twin) |
| No tier P cell | REQ-09 (constancy), REQ-11 (start from the beginning): no parameter of their own |
| Outside the specification layer | REQ-14 (no deadline stated), REQ-15 (`CHECK_STICKY` = 0), REQ-16 to REQ-19 (excluded, X-01, X-02, X-05, X-07) |
| Planted defects | `nocmp` (per-bit comparison), `noeot` (`check_phase` report of the expectation queue), `both` |

### 12.2 PWM (prototype, not validated)

| Item | Value |
|---|---|
| Product machine | `harness/formal_matrix/pwm_matrix.sv` (generated by `gen_pwm_matrix.py`), `run_pwm.py`, `validate_pwm_mx.py`, driver `experiments/e09_pwm.py` |
| Opportunity | Section 5.3, `H = 7` pulse cycles for master in plain mode |
| Tier P parameters, implemented | `DC_RESN` (REQ-03, REQ-09), `PHASE_DELAY` (REQ-06), `A` (REQ-07, REQ-08, REQ-10), `INVERT` (REQ-13) |
| Tier P parameters, not implemented | `CLK_DIV` (REQ-01; the bounded space has `CLK_DIV` = 0), `EN` (REQ-12: enable one or two cycles early) |
| Known obstacles | (1) The twin for `PHASE_DELAY` is the existing `X_PHASE` construction of `harness/formal/conf_top2.sv` with the roles reversed. (2) The scoreboard's lead over each register write (skew 3 to 4 core cycles) must stay a free schedule parameter. (3) The bookkeeping of `conf_top2.sv` (covering item, `items_since`) reads checker signals and must not enter a cell. |
| Status | One stage run twice; witness validation disagrees with the machine on 7 of 21 witnesses; every cell NOT DECIDED (`docs/RESULTS_E09.md`, Section 3.6). |

# PATTGEN: readings of underspecified documentation

## 1. Method

1.1 Every point the documentation does not determine, or on which two documents of one version
disagree, is listed with its admissible readings and the oracle's treatment. A reading is
admissible unless a sentence or figure of the same version contradicts it. Abbreviations and
notation are those of `requirements.md` section 1.

1.2 Treatment classes.
* **Forced**: one admissible reading; enforced in the specification layer.
* **Envelope**: several admissible readings that differ in the value of a pin in a phase; the pin
  may take any value of the set in the specification layer, REQ-09 keeps it constant within the
  phase, and a silent default (S-xx) selects one value.
* **Hypothesis**: several admissible readings that differ for the whole trace; each is tracked in
  parallel and the trace is a violation only if it contradicts all of them. A silent default
  selects one hypothesis.
* **Window**: a bounded group of cycles in which the pins are don't-care in the specification
  layer; a silent default fills the window.
* **Excluded**: outside the modelled scenario (`requirements.md` section 7).

1.3 Summary.

| Id | Topic | Class | Admissible set | Default | Parameter |
|----|-------|-------|----------------|---------|-----------|
| A-01 | start latency | Hypothesis | `L` in `LAT_MIN..LAT_MAX` (0..3) | S-01: `L = 1` | `LAT_MIN`, `LAT_MAX`, `LAT_DEF` |
| A-02 | first half period | Forced | `N` cycles at `polarity` | n/a | none |
| A-03 | disabled `pcl` level | Envelope | `{inact_pcl, polarity}` | S-02: `inact_pcl` | none |
| A-04 | earlgrey inactive `pda` level | Envelope | `{inact_pda, 0}` | S-03: `inact_pda` | `DOC_VERSION` |
| A-05 | earlgrey `pcl` level after completion | Envelope | `{inact_pcl, polarity}` | S-04: `inact_pcl` | `DOC_VERSION` |
| A-06 | completion instant | Forced | `k = T` | n/a | none |
| A-07 | `pda` change relative to the `pcl` edge | Forced | same cycle | n/a | none |
| A-08 | disable latency | Window | `F .. F+DIS_MAX-1` | S-05: 1 cycle | `DIS_MAX`, `DIS_DEF` |
| A-09 | pins directly after reset | Window | lines `0 .. SETTLE-1` | S-08: inactive levels from line 0 | `SETTLE` |
| A-10 | `intr_done` timing | Window | from `S+T-DONE_EARLY`, deadline `E+LAT_MAX+T+DONE_MAX` | S-06: first END cycle | `DONE_EARLY`, `DONE_MAX` |
| A-11 | earlgrey bit order inside a register | Forced | LSB first | n/a | none |
| A-12 | `intr_done` persistence | Undefined | any | S-07: stays set | none |
| A-13 | independence of the inactive phases | Envelope | per-phase choice | S-02..S-04 | none |
| A-14 | `intr_done` after a disable close to completion | Window | REQ-13 uses the disable window | n/a | `DIS_MAX` |
| A-15 | meaning of "repeated up to 1024 times" | Forced | sent `reps+1` times | n/a | none |
| A-16 | documentation errata and notation | n/a | n/a | n/a | none |
| A-17 | `req_viol` attribution | oracle design | `requirements.md` section 9 | n/a | none |
| A-18 | `prediv` wider than the model | Excluded (X-06) | no verdict | n/a | `PREDIV_W` |
| A-19 | reference event for `enable` | Forced by INTERFACE.md | core-domain `CTRL.ENABLE_CH0` | n/a | none |

## 2. Entries

### A-01 Start latency

2.1.1 Text. ToO: *"Once the FSM is enabled, it transitions to the `ACTIVE` state."* No sentence
gives a number of clock cycles.

2.1.2 Figures. The PG polarity figure draws `DATA[0]` and the first (inactive-polarity) half
period in the column in which `CTRL.ENABLE_CH0` rises: `L = 0` at the figure's resolution of one
half period per column. The PG inactive-level figure draws the first bit one column after
`CTRL.ENABLE` rises, with `pcl` toggling every column: `L = 1` if a column is one clock cycle.

2.1.3 Structure. A state register that leaves `IDLE` in the cycle after `enable` is sampled gives
`L = 1`. RM-M *"they are driven straight from flops"* admits an output register after the state
register: `L = 2`.

2.1.4 Readings: `L = 0` (polarity figure), `L = 1` (inactive-level figure, state register),
`L = 2` (state register and output register). No sentence excludes a further register stage.

2.1.5 Treatment. Hypotheses `L = LAT_MIN .. LAT_MAX`, default `0 .. 3`: the three derived values
and one further cycle of margin. A latency above `LAT_MAX` is reported as REQ-10; this bound is
class I and is the first parameter to widen if a finding rests on REQ-10 alone. S-01 reports
`L != LAT_DEF = 1`.

### A-02 First half period

2.2.1 ToO: the clock-divide counter and the internal clock reset to 0 in `IDLE`; the counter
*"increments every cycle"* in `ACTIVE` and the internal clock toggles on the match. PG: `pcl`
*"should start low"* (polarity 0) and *"starts high"* (polarity 1). Both PG figures show a full
first half period at the start level.

2.2.2 One reading: the first `N` active cycles have `pcl = polarity`; the first bit slot is `2N`
cycles like every other. When the disabled level equals `polarity` and `inact_pda = data[0]`, the
start instant is not observable and several latency hypotheses stay alive until the first edge.

### A-03 Disabled `pcl` level (both versions)

2.3.1 Reading REG. HJ `CTRL.INACTIVE_LEVEL_PCL_CH0`: *"If 0, `pcl` is low when pattgen is not
actively sending data bits (i.e., when pattgen is disabled or all data bits have been sent)."*

2.3.2 Reading FSM. ToO: the internal clock resets to 0 in `IDLE` and *"`pcl` is directly driven by
`pcl_int`, unless the `polarity` input is high, in which case `pcl` is inverted"*, which gives
`pcl = polarity` while disabled. The PG polarity figure draws `pcl1_tx` high before the enable,
with `CTRL.POLARITY_CH1` high and no inactive-level field shown; PG: *"inverts the `pcl` clock so
that it starts high"*.

2.3.3 The two readings differ when `polarity != inact_pcl`. Neither is contradicted in either
version: ToO-M states the inactive level for the `END` state only. Treatment: envelope
`{inact_pcl, polarity}` for `t < S` and after the disable window; S-02 selects `inact_pcl`.

### A-04 Inactive `pda` level in earlgrey_1.0.0

2.4.1 Reading REG. HJ `CTRL.INACTIVE_LEVEL_PDA_CH0` and the PG inactive-level section and figure
(present in earlgrey_1.0.0): `pda = inact_pda` when disabled and after completion.

2.4.2 Reading FSM. ToO-E: *"All counters halt, the `pda` data lines reset to zero"*; the ToO-E
input list has no inactive-level input. "Reset to zero" names zero as the reset (idle) value, so
the reading extends to the disabled state.

2.4.3 Treatment in earlgrey_1.0.0: envelope `{inact_pda, 0}` in IDLE, END and after disable; S-03
selects `inact_pda`. In master the ToO, HJ, PG and RM agree: `pda = inact_pda`, class F.

### A-05 `pcl` level after completion in earlgrey_1.0.0

2.5.1 ToO-E says *"All counters halt"* and does not mention `pcl`. With the internal clock halted
after its last falling edge, the general sentence of REQ-02 gives `pcl = polarity`. HJ and the PG
figure give `pcl = inact_pcl`.

2.5.2 Treatment in earlgrey_1.0.0: envelope `{inact_pcl, polarity}`; S-04 selects `inact_pcl`.
In master ToO-M states *"the `pcl` clock line similarly assumes `inactive_level_pcl`"*: class F.

### A-06 Completion instant

2.6.1 ToO: the repetition counter returns to zero upon reaching `reps`, and *"When this reset
occurs, the FSM transitions to the `END` state."* The repetition counter advances when the bit
counter returns to zero, which happens on a falling edge of the internal clock. The PG
inactive-level figure shows the last bit with a full low and high half period and both pins at
the inactive level in the next column, where `pcl` would otherwise have fallen.

2.6.2 One reading: END begins at `k = T`; the last bit slot is complete. Class R. A design that
holds the pins for a further cycle is reported as REQ-07.

### A-07 `pda` change relative to the `pcl` edge

2.7.1 HJ: `pda` *"changes on falling edge of pcl"*. Both PG figures draw the change in the column
of the edge. A reading in which `pda` lags the edge by a clock cycle has no support in text or
figure. One reading: same cycle. Class R; no parameter.

### A-08 Disable latency

2.8.1 ToO: *"Disabling the FSM is equivalent to an FSM reset"*. No latency is stated and no
figure shows the pins at a disable in mid-pattern (the PG inactive-level figure shows a disable
after completion only).

2.8.2 Readings: the pins leave the pattern in cycle `F`, `F+1` or `F+2`, by the argument of
2.1.3; within those cycles the pattern either continues or the pins already show the disabled
level.

2.8.3 Treatment: cycles `F .. F+DIS_MAX-1` are don't-care (default `DIS_MAX = 3`). From
`F + DIS_MAX` the disabled levels of REQ-08 apply and are constant. S-05 selects: the pattern (or
END level) continues in cycle `F`, disabled levels from `F+1`.

### A-09 Pins directly after reset

2.9.1 INTERFACE.md states that the configuration is constant after reset and is written while the
channel is disabled; it does not state how many cycles before line 0 the write occurred. The PG
inactive-level figure shows one column between a write of the inactive-level fields and the pins;
RM-M: the local copy of the parameters is *"updated on the posedge of every clock cycle that the
channel is not enabled"*.

2.9.2 Treatment: while a hypothesis is in IDLE, lines `0 .. SETTLE-1` are don't-care (default
`SETTLE = 2`). ACTIVE cycles inside that range are checked. S-08 selects the inactive levels from
line 0.

### A-10 `intr_done` timing

2.10.1 ToO: on the transition to `END` *"an interrupt event is sent out to signal completion"*.
RM-M: *"When a pattern completes, the associated interrupt line (`done_ch0` or `done_ch1`) goes
high."* No latency
between the pins and the interrupt state bit is given, and the harness reports the state bit, not
the event.

2.10.2 Earliest. The event belongs to the transition, which is decided in the last ACTIVE cycle;
a state bit set from it is visible from the first END cycle. A design whose pins are registered
one stage after its state shows the state bit one cycle before the pins reach END.
`DONE_EARLY = 1` admits `intr_done` from cycle `S + T - 1`; earlier is REQ-13.

2.10.3 Latest. "When a pattern completes" forces the event (REQ-14) and gives no bound. The
deadline `DONE_MAX = 8` cycles after the first END cycle of the latest hypothesis is class I.
`DONE_MAX = 0` removes it. The deadline is cancelled if `enable` falls before it.

2.10.4 `intr_done` never kills a latency hypothesis and is never used as a time reference
(INTERFACE.md 1.4). REQ-13 consults only hypotheses that the pins have not contradicted.

2.10.5 S-06 selects: `intr_done(t) = 1` exactly from the first END cycle of the default reading.

### A-11 Bit order inside a register in earlgrey_1.0.0

2.11.1 RM-M states *"each register is sent LSB-first"*. earlgrey_1.0.0 has no such sentence; it
has the PG sentence on the order of the two registers, the ToO sentence that the bit counter
*"selects the bit value from the appropriate sequence position"* with a counter that starts at 0,
and both PG figures labelled `DATA[0]`, `DATA[1]`, `DATA[2]` and `[0]`, `[1]`, `[2]`, `[3]` in
transmission order. One reading: bit `b` of the 64-bit value. Class R in earlgrey_1.0.0.

### A-12 `intr_done` persistence

2.12.1 RG: `INTR_STATE.done_ch0` is `rw1c`; it stays set until software writes 1. INTERFACE.md
does not state whether the scenario clears it. Treatment: no specification check; S-07 reports a
fall of `intr_done` after it was seen high.

### A-13 Independence of the inactive phases

2.13.1 Where A-03..A-05 admit two levels, a design may follow one reading before the enable and
the other after completion (master itself states `inact_pcl` for END and draws `polarity` before
the enable). Treatment: the envelope is applied per phase; REQ-09 requires a constant level within
IDLE, within END, and after the disable window, not across them.

### A-14 `intr_done` after a disable close to completion

2.14.1 Under a late-disable reading (A-08) the pattern can complete inside the disable window.
Treatment: for REQ-13 only, the reference pattern keeps running for `DIS_MAX` cycles after `F`;
`intr_done` is admitted if any live hypothesis reaches `k >= T - DONE_EARLY` within that window.
Outside that case `intr_done` after a disable in mid-pattern is REQ-13.

### A-15 Meaning of "repeated up to 1024 times"

2.15.1 RM-E: *"Each pattern can be repeated up to 1024 times."* HJ feature `PATTGEN.CONFIG.REPEAT`:
*"Each channel can be configured to repeat the pattern up to 1024 times."* A reading "sent once and
repeated `reps+1` further times" contradicts HJ *"Number of pattern repetitions ..., minus 1"*
with range 0..1023, PG *"to send a pattern 30 times, a value of 29"* and RM-M *"a repeat count of
0 means that the pattern should be sent once"*. One reading: sent `reps + 1` times.

### A-16 Documentation errata and notation

| # | Location | Text | Resolution |
|---|----------|------|------------|
| 1 | RM-M Pre-divider | *"if the pre-divider has value `N` then `pcl` will have a period of `2*N` cycles"* | `N` is the count, field value + 1; the same paragraph, its figure and the formula give period `2 (CLK_RATIO + 1)`. |
| 2 | RM-M Pre-divider | *"with a maximum value of `1 << 32`"* | The field is 32 bits; the maximum count is `2^32`, the maximum field value `2^32 - 1`. |
| 3 | RM-M Pre-divider figure | rows start high at the left edge | The figure has no enable; it fixes period and duty only. Reproduced exactly with `polarity = 1`, and inverted with `polarity = 0`. |
| 4 | RM-M / ToO | module named `pattgen_chan` in RM-M and `pattgen_fsm` in ToO | Naming only. |
| 5 | PG polarity figure | `pda` drawn `x` before the enable | The figure leaves the disabled `pda` level open; REQ-08 takes it from HJ. |
| 6 | ToO-E | *"overflows matching the value"* | Read with the formula: the counter counts `0 .. CLK_RATIO`. |
| 7 | HJ `PREDIV_CH0` | *"fpr"* | Typographical. |

### A-17 `req_viol` attribution

2.17.1 A violation is detected when no reading is left. The bits name the requirements used by
the readings that died last (`requirements.md` section 9). A trace whose start is not observable
at first (A-02) and that later deviates is attributed to the requirement of the deviating cycle,
without REQ-10.

### A-18 `prediv` wider than the model

2.18.1 The half-period counter of the oracle has `PREDIV_W` bits (default 8) to bound the state.
For `prediv >= 2^PREDIV_W` both layers are silent and `exp_valid = 0`. `PREDIV_W = 32` covers the
full field.

### A-19 Reference event for `enable`

2.19.1 The documentation describes `CTRL.ENABLE_CH0` as a register field. INTERFACE.md defines the
port as that field *"as seen in the core clock domain"*. All latencies in this specification are
counted from the first cycle in which that port is high. Bus latency is outside the oracle.

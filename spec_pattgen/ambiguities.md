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

1.3 Summary (revision 2, after `AUDIT_01.md`). "Spec layer" is what `spec_viol` enforces.

| Id | Topic | Class | Spec layer | Silent default | Parameter |
|----|-------|-------|------------|----------------|-----------|
| A-01 | start latency | Hypothesis, open-ended (class I bound) | `L >= LAT_MIN`; tracked up to `DEPTH`, untracked beyond | S-01: `L = 1`; S-09: `L <= max(LAT_MAX, N)` | `LAT_MIN`, `LAT_MAX`, `LAT_DEF`, `LAT_OPEN` |
| A-02 | first half period | Forced | `N` cycles at `polarity` | n/a | none |
| A-03 | disabled `pcl` level | Envelope | `{inact_pcl, polarity}` | S-02: `inact_pcl` | none |
| A-04 | earlgrey inactive `pda` level | Envelope | `{inact_pda, 0}` | S-03: `inact_pda` | `DOC_VERSION` |
| A-05 | earlgrey `pcl` level after completion | Envelope | `{inact_pcl, polarity}` | S-04: `inact_pcl` | `DOC_VERSION` |
| A-06 | completion instant | Window (class I) | `k = T .. T+END_MAX-1` don't-care | S-10: `k = T` | `END_MAX` |
| A-07 | `pda` change relative to the `pcl` edge | Window (class I) | first `PDA_LAG` cycle of a slot: old or new bit | S-11: same cycle | `PDA_LAG` |
| A-08 | disable latency | Open-ended (class I) | rules A and B of REQ-12 | S-05: 1 cycle; S-12: `DIS_MAX` | `DIS_DEF`, `DIS_MAX` |
| A-09 | pins directly after reset | Open-ended (class I) | one settling change per pin | S-08: settled by line `SETTLE` | `SETTLE` |
| A-10 | `intr_done` timing | Window / open-ended | not before `S+T-DONE_EARLY`; no deadline | S-06: from `k = T` | `DONE_EARLY`, `DONE_MAX` |
| A-11 | earlgrey bit order inside a register | Forced (class R) | LSB first | n/a | none |
| A-12 | `intr_done` persistence | Forced by RG, excluded by scenario | not checked | S-07: stays set | `CHECK_STICKY` |
| A-13 | pins in the latency interval; independence of the inactive phases | Envelope | REQ-08 sets, no constancy | S-02, S-03 | none |
| A-14 | `intr_done` after a halted pattern | Undefined | not checked | S-06 | none |
| A-15 | meaning of "repeated up to 1024 times" | Forced | sent `reps+1` times | n/a | none |
| A-16 | documentation errata and notation | n/a | n/a | n/a | none |
| A-17 | `req_viol` attribution | oracle design | `requirements.md` section 9 | n/a | none |
| A-18 | `prediv` wider than the model | Excluded (X-06) | no verdict, `cfg_oob` | n/a | `PREDIV_W` |
| A-19 | reference event for `enable` | Forced by INTERFACE.md | core-domain `CTRL.ENABLE_CH0` | n/a | none |
| A-20 | `STRICT` | oracle design | default reading only | n/a | `STRICT` |

## 2. Entries

### A-01 Start latency

2.1.1 Text. ToO: *"Once the FSM is enabled, it transitions to the `ACTIVE` state."* No sentence
gives a number of clock cycles.

2.1.2 Figures. The PG polarity figure draws `DATA[0]` and the first half period in the column in
which `CTRL.ENABLE_CH0` rises: 0 columns. The PG inactive-level figure draws the first bit one
column after `CTRL.ENABLE` rises: 1 column. In both figures `pcl` toggles once per column, so a
column is one half period (`N` cycles). The inactive-level figure therefore supports `L = 1` only
for `prediv = 0` and supports `L = N` in general.

2.1.3 Structure. A state register that leaves `IDLE` in the cycle after `enable` is sampled gives
`L = 1`. RM-M *"they are driven straight from flops"* admits an output register after the state
register: `L = 2`. This is a structural conjecture, not a documented fact.

2.1.4 Supported values: 0, 1, 2, `N`. No sentence excludes any larger value.

2.1.5 Treatment. The specification layer has no upper bound (`LAT_OPEN = 1`): `NH` slots start
as `L = LAT_MIN .. DEPTH` with `DEPTH = LAT_MAX + 2^PREDIV_W`, and a later start takes a freed slot
while the pins have stayed in the REQ-08 sets (`requirements.md` REQ-10 and 10.1). `NH` (12 by
default) is a model state bound, not a protocol bound: if a genuinely live start finds no free slot
and every tracked slot later dies (or `intr_done` rises with no tracked slot allowing it), `hyp_oob`
latches 1 and the oracle freezes rather than silently accepting (`requirements.md` 10.2, X-10). S-01
reports `L != LAT_DEF = 1`. S-09 reports that no hypothesis with `L <= max(LAT_MAX, N)` (default
`max(3, N)`) is left. `LAT_OPEN = 0` turns the S-09 bound into a specification bound.

2.1.6 Cost of the open bound: `requirements.md` 10.1 and 10.2.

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

2.3.2 Reading FSM. ToO-M: the internal clock resets to 0 in `IDLE` and *"The FSM clock output, `pcl`, is
directly driven by `pcl_int`, unless the `polarity` input is high, in which case `pcl` is inverted
from `pcl_int`."*, which gives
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
occurs, the FSM transitions to the `END` state."* No cycle is given. The PG inactive-level figure
shows the last bit with a full period and the inactive levels in the next column; a column is a
half period, and in that figure the inactive levels equal the last active levels, so the figure
does not resolve one clock cycle.

2.6.2 Readings: the inactive levels appear at `k = T`; or one cycle later, by the state-register
argument of 2.1.3 applied to the END transition, with the pins showing a continued pattern
(`pcl = polarity`, `pda = data[0]` or the last bit) in between. Class I.

2.6.3 Treatment: cycles `k = T .. T + END_MAX - 1` are don't-care (default `END_MAX = 1`); the
REQ-07 sets and REQ-09 apply from `k = T + END_MAX`. S-10 selects `k = T`. A design that needs
more than `END_MAX` cycles is reported as REQ-07; `END_MAX` is the parameter to widen.

### A-07 `pda` change relative to the `pcl` edge

2.7.1 HJ: `pda` *"changes on falling edge of pcl"*. ToO: the bit counter *"increments on every
falling edge"*. The text states the edge, not the cycle. Both PG figures draw the change in the
column of the edge; a column is a half period, so for `N > 1` they do not resolve one cycle. A
counter that advances in the cycle after the edge is not contradicted. Class I.

2.7.2 What the figures force: the change belongs to the documented edge (not to the opposite
edge) and each bit occupies one `pcl` period.

2.7.3 Treatment: in the first cycle of each bit slot `pda` may show the previous slot's bit or
the new bit (`PDA_LAG = 1`); for the first slot the previous value is a value of the inactive
set; after completion `pda` is don't-care for one cycle beyond the END window. The lag is a
per-cycle window, not a per-trace hypothesis: a trace that lags at some edges only is accepted.
S-11 selects no lag. `PDA_LAG = 0` enforces the same-cycle reading.

### A-08 Disable latency

2.8.1 ToO: *"Disabling the FSM is equivalent to an FSM reset"*. No latency is stated and no
figure shows the pins at a disable in mid-pattern.

2.8.2 Forced: a disabled channel is in `IDLE`, so once the pins are back at the REQ-08 levels
they stay there. Not forced: when they return, and what they show until then.

2.8.3 Treatment: `requirements.md` REQ-12, rules A and B. No bound is enforced. S-05 selects a
latency of one cycle (running value in cycle `F`, inactive levels from `F+1`); S-12 reports pins
outside the REQ-08 sets at `F + DIS_MAX` or later (default 3).

2.8.4 Limit: `requirements.md` 10.3.

### A-09 Pins directly after reset

2.9.1 INTERFACE.md states that the configuration is constant after reset and is written while the
channel is disabled; it does not state how many cycles before line 0 the write occurred. No
document gives the latency from a configuration field to the pins (the PG inactive-level figure
shows one column).

2.9.2 Forced: the pins of a disabled, configured channel are at the REQ-08 levels and constant.
Not forced: the line at which the configuration has taken effect.

2.9.3 Treatment: before `E` each pin may change once; the value after the change must be in its
REQ-08 set and must hold until `E`. A pin showing an inadmissible level that never changes is not
a specification violation (the configuration may not have taken effect); it is S-08 from line
`SETTLE` (default 2). An admissible level that differs from the register level is S-02 / S-03.

### A-10 `intr_done` timing

2.10.1 ToO: on the transition to `END` *"an interrupt event is sent out to signal completion"*.
RM-M: *"When a pattern completes, the associated interrupt line (`done_ch0` or `done_ch1`) goes
high."* No latency between the pins and the interrupt state bit is given, and the harness reports
the state bit, not the event.

2.10.2 Earliest. The documentation ties the event to the END transition and supports neither
"same cycle as the pins" nor "one cycle before". `DONE_EARLY = 1` admits `intr_done` from the
last active cycle `S + T - 1`; this widens only. Earlier is REQ-13 (class R).

2.10.3 Latest. No deadline is stated. `DONE_MAX = 0`: the specification layer has no deadline; a
late `intr_done` is S-06. The forced part of REQ-14 on a finite trace is reported by the Python
model as `Result.done_missing`, separate from `spec_viol`. `DONE_MAX > 0` is kept for
experiments.

2.10.4 `intr_done` never kills a latency hypothesis and is never used as a time reference
(INTERFACE.md 1.4). REQ-13 consults only hypotheses that the pins have not contradicted.

2.10.5 S-06 selects: `intr_done(t) = 1` exactly from active cycle `k = T` of the default reading.

### A-11 Bit order inside a register in earlgrey_1.0.0

2.11.1 RM-M states *"each register is sent LSB-first"*. earlgrey_1.0.0 has no such sentence; it
has the PG sentence on the order of the two registers, the ToO sentence that the bit counter
*"selects the bit value from the appropriate sequence position"* with a counter that starts at 0,
and both PG figures labelled `DATA[0]`, `DATA[1]`, `DATA[2]` and `[0]`, `[1]`, `[2]`, `[3]` in
transmission order. One reading: bit `b` of the 64-bit value. Class R in earlgrey_1.0.0.

### A-12 `intr_done` persistence

2.12.1 RG: `INTR_STATE.done_ch0` is `rw1c`; ToO: the interrupt is cleared by writing 1. The bit
therefore stays set until software writes it (REQ-15). INTERFACE.md does not state whether the
scenario clears it. Treatment: S-07 by default; `CHECK_STICKY = 1` enforces REQ-15 in the
specification layer for scenarios known to contain no clear.

### A-13 Pins in the latency interval; independence of the inactive phases

2.13.1 Where A-03..A-05 admit two levels, a design may follow one reading before the enable and
the other after completion (master itself states `inact_pcl` for END and draws `polarity` before
the enable). The envelope is applied per phase.

2.13.2 Latency interval `E <= t < S`. HJ: the inactive level holds *"when pattgen is not actively
sending data bits"*; the ToO derivation gives `pcl = polarity` once the FSM has left reset. Both
levels are admissible in this interval, and a design may move from the register level to
`polarity` when `enable` rises. Treatment: REQ-08 sets without constancy. Constancy in this
interval is silent (S-02, S-03 against the register levels).

### A-14 `intr_done` after a halted pattern

2.14.1 No sentence states that a pattern halted by a disable raises no interrupt, and
*"raise if pattern generation on Channel 0 is complete"* does not say "only if" for a halted
channel. Treatment: `intr_done` is not judged at `t >= F` in the specification layer. The default
reading (no completion unless active cycle `T` is reached before `F + DIS_DEF`) is checked by
S-06.

### A-15 Meaning of "repeated up to 1024 times"

2.15.1 RM-E: *"Each pattern can be repeated up to 1024 times."* HJ feature `PATTGEN.CONFIG.REPEAT`:
*"Each channel can be configured to repeat the pattern up to 1024 times."* A reading "sent once and
repeated `reps+1` further times" contradicts HJ *"Number of pattern repetitions for Channel 0, minus 1.
Valid values: 0..1023."*, PG *"to send a pattern 30 times, a value of 29"* and RM-M *"a repeat count of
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
without REQ-10. The bits are not individually established (`AUDIT_01.md` 7.3).

### A-18 `prediv` wider than the model

2.18.1 The half-period counter of the oracle has `PREDIV_W` bits (default 3, `prediv <= 7`) and
the latency tracker has `LAT_MAX + 2^PREDIV_W` stages. For `prediv >= 2^PREDIV_W` the output
`cfg_oob` is 1, both layers are silent and `exp_valid = 0`. A harness must keep
`prediv < 2^PREDIV_W` or treat `cfg_oob` as "not judged".

### A-19 Reference event for `enable`

2.19.1 The documentation describes `CTRL.ENABLE_CH0` as a register field. INTERFACE.md defines the
port as that field *"as seen in the core clock domain"*. All latencies in this specification are
counted from the first cycle in which that port is high. Bus latency is outside the oracle.

### A-20 `STRICT`

2.20.1 `STRICT = 1` replaces the reading set by the default reading of `silent_defaults.md`:
latency `LAT_DEF`, register levels, no END window, no `pda` lag, disable latency `DIS_DEF`,
`intr_done` from `k = T`. Every deviation except S-07 sets `spec_viol`; pins before `E` are not
judged below line `SETTLE`. A `STRICT` verdict is not a specification violation in the sense of
`requirements.md` 1.2; the parameter exists to reproduce single-reading behaviour.

# OpenTitan PATTGEN: requirements for channel 0

## 1. Sources and conventions

1.1 Sources. For each version `V` in {`master`, `earlgrey_1.0.0`}:
`artifacts/opentitan_pattgen/V/doc/theory_of_operation.md` (ToO), `doc/programmers_guide.md` (PG),
`doc/registers.md` (RG), `doc/interfaces.md` (IF), `README.md` (RM), `data/pattgen.hjson` (HJ);
and `harness/pattgen/INTERFACE.md` (port list, scenario, sampling convention). No other source
contributes content. A suffix selects the version: ToO-M, ToO-E, RM-M, RM-E. A source cited
without suffix has identical text in both versions at the quoted place (HJ, IF and the quoted
parts of PG and RG are identical in both versions; section 8 lists every difference). Quotes are
verbatim with link markup removed; the two frequency formulas are transliterated from LaTeX.

1.2 Verdict layers. The oracle (`pattgen_spec_oracle.sv`, `pattgen_spec_model.py`) reports two
independent verdicts.
* `spec_viol` / `req_viol`: the observed pins or `intr_done` contradict every admissible reading
  of the requirements below. Bit `i` of `req_viol` corresponds to REQ-(i+1), REQ-01..REQ-14.
* `silent_viol` / `silent_id`: deviation from a default adopted where the documentation is silent
  or inconsistent (`silent_defaults.md`, S-01..S-08). This is never a specification violation.
Readings and their admissibility are recorded in `ambiguities.md` (A-01..A-19).

1.3 Classification.
* **F** (forced): the text or a figure states it; no other reading is admissible.
* **R** (reasonable reading): derived from text and figures that agree; no documented
  alternative. Enforced in the specification layer.
* **I** (interpretation): the documentation gives no value. The value is a parameter; the default
  is the widest set this document can justify, and the single default value is checked on the
  silent layer only.

1.4 Notation.
* `t` is the core-clock cycle, equal to trace line `t`; cycle 0 is the first cycle after reset
  release. Signals are those of INTERFACE.md section 2.
* `N = prediv + 1`, `B = len + 1`, `P = reps + 1`, `T = 2 N B P`.
* `E` is the first cycle with `enable = 1`. `F` is the first cycle after `E` with `enable = 0`
  (absent if `enable` stays high).
* `L` is the start latency: the pattern occupies cycles `S .. S+T-1` with `S = E + L`.
  `k = t - S` is the active cycle index.
* For `0 <= k < T`: `h = floor(k / N)` (half-period index), `pcl_int(k) = h mod 2`,
  `slot = floor(h / 2)`, `b = slot mod B` (bit index), `rep = floor(slot / B)` (repetition).
* Phases under latency `L`: IDLE (`t < S`, or the channel is disabled), ACTIVE (`0 <= k < T`),
  END (`k >= T`, `enable` still high).

## 2. Clock

**REQ-01 Half period.** Class F. Versions: both.
ToO-M "Design Details": *"The clock-divide counter `clk_cnt` increments every cycle, except when
it return to zero upon matching the value applied to the `prediv` input."* *"At this point,
`pcl_int` is toggled."* ToO-E: *"The clock-divide counter `clk_div` increments every cycle, except
when it overflows matching the value applied to the `clk_pre_divide` input."* *"Then `clk_div`
resets to 0, toggling `clk_int` in the process."* ToO: *"Two overflow events result in a complete
clock cycle, resulting in an internal clock frequency of:"* `f_pclx = f_(I/O clk) / (2 (CLK_RATIO+1))`.
PG step 5: *"The resulting clock frequency will be slower than the input I/O clock by a ratio of
2&times;(CLK_RATIO+1)"*. RM-M "Pre-divider": *"A field value of zero means that the pre-divider
counts to zero and alternates every cycle."* RM-E "Features": *"32-bit pre-divider to derive
pattern clock from I/O clock (minimum ratio: 2)."*
Restatement: in ACTIVE, `pcl_int(k) = floor(k / N) mod 2`. `pcl` has period `2N` cycles and is
high for `N` cycles of each period.

**REQ-02 Polarity and start level.** Class F. Versions: both.
ToO-M: *"The FSM clock output, `pcl`, is directly driven by `pcl_int`, unless the `polarity` input
is high, in which case `pcl` is inverted from `pcl_int`."* (ToO-E: same sentence with `clk_int`.)
ToO-M: *"The internal counters, the clock-divide, `bit_cnt` and `rep_cnt` all reset to 0, as does
`pcl_int`."* (ToO-E: `bit_ctr`, `repeat_ctr`, `clk_int`.) PG step 2: *"a zero in the polarity bit
indicates that the channel clock line (`pcl`) should start low, and the channel data line `pda`
transitions on every falling edge of `pcl`."* *"A one in the polarity bit inverts the `pcl` clock
so that it starts high and `pda` transitions on the rising edge."*
Restatement: in ACTIVE, `pcl(S + k) = pcl_int(k) XOR polarity`. The first `N` active cycles have
`pcl = polarity`.

## 3. Data

**REQ-03 Bit slot and transition edge.** Class F (edge), R (same-cycle alignment, A-07).
Versions: both.
HJ `CTRL.POLARITY_CH0`: *"If low, `pda` signal changes on falling edge of pcl signal, otherwise
pda changes on rising edge."* ToO-M: *"The `bit_cnt` counter increments on every falling edge of
`pcl_int`, until it returns to zero at the pattern length based on the `len` input."* (ToO-E:
*"The `bit_ctr` counter increments on every falling edge of `clk_int`, until it overflows at the
pattern length based on the `pattern_size` input."*) RM-E: *"data is transmitted serially on a
one-bit data (`pda`) output, which is synchronous to a corresponding parallel clock signal
(`pcl`)."* Both PG figures draw the `pda` change in the same column as the `pcl` edge.
Restatement: bit slot `slot` occupies active cycles `[2N slot, 2N (slot + 1))`; `pda` is constant
within a slot; a slot boundary coincides with a falling edge of `pcl_int`.

**REQ-04 Bit order.** Class F (master), R (earlgrey; A-11). Versions: both.
PG step 4: *"The first 32 bits to be transmitted are programmed into the lower half of the
multi-register (i.e. `DATA_CH0_0`), and the latter 32 bits are programmed into the upper half of
the multi-register (i.e. `DATA_CH0_1`)."* (PG-E: *"The first 32 bits to be transmitted, are
programmed in the lower half of the multi-register (i.e. `DATA_CH0_0`), and the latter 32 bits are
programmed in the upper half of the multi-register (i.e. `DATA_CH0_1`)."*) RM-M "Patterns": *"The
multiregister is serialized starting with the register with the lowest index (e.g. `DATA_CH0_0`)
and each register is sent LSB-first."* ToO-M: *"The value of `bit_cnt` selects the bit value from
the appropriate sequence position, via this multiplexor."* PG figures label the successive values
`DATA[0] DATA[1] DATA[2]` and `[0]=1'b0 [1]=1'b1 [2]=1'b0 [3]=1'b1`.
Restatement: in ACTIVE, `pda(S + k) = data[b]` with `data = {DATA_CH0_1, DATA_CH0_0}`.

**REQ-05 Pattern length.** Class F. Versions: both.
HJ `SIZE.LEN_CH0`: *"Length of the seed pattern for Channel 0, minus 1. Valid values: 0..63."*
PG step 3: *"For example, to generate a 16-bit pattern, a value of 15 should be written to the
field `SIZE.LEN_CH0`."* (PG-E: *"an 16-bit pattern"*.)
Restatement: `b` ranges over `0 .. len`; the slot after bit `len` carries bit 0. Bits
`data[63 : len+1]` do not appear on `pda`.

**REQ-06 Repetitions.** Class F (count), F master / R earlgrey (no gap). Versions: both.
HJ `SIZE.REPS_CH0`: *"Number of pattern repetitions for Channel 0, minus 1. Valid values:
0..1023."* PG step 6: *"For example, to send a pattern 30 times, a value of 29 should be written
into the field `SIZE.REPS_CH0`."* (PG-E: *"to repeat a pattern 30, a value of 29 should written to
the field"*.) RM-M "Patterns": *"There are no gaps between repeats: the MSB of a pattern is
immediately followed by its LSB again."* *"For example, a repeat count of 0 means that the pattern
should be sent once."* *"A repeat count of `10'h3ff` means the patter should be sent 1024 times."*
ToO-M: *"Whenever `bit_cnt` returns to zero, the repetition counter `rep_cnt` increments, and the
pattern starts again."* (ToO-E: *"Finally whenever `bit_ctr` overflows and reverts to zero, the
`repeat_ctr` increments, and the pattern starts again."*)
Restatement: the pattern of `B` bits is sent `P` times in consecutive slots; ACTIVE lasts exactly
`T = 2 N B P` cycles and contains `B P` periods of `pcl`.

## 4. Completion, inactive levels, start and stop

**REQ-07 Completion.** Class R (time, A-06); levels F (master), envelope (earlgrey, A-04, A-05).
ToO-M: *"Finally, `rep_cnt` returns to zero upon reaching the input value `reps`."* *"When this
reset occurs, the FSM transitions to the `END` state."* *"All counters halt, the `pda` data line
returns to its inactive state as specified by `inactive_level_pda`, the `pcl` clock line similarly
assumes `inactive_level_pcl` and an interrupt event is sent out to signal completion."*
ToO-E: *"Finally `repeat_ctr` overflows to zero as it reaches the input value `n_repeats`."*
*"When this overflow occurs, the FSM transitions to the `END` state."* *"All counters halt, the
`pda` data lines reset to zero, and an interrupt event is sent out to signal completion."*
HJ `CTRL.INACTIVE_LEVEL_PCL_CH0`: *"If 0, `pcl` is low when pattgen is not actively sending data
bits (i.e., when pattgen is disabled or all data bits have been sent). If 1, `pcl` is high when
pattgen is not actively sending data bits."* HJ `CTRL.INACTIVE_LEVEL_PDA_CH0`: the same sentence
for `pda`. PG "Using the *inactive level* feature": *"By default, the `pcl` and `pda` outputs are
zero when pattgen is inactive (i.e., when pattgen is disabled or after it has sent all data
bits)."* The figure in that section shows both pins at the inactive level in the column where the
next falling edge of `pcl` would occur.
Restatement: for `k >= T` with `enable = 1`:

| Version | `pcl` | `pda` |
|---------|-------|-------|
| master | `= inact_pcl` | `= inact_pda` |
| earlgrey_1.0.0 | `in {inact_pcl, polarity}` | `in {inact_pda, 0}` |

**REQ-08 Levels while disabled.** Class F (as stated sets; A-03, A-04). Versions: both.
HJ `CTRL.INACTIVE_LEVEL_*_CH0` and PG as quoted in REQ-07 (*"when pattgen is disabled"*). RM-M
"Inactive level": *"In times when a pattern is not being transmitted, the channel is considered
inactive."* ToO: *"Each FSM is disabled when `enable` is low."* *"Disabling the FSM is equivalent
to an FSM reset, and both operations place the FSM in the `IDLE` state."* The PG polarity figure
draws `pcl1_tx` high before `CTRL.ENABLE` rises, with `CTRL.POLARITY_CH1` high.
Restatement: for `SETTLE <= t < E` (and for all `t >= SETTLE` if `enable` never rises):

| Version | `pcl` | `pda` |
|---------|-------|-------|
| master | `in {inact_pcl, polarity}` | `= inact_pda` |
| earlgrey_1.0.0 | `in {inact_pcl, polarity}` | `in {inact_pda, 0}` |

**REQ-09 Constant while inactive.** Class F (master), R (earlgrey). Versions: both.
RM-M "Inactive level": *"At those times, the `pcl` and `pda` outputs are constant, set to a level
that can be configured."* In earlgrey every reading of REQ-07 and REQ-08 gives a level that is a
function of the static configuration only.
Restatement: if cycles `t-1` and `t` both lie in IDLE (with `t-1 >= SETTLE`), both in END, or both
after the disable window of REQ-12, then `pcl(t) = pcl(t-1)` and `pda(t) = pda(t-1)`. The levels
of different phases are not required to be equal where REQ-07/REQ-08 admit two values.

**REQ-10 Start latency.** Class F (the pattern starts after enable), I (bounds; A-01).
Versions: both.
ToO: *"Once the FSM is enabled, it transitions to the `ACTIVE` state."* PG step 7: *"Finally, to
start the pattern set the `CTRL.ENABLE_CH0`."* (PG-E: *"Finally to start the pattern, set the
`CTRL.ENABLE_CH0`."*) The PG polarity figure shows `DATA[0]` in the column in which
`CTRL.ENABLE_CH0` rises; the PG inactive-level figure shows the first data bit one column after
`CTRL.ENABLE` rises.
Restatement: there is `L` with `LAT_MIN <= L <= LAT_MAX` such that REQ-01..REQ-07 hold with
`S = E + L`, and the pins satisfy REQ-08/REQ-09 for `E <= t < S`. Defaults `LAT_MIN = 0`,
`LAT_MAX = 3`.

**REQ-11 Start from the beginning.** Class F. Versions: both.
ToO: *"Enabling the pattern generator channel starts the pattern from the beginning."*
Restatement: active cycle `k = 0` has `pcl_int = 0`, `b = 0`, `rep = 0`.

**REQ-12 Disable.** Class F (return to the disabled levels), I (bound; A-08). Versions: both.
ToO: *"The pattern can be started (or halted) on either channel by setting the corresponding
`CTRL.ENABLE` bit to 1 (or 0) for the desired channel."* *"Each FSM is disabled when `enable` is
low."* *"Disabling the FSM is equivalent to an FSM reset, and both operations place the FSM in the
`IDLE` state."*
Restatement: for `t >= F + DIS_MAX` the pins satisfy the sets of REQ-08 and are constant (REQ-09).
Cycles `F .. F + DIS_MAX - 1` are don't-care. Default `DIS_MAX = 3`. This holds whether `F` falls
in IDLE, ACTIVE or END.

## 5. Done event

**REQ-13 No done before completion.** Class R (A-10). Versions: both.
IF "Interrupts": *"raise if pattern generation on Channel 0 is complete"*. ToO "Interrupts":
*"The pattern generator HWIP provides two interrupt pins, `done_ch0` and `done_ch1`, which
indicate the completion of pattern generation on the output channels."* RG `INTR_STATE`: reset
value `0x0`. HJ: *"Effectively, Pattern Generator outputs the pattern data a specified number of
times with the corresponding clock and then raises an interrupt when it is done."*
Restatement: `intr_done(t) = 1` requires a latency hypothesis `L`, not yet contradicted by the
pins, and a cycle `t' <= t` with `t' >= E + L + T - DONE_EARLY`. Default `DONE_EARLY = 1`. If the
channel is disabled before that point (allowing for REQ-12), `intr_done` stays 0.

**REQ-14 Done on completion.** Class F (the event occurs), I (deadline; A-10). Versions: both.
ToO-M: *"an interrupt event is sent out to signal completion."* (ToO-E: same words.) RM-M
"Interrupts": *"When a pattern completes, the associated interrupt line (`done_ch0` or `done_ch1`)
goes high."* HJ feature `PATTGEN.COMPLETE`: *"Once a pattern is finished, an interrupt is raised."*
Restatement: if `enable` stays high through cycle `E + LAT_MAX + T + DONE_MAX`, then
`intr_done = 1` in at least one cycle `<=` that cycle. Default `DONE_MAX = 8`; `DONE_MAX = 0`
removes the deadline from the specification layer.

## 6. Requirements stated by the documentation and not checked

**REQ-15 Configuration is latched while disabled.** Class F. Versions: both. Excluded: X-01.
ToO: *"Please note that writes to a channel's configuration registers have no effect while the
channel is enabled."* *"For operational simplicity, the configuration registers are only
transferred into the internal finite state machines while a channel is disabled."* *"Changes to
the configuration registers only take effect once the channel has been disabled and re-enabled."*
RM-M "Sensitivity when enabled": *"These get updated on the posedge of every clock cycle that the
channel is not enabled, then stay constant when the channel is enabled."*

**REQ-16 Restart.** Class F. Versions: both. Excluded: X-02.
ToO: *"The entire sequence can be restarted either by resetting or disabling and re-enabling the
FSM."*

**REQ-17 Outputs driven from flops.** Class F. Version: master only. Not observable (X-05).
RM-M "Clean output signals": *"In order to ensure that the output signals switch cleanly, they are
driven straight from flops."*

## 7. Exclusions

| Id | Excluded behaviour | Reason | Oracle treatment |
|----|--------------------|--------|------------------|
| X-01 | Configuration writes while enabled or at any time after line 0 (REQ-15). | INTERFACE.md 1.1: the configuration is constant for the trace. | Configuration ports are read live and assumed constant. No verdict is defined if they change. |
| X-02 | A second rise of `enable` (REQ-16). | INTERFACE.md 1.2: `enable` rises once. | From the cycle of the second rise onward no verdict is produced and `exp_valid = 0`. Earlier verdicts stay. |
| X-03 | Channel 1 and synchronous start of both channels. | Port list has channel 0 only. | None. |
| X-04 | `INTR_ENABLE`, `INTR_TEST`, clearing `INTR_STATE`, the interrupt pin, alerts, TL-UL. | Not on the port list. Clearing is covered by S-07 only. | None. |
| X-05 | Glitches inside a clock cycle (REQ-17). | Cycle-sampled trace. | None. |
| X-06 | `prediv >= 2^PREDIV_W`. | State bound of the model (default `PREDIV_W = 8`). | No verdict, `exp_valid = 0`. |
| X-07 | The latency from a write of `CTRL.INACTIVE_LEVEL_*` to the pins (PG inactive-level figure, columns 1 to 2). | Configuration is static. | Lines `0 .. SETTLE-1` are don't-care while inactive (A-09). |
| X-08 | Reset asserted inside a trace. | INTERFACE.md 1.1. | The oracle state is reset. |

## 8. Differences between the two documentation versions

| Id | File | master | earlgrey_1.0.0 | Effect |
|----|------|--------|----------------|--------|
| D-1 | ToO, END sentence | *"the `pda` data line returns to its inactive state as specified by `inactive_level_pda`, the `pcl` clock line similarly assumes `inactive_level_pcl`"* | *"the `pda` data lines reset to zero"*; `pcl` is not mentioned | REQ-07 and REQ-08 sets; `DOC_VERSION` |
| D-2 | ToO, FSM inputs | list includes `inactive_level_pcl` and `inactive_level_pda` | list has neither | supports D-1 |
| D-3 | ToO, signal names | `clk_cnt`, `pcl_int`, `bit_cnt`, `rep_cnt`, `prediv`, `data`, `len`, `reps`; "returns to zero" | `clk_div`, `clk_int`, `bit_ctr`, `repeat_ctr`, `clk_pre_divide`, `pattern`, `pattern_size`, `n_repeats`; "overflows" | none |
| D-4 | RM | sections Channels, Patterns (LSB-first, no gaps, minus-one encoding with examples), Polarity, Pre-divider (figure), Interrupts, Inactive level ("constant"), Synchronous channels, Sensitivity when enabled, Clean output signals, Alert behaviour | feature list only; states "minimum ratio: 2" and "synchronous to a corresponding parallel clock signal" | class of REQ-04, REQ-06, REQ-09; REQ-17 exists in master only |
| D-5 | PG | wording corrections | original wording | none |
| D-6 | RG `ALERT_TEST` | has `regwen` bit 31 | no `regwen` | none (X-04) |
| D-7 | HJ, IF, checklist | identical | identical | none; both versions define `CTRL.INACTIVE_LEVEL_*` |

The HJ, RG and PG of earlgrey_1.0.0 define and illustrate the inactive-level fields while its ToO
does not. Both statements are kept as admissible readings in earlgrey_1.0.0 (A-04, A-05).

## 9. Attribution of `req_viol`

9.1 `req_viol` is latched in the cycle in which the last latency hypothesis dies (or a global
check fails). It is the union, over the hypotheses alive at the start of that cycle, of the bits
below. The bits name the requirements that the last readings needed; a single observation cannot
separate them further.

| Phase of the hypothesis | Observation | Bits |
|-------------------------|-------------|------|
| IDLE, `enable` not yet seen | level outside REQ-08 | REQ-08 |
| IDLE, `enable` not yet seen | level inside the set, changed | REQ-09 |
| IDLE, `enable` seen | any rejected value | REQ-10 (and REQ-09 if the level is inside the set) |
| ACTIVE | `pcl` differs | REQ-01, REQ-02 (and REQ-10 in the first bit slot) |
| ACTIVE, first bit slot | `pda` differs | REQ-04, REQ-10, REQ-11 |
| ACTIVE, bit 0 of a later repetition | `pda` differs | REQ-05, REQ-06 |
| ACTIVE, other slots | `pda` differs | REQ-03, REQ-04 |
| END | level outside REQ-07 | REQ-07 |
| END | level inside the set, changed | REQ-09 |
| after `F + DIS_MAX` | level outside REQ-08 | REQ-12 |
| after `F + DIS_MAX` | level inside the set, changed | REQ-09 |
| any | `intr_done` early | REQ-13 |
| any | deadline passed | REQ-14 |

9.2 After the first violation the oracle is frozen: `spec_viol` and `req_viol` hold, the silent
layer stops, `exp_valid = 0`.

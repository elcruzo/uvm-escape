# OpenTitan PATTGEN: requirements for channel 0 (revision 2)

## 1. Sources and conventions

1.1 Sources. For each version `V` in {`master`, `earlgrey_1.0.0`}:
`artifacts/opentitan_pattgen/V/doc/theory_of_operation.md` (ToO), `doc/programmers_guide.md` (PG),
`doc/registers.md` (RG), `doc/interfaces.md` (IF), `README.md` (RM), `data/pattgen.hjson` (HJ);
and `harness/pattgen/INTERFACE.md` (port list, scenario, sampling convention). No other source
contributes content. A suffix selects the version: ToO-M, ToO-E, RM-M, RM-E. A source cited
without suffix has identical text in both versions at the quoted place. Quotes are verbatim with
link markup removed; the two frequency formulas are transliterated from LaTeX.

1.2 Revision 2 applies `AUDIT_01.md` section 4. Rule: a bound or a cycle count that no sentence
or figure states is not enforced by `spec_viol`. It is a silent default.

1.3 Verdict layers. The oracle (`pattgen_spec_oracle.sv`, `pattgen_spec_model.py`) reports two
independent verdicts and one status.
* `spec_viol` / `req_viol`: the observation contradicts every admissible reading. Bit `i` of
  `req_viol` corresponds to REQ-(i+1), REQ-01..REQ-15.
* `silent_viol` / `silent_id`: deviation from the default reading (`silent_defaults.md`,
  S-01..S-12). This is never a specification violation.
* `cfg_oob`: `prediv >= 2^PREDIV_W` (default `PREDIV_W = 3`, `prediv <= 7`). The configuration is
  outside the modelled range and **no verdict of either layer is produced** (X-06). A harness
  must constrain `prediv < 2^PREDIV_W` or observe `cfg_oob`.
* `hyp_oob`: sticky; more than `NH` start-latency hypotheses were simultaneously alive (a genuinely
  live start in a cycle after `E + DEPTH` found no free slot) and every tracked slot subsequently
  died or `intr_done` rose with no tracked slot allowing it (X-10). The oracle freezes with
  `exp_valid = 0` and refuses to silently accept (`judge_trace` raises `OracleOutOfBoundsError`).
* `STRICT = 1` makes the default reading the only reading: every silent deviation except S-07
  sets `spec_viol`.

1.4 Classification.
* **F** (forced): the text or a figure states it; no other reading is admissible.
* **R** (reasonable reading): derived from text and figures that agree; no alternative reading
  is supported by a sentence or figure. Enforced in the specification layer.
* **I** (interpretation): the documentation gives no value. The specification layer admits every
  value; one default value is checked on the silent layer.

1.5 Notation.
* `t` is the core-clock cycle, equal to trace line `t`; cycle 0 is the first cycle after reset
  release. Signals are those of INTERFACE.md section 2.
* `N = prediv + 1`, `B = len + 1`, `P = reps + 1`, `T = 2 N B P`.
* `E` is the first cycle with `enable = 1`. `F` is the first cycle after `E` with `enable = 0`.
* `L` is the start latency: the pattern occupies cycles `S .. S+T-1` with `S = E + L`.
  `k = t - S` is the active cycle index.
* For `0 <= k < T`: `h = floor(k / N)`, `pcl_int(k) = h mod 2`, `slot = floor(h / 2)`,
  `b = slot mod B` (bit index), `rep = floor(slot / B)` (repetition).
* Inactive sets. `IP = {inact_pcl, polarity}`. `ID = {inact_pda}` (master), `{inact_pda, 0}`
  (earlgrey_1.0.0). `EP = {inact_pcl}` (master), `{inact_pcl, polarity}` (earlgrey_1.0.0).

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
pattern clock from I/O clock (minimum ratio: 2)."* HJ `CTRL.ENABLE_CH0` tag comment: *"DUT can
operate with zero values programmed to registers"* (the all-zero configuration is legal: `T = 2`).
Restatement: in the active interval, `pcl_int(k) = floor(k / N) mod 2`.

**REQ-02 Polarity and start level.** Class F. Versions: both.
ToO-M: *"The FSM clock output, `pcl`, is directly driven by `pcl_int`, unless the `polarity` input
is high, in which case `pcl` is inverted from `pcl_int`."* (ToO-E: same sentence with `clk_int`.)
ToO-M: *"The internal counters, the clock-divide, `bit_cnt` and `rep_cnt` all reset to 0, as does
`pcl_int`."* (ToO-E: `bit_ctr`, `repeat_ctr`, `clk_int`.) PG step 2: *"a zero in the polarity bit
indicates that the channel clock line (`pcl`) should start low, and the channel data line `pda`
transitions on every falling edge of `pcl`."* *"A one in the polarity bit inverts the `pcl` clock
so that it starts high and `pda` transitions on the rising edge."*
Restatement: `pcl(S + k) = pcl_int(k) XOR polarity` for `0 <= k < T`.

## 3. Data

**REQ-03 Bit slot and transition edge.** Class F (edge; one bit per `pcl` period), I (cycle
alignment; A-07). Versions: both.
HJ `CTRL.POLARITY_CH0`: *"If low, `pda` signal changes on falling edge of pcl signal, otherwise
pda changes on rising edge."* ToO-M: *"The `bit_cnt` counter increments on every falling edge of
`pcl_int`, until it returns to zero at the pattern length based on the `len` input."* (ToO-E:
*"The `bit_ctr` counter increments on every falling edge of `clk_int`, until it overflows at the
pattern length based on the `pattern_size` input."*) RM-E: *"data is transmitted serially on a
one-bit data (`pda`) output, which is synchronous to a corresponding parallel clock signal
(`pcl`)."*
Forced: bit slot `slot` belongs to active cycles `[2N slot, 2N (slot + 1))`; `pda` changes at the
slot boundary and nowhere else. Not forced: the cycle. The figures draw the change in the column
of the edge; a column is a half period, so they do not resolve one clock cycle.
Specification layer: in the first `PDA_LAG` cycle of a slot (default 1) `pda` may still show the
previous slot's bit (for the first slot: a value of `ID`); in all other active cycles
`pda = data[b]`. Silent default S-11: no lag.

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
Restatement: the bit of slot `slot` is `data[b]` with `data = {DATA_CH0_1, DATA_CH0_0}`.

**REQ-05 Pattern length.** Class F. Versions: both.
HJ `SIZE.LEN_CH0`: *"Length of the seed pattern for Channel 0, minus 1. Valid values: 0..63."*
PG step 3: *"For example, to generate a 16-bit pattern, a value of 15 should be written to the
field `SIZE.LEN_CH0`."* (PG-E: *"an 16-bit pattern"*.)
Restatement: `b` ranges over `0 .. len`; the slot after bit `len` carries bit 0.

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
Restatement: the pattern of `B` bits is sent `P` times in consecutive slots; the active interval
has `B P` slots and `B P` periods of `pcl`.

## 4. Completion, inactive levels, start and stop

**REQ-07 Completion.** Levels: F (master), envelope (earlgrey; A-04, A-05). The channel stays
inactive: F. Completion instant: I (A-06).
ToO-M: *"Finally, `rep_cnt` returns to zero upon reaching the input value `reps`."* *"When this
reset occurs, the FSM transitions to the `END` state."* *"All counters halt, the `pda` data line
returns to its inactive state as specified by `inactive_level_pda`, the `pcl` clock line similarly
assumes `inactive_level_pcl` and an interrupt event is sent out to signal completion."*
ToO-E: *"Finally `repeat_ctr` overflows to zero as it reaches the input value `n_repeats`."*
*"When this overflow occurs, the FSM transitions to the `END` state."* *"All counters halt, the
`pda` data lines reset to zero, and an interrupt event is sent out to signal completion."*
ToO: *"The entire sequence can be restarted either by resetting or disabling and re-enabling the
FSM."* HJ `CTRL.INACTIVE_LEVEL_PCL_CH0`: *"If 0, `pcl` is low when pattgen is not actively sending
data bits (i.e., when pattgen is disabled or all data bits have been sent). If 1, `pcl` is high
when pattgen is not actively sending data bits."* HJ `CTRL.INACTIVE_LEVEL_PDA_CH0`: the same
sentence for `pda`. PG "Using the *inactive level* feature": *"By default, the `pcl` and `pda`
outputs are zero when pattgen is inactive (i.e., when pattgen is disabled or after it has sent all
data bits)."*
Forced: after the last bit slot the pins go to `pcl in EP`, `pda in ID` and stay there for as long
as `enable` stays high; no further pattern is produced. Not forced: the cycle of the transition.
Specification layer: cycles `k = T .. T + END_MAX - 1` are don't-care (default `END_MAX = 1`);
`pda` is don't-care for `PDA_LAG` further cycles; from then on the sets above and REQ-09 apply.
Silent default S-10: the inactive levels appear at `k = T`.

**REQ-08 Levels while not sending.** Class F (as sets; A-03, A-04). Versions: both.
HJ `CTRL.INACTIVE_LEVEL_*_CH0` and PG as quoted in REQ-07 (*"when pattgen is disabled"*). RM-M
"Inactive level": *"In times when a pattern is not being transmitted, the channel is considered
inactive."* ToO: *"Each FSM is disabled when `enable` is low."* *"Disabling the FSM is equivalent
to an FSM reset, and both operations place the FSM in the `IDLE` state."* The PG polarity figure
draws `pcl1_tx` high before `CTRL.ENABLE` rises, with `CTRL.POLARITY_CH1` high.
Forced: a disabled channel whose configuration has taken effect shows `pcl in IP`, `pda in ID`.
Not forced: how long after reset or after the configuration write the pins take those levels
(A-09).
Specification layer:
* Before `E`: each pin may change at most once (configuration settling). A pin that changes must
  change to a value of its set (REQ-08) and must not change again (REQ-09). A pin that never
  changes is not judged before `E`.
* For `E <= t < S` (latency interval, A-13): `pcl in IP`, `pda in ID`, without constancy.
Silent defaults: S-08 (pins at an admissible level from line `SETTLE`), S-02, S-03 (register
levels).

**REQ-09 Constant while inactive.** Class F (master), R (earlgrey). Versions: both.
RM-M "Inactive level": *"At those times, the `pcl` and `pda` outputs are constant, set to a level
that can be configured."* In earlgrey every reading of REQ-07 and REQ-08 gives a level that is a
function of the static configuration only.
Specification layer: constancy is applied (a) after completion (REQ-07), (b) before `E` after a
pin's single settling change (REQ-08), (c) after a disable once the pins have returned (REQ-12).
It is not applied in the latency interval `E <= t < S`.

**REQ-10 Start latency.**
ToO: *"Once the FSM is enabled, it transitions to the `ACTIVE` state."* PG step 7: *"Finally, to
start the pattern set the `CTRL.ENABLE_CH0`."* (PG-E: *"Finally to start the pattern, set the
`CTRL.ENABLE_CH0`."*) The PG polarity figure shows `DATA[0]` in the column in which
`CTRL.ENABLE_CH0` rises; the PG inactive-level figure shows the first data bit one column after
`CTRL.ENABLE` rises. A column is one half period (`N` cycles).

| Part | Status | Layer |
|------|--------|-------|
| The pattern does not start before `enable` is high (`L >= LAT_MIN = 0`). | forced by text | specification |
| Between `E` and the start the pins are at inactive levels (REQ-08 sets). | forced by text (HJ: *"not actively sending data bits"*) | specification |
| `L = 1` cycle. | silent default S-01 (`LAT_DEF`) | silent |
| `L <= max(LAT_MAX, N)`, default `max(3, N)`: every latency a figure or the register argument supports (0, 1, 2, one half period). | silent default S-09 | silent (specification if `LAT_OPEN = 0`) |

Specification layer: `NH = DEPTH - LAT_MIN + 1` slots, `DEPTH = LAT_MAX + 2^PREDIV_W` (11 by
default, so `NH = 12`), each holding one start-latency hypothesis checked against REQ-01..REQ-09;
they start as `L = LAT_MIN .. DEPTH`. `NH` is the finite slot budget of the model, not a protocol
bound (a repeating or constant pattern with `IP = {0, 1}` can admit up to `B * P` live starts).
With `LAT_OPEN = 1` the reading "not started yet" stays alive while both pins are in the REQ-08 sets
in every cycle since `E`; while it is alive, the start in each cycle after `E + DEPTH` takes the
lowest dead slot and is judged from that cycle on like every other hypothesis. A genuinely live
start (matching cycle `t`'s pins) that finds no slot free is dropped; from then on pin expectations
are undetermined (`exp_valid = 0`), and if every tracked slot dies or `intr_done` rises while no
tracked slot allows it, `hyp_oob` latches `1` and the oracle freezes (never silently accepts).
`req_viol` bit REQ-10 is set when the pins leave the REQ-08 sets while every surviving reading is
still waiting, or deviate in the first bit slot.

**REQ-11 Start from the beginning.** Class F. Versions: both.
ToO: *"Enabling the pattern generator channel starts the pattern from the beginning."*
Restatement: active cycle `k = 0` has `pcl_int = 0`, `b = 0`, `rep = 0`.

**REQ-12 Disable.**
ToO: *"The pattern can be started (or halted) on either channel by setting the corresponding
`CTRL.ENABLE` bit to 1 (or 0) for the desired channel."* *"Each FSM is disabled when `enable` is
low."* *"Disabling the FSM is equivalent to an FSM reset, and both operations place the FSM in the
`IDLE` state."*

| Part | Status | Layer |
|------|--------|-------|
| A disabled channel is in `IDLE`: once the pins have returned to the REQ-08 sets they stay constant while `enable` stays low. | forced by text | specification |
| The pins return in the cycle after `enable` falls (`DIS_DEF = 1`). | silent default S-05 | silent |
| The pins have returned `DIS_MAX = 3` cycles after `enable` falls. | silent default S-12 | silent |

Specification layer, for `t >= F`. The trace is accepted if at least one of the following holds.
(A) Per pin: any value until the pin is first seen in its REQ-08 set, constant from then on.
(B) The pins continue the pattern of a surviving latency hypothesis (through completion, if
reached) for any number of cycles, then both pins take values of the REQ-08 sets and stay
constant. Rule B covers a pattern value that coincides with an inactive level before the pins
return. A trace in which the pins never return is not a specification violation on a finite
trace; it is S-12.

## 5. Done event

**REQ-13 No done before completion.** Class R (A-10). Versions: both.
IF "Interrupts": *"raise if pattern generation on Channel 0 is complete"*. ToO "Interrupts":
*"The pattern generator HWIP provides two interrupt pins, `done_ch0` and `done_ch1`, which
indicate the completion of pattern generation on the output channels."* RG `INTR_STATE`: reset
value `0x0`. HJ: *"Effectively, Pattern Generator outputs the pattern data a specified number of
times with the corresponding clock and then raises an interrupt when it is done."*
Specification layer, for `t < F` only: `intr_done(t) = 1` requires a latency hypothesis not yet
contradicted by the pins and a cycle `t' <= t` at which that hypothesis is in its last active
cycle (`DONE_EARLY = 1`) or later. After a disable `intr_done` is not judged: no sentence
addresses a halted pattern (silent default S-06). If only the untracked reading is left,
`intr_done` is not judged.

**REQ-14 Done on completion.**
ToO-M: *"an interrupt event is sent out to signal completion."* (ToO-E: same words.) RM-M
"Interrupts": *"When a pattern completes, the associated interrupt line (`done_ch0` or `done_ch1`)
goes high."* HJ feature `PATTGEN.COMPLETE`: *"Once a pattern is finished, an interrupt is raised."*

| Part | Status | Layer |
|------|--------|-------|
| The event occurs after a completed pattern. | forced by text; no deadline is stated | Python model only: `Result.done_missing` (pattern completed under every surviving reading, `intr_done` never seen by the end of the trace). Not part of `spec_viol`. |
| `intr_done` is high from the first cycle after the last bit slot. | silent default S-06 | silent |
| Deadline `DONE_MAX` cycles after completion of the deepest tracked hypothesis. | experiment parameter, default 0 = none | specification only if `DONE_MAX > 0` |

**REQ-15 Done state persists.** Class F. Versions: both. Not enforced by default (X-09).
RG `INTR_STATE`: field `done_ch0`, type `rw1c`. ToO-M "Interrupts": *"To clear the interrupts, a
value of `1` must be written to the corresponding bits of the `INTR_STATE` register."* (ToO-E:
*"To clear the interrupts, bit `1` must be written the corresponding bits of `INTR_STATE`
register"*.) IF: interrupt type *"Event"*.
Restatement: once `intr_done = 1` it stays 1 until software writes 1 to the bit. INTERFACE.md
does not state whether the scenario clears the bit, and defines `intr_done` as a design-reported
event. Specification layer only with `CHECK_STICKY = 1`; default: silent default S-07.

## 6. Requirements stated by the documentation and not checked

**REQ-16 Configuration is latched while disabled.** Class F. Versions: both. Excluded: X-01.
ToO: *"Please note that writes to a channel's configuration registers have no effect while the
channel is enabled."* *"For operational simplicity, the configuration registers are only
transferred into the internal finite state machines while a channel is disabled."* *"Changes to
the configuration registers only take effect once the channel has been disabled and re-enabled."*
RM-M "Sensitivity when enabled": *"These get updated on the posedge of every clock cycle that the
channel is not enabled, then stay constant when the channel is enabled."* *"The only field that
has an effect when the channel is enabled is the associated `ENABLE_CH*` field in the `CTRL`
register."*

**REQ-17 Restart.** Class F. Versions: both. Excluded: X-02.
ToO: *"The entire sequence can be restarted either by resetting or disabling and re-enabling the
FSM."*

**REQ-18 Outputs driven from flops.** Class F. Version: master only. Not observable (X-05).
RM-M "Clean output signals": *"In order to ensure that the output signals switch cleanly, they are
driven straight from flops."*

**REQ-19 Inactive-level fields act on a disabled channel.** Class F. Versions: both. Excluded:
X-07. PG: *"The value of the output changes when these CSR fields are set, as the following
example shows:"*

## 7. Exclusions

| Id | Excluded behaviour | Reason | Oracle treatment |
|----|--------------------|--------|------------------|
| X-01 | Configuration writes while enabled or at any time after line 0 (REQ-16). | INTERFACE.md 1.1: the configuration is constant for the trace. | Configuration ports are read live and assumed constant. No verdict is defined if they change. |
| X-02 | A second rise of `enable` (REQ-17). | INTERFACE.md 1.2: `enable` rises once. | From the cycle of the second rise onward no verdict is produced and `exp_valid = 0`. Earlier verdicts stay. |
| X-03 | Channel 1 and synchronous start of both channels. | Port list has channel 0 only. | None. |
| X-04 | `INTR_ENABLE`, `INTR_TEST`, the interrupt pin, alerts, TL-UL. | Not on the port list. | None. |
| X-05 | Glitches inside a clock cycle (REQ-18). | Cycle-sampled trace. | None. |
| X-06 | `prediv >= 2^PREDIV_W`. | State bound of the model (default `PREDIV_W = 3`). | `cfg_oob = 1`; no verdict of either layer, `exp_valid = 0`. |
| X-07 | A write of `CTRL.INACTIVE_LEVEL_*` inside the trace (REQ-19). | Configuration is static. | One settling change per pin is admitted before `E` (REQ-08). |
| X-08 | Reset asserted inside a trace. | INTERFACE.md 1.1. | The oracle state is reset. |
| X-09 | Clearing of `INTR_STATE.done_ch0` by software (REQ-15). | The scenario does not state whether the bit is cleared. | `CHECK_STICKY = 0`: S-07 only. |
| X-10 | More than `NH` start-latency hypotheses simultaneously alive (`LAT_OPEN = 1`). | Fixed slot count of the hardware oracle (`NH = DEPTH - LAT_MIN + 1`, 12 by default; not a protocol bound). | Dropped live starts make expectations undetermined; if every tracked slot dies or `intr_done` rises without a tracked witness, `hyp_oob = 1`, oracle freezes, `exp_valid = 0` (`judge_trace` raises `OracleOutOfBoundsError`). |

## 8. Differences between the two documentation versions

| Id | File | master | earlgrey_1.0.0 | Effect |
|----|------|--------|----------------|--------|
| D-1 | ToO, END sentence | *"the `pda` data line returns to its inactive state as specified by `inactive_level_pda`, the `pcl` clock line similarly assumes `inactive_level_pcl`"* | *"the `pda` data lines reset to zero"*; `pcl` is not mentioned | sets `ID`, `EP`; `DOC_VERSION` |
| D-2 | ToO, FSM inputs | list includes `inactive_level_pcl` and `inactive_level_pda` | list has neither | supports D-1 |
| D-3 | ToO, signal names | `clk_cnt`, `pcl_int`, `bit_cnt`, `rep_cnt`, `prediv`, `data`, `len`, `reps`; "returns to zero" | `clk_div`, `clk_int`, `bit_ctr`, `repeat_ctr`, `clk_pre_divide`, `pattern`, `pattern_size`, `n_repeats`; "overflows" | none |
| D-4 | RM | sections Channels, Patterns (LSB-first, no gaps, minus-one encoding with examples), Polarity, Pre-divider (figure), Interrupts, Inactive level ("constant"), Synchronous channels, Sensitivity when enabled, Clean output signals, Alert behaviour | feature list only; states "minimum ratio: 2" and "synchronous to a corresponding parallel clock signal" | class of REQ-04, REQ-06, REQ-09; REQ-18 exists in master only |
| D-5 | PG | wording corrections | original wording | none |
| D-6 | RG `ALERT_TEST` | has `regwen` bit 31 | no `regwen` | none (X-04) |
| D-7 | ToO "Interrupts", clear sentence | *"a value of `1` must be written to the corresponding bits of the `INTR_STATE` register."* | *"bit `1` must be written the corresponding bits of `INTR_STATE` register"* | none (REQ-15) |
| D-8 | HJ, IF, checklist | identical | identical | none; both versions define `CTRL.INACTIVE_LEVEL_*` |

The HJ, RG and PG of earlgrey_1.0.0 define and illustrate the inactive-level fields while its ToO
does not. Both statements are kept as admissible readings in earlgrey_1.0.0 (A-04, A-05). The
extension of "reset to zero" from the END state to the disabled state is an inference from D-1;
it widens the admissible set only.

## 9. Attribution of `req_viol`

9.1 `req_viol` is latched in the cycle in which the last reading dies. It is the union, over the
hypotheses alive at the start of that cycle, of the bits below. A consumer must not read the bits
as individually established: they name the requirements the last readings needed.

| Phase of the hypothesis | Observation | Bits |
|-------------------------|-------------|------|
| before `E` | first change of a pin, to a value outside its set | REQ-08 |
| before `E` | second change of a pin | REQ-09 |
| waiting (`E <= t < S`) | value outside the REQ-08 sets | REQ-10 |
| active | `pcl` differs | REQ-01, REQ-02 (and REQ-10 in the first bit slot) |
| active, first bit slot | `pda` differs | REQ-04, REQ-10, REQ-11 |
| active, later slots | `pda` differs | REQ-03, REQ-04, REQ-05, REQ-06 |
| after completion and its window | level outside the REQ-07 sets | REQ-07 |
| after completion and its window | level inside the sets, changed | REQ-09 |
| after `F` | rules A and B both fail, pins outside the REQ-08 sets | REQ-12 |
| after `F` | rules A and B both fail, pins inside the sets | REQ-09 |
| `t < F` | `intr_done` early | REQ-13 |
| `DONE_MAX > 0` | deadline passed | REQ-14 |
| `CHECK_STICKY = 1` | `intr_done` falls | REQ-15 |

9.2 After the first violation the oracle is frozen: `spec_viol` and `req_viol` hold, the silent
layer stops, `exp_valid = 0`.

9.3 With `STRICT = 1` the bits are derived from the silent ids: S-01, S-09 give REQ-10; S-02,
S-03, S-08 give REQ-08; S-04, S-10 give REQ-07; S-05, S-12 give REQ-12; S-11 gives REQ-03; S-06
gives REQ-13 (`intr_done` high) or REQ-14 (`intr_done` low).

## 10. Known limits of the specification layer

10.1 With `LAT_OPEN = 1` a start later than `E + DEPTH` is judged in a slot freed by a dead
hypothesis. Revision 2 stopped judging a trace once only the reading "latency > DEPTH" was left,
which happened whenever both pins stayed in the REQ-08 sets through `E + DEPTH` (`IP = {0, 1}`,
or a first edge after `E + DEPTH`): a `pcl` period two or three times the configured one was then
never reported (O7; `o7_slow_clock.py`: 904 of 2048 such traces unreported before the change, 0
after). What remains is 10.2: when more starts stay alive than there are slots, the excess is
dropped. `LAT_OPEN = 0` restores the bound `L <= max(LAT_MAX, N)` in the specification layer (the
setting `AUDIT_01.md` 4.1 names as sufficient).

10.2 A start that is not observable (inactive levels equal to the start levels) leaves several
latency hypotheses alive; a first half period lengthened by up to `DEPTH` cycles is accepted. `NH`
(12 by default) is a model state bound, not a protocol bound: a repeating pattern or constant data
with `IP = {0, 1}` (such as `data = 0, inact_pda = 0, inact_pcl != polarity`, or `reps >= 12` in
earlgrey with `inact_pda = 1, inact_pcl != polarity`) can keep more than `NH` starts alive at once.
When a genuinely live start finds no free slot, the excess is dropped and `exp_valid = 0`; if every
tracked start subsequently dies or `intr_done` rises before any tracked start can complete, `hyp_oob`
latches `1` and the oracle freezes loudly (never silently accepting; `judge_trace` raises
`OracleOutOfBoundsError` and graders refuse `hyp_oob`).

10.3 After a disable, a design whose two pins return in different cycles and whose pattern value
coincided with the inactive levels before either returned satisfies neither rule A nor rule B.

# Readings of underspecified documentation

## 1. Method

1.1 Every point the documentation does not determine is listed with its admissible readings and
the oracle's treatment. A reading is admissible unless a sentence or figure contradicts it.

1.2 Treatment classes.
* **Forced**: one admissible reading; enforced in the specification layer.
* **Envelope**: several admissible readings that differ beat by beat; those beats are don't-care in
  the specification layer, and a silent default (S-xx) fills them in the default reading.
* **Hypothesis**: several admissible readings that differ for a whole trace; each is tracked in
  parallel and the trace is a violation only if it contradicts all of them. A silent default
  selects hypothesis 0.
* **Excluded**: outside the modelled scenarios (requirements.md §6).

1.3 Summary.

| Id | Topic | Class | Default / set | Parameter |
|----|-------|-------|---------------|-----------|
| A-01 | duty 0 | Forced | no pulse | — |
| A-02 | 100% duty | Forced | impossible | — |
| A-03 | latency CNTR_EN to pin | Forced | exactly 2 | `LAT_MIN`, `LAT_MAX` |
| A-04 | level vs start/end comparator | Envelope (with A-07) | level | — |
| A-05 | phase-delay truncation | Forced | `MSB(PD)` | — |
| A-06 | fall point at reduced resolution | Forced | `MSB(PD)+MSB(duty)` | `FALL_MODE` |
| A-07 | wrap tail across a duty change | Envelope | S-02 level | — |
| A-08 | blink/heartbeat alignment | Hypothesis | S-05 F0; set {F0, F1, P0, R0, R1} | `ALIGN_FREE_RUN` |
| A-09 | heartbeat A = B | Envelope | S-03 literal | — |
| A-10 | output while counter held | Forced (EN=0) / Envelope (EN=1) | S-01 INVERT | — |
| A-11 | heartbeat return dwell | Hypothesis | S-04 X+1; set {X+1, 2(X+1)} | `HB_DWELL2` |
| A-12 | `start_cntr` | Undefined | unused | `CHECK_START_CNTR` |
| A-13 | documentation errata | — | — | — |
| A-14 | saturation value and path | Forced | clamp, lattice kept | — |
| A-15 | heartbeat units and compare width | Forced | 16-bit | — |
| A-16 | comparator modulus | Forced | MSB arithmetic mod N | — |
| A-17 | CNTR_EN deassertion | Forced + undetermined window | REQ-26 | — |
| A-18 | `req_viol` attribution | oracle design | requirements.md §7 | — |
| A-19 | EN latency | Forced | 1 cycle | `EN_LAT` |
| A-20 | EN change while running | Undetermined window | through the following pulse | `EN_CHANGE_DC` |
| A-21 | sequence after disable/re-enable | Envelope (EN-referenced hypotheses) | S-06 restart | — |
| A-22 | enabled channel, counter held | see A-10 | S-01 | — |

## 2. Entries

**A-01 Duty 0.** The rise sentence and the fall sentence coincide for `MSB(duty) = 0`. Readings:
(a) no pulse; (b) a 100% output; (c) a one-beat pulse. (b) contradicts *"ranges from 0 to
99.998%"*. (c) contradicts *"DC(x; DC_RESN) = MSB(x; DC_RESN+1)/2^(DC_RESN+1)"*. Only (a) is
admissible. Forced (REQ-10).

**A-02 Full duty.** *"ranges from 0 to 99.998%"* and the DC formula bound the duty by `(N-1)/N`.
Forced (REQ-10).

**A-03 Latency.** The quoted text is *"exactly one clock cycle for the phase counter to start"* plus
*"an additional delay cycle"*, hedged by *"typical"* and *"minimum two clock delay"*. "Typical" is
qualified by "exactly" in the same sentence. "Minimum" refers to the rising edge of the first
pulse, which is later than `E + 2` for `MSB(PD) > 0`. The reference event is `sync(CFG.CNTR_EN)`
(figure labels), which is the harness `cntr_en` (INTERFACE.md). Admissible set: {2}. The range
mechanism (`LAT_MIN`, `LAT_MAX`, silent default S-07) is retained for experiments.

**A-04 Comparator semantics.**
* Readings: a level window `d = ((P - r) mod N) < w(n)`, or a start/end (set/reset) output.
* Figure 2 channel 1 is high in beat 0 of pulse cycle 0, before any rise event. This excludes a
  set/reset output that starts low.
* In steady state the two readings differ only in the wrap tail after a duty change (A-07).

**A-05 Phase-delay truncation.** *"the same comparison applies, but using only the most
significant (DC_RESN+1) bits"* gives `r = PD >> sh`. Forced.

**A-06 Fall point at reduced resolution.**
* Readings: (0) `MSB(PD) + MSB(duty)`; (1) `MSB(PD + duty)`.
* (1) produces an observed duty above `MSB(duty)/N` when low-order bits carry, which contradicts
  *"the observed duty cycle will be rounded down"*.
* Only (0) is admissible. `FALL_MODE = 1` is available for experiments.

**A-07 Wrap tail across a duty change.**
* *"compares this value to the current duty cycle"* supports the level reading: the tail of cycle
  `n` uses `duty(n)`.
* *"the pulse will start in one pulse cycle and end in the next"* treats the spanning pulse as one
  pulse defined where it starts: the tail of cycle `n` uses `duty(n-1)`.
* Neither sentence addresses a duty change at the boundary, so both readings are admissible.
  Treatment: when `duty(n) ≠ duty(n-1)` (detected as a blink switch or heartbeat step at the
  boundary), the beats `P < r` of cycle `n` are don't-care. Default S-02 (level).
* The condition is evaluated per hypothesis. The don't-care covers every tail beat of that cycle,
  a superset of the beats where the two readings differ.

**A-08 Blink/heartbeat alignment.** The pattern is stated (*"starts with X+1 pulses at A"*) but
not its alignment to CNTR_EN or EN. In the heartbeat figure BLINK_EN rises in pulse cycle 1 and
the X+1 = 2 cycles at A are drawn in cycles 2–3, so one A cycle beyond X+1 follows the enable.
Admissible alignments, each a hypothesis:
* **F0**: position 0 is the first pulse cycle that begins with `en_p = 1`;
* **F1**: F0 plus one additional A cycle;
* **P0**: position 0 is the pulse cycle in which `en_p` becomes 1;
* **R0 / R1**: position 0 is pulse cycle 0 / 1 after the counter starts, independent of EN.
  These are the literal reading: only BLINK_EN clearing is a documented reset.

With EN high before the counter starts (v1), F0 = P0 = R0 and F1 = R1. Default S-05 (F0).

**A-09 Heartbeat with A = B.** ToO: *"(This all assumes that DUTY_CYCLE_0.B_0 >
DUTY_CYCLE_0.A_0. If DUTY_CYCLE_0.B_0 < DUTY_CYCLE_0.A_0, the cycle is similar but with all the signs
reversed.)"*. The case A = B is outside the description. Treatment: in heartbeat mode with
A = B, every enabled running cycle is don't-care. Default S-03: the literal sequence A, A+s, A, ...,
because the first increase is stated unconditionally.

**A-10 Output while the phase counter is held.**
* EN = 0: *"the output is low if a PWM channel is disabled"* forces `pwm = INVERT` (forced for
  INVERT = 0 at all cycles, and for INVERT = 1 from comparator cycle `E`; X-06).
* EN = 1: no sentence states the output. The two documentation-derived readings are:
  * (i) an idle output, because no beat has occurred and the ToO figures draw `pwm_out_d` low
    before the first beat (the figures do not show PWM_EN);
  * (ii) the level comparator of A-04 applied to the held counter value 0, which both figures
    draw, giving an active output when `((0 - r) mod N) < w(A)`.
* Both readings agree when `((0 - r) mod N) >= w(A)`; the pin is then forced to INVERT from
  comparator cycle `E`. Otherwise the pin is don't-care and silent default S-01 (INVERT) applies.
* Before comparator cycle `E` the configuration in effect is not known (X-06), so an enabled
  channel is don't-care there.

**A-11 Heartbeat return dwell.** The figure ends after one A cycle of the return. *"returns to
A ... and the whole process repeats"* together with *"starts with X+1 pulses at A"* admits a return
dwell of X+1 (the process restarts at A) and 2(X+1) (the return point is held X+1, then the
restarted process holds A for X+1). Both are hypotheses. Default S-04 (X+1).

**A-12 start_cntr.** Not a documented signal. Unused for timing; REQ-25 is optional and off.

**A-13 Documentation errata.**
* Figure 1 labels the fourth beat 0x80; the increment 2^(15-10) = 0x20 gives 0x60. The label is
  taken as an erratum.
* "(mod 2^(DC_RESN+1))" in the full-resolution sentence is consistent only in MSB units (A-16).
* RM and HJ give a 27-bit divider; the harness port is 16-bit.
* PG says X and Y set the number of pulse cycles, while ToO and HJ say X+1 and Y+1. ToO and HJ,
  confirmed by the heartbeat figure, govern.

**A-14 Saturation.** Clamping is to 0x0000 / 0xFFFF. *"All other points ... are unaffected"* keeps
the descent on the lattice `A ± k*s`. Forced.

**A-15 Heartbeat units.** *"Y+1 units"* is read in 2^-16 units, like every duty register. The
reversal test compares the 16-bit values. Forced by *"internally represented as a 16-bit value"*.

**A-16 Comparator modulus.** All comparator arithmetic is on the (R+1)-bit values `P`, `r`, `w`
modulo N. Forced.

**A-17 CNTR_EN deassertion.**
* *"The PWM phase counter is reset whenever CFG.CNTR_EN is disabled"*; figure 1 shows the restart.
* For `LAT_MAX` cycles after the deassertion the output register still presents the last running
  comparator value, so the pin is undetermined in both layers. Afterwards A-10 applies.
* The blink counter is documented as reset only by BLINK_EN clearing, so the sequence after a
  restart is not determined (S-06). The counter restart itself follows REQ-04/05 (REQ-26).

**A-18 Attribution.** requirements.md §7.

**A-19 EN latency.** `en` on the harness port is `PWM_EN.EN_0.q`. *"take effect immediately"*
places the effect at the comparator in the same cycle, and REQ-05 adds one register:
`EN_LAT = 1`. Inside the REQ-12b window the exact latency is unobservable.

**A-20 EN change while running.** *"the shape of the following pulse may be unpredictable"*.
* The excused interval starts at the change and ends at the second rise beat after it. It
  therefore contains any pulse in progress and the entire following pulse, wrap tail included.
* Both layers are undetermined in the interval.
* `EN_CHANGE_DC = 0` removes the interval for experiments.

**A-21 Sequence after a disable while running.**
* Readings: restart at re-enable, resume from the held position, or free-run.
* R0/R1 hypotheses cover free-running.
* For the EN-referenced hypotheses (F0, F1, P0), once they have started and EN falls while the
  counter runs, the blink/heartbeat duty is not determined for the rest of the trace.
* Default S-06: restart at F0 alignment.

**A-22 Enabled channel with the counter held.** Treated in A-10. The argument rests on ToO
text and figures only: the disabled-channel sentence, the held counter value 0 drawn in both
figures, the `pwm_out_d` trace of figure 2, and the PG procedure order.

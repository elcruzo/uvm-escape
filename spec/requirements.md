# OpenTitan PWM: independent requirements (single channel, v1 scenario)

Source documents (the only ones consulted):
`artifacts/opentitan_pwm/master/doc/theory_of_operation.md` (ToO),
`doc/programmers_guide.md` (PG), `README.md` (RM), `data/pwm.hjson` (HJ),
`harness/INTERFACE.md` (port list / scenario). No RTL or DV sources were read.

## Notation

* `R` = `CFG.DC_RESN` (0..15), `sh = 15 - R`, `N = 2^(R+1)` (beats per pulse cycle),
  `C = CFG.CLK_DIV + 1` (clocks per beat).
* `MSB(x) = x >> sh` (the `R+1` most significant bits of a 16-bit value).
* `PD = PWM_PARAM_0.PHASE_DELAY_0`, `A = DUTY_CYCLE_0.A_0`, `B = DUTY_CYCLE_0.B_0`,
  `X = BLINK_PARAM_0.X_0`, `Y = BLINK_PARAM_0.Y_0`, `s = Y + 1`.
* `t` = core-clock cycle = trace line `t` (INTERFACE.md sampling convention: values *during*
  cycle `t`, consumed by the oracle at the rising edge ending cycle `t`; cycle 0 = first cycle after
  reset release). `E` = first cycle with synchronised `cntr_en == 1`.
* `en(t)` = `PWM_EN.EN_0.q` during cycle `t` (static in v1, per-cycle in v2);
  `en_p(t) = en(t - EN_LAT)`, default `EN_LAT = 1` (REQ-12b).
* `LAT` = total cycles from `E` until the pin shows beat 0 (default 2 = REQ-04 + REQ-05).
* Running index `k = t - E - LAT`; for `k >= 0`: `beat(k) = floor(k / C)`,
  `P(k) = beat mod N` (= `MSB(phase_ctr)`), pulse-cycle index `n(k) = floor(beat / N)`.
* `duty(n)` is the 16-bit internal `duty_cycle` in force in pulse cycle `n` (REQ-15..23).
* `w(n) = MSB(duty(n))`, `r = MSB(PD)`.
* `d(k) = [ ((P(k) - r) mod N) < w(n(k)) ]` (ideal active-high comparator output).
* Pin: `pwm(t) = INVERT ^ (en_p(t) & d(k))` for `k >= 0`; `pwm(t) = INVERT` (idle) for `k < 0`.

Bit `i` of the oracle's `req_viol` corresponds to REQ-(i+1). "Checked" says how the oracle
attributes a pin mismatch to the requirement (attribution is a heuristic; every mismatch sets
`spec_viol` regardless of attribution).

---

### Phase counter

**REQ-01 Beat period.**
HJ CFG.CLK_DIV: *"Sets the period of each PWM beat to be (CLK_DIV+1) input clock periods."*
ToO "PWM Phase Counter": *"f_beat = f_core_clk / (CLK_DIV+1)"*.
Math: beat `b` occupies exactly the clocks `k in [b*C, (b+1)*C)`; `d` is constant within a beat.
Checked: mismatch at a non-first clock of a beat (when `C > 1`).

**REQ-02 Phase increment.**
ToO "PWM Phase Counter": *"During each beat, the 16-bit phase counter increments by
2<sup>(16-DC_RESN-1)</sup> (modulo 65536)."* and *"the phase counter is also a 16-bit quantity"*.
Math: `phase_ctr(beat b) = (b * 2^sh) mod 2^16`, starting from 0; hence `MSB(phase_ctr) = b mod N`.
Checked: structurally (any violation shows as REQ-06/07/08 mismatch).

**REQ-03 Pulse cycle = wrap.**
ToO: *"Each PWM pulse cycle is divided into 2<sup>DC_RESN+1</sup> beats."*; *"A PWM pulse cycle
is completed each time the phase counter overflows to 0."*; *"Whenever the phase counter loops
back to zero, this marks the start of a new pulse cycle."* HJ CFG.CLK_DIV: *"the period between
output pulses is 2^(DC_RESN+1)*(CLK_DIV+1) times longer than the input clock period."*
Math: pulse cycle `n` = beats `[n*N, (n+1)*N)` = clocks `[n*N*C, (n+1)*N*C)`; period `N*C`.
Checked: mismatch on beat 0 of a pulse cycle `n >= 1`.

**REQ-04 Counter start latency.**
ToO (end of comparator section): *"the first beat (labeled "0") does not start for one clock
after CFG.CNTR_EN is asserted. This delay is typical, and reflects the fact that it takes exactly
one clock cycle for the phase counter to start"*; HJ CFG.CNTR_EN: *"Assert this bit to enable the
PWM phase counter."*
Math: beat 0 starts at cycle `E + 1` (comparator domain). Both doc waveforms confirm
(`sync(CNTR_EN)` rises at col 2 / col 1; first beat at col 3 / col 2).
Checked: mismatch during the first beat of pulse cycle 0 (together with REQ-05).

**REQ-05 Output register.**
ToO: *"There is a register pwm_out at the output pin, which adds an additional delay cycle before
the output pin. Thus, in addition to delay of the clock domain crossing, there is in total a
minimum two clock delay between the assertion of CFG.CNTR_EN and the rising edge of the first
output pulse."* Waveform: `pwm_out_q` = `pwm_out_d` delayed by one clock.
Math: `pwm(t) = INVERT ^ pwm_out_d(t-1)`; together with REQ-04, `LAT = 2`
(parameterised as `[LAT_MIN, LAT_MAX]`, see ambiguities A-03).

### Comparator and pulse shape

**REQ-06 Rising edge.**
ToO "PWM Comparators": *"the channel output rises when the phase counter equals
PWM_PARAM_0.PHASE_DELAY_0 ... In both cases, the transition occurs at the beginning of the beat.
When operating at lower resolution the same comparison applies, but using only the most
significant (DC_RESN+1) bits."* HJ PHASE_DELAY: *"Phase delay of the PWM leading edge, in units of
2^(-16) PWM cycles."*
Math: if `w(n) > 0`, `d` is 1 for the beat with `P = r` (start of the pulse).
Checked: mismatch in the beat `P == r` while `d == 1`.

**REQ-07 Falling edge.**
ToO: *"and falls when the phase counter equals PWM_PARAM_0.PHASE_DELAY_0 + duty_cycle
(mod 2<sup>(DC_RESN+1)</sup>)."*
Math: `d` is 0 in the beat with `P = (r + w(n)) mod N` (default FALL_MODE 0; A-06).
Checked: mismatch in that beat while `d == 0`.

**REQ-08 Pulse body / duty-cycle definition.**
ToO "Phase and Duty Cycle Representation": *"DC ≡ d/T"*, *"DC(x)=x/2^16"*; ToO: *"each channel has
a comparator which compares this value to the current duty cycle and phase value and generates
the appropriate pulse."*
Math: `d(k) = [((P - r) mod N) < w(n)]`, i.e. high for exactly `w(n)` of the `N` beats of the
window starting at `r`, low otherwise.
Checked: mismatch at any other in-window / out-of-window beat.

**REQ-09 Resolution (rounding down).**
ToO: *"the observed duty cycle will be rounded down to the next lowest multiple of
2<sup>-(CFG.DC_RESN+1)</sup> ... only the CFG.DC_RESN+1 most significant bits are relevant:
DC(x; DC_RESN) = MSB(x; DC_RESN+1) / 2^(DC_RESN+1)"*. HJ DC_RESN: *"only the (DC_RESN+1) most
significant bits of each phase or duty cycle register are relevant."*; HJ DUTY_CYCLE.A/B: *"The
actual precision is however limited to the (DC_RESN+1) most significant bits."*
Math: `r = PD >> sh`, `w = duty >> sh`; the low `sh` bits of PD and duty have no effect.
Checked (diagnostic): mismatch where the untruncated 16-bit comparison would give the observed value.

**REQ-10 Duty-cycle range (0 allowed, 100% impossible).**
ToO: *"Since 0≤d≤T, the duty cycle ranges from 0 to 1."* ... *"Thus the allowed duty cycle in
principle ranges from 0 to 99.998% (i.e. 1-(½)^16)."*
Math: `MSB(duty) = 0` ⇒ `d ≡ 0` for the whole pulse cycle (no pulse); since `w <= N-1`, every
enabled pulse cycle has at least one low beat (max DC `= 1 - 2^-(R+1)`).
Checked: mismatch in a pulse cycle with `w == 0`.

**REQ-11 Wrap-around pulse.**
ToO: *"If the combination of phase delay and duty cycle is larger than one pulse cycle, the pulse
will start in one pulse cycle and end in the next. In this case the comparator output will be high
at the beginning of each cycle, as seen in the example waveform below."* (channel 1 of the
waveform: high in the very first beat after CNTR_EN.)
Math: if `r + w > N`, `d = 1` for `P in [0, r + w - N)`, including in pulse cycle 0.
Checked: mismatch with `d == 1` and `P < r`.

**REQ-12 Channel enable.** (one req_viol bit; sub-clauses a–d)
(a) ToO: *"Clearing PWM_EN.EN_0 disables the channel, suppressing all output pulses."*; *"By
default the pulses are all active-high, meaning the output is low if a PWM channel is disabled."*
Math: `en_p(t) = 0` ⇒ `pwm(t) = INVERT` (for `k >= 0`; for `k < 0` REQ-14 already gives INVERT).
(b) ToO: *"Enabling PWM_EN.EN_0, or changing PWM_PARAM_0.PHASE_DELAY_0 is acceptable while the PWM
channel is enabled. Since these registers take effect immediately, the shape of the following
pulse may be unpredictable if they are changed while CFG.CNTR_EN is active"*; PG: *"These changes
will take place immediately, regardless of whether the phase_ctr is currently in the middle of a
pulse cycle."* Math: an EN change reaches the comparator in the same cycle and the pin one cycle
later through the pwm_out register (REQ-05): `en_p(t) = en(t-1)`. If `en_p` changes at `t0`
while the counter runs, the pin is unconstrained from `t0` until the first clock of the next beat
with `P = r` (the next rising edge, i.e. the "following pulse" is excused); `EN_CHANGE_DC`.
(c) ToO: *"Changes to PWM_EN.EN_0 bit have no effect on the timing of the pulses, as the phase_ctr
is common to all channels."* Math: `k`, `beat`, `P`, `n` do not depend on `en`.
(d) ToO "Standard Blink Mode": *"Typically multiple channels need to be configured to blink
synchronously ... This can be achieved by first disabling the desired PWM outputs using the
PWM_EN multi-register. Once the blink parameters have been configured for these channels, they
can be simultaneously re-enabled using a single write to PWM_EN."* (also PG). For that procedure
to synchronise channels, the blink/heartbeat sequence must not run while the channel is disabled.
Math (A-21): the sequence index restarts at 0 in the first pulse cycle that *begins* with
`en_p = 1` after any pulse cycle in which `en_p` was 0 at some clock.
Checked: mismatch while `en_p = 0` (and every don't-care window is tagged REQ-12).

**What the docs say about "channel enabled but counter not running".** Only indirectly: the counter
is held in reset while CNTR_EN is low (REQ-14), the comparator produces pulses only per beat, and
the second ToO waveform shows `pwm_out_d = 0` before the first beat (ch0 has PD = 0, DC = 9, so a
level comparator on a stopped counter at phase 0 would be high there, but the waveform shows it
low). The oracle therefore expects the idle level (INVERT) whenever the counter is not running,
whatever EN is (A-22). No sentence states this directly.

**REQ-13 Polarity.**
RM: *"By default the output pulses are active-high, however the polarity can also be inverted"*;
HJ INVERT: *"Write 1 to this bit to invert the output for each channel, so that the corresponding
output is active-low."*; HJ PHASE_DELAY: *"The leading edge will be the rising edge of the output
signal unless the corresponding INVERT bit is set."*
Math: `pwm = INVERT ^ (EN & d)`.
Checked: set together with the primary requirement whenever INVERT = 1.

**REQ-14 Counter idle while not enabled.**
ToO: *"The PWM phase counter is reset whenever CFG.CNTR_EN is disabled."*; HJ CNTR_EN: *"Clearing
this bit disables and resets the phase counter."* plus REQ-04/05 (no beat before `E+1`).
Math: for `k < 0` no pulse has started: `pwm(t) = INVERT` (checked per A-10 parameters).

### Duty-cycle source

**REQ-15 Blink disabled ⇒ constant A.**
HJ BLINK_EN: *"If cleared, the output duty cycle will remain constant at DUTY_CYCLE.A."*; ToO: *"By
default, the duty cycle of each channel is directly controlled by firmware, by writing the desired
PWM duty cycle to the DUTY_CYCLE_0.A_0 register."*; ToO: *"To enter heartbeat mode, assert both
BLINK_EN_0 and HTBT_EN_0."*
Math: `BLINK_EN = 0` ⇒ `duty(n) = A` for all `n` (HTBT_EN ignored).
Checked: additionally flagged on any mismatch when `BLINK_EN = 0, HTBT_EN = 1`.

**REQ-16 Standard blink.**
ToO "Standard Blink Mode": *"The sequence starts with BLINK_PARAM_0.X_0+1 pulses at
DUTY_CYCLE_0.A_0, followed by BLINK_PARAM_0.Y_0+1 pulses at DUTY_CYCLE_0.B_0, after which the
cycle repeats until blink mode is disabled."* HJ HTBT_EN / X / Y confirm.
Math: `BLINK_EN=1, HTBT_EN=0`: with `m = n - BLINK_START_DELAY` (default 0),
`duty(n) = A` if `m < 0` or `(m mod (X+Y+2)) < X+1`, else `B`.
Checked: mismatch where `d` under `duty(n)` differs from `d` under `A`.

**REQ-17 Heartbeat start.**
ToO "Heartbeat Mode": *"The sequence starts with BLINK_PARAM_0.X_0+1 pulses at
DUTY_CYCLE_0.A_0."*; *"In the heartbeat process, the duty cycle always starts at
DUTY_CYCLE_0.A_0"*.
Math: `duty(n) = A` for `m in [0, X]`.

**REQ-18 Heartbeat step.**
ToO: *"The duty cycle then increases by BLINK_PARAM_0.Y_0+1 units, and BLINK_PARAM_0.X_0+1 more
pulses are generated at the new duty cycle."* HJ HTBT_EN: *"in steps of (BLINK_PARAM.Y+1), with an
increment (decrement) once every (BLINK_PARAM.X+1) PWM cycles."*
Math: heartbeat point index `i = floor(m / (X+1))`; while ascending `v_{i+1} = v_i + s`
(16-bit units).

**REQ-19 Heartbeat reversal.**
ToO: *"The cycle repeats until the duty cycle ≥ DUTY_CYCLE_0.B_0, at which point the cycle is
reversed, decrementing with the same step-size and rate"*.
Math: `K = min{k >= 1 : A + k*s >= B}` = `max(1, ceil((B-A)/s))`; point `K` is held for X+1
pulses, then `v` decreases by `s` per X+1 pulses.

**REQ-20 Heartbeat return and repeat.**
ToO: *"... until the duty cycle once again returns to DUTY_CYCLE_0.A_0 and the whole process
repeats."*; RM: *"the internal duty cycle begins to decrement until it returns to the initial value,
at which point the cycle repeats"*.
Math: point sequence `k_i = j if j <= K else 2K - j`, `j = i mod 2K`; `v_i = A ± k_i*s`.
(A is held X+1 pulses on return, see A-11.)

**REQ-21 Heartbeat with B < A.**
ToO: *"If DUTY_CYCLE_0.B_0 < DUTY_CYCLE_0.A_0, the cycle is similar but with all the signs
reversed. For instance, the duty cycle is repeatedly decremented until reaching DUTY_CYCLE_0.B_0."*
Math: `K = ceil((A-B)/s)` (first `k` with `A - k*s <= B`), `v_i = A - k_i*s`.

**REQ-22 Heartbeat overshoot.**
ToO: *"it may slightly exceed DUTY_CYCLE_0.B_0 on the last step if the step-size does not evenly
divide the difference between duty cycles."*
Math: the extreme point is `A ± K*s` (not clamped to B).

**REQ-23 Heartbeat saturation.**
ToO: *"The duty cycle is never allowed to overflow or underflow, even if DUTY_CYCLE_0.B_0 is very
close to the minimum or maximum 16-bit value. If needed, the most extreme value in the duty_cycle
sequence is truncated to stay within the allowable 16-bit range. All other points in the heartbeat
sequence are unaffected by this truncation."*
Math: `duty(n) = clamp(v_i, 0, 0xFFFF)`, with `v_i` computed on the unclamped lattice.

**REQ-24 Duty changes only at pulse-cycle granularity.** (sequence restart on enable: REQ-12d)
HJ X/Y: *"(X+1) pulse cycles"*, *"every (X+1) PWM cycles"*; ToO blink text counts "pulses".
Math: `duty` is a function of `n` only (constant over the `N*C` clocks of a pulse cycle).
Checked: structurally (model); violations surface as REQ-16..23 mismatches.

### Optional

**REQ-25 start_cntr consistency (off by default, `CHECK_START_CNTR`).**
ToO: *"The PWM phase counter is reset whenever CFG.CNTR_EN is disabled."*
Math: `start_cntr(t) ⇒ cntr_en(t)`. The docs do not define the DUT signal `start_cntr`, so this is
only a weak, optional consistency check (A-12); the oracle never uses `start_cntr` for timing.

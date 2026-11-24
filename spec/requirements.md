# OpenTitan PWM: requirements for one channel

## 1. Sources and conventions

1.1 Sources. `artifacts/opentitan_pwm/master/doc/theory_of_operation.md` (ToO),
`doc/programmers_guide.md` (PG), `README.md` (RM), `data/pwm.hjson` (HJ), and
`harness/INTERFACE.md` (port list, scenario, sampling convention). No other source contributes
content. Quotes are verbatim with link markup removed, except: REQ-01 transliterates a LaTeX
formula; REQ-15 omits the `PWM_PARAM_0.` register prefix; REQ-24 quotes HJ fields
`PWM_PARAM.HTBT_EN` and `BLINK_PARAM.X`. These abbreviations do not alter meaning.

1.2 Verdict layers. The oracle (`spec/pwm_spec_oracle.sv`, `spec/pwm_spec_model.py`) reports
two independent verdicts.
* `spec_viol` / `req_viol`: the observed pin contradicts every admissible reading of the
  requirements below. Bit `i` of `req_viol` corresponds to REQ-(i+1).
* `silent_viol` / `silent_id`: the pin deviates from a default the oracle adopts where the
  documentation is silent (`spec/silent_defaults.md`, S-01..S-07). This is never a
  specification violation.
Readings and their admissibility are recorded in `spec/ambiguities.md`.

1.3 Notation.
* `R = CFG.DC_RESN`, `sh = 15 - R`, `N = 2^(R+1)` (beats per pulse cycle), `C = CFG.CLK_DIV + 1`.
* `MSB(x) = x >> sh`. `PD`, `A`, `B`, `X`, `Y` are PHASE_DELAY_0, DUTY_CYCLE_0.A_0/B_0, and
  BLINK_PARAM_0.X_0/Y_0. `s = Y + 1`.
* `t` is the core-clock cycle, equal to trace line `t` (values during cycle `t`; cycle 0 is the
  first cycle after reset release). `E` is the first cycle with `cntr_en = 1`.
* `LAT` is the number of cycles from `E` until the pin shows beat 0 (REQ-04 + REQ-05).
  `k = t - E - LAT`. For `k >= 0`: `beat = floor(k / C)`, `P = beat mod N`,
  `n = floor(beat / N)`.
* `duty(n)` is the 16-bit internal duty cycle in pulse cycle `n`. `w(n) = MSB(duty(n))`,
  `r = MSB(PD)`.
* `d(k) = [((P - r) mod N) < w(n)]` is the active-high comparator output (level reading).
* `en(t)` is `PWM_EN.EN_0.q` during cycle `t`. `en_p(t) = en(t - 1)` is the enable as seen at the
  pin (REQ-12b).
* `pwm(t) = INVERT ^ (en_p(t) & d(k))` for `k >= 0`.

## 2. Phase counter

**REQ-01 Beat period.** HJ CFG.CLK_DIV: *"Sets the period of each PWM beat to be (CLK_DIV+1) input
clock periods."* ToO "PWM Phase Counter": *"f_beat = f_core_clk / (CLK_DIV+1)"*.
Beat `b` occupies clocks `k ∈ [b*C, (b+1)*C)`; `d` is constant within a beat.

**REQ-02 Phase increment.** ToO: *"During each beat, the 16-bit phase counter increments by
2^(16-DC_RESN-1) (modulo 65536)."* `phase_ctr(b) = (b * 2^sh) mod 2^16`, so `MSB(phase_ctr) =
b mod N`. Covered structurally: a violation appears as a REQ-06/07/08 mismatch.

**REQ-03 Pulse cycle.** ToO: *"Each PWM pulse cycle is divided into 2^(DC_RESN+1) beats."*;
*"A PWM pulse cycle is completed each time the phase counter overflows to 0."*; *"Whenever the phase
counter loops back to zero, this marks the start of a new pulse cycle."* Pulse cycle `n` spans
clocks `[n*N*C, (n+1)*N*C)`.

**REQ-04 Counter start.** ToO: *"the first beat (labeled "0") does not start for one clock after
CFG.CNTR_EN is asserted. This delay is typical, and reflects the fact that it takes exactly one clock
cycle for the phase counter to start"*. Beat 0 starts at comparator cycle `E + 1`. Both ToO figures
agree.

**REQ-05 Output register.** ToO: *"There is a register pwm_out at the output pin, which adds an
additional delay cycle before the output pin. Thus, in addition to delay of the clock domain
crossing, there is in total a minimum two clock delay between the assertion of CFG.CNTR_EN and the
rising edge of the first output pulse."* `pwm(t)` reflects the comparator at `t - 1`.
Admissible latency set: `LAT = 2` (`LAT_MIN = LAT_MAX = 2`). Reasons:
(i) "exactly one clock cycle" and "an additional delay cycle" each fix one cycle;
(ii) "typical" in the same sentence is qualified by "exactly";
(iii) "minimum" refers to the rising edge of the first pulse, which occurs later than `E + 2`
whenever `MSB(PD) > 0`, and is satisfied by `LAT = 2`.
A latency below 2 contradicts every reading. A latency above 2 contradicts "exactly". The range
mechanism remains available (`LAT_MIN`, `LAT_MAX`).

**REQ-26 Counter restart.** ToO: *"The PWM phase counter is reset whenever CFG.CNTR_EN is
disabled."*; HJ CNTR_EN: *"Clearing this bit disables and resets the phase counter."* Figure 1
(second half) shows the counter restarting from 0 one cycle after `sync(CFG.CNTR_EN)` is
re-asserted. After re-assertion, REQ-04/05 apply again from the new `E`. The `LAT_MAX` cycles
after a deassertion are not determined (the output register still holds the last running value).

## 3. Comparator and pulse shape

**REQ-06 Rising edge.** ToO: *"the channel output rises when the phase counter equals
PWM_PARAM_0.PHASE_DELAY_0 ... In both cases, the transition occurs at the beginning of the beat. When
operating at lower resolution the same comparison applies, but using only the most significant
(DC_RESN+1) bits."* If `w(n) > 0`, `d = 1` in the beat with `P = r`.

**REQ-07 Falling edge.** ToO: *"and falls when the phase counter equals PWM_PARAM_0.PHASE_DELAY_0 +
duty_cycle (mod 2^(DC_RESN+1))."* `d = 0` in the beat with `P = (r + w(n)) mod N`. This uses
`FALL_MODE = 0`; ambiguities A-06 explains why `FALL_MODE = 1` is not admissible by default.

**REQ-08 Pulse body.** ToO: *"DC ≡ d/T"*, *"DC(x)=x/2^16"*, and *"each channel has a comparator
which compares this value to the current duty cycle and phase value and generates the appropriate
pulse."* `d(k) = [((P - r) mod N) < w(n)]`.

**REQ-09 Resolution.** ToO: *"the observed duty cycle will be rounded down to the next lowest
multiple of 2^-(CFG.DC_RESN+1)"*; HJ DC_RESN: *"only the (DC_RESN+1) most significant bits of each
phase or duty cycle register are relevant."* `r = PD >> sh` and `w = duty >> sh`.

**REQ-10 Duty-cycle range.** ToO: *"Since 0≤d≤T, the duty cycle ranges from 0 to 1."*; *"Thus the
allowed duty cycle in principle ranges from 0 to 99.998% (i.e. 1-(½)^16)."*; and
*"DC(x; DC_RESN) = MSB(x; DC_RESN+1)/2^(DC_RESN+1)"*.
* If `MSB(duty) = 0`, `d ≡ 0` over the pulse cycle.
* Every enabled pulse cycle has at least one inactive beat.

Admissibility: the formula gives `DC = 0` for `MSB(duty) = 0`. A 100% reading contradicts
"0 to 99.998%". A one-beat reading contradicts the formula. Hence every admissible reading gives
no pulse (ambiguities A-01).

**REQ-11 Wrap-around pulse.** ToO: *"If the combination of phase delay and duty cycle is larger than
one pulse cycle, the pulse will start in one pulse cycle and end in the next. In this case the
comparator output will be high at the beginning of each cycle"*. Figure 2 channel 1 shows the output
high in beat 0 of pulse cycle 0. If `r + w > N`, then `d = 1` for `P < r + w - N`.
Where `duty(n) ≠ duty(n-1)` (blink/heartbeat), the tail beats `P < r` of pulse cycle `n` are not
determined: the level reading uses `duty(n)`, and the start-to-end reading uses `duty(n-1)`
(ambiguities A-07; silent default S-02).

## 4. Enable, polarity, idle

**REQ-12 Channel enable.**
* (a) ToO: *"Clearing PWM_EN.EN_0 disables the channel, suppressing all output pulses."*; *"the
  output is low if a PWM channel is disabled."* If `en_p(t) = 0`, then `pwm(t) = INVERT`. This
  holds whether or not the counter is running.
* (b) ToO: *"Enabling PWM_EN.EN_0, or changing PWM_PARAM_0.PHASE_DELAY_0 is acceptable while the PWM
  channel is enabled. Since these registers take effect immediately, the shape of the following
  pulse may be unpredictable if they are changed while CFG.CNTR_EN is active"*; PG: *"These changes
  will take place immediately, regardless of whether the phase_ctr is currently in the middle of a
  pulse cycle."*
  * "Immediately" places the change at the comparator in the same cycle, and REQ-05 adds the
    output register: `en_p(t) = en(t-1)` (`EN_LAT = 1`).
  * After an `en_p` change while the counter runs, the pin is not determined from the change up to
    the second rise beat (`P = r`) after it. That interval contains the whole pulse following the
    change (`EN_CHANGE_DC = 1`).
* (c) ToO: *"Changes to PWM_EN.EN_0 bit have no effect on the timing of the pulses, as the phase_ctr
  is common to all channels."* `k`, `P` and `n` are independent of `en`.
* (d) ToO "Standard Blink Mode": *"This can be achieved by first disabling the desired PWM outputs
  using the PWM_EN multi-register. Once the blink parameters have been configured for these
  channels, they can be simultaneously re-enabled using a single write to PWM_EN."* The
  documentation does not fix where the blink/heartbeat sequence begins relative to the enable.
  Admissible alignments, tracked as hypotheses:
  * F0: from the first pulse cycle that begins enabled;
  * F1: F0 plus one additional A cycle, as the heartbeat figure admits;
  * P0: from the pulse cycle in which the enable arrives;
  * R0, R1: free-running from the counter start, ignoring EN, with zero or one additional A cycle.

  After a disable while the sequence runs, the sequence may restart, resume or continue. Blink
  and heartbeat duty values of the EN-referenced hypotheses are then not determined (S-06).

**REQ-13 Polarity.** RM: *"By default the output pulses are active-high, however the polarity can
also be inverted"*; HJ INVERT: *"invert the output for each channel, so that the corresponding output
is active-low."* `pwm = INVERT ^ (en_p & d)`.

**REQ-14 Output while the phase counter is held.** ToO: *"The PWM phase counter is reset whenever
CFG.CNTR_EN is disabled."*; ToO: *"the output is low if a PWM channel is disabled."* Both figures
draw the held counter value as 0.
* (a) If `en_p = 0`, then `pwm = INVERT`. This is forced for INVERT = 0 at every cycle. For
  INVERT = 1 it is forced from comparator cycle `E` (INTERFACE.md: all writes precede `cntr_en`).
* (b) If `en_p = 1` and the configuration is in effect, the admissible readings are an idle output
  and a level comparator on the held phase 0. They agree when `((0 - r) mod N) >= w(A)`, and then
  `pwm = INVERT` is forced. Otherwise the pin is not determined (silent default S-01).
* (c) PG enables a channel only after the frequency procedure has asserted CNTR_EN. No documented
  procedure enables a channel while the counter is held (exclusion X-07).

## 5. Duty-cycle source

**REQ-15 Blink disabled.** HJ BLINK_EN: *"If cleared, the output duty cycle will remain constant at
DUTY_CYCLE.A."*; ToO: *"To enter heartbeat mode, assert both BLINK_EN_0 and HTBT_EN_0."*
If BLINK_EN = 0, then `duty(n) = A`, and HTBT_EN has no effect.

**REQ-16 Standard blink.** ToO: *"The sequence starts with BLINK_PARAM_0.X_0+1 pulses at
DUTY_CYCLE_0.A_0, followed by BLINK_PARAM_0.Y_0+1 pulses at DUTY_CYCLE_0.B_0, after which the cycle
repeats until blink mode is disabled."* At sequence position `m >= 0`:
`duty = A` if `(m mod (X+Y+2)) < X+1`, else `B`. The alignment of `m` is given in REQ-12d.

**REQ-17 Heartbeat start.** ToO: *"The sequence starts with BLINK_PARAM_0.X_0+1 pulses at
DUTY_CYCLE_0.A_0."* `duty = A` for `m ∈ [0, X]`.

**REQ-18 Heartbeat step.** ToO: *"The duty cycle then increases by BLINK_PARAM_0.Y_0+1 units, and
BLINK_PARAM_0.X_0+1 more pulses are generated at the new duty cycle."* While ascending, each point
is `s` above the previous one (16-bit units) and is held `X+1` pulse cycles.

**REQ-19 Heartbeat reversal.** ToO: *"The cycle repeats until the duty cycle ≥ DUTY_CYCLE_0.B_0, at
which point the cycle is reversed, decrementing with the same step-size and rate"*.
For `B > A`: `K = ceil((B-A)/s)`. Point `K` is held `X+1` pulse cycles, then the duty decreases
by `s` per `X+1` pulse cycles. For `A = B` the documentation excludes the case (*"This all assumes
that B > A"*), and the duty sequence is not determined (S-03).

**REQ-20 Heartbeat return.** ToO: *"until the duty cycle once again returns to DUTY_CYCLE_0.A_0 and
the whole process repeats."* The process repeats from A. The return dwell at A is either `X+1`
or `2(X+1)` pulse cycles. Both are admitted as hypotheses (ambiguities A-11; S-04).

**REQ-21 Heartbeat with B < A.** ToO: *"If DUTY_CYCLE_0.B_0 < DUTY_CYCLE_0.A_0, the cycle is similar
but with all the signs reversed."* `K = ceil((A-B)/s)`, with points `A - k*s`.

**REQ-22 Heartbeat overshoot.** ToO: *"it may slightly exceed DUTY_CYCLE_0.B_0 on the last step if the
step-size does not evenly divide the difference between duty cycles."* The extreme point is
`A ± K*s`, not B.

**REQ-23 Heartbeat saturation.** ToO: *"If needed, the most extreme value in the duty_cycle sequence
is truncated to stay within the allowable 16-bit range. All other points in the heartbeat sequence
are unaffected by this truncation."* `duty = clamp(A ± k*s, 0, 0xFFFF)` on the unclamped lattice.

**REQ-24 Pulse-cycle granularity.** HJ PWM_PARAM.HTBT_EN: *"with an increment (decrement) once every
(BLINK_PARAM.X+1) PWM cycles"*; HJ BLINK_PARAM.X: *"will pulse at duty cycle A for (X+1) pulse
cycles"*. `duty` is constant within a pulse cycle. Covered structurally through REQ-16..23.

**REQ-25 start_cntr consistency (optional, `CHECK_START_CNTR = 0`).** ToO: *"The PWM phase counter
is reset whenever CFG.CNTR_EN is disabled."* `start_cntr(t) ⇒ cntr_en(t)`. The documentation
does not define `start_cntr`; the oracle never uses it for timing.

## 6. Exclusions

The following documented statements are outside the modelled scenarios: static configuration,
`cntr_en` rising once (v1) or toggling, `en` per cycle (v2), and a single channel. With
`CHECK_CFG_STABLE = 1`, any change of a static configuration input while `cntr_en = 1` makes every
later cycle undetermined in both layers.

* **X-01** ToO: *"changes to CFG.CLK_DIV or CFG.DC_RESN only take effect when CFG.CNTR_EN is
  disabled."* Static configuration only.
* **X-02** ToO: *"changes to the BLINK_PARAM_0 register or to the register field
  PWM_PARAM_0.HTBT_EN_0 only take effect when the PWM_PARAM_0.BLINK_EN_0 is deasserted."*
  Static configuration only.
* **X-03** ToO: *"This counter is reset whenever PWM_PARAM_0.BLINK_EN_0 is cleared. In other words,
  changing the blink behavior requires first halting the blink pattern, and the pattern starts from
  the beginning whenever the blink enable bit is reasserted."* BLINK_EN is static.
* **X-04** ToO: *"Changes to the duty cycle register DUTY_CYCLE_0.A_0 may also be effective
  immediately, but only when blinking is disabled."*; ToO, PHASE_DELAY: *"these registers take
  effect immediately"*; PG: *"These changes will take place immediately"*. Only the EN part is
  modelled (REQ-12b). A, PHASE_DELAY and INVERT are static.
* **X-05** HJ `pwm` output: *"though this output is always enabled, there is a formal set of enable
  pins (pwm_en_o)"*. The `pwm_en_o` pins are not on the harness port list.
* **X-06** HJ reset values (CNTR_EN 0, EN 0, DC_RESN 7, CLK_DIV 0x8000, A = B = 0x7fff) and REGWEN
  locking. These are not observable through the harness ports. Before `E` the configuration
  in effect is not known (REQ-14a/b treat it as such).
* **X-07** PG ordering: the frequency procedure asserts CNTR_EN, and the channel procedure ends
  with *"Set PWM_EN.EN_0 to turn the channel on."* No documented procedure enables a channel
  while the counter is held. The resulting state is S-01.
* **X-08** Multi-channel statements: the shared phase counter across channels and synchronous
  blinking of several channels. Single-channel harness. REQ-12c/d retain the single-channel
  consequences.

## 7. Attribution

On a specification violation, `req_viol` receives the requirement tags of every hypothesis that
died in that cycle. The tags come from a priority classification:
idle/held (REQ-14), disabled (REQ-12), first beat (REQ-04/05, plus REQ-26 after a restart),
blink/heartbeat source (REQ-16..23, only when the source changes the expected bit), zero width
(REQ-10), rise beat (REQ-06), fall beat (REQ-07), wrap tail (REQ-11), pulse body (REQ-08).
REQ-01, REQ-03, REQ-09, REQ-13 and REQ-15 are added as context tags. REQ-02 and REQ-24 are
covered structurally. Under `STRICT = 1`, deviations that rest only on a silent default carry no
heartbeat tag for A = B.

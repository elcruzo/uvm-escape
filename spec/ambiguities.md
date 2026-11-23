# Ambiguities, underspecified points and doc errata

Each entry: the doc text involved, the possible readings, the oracle default, and whether it is a
parameter of `pwm_spec_oracle` (and the same-named key in `pwm_spec_model.py`). All entries were
resolved from the documentation alone (no RTL/DV consulted).

| ID | Topic | Default | Parameter |
|----|-------|---------|-----------|
| A-01 | duty 0 (rise == fall) | constant low | no (forced by DC formula) |
| A-02 | 100% duty possible? | no; max `1-2^-(R+1)` | no (stated) |
| A-03 | latency CNTR_EN to pin | exactly 2 | `LAT_MIN`, `LAT_MAX` |
| A-04 | level vs set/reset comparator | level (window) | partially (`WRAP_MODE`) |
| A-05 | phase delay "rounded down" | `MSB(PD)` truncation | no |
| A-06 | fall point at low resolution | `MSB(PD)+MSB(duty)` | `FALL_MODE` |
| A-07 | wrap pulse across a duty change | current-cycle duty | `WRAP_MODE` |
| A-08 | blink sequence start | pulse cycle 0 is first of X+1 | `BLINK_START_DELAY` |
| A-09 | heartbeat A == B | literal: A, A+s, A, ... | `HB_EQ_MODE` |
| A-10 | idle pin before counter runs | low (INVERT=0) / high from E+1 (INVERT=1) | `CHECK_IDLE`, `CHECK_IDLE_INV` |
| A-11 | heartbeat endpoint dwell | X+1 at top and at A | no |
| A-12 | meaning of `start_cntr` | undefined; unused | `CHECK_START_CNTR` (off) |
| A-13 | doc errata | see below | no |
| A-14 | saturation value / path after it | 0xFFFF/0, lattice kept | no |
| A-15 | heartbeat step units and compare width | 16-bit units, full 16-bit compare | no |
| A-16 | `mod 2^(DC_RESN+1)` at full resolution | read as MSB arithmetic | no |
| A-17 | CNTR_EN deassertion / mid-run writes | out of v1 scope | no |
| A-18 | req_viol attribution | heuristic | no |
| A-19 | EN latency to the pin | 1 cycle | `EN_LAT` |
| A-20 | EN change while running ("unpredictable") | don't care until next rise | `EN_CHANGE_DC` |
| A-21 | blink sequence vs EN | restart at first fully enabled pulse cycle | partially (`BLINK_START_DELAY`) |
| A-22 | output when enabled but counter stopped | idle (INVERT) | `CHECK_IDLE*` |
| A-23 | independence breach disclosure | see entry | n/a |

---

**A-01 duty_cycle == 0 (rise and fall in the same beat).**
ToO says the output "rises when phase == PD" and "falls when phase == PD + duty_cycle". For
`MSB(duty) = 0` both happen in the same beat. Possible readings: (a) no pulse (0%); (b) set wins,
so the output stays high for a whole cycle (100%); (c) a one-beat glitch.
The ToO formula `DC(x; DC_RESN) = MSB(x; DC_RESN+1)/2^(DC_RESN+1)` and "0 ≤ d ≤ T, ranges from 0"
give 0, so **(a) is adopted** (window semantics, REQ-10). This is treated as forced, so there is
no parameter. The same applies to any `duty < 2^sh` at reduced resolution ("rounded down").

**A-02 Is a full 100% output possible?**
"allowed duty cycle in principle ranges from 0 to 99.998%". At resolution R the maximum is
`(N-1)/N`, so an enabled channel always has at least one inactive beat per pulse cycle. Adopted
as stated. Note that the PHASE_DELAY doc and the heartbeat saturation text never say "100%" either.

**A-03 Latency from synchronised CNTR_EN to the first beat and to the pin.**
ToO: "first beat ... does not start for one clock after CFG.CNTR_EN is asserted ... it takes
exactly one clock cycle", "a register pwm_out at the output pin, which adds an additional delay
cycle", "in total a **minimum** two clock delay". Readings: exactly 2 (the two waveforms show 2);
or "≥ 2" with unspecified extra delay. Also, "asserted" could mean the raw register write rather
than `sync(CNTR_EN)`. The waveforms label `sync(CFG.CNTR_EN)`, so the oracle counts from the
first cycle of the harness's synchronised `cntr_en`.
Note that "minimum" is consistent with exactly 2. The first *rising edge* of an output is later
than 2 cycles whenever PHASE_DELAY > 0, so "minimum two clock delay ... to the rising edge of the
first output pulse" is a lower bound over all configurations, not slack in the pipeline.
**Default: exactly 2** (`LAT_MIN = LAT_MAX = 2`). The default comes from "exactly one clock cycle"
plus "an additional delay cycle" and both waveforms, not from the lead's brief (the brief's
example value has been disregarded as requested; it happens to be the same number). A range `[LAT_MIN, LAT_MAX]` can be set: the pin
must then match the model under some single latency L in that range for the whole trace
(candidate elimination). The 1+1 split between counter start and pin register can't be observed
at the pin, so only the sum is a parameter.

**A-04 Level comparator vs. edge-triggered set/reset.**
The "rises when ... equals / falls when ... equals" wording suggests an S/R flop. The waveform
(channel 1, PD=15, DC=3 at R=3) shows `pwm_out_d` already high in beat 0 of the first pulse cycle,
before any "rise" event. An S/R flop starting at 0 could not do that. **Adopted: level/window
semantics** `d = ((P - r) mod N) < w`, consistent with "compares this value to the current duty
cycle and phase value". The two readings only differ when the duty changes between pulse cycles
(A-07) and at start-up (resolved by the waveform).

**A-05 "Rounded down" for the phase delay.**
"Rounded down" is said only of the duty cycle. For phase, the ToO says only "the same comparison
applies, but using only the most significant (DC_RESN+1) bits". **Adopted: `r = PD >> sh`**
(truncation = floor). Rounding to nearest is not supported by any text. No parameter.

**A-06 Fall point at reduced resolution: `MSB(PD) + MSB(duty)` vs `MSB(PD + duty)`.**
"falls when the phase counter equals PD + duty_cycle (mod ...) ... using only the most significant
bits" can be read as truncating each operand (mode 0) or truncating the 16-bit sum (mode 1). The
two differ when the discarded low bits of PD and duty carry into the kept bits. For example, R=0,
PD=0x4000, duty=0x4000 gives 0% in mode 0 and 50% in mode 1. Mode 1 breaks the "observed duty
cycle rounded down to a multiple of 2^-(R+1)" statement (the observed duty can round *up*).
**Default FALL_MODE = 0.** FALL_MODE = 1 is available.

**A-07 Wrap-around pulse when the duty changes at a pulse-cycle boundary (blink/heartbeat).**
A pulse that starts in cycle n and ends in n+1 ("the pulse will start in one pulse cycle and end
in the next") can have its tail governed by duty(n), the duty of the cycle in which it started
(S/R reading), or by duty(n+1), the current comparator input (level reading).
**Default WRAP_MODE = 0 (level, duty(n+1)).** WRAP_MODE = 1 marks every tail beat where the
two readings disagree as don't-care. The first pulse cycle is always level (waveform).

**A-08 Where the blink / heartbeat sequence starts.**
The blink text says the sequence "starts with X+1 pulses at A". In the heartbeat waveform,
BLINK_EN rises in pulse cycle 1 and the X+1 = 2 pulses at A are cycles 2–3, so the sequence starts
at the first *full* pulse cycle after enable. In the v1 scenario, blink is enabled before the
counter starts, so pulse cycle 0 is the first full cycle. However, an implementation that, say,
counts from a cycle-end event could spend X+2 pulses at A first.
**Default BLINK_START_DELAY = 0** (cycle 0 is the first of the X+1). Any number of extra A pulses
can be set. "Pulse" is read as "pulse cycle" (HJ: "(X+1) pulse cycles", "(X+1) PWM cycles"),
including cycles where the effective duty is 0.

**A-09 Heartbeat with A == B.**
The doc only covers B > A and B < A. Readings: (0) literal text: "starts with X+1 pulses at A. The
duty cycle **then increases** by Y+1 ... repeats until duty ≥ B". The first step is unconditional,
giving A, A+s, A, A+s, ... (period 2(X+1)). (1) the target is already reached, so the duty stays at A.
(2) undefined.
**Default HB_EQ_MODE = 0 (literal).** 1 = constant A, 2 = whole trace don't-care.
The same literal rule (reversal is tested only after a step) also decides the case B ≤ A + s.

**A-10 Pin value before the counter runs; reset value; when INVERT takes effect.**
The docs say "the output is low if a PWM channel is disabled" (active-high default), and that
INVERT makes the output active-low. They do not give the pin's reset value or say exactly when a
written INVERT reaches the pin. The harness says all config writes precede `cntr_en`, but the order
of the CDC paths is not documented.
**Defaults:** `CHECK_IDLE = 1`: with INVERT = 0 the pin must be 0 from the first post-reset cycle
until the first pulse. `CHECK_IDLE_INV = 1`: with INVERT = 1 the pin must be 1 for
`E+1 <= t < E+LAT` and is don't-care before `E+1`. Both can be turned off.

**A-11 Heartbeat dwell at the endpoints.**
The waveform shows the top point (23) held for X+1 = 2 pulses. It is cut off after the return to
A (cycle 18 shows a single A pulse), so it does not show whether A is held X+1 or 2(X+1) pulses
on return. "The whole process repeats" plus "starts with X+1 pulses at A" gives
**X+1 (adopted)**. No parameter; this is a candidate to add if a DUT disagrees.

**A-12 `start_cntr`.**
This DUT/TB-reported signal (`clr_phase_cntr`) is not defined in the docs. The oracle never uses it
for timing. Optional REQ-25 (`CHECK_START_CNTR`, default 0) only checks that it is not asserted
while `cntr_en` is low ("counter is reset whenever CNTR_EN is disabled"). A stronger
"start_cntr pulses exactly at E" check would rely on undocumented semantics and is not provided.

**A-13 Documentation errata / inconsistencies found.**
* Clock-divider waveform (CLK_DIV=2, DC_RESN=10): the phase_ctr labels read 0x00, 0x20, 0x40,
  **0x80**. With an increment of 2^(15-10) = 0x20 the 4th beat must be 0x60. Treated as a label typo.
* The comparator text writes "PD + duty_cycle (mod 2^(DC_RESN+1))" while discussing the
  DC_RESN == 15 case on the 16-bit counter. This only makes sense in MSB units (A-16).
* RM/README call the divider 27-bit (HJ CLK_DIV is bits 26:0). The harness port is 16-bit,
  which is fine for the small harness values.
* The PG says "Set BLINK_PARAM_0.X_0 ... to set the number of pulse cycles respectively spent at
  duty cycle A and duty cycle B", while ToO/HJ say X+1 and Y+1 pulses. The oracle follows the
  "+1" text (ToO and HJ agree, and the heartbeat waveform confirms X+1).
* HJ X field: "will be incremented (or decremented) every (X+1) cycles" says "cycles", which is
  read as pulse cycles (HJ HTBT_EN: "every (BLINK_PARAM.X+1) PWM cycles").

**A-14 Saturation value and the path after truncation.**
"the most extreme value ... is truncated to stay within the allowable 16-bit range": the value is
clamped to 0xFFFF / 0x0000, not to the largest value representable at resolution R (the two are
the same after MSB truncation). "All other points ... unaffected": the descent uses the original
lattice `A + k*s`, not `0xFFFF - s`. Adopted as stated. No parameter.

**A-15 Heartbeat step units and comparison precision.**
"increases by Y+1 units" is read as 16-bit units (2^-16 of a cycle, as for all duty registers),
so at low resolution several consecutive points can map to the same observed duty. The reversal
test `duty ≥ B` uses the full 16-bit values, not the MSBs. Both choices follow from "internally
represented as a 16-bit value" and "the observed duty cycle will be rounded down". No parameter.

**A-16 Modular arithmetic of the comparator.**
"(mod 2^(DC_RESN+1))" is read as: all comparator arithmetic is on the (R+1)-bit MSB values
`P, r, w` modulo N. With this reading the full-resolution case coincides with 16-bit arithmetic.

**A-17 Out of v1 scope.**
Runtime changes (CNTR_EN deassertion, writes while running: "the shape of the following pulse may
be unpredictable") are not modelled. If `cntr_en` drops, the oracle simply resets its model and
the idle check resumes. The latency of the pin returning to idle is not specified.

**A-18 req_viol attribution (oracle design choice, not a spec gap).**
`spec_viol` is exact. Attributing a mismatch to one REQ is a priority heuristic:
idle → disabled → first beat (REQ-04/05) → blink/heartbeat source (only if the blink duty changes
the expected bit) → zero width → rise beat → fall beat → wrap tail → pulse body. REQ-01, 03, 09,
13 and 15 are added as extra tags. REQ-02 and REQ-24 are covered only structurally.

**A-19 Latency from PWM_EN.EN_0 to the pin.**
ToO: the registers "take effect immediately"; there is "a register pwm_out at the output pin".
`en` on the harness port is the core-domain register value (`.q`), so the comparator is gated in
the same cycle and the pin follows one cycle later. **Default EN_LAT = 1**, parameterised (0..8).
With a latency range (`LAT_MIN < LAT_MAX`), EN timing shifts together with the candidate
latency (the oracle evaluates EN in each candidate's stream domain).

**A-20 Enabling/disabling a channel mid-pulse-cycle.**
The docs say this is "acceptable" but that "the shape of the following pulse may be unpredictable
... this glitch in a single pulse". They do not say which pulse, or how long the excused region
is. **Default EN_CHANGE_DC = 1**: from the first pin cycle affected by the change until the first
clock of the next rise beat (`P = r`), the pin is don't-care; the pulse from that rise onward is
fully checked. EN_CHANGE_DC = 0 makes the change exact (gating takes effect EN_LAT cycles after
`en` changes, mid-beat if necessary). Other readings, not provided: excuse the whole current
and next pulse cycle, or excuse nothing but forbid only "extra" pulses. The same text covers
PHASE_DELAY and DUTY_CYCLE.A writes while running. Those are not ports that can change in v1/v2,
so they are not modelled.

**A-21 Blink/heartbeat sequence vs channel enable.**
The docs reset the blink counter only on BLINK_EN clear ("This counter is reset whenever
PWM_PARAM_0.BLINK_EN_0 is cleared"), but they present PWM_EN as the way to *synchronise* blinking
channels. That only works if the sequence is held or restarted while the channel is disabled.
Readings: (a) the sequence restarts when the channel is re-enabled (adopted); (b) the sequence
free-runs regardless of EN (then the documented synchronisation procedure would only work through
the BLINK_EN rewrite it includes); (c) the sequence is held (paused) while disabled and resumes.
**Adopted (a)**: the sequence index is 0 in the first pulse cycle that begins with `en_p = 1` after
a pulse cycle in which `en_p` was 0 at any clock. Cycles before that use A, which matches the
heartbeat waveform where the sequence starts at the first full pulse cycle after BLINK_EN rises.
In v1 (EN static 1) all readings coincide. (b) and (c) are not parameterised: **flag for v2**.

**A-22 Output when the channel is enabled but the counter is not running.**
No sentence covers it. Indirect evidence: the counter is "reset" (not running) while CNTR_EN is low.
The second ToO waveform shows `pwm_out_d = 0` before the first beat for ch0 (PD = 0, DC = 9), where
a level comparator on a counter held at 0 would be high. The idle-level reading is therefore
adopted: pin = INVERT until the first beat reaches the pin (REQ-14, `CHECK_IDLE`,
`CHECK_IDLE_INV`). The alternative (enabled channel compares against the stopped counter at
phase 0, so the pin can be active before CNTR_EN) is not supported by the docs. It can be
neutralised with `CHECK_IDLE = CHECK_IDLE_INV = 0`, which makes every pre-start cycle don't-care.

**A-23 Independence breach (disclosure).**
After the A-10/A-22 defaults had been chosen and implemented, I followed INTERFACE.md's pointer to
`docs/SELF_REVIEW_01.md`, which is not on the allowed-source list. It contains one RTL-derived
sentence relevant here: under the config-before-enable order, master RTL drives the pin active
before CNTR_EN rises. Nothing was changed because of it: the A-10/A-22 defaults predate that read
and stay doc-derived. Expect the oracle (with `CHECK_IDLE = 1`) to flag that RTL behaviour in v1
traces as an REQ-14 violation of the doc-derived idle reading. Its spec status is exactly
ambiguity A-22. No other RTL/DV content was read. `tools/trace.py` (trace format only) was read
at the lead's request.

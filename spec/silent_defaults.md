# Silent defaults

## 1. Purpose

1.1 A silent default is a value or behaviour the oracle adopts where the documentation is silent,
or where it explicitly excludes the case. A deviation from a silent default sets `silent_viol`
and the matching bit of `silent_id` (`silent_id[i]` ⇔ S-(i+1)). It never sets `spec_viol`.

1.2 The default reading is hypothesis 0 (alignment F0, return dwell X+1) at latency `LAT_MIN`.
Every don't-care in that hypothesis is filled by the defaults below.

1.3 A cycle records a silent deviation when the pin differs from the default reading and the
specification layer does not report a violation in that cycle. `silent_id` receives:
* the default(s) that filled the don't-care in that cycle (S-01, S-02, S-03, S-06); and
* if hypothesis 0 is dead while other hypotheses survive, the hypothesis dimensions in which the
  survivors differ from hypothesis 0 (S-04 dwell, S-05 alignment, S-07 latency). Several bits are
  set when the survivors differ in several dimensions.

1.4 With `STRICT = 1`, the default reading is the only reading and its deviations set `spec_viol`.

## 2. Defaults

| Id | Default | Why the documentation is silent | Related |
|----|---------|---------------------------------|---------|
| S-01 | While the phase counter is held and `en_p = 1`, `pwm = INVERT`. | No sentence states the output of an enabled channel whose counter is held. The disabled-channel sentence covers EN = 0 only. A level comparator on the held phase 0 is active when `((0 - r) mod N) < w(A)`, while an idle output is not. PG never enables a channel before CNTR_EN (X-07). | REQ-14b, A-10 |
| S-02 | The wrap-around tail of pulse cycle `n` (`P < r`) uses `duty(n)` (level reading). | Two sentences point different ways. *"compares this value to the current duty cycle"* supports duty(n). *"the pulse will start in one pulse cycle and end in the next"* describes one pulse spanning two cycles, which supports the duty of the cycle in which the pulse started, duty(n-1). The text does not cover a duty change across the boundary. | REQ-11, A-07 |
| S-03 | Heartbeat with A = B: the sequence is A, A+s, A, ... (the first step is unconditional). | ToO describes B > A and B < A only (*"This all assumes that B > A"*). | REQ-19, A-09 |
| S-04 | The heartbeat holds A for X+1 pulse cycles on return. | The heartbeat figure ends after one A cycle of the return dwell. *"returns to A ... and the whole process repeats"*, together with *"starts with X+1 pulses at A"*, admits X+1 and 2(X+1). | REQ-20, A-11 |
| S-05 | The blink/heartbeat sequence starts in the first pulse cycle that begins with the channel enabled (alignment F0). | The text gives the pattern but not its alignment to CNTR_EN or EN. The heartbeat figure shows one A cycle beyond X+1 after BLINK_EN. Only BLINK_EN clearing is documented as a reset. | REQ-12d, REQ-16, REQ-17, A-08, A-21 |
| S-06 | After a disable while running, or a CNTR_EN deassertion, the sequence restarts at F0 alignment. | Only BLINK_EN clearing is documented as resetting the blink counter. Restart, resume and continue are all admissible. | REQ-12d, REQ-26, A-21 |
| S-07 | Latency `LAT_MIN` when `LAT_MIN < LAT_MAX`. | Applies only when a latency range is configured. The default range is `[2, 2]` (REQ-05). | REQ-04, REQ-05, A-03 |

## 3. Cycles that are undetermined in both layers (no default)

3.1 The excused interval after an EN change while running (REQ-12b). The documentation states
that the shape is unpredictable.

3.2 The `LAT_MAX` cycles after a CNTR_EN deassertion (REQ-26).

3.3 Cycles before comparator cycle `E` with `en_p = 0` and INVERT = 1. The time at which the INVERT
write takes effect is not given (X-06).

3.4 All cycles after a static configuration input changes while `cntr_en = 1`
(`CHECK_CFG_STABLE`, X-01..X-04).

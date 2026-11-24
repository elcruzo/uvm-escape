<!-- DRAFT — NOT POSTED. Correction to follow-up comment 1 on lowRISC/opentitan#32615.
     Source: docs/SELF_REVIEW_02.md, Section 7 (a re-check of the comment against the data).
     The live comment was compared with the stored text on 2026-11-24: identical. -->

Corrections to my follow-up comment above. I re-checked it against the data and five statements
were wrong or too narrow. The issue description itself is unchanged, and the same caveats apply
(reduced Verilator environment, unmodified monitor and scoreboard classes, traces from the
unmodified `pwm_core`; not reproduced in the dvsim bench).

1. **Item 4 (start-up, `DUTY_CYCLE` at its reset value).** The rejection needs `DC_RESN >= 1`.
   With `DC_RESN = 0` that configuration is accepted in our environment.
2. **Item 2 (heartbeat with `A == B`).** "Observable only for `A = B = 0`, `X = Y = 0xFFFF`" is
   true only among the value pairs `pwm_perf_vseq` draws. Other heartbeat configurations with
   `A == B` are also rejected in our environment, for example `A = B = 0x4000`, `X = 4`,
   `Y = 0x3fff`. In the `pwm_perf` case the fatal came 65538 pulse cycles after the enable, not
   "about 65545".
3. **Item 1 (blink and heartbeat).** Both cases are wider than I wrote.
   - First case: it also occurs with the expectation three items ahead when the shorter of
     `BLINK_PARAM.X` and `Y` is 3 to 6, without the top phase-delay bit set, and we saw it at 4
     core clocks per pulse cycle as well as at 2.
   - Second case: it applies when the shorter of `X` and `Y` is 0, 1 or 2, not only 0. One of our
     two examples fails when the four-item window expires, not through the resynchronisation at
     lines 314-321.
4. **Item 3 (the public regression report).** I wrote that the February 2025 report on
   reports.opentitan.org "predates this scoreboard". That is not established. What the report
   shows is that it was produced with the earlier scoreboard (its mismatch is reported at
   `pwm_scoreboard.sv:251` with severity `UVM_ERROR`). It still cannot test the predictions.
5. **Item 3 (rates).** For completeness, the estimate for `pwm_rand_output` is a range of about 1
   to 4 in 10000 seeds, and `pwm_heartbeat_wrap`, which I did not mention, is estimated at about
   2 to 7 in 10000. These remain estimates from reading the sequences, not measurements.

The question in item 3 stands: if the current nightly shows no intermittent "did not MATCH"
failures in `pwm_perf`, `pwm_phase` or `pwm_stress_all`, then our environment or our estimates
are wrong, and we would be glad to know.

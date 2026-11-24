Follow-up, with the same caveats as the report above (reduced Verilator environment, unmodified
monitor and scoreboard classes, traces from the unmodified `pwm_core`; not reproduced in the
dvsim bench).

1. The change suggested above addresses only the late-enable case. We have since found further
   cases in which the unmodified scoreboard raises "did not MATCH" on correct DUT output, with
   `PWM_EN` written *before* the fifth item, and the suggested change does not affect them:
   - Blink and heartbeat at `CLK_DIV=0, DC_RESN=0`: the scoreboard starts its blink count at
     the `PWM_EN` address phase (lines 165-167) and counts every monitor item (568-574),
     including idle items that precede the DUT-side enable. When it is about four or more items
     ahead, the four-item window re-armed at line 571 expires while the DUT is still in the
     previous blink phase, and line 384 fires. With a phase delay whose top bit is set this
     happened in our runs for `BLINK_PARAM` values of any size (for example `X=7, Y=11`,
     duty cycles `0x4000`/`0xC000`, phase delay `0xAAAA`, as in `pwm_phase_vseq`), when the
     enable took effect an even number of core cycles (8 or more) after `CNTR_EN` and four
     cycles after its address phase.
   - Blink with `BLINK_PARAM.X = 0` or `Y = 0`: the expectation leaves the one-cycle phase on
     an item that precedes the DUT-side enable; the later resynchronisation (lines 314-321)
     reloads the counter of the wrong phase. Seen at `CLK_DIV`/`DC_RESN` giving 2, 4 and 8
     core clocks per pulse cycle.
2. Heartbeat with `DUTY_CYCLE.A == DUTY_CYCLE.B`: the scoreboard takes `LargeB` (lines 440,
   535) and predicts one step to `A + Y + 1`; `pwm_chan` holds `A` (`pattern_repeat`). The
   documentation describes only `B > A` and `B < A`. `pwm_perf_vseq` generates this case
   (`A = B`, unconstrained `BlinkEn`/`HtbtEn`). The mismatch is observable only for
   `A = B = 0`, `X = Y = 0xFFFF`, where the prediction is clamped to `0xFFFF` after 65536
   pulse cycles; in our environment line 384 fires about 65545 pulse cycles after the enable.
3. If our reading of the sequences is right, case 2 should occur in roughly 3 in 1000
   `pwm_perf` seeds (pulse cycles of up to about 14 core clocks, so that 65545 pulse cycles
   fit into the test), and also in the `pwm_perf_vseq` sub-sequences of `pwm_stress_all`. By the
   same kind of reading, the blink and heartbeat cases of item 1 should occur in roughly 1 in 1000
   `pwm_phase` seeds and 1 in 10000 `pwm_rand_output` seeds. These are estimates from source
   reading, not measurements. We could not check them: the only public regression report we found
   for PWM (reports.opentitan.org) is from February 2025 and predates this scoreboard. A failing
   `pwm_perf` seed of case 2 would show a heartbeat channel with `A = B = 0`, `X = Y = 0xFFFF` and
   the fatal late in the test. If the current nightly shows no intermittent "did not MATCH"
   failures in `pwm_perf`, `pwm_phase` or `pwm_stress_all`, then our environment or our estimates
   are wrong, and we would be grateful to know either way.
4. A further start-up observation: `duty_cycle` has no initialiser (line 50), the reset branch
   of `compare_trans` that sets `0x7fff` (lines 422-423) appears not to execute in a single-reset
   run (the task is already blocked in `item_fifo.get()` when reset arrives), and `csr_update`
   skips a `DUTY_CYCLE` write equal to the reset value. A channel run at `A = B = 0x7fff` is then
   predicted with duty 0. The start-up sequence is our reading of the base classes; with our
   environment set up that way, the scoreboard rejects the correct output for that configuration.
   The existing sequences reach it only by a 2^-32 draw.

None of this changes the description of the late-enable case above. The frequency estimate
given there (about 5e-5 per seed) covers that case only.

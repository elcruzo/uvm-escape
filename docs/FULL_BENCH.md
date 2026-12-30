# Full OpenTitan bench: directed PWM experiment

Status: candidate sequence prepared; **not run in dvsim**. No full bench
reproduction is established. The local environment lacked VCS and Xcelium.
The patch is based on OpenTitan commit
`d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd`.

## Goal

Investigate the late enable false alarm from [E02](RESULTS_E02.md) in the
production PWM bench. Its reduced replay used a direct core interface and
assumed a CDC skew. The full bench may behave differently.

## Prerequisites

Follow [OpenTitan DV setup](https://opentitan.org/book/doc/getting_started/setup_dv.html)
for the pinned checkout, including a supported licensed simulator, FuseSoC,
Python dependencies and the generated PWM IP. The official guide describes
VCS and Xcelium support. Use a disposable OpenTitan checkout.

## Prepare

1. In the pinned OpenTitan checkout, check and apply
   `experiments/full_bench/pwm-late-enable.patch` from this repository with
   `git apply --check` followed by `git apply`. The patch changes the PWM
   smoke sequence template only. Keep the unmodified checkout as a baseline.
2. Generate the PWM IP from the modified template using the OpenTitan IP
   generation flow. Ensure the simulator file list uses the generated
   sequence, and that the PWM simulation config and core resolve to that
   generated IP. The patch alone does not regenerate or build the bench.
3. Run `pwm_smoke` with the generated PWM sim config via `dvsim`. Select
   `--tool xcelium` for Xcelium or `--tool vcs` for VCS. For example, with
   the generated config path in `PWM_SIM_CFG`:
   `dvsim "$PWM_SIM_CFG" -i pwm_smoke --tool xcelium --fixed-seed=1`.
   Consult the installed dvsim help for passing run options.
4. Run the directed sequence with `+escape_gap=0` and `+escape_gap=40`
   in separate runs. The default is 40 core clocks. The gap is measured
   before issuing the CSR write, so it is not the observed core register gap.
   The sequence configures channel 0 for plain 50% duty and period 4.

## Evidence gate

Save the upstream commit, patch, generated file provenance, exact commands,
seed, simulator version and logs. Capture core `CNTR_EN`, core `PWM_EN`,
TL write timing, PWM pin and scoreboard item counts and errors. Establish that
the intended sequence ran and that the monitor observed pulses. Check the
register timing and legal behavior against the pinned documentation. Compare
short and long gaps and rule out setup failures and race dependent verdicts.
A scoreboard error alone is insufficient. If no failure occurs, record the
observed timing and outcome; do not infer a full bench reproduction from E02.

This patch is an unvalidated candidate until it compiles and runs in that
environment. The full bench result remains open.

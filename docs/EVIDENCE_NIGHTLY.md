# Evidence note — the public OpenTitan nightly record for PWM

Date of access: 2026-11-23. Purpose: test the prediction of `docs/AUDIT_E04.md` Section 3 that
the upstream nightly regression should visibly fail on `pwm_perf` if class S1 (heartbeat with
A = B) fires at the estimated rate.

## 1. What is publicly available

| Item | Value |
|---|---|
| URL | https://reports.opentitan.org/hw/ip/pwm/dv/latest/report.html (linked from the top-level summary at `hw/top_earlgrey/dv/summary/latest/report.html`) |
| Report date | Saturday 8 February 2025, 05:05:54 UTC |
| Revision and branch | `9f20940d49`, branch `os_regression` |
| Simulator | Xcelium |
| Stored copy | `results/nightly/opentitan_pwm_report_2025-02-08.html` |

No later report was found at this site: the paths for the templated PWM (`ip_autogen/pwm`) under
`top_earlgrey` and `top_darjeeling` return 404. The record therefore predates the scoreboard under
study in E02–E04 (the failing line number, 251, is the mismatch report of the older scoreboard;
the current scoreboard's is 384).

## 2. Content of that report

| Test | Passing | Total | Pass rate |
|---|---|---|---|
| `pwm_smoke` | 50 | 50 | 100% |
| `pwm_perf` | 49 | 50 | 98% |
| `pwm_rand_output` | 49 | 50 | 98% |
| `pwm_stress_all` | 49 | 50 | 98% |

Failure buckets:

1. `UVM_FATAL (uvm_phase.svh:1521) [PH_TIMEOUT]`: 2 failures (`pwm_rand_output` seed index 25,
   `pwm_perf` seed index 48).
2. `UVM_ERROR (pwm_scoreboard.sv:251) scoreboard`: 1 failure (`pwm_stress_all` seed index 7).

## 3. What this does and does not establish

1. **Established.** On the older scoreboard, the public nightly record contains a scoreboard
   mismatch report in one of 50 `pwm_stress_all` seeds. The checker's mismatch report does occur
   in the real bench at a visible rate on that version.
2. **Not established.** Whether that failure was a checker false alarm or a design fault; the log
   is not public.
3. **Not established.** Anything about the current (master) scoreboard. The prediction for S1,
   C2 and C1 on master is neither confirmed nor refuted by this record.
4. **What would settle it.** One run of the current `pwm_perf`, `pwm_phase` and `pwm_rand_output`
   tests at a few hundred seeds in the dvsim bench, or access to the current nightly dashboard.

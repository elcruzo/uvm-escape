# Results E03 — Formal search with the real RTL in the loop reaches the late-enable false alarm

Date: 2026-11-23. Status: **each witness passes four checks made by the same session; this
experiment has no independent audit.** The late-enable false alarm it reaches is the E02 class:
confirmed on the unmodified monitor and scoreboard classes in a reduced environment, trigger
condition `G >= 5P + 3 + skew`, nearly unreachable by the existing regression, and not reproduced
in the full dvsim bench (`harness/replay/AUDIT_01.md`, Section 6).

Correction (2026-11-24; `docs/SELF_REVIEW_02.md`): the original title said the search found the
class "unguided". The query was written after E02 had located the class, and its configuration
space was restricted to plain mode at pulse period 2; "unguided" is withdrawn, as it was for the
later experiments (`docs/AUDIT_E05.md`, `docs/AUDIT_E06.md`).

## 1. Objective

Determine whether bounded model checking, given only the checker model, the real design and the
oracle, finds a rejection of the unmodified RTL without being told where to look. Experiment 02
established such a rejection by directed simulation; this experiment tests the search itself.

## 2. Method

Product machine `harness/formal/conf_rtl.sv` (scenario v2):

| Component | Source |
|---|---|
| Design | `pwm_core` + `pwm_chan` (master), unmodified, translated to Verilog by sv2v 0.0.13 |
| Checker | `checker_models/pwm_checker_master.sv` (audited port) |
| Oracle | `spec/pwm_spec_oracle.sv` (revision 2, two verdict layers) |
| Solver | SymbiYosys cover mode, Yosys 0.71, Z3 |

Free variables: all channel configuration (constant), the cycle of `CFG.CNTR_EN` (6 to 12), the
cycle of `PWM_EN` (after `CNTR_EN`), and the scoreboard's lead over each register write (0 to 2
cycles). Restrictions of this run: plain mode (`BLINK_EN = 0`), `CLK_DIV = 0`, `DC_RESN = 0`
(pulse period 2), depth 40.

Queries: `c_reject` (the checker rejects the real design) and `c_reject_clean` (in addition the
oracle reports neither layer for 6 further cycles).

Commands:

```
python3 rtl_harness/check_sv2v.py --n 200          # translation check
TOP=conf_rtl PARAMS="MAX_DC_RESN=0" harness/formal/run_conf.sh rtl_m 40 live CHECKER_MASTER PLAIN_ONLY
python3 harness/formal/validate_rtl_witness.py build/formal/rtl_m master
```

## 3. Results

| Quantity | Value |
|---|---|
| `c_reject` reached | step 22 |
| `c_reject_clean` reached | step 28 |
| Solver wall time | 3 min 55 s |
| sv2v translation check | 200 of 200 random configurations identical to the original RTL on all four trace columns over 400 cycles |

Validation of each witness (`results/e03/rtl_m_witnesses.json`):

| Check | Witness 0 | Witness 1 |
|---|---|---|
| Re-simulation of the original SystemVerilog RTL reproduces the witness pin and `start_cntr` | Identical | Identical |
| Python checker port | Rejects | Rejects |
| Oracle, specification layer | No violation | No violation |
| Oracle, silent-default layer | No deviation | No deviation |
| Real UVM classes (`harness/replay`) | `uvm_fatal` "did not MATCH" at cycle 20 | `uvm_fatal` "did not MATCH" at cycle 20 |
| Classification | Confirmed false alarm | Confirmed false alarm |

Both witnesses have `CNTR_EN` at cycle 6 and `PWM_EN` at cycle 20: a gap of 14 core cycles at pulse
period 2, which satisfies the trigger condition of Experiment 02 (`G >= 5P + 3 + skew`). The solver
reached the class of Experiment 02 without guidance.

### 3.1 Realistic scoreboard lead

A second run restricts the scoreboard's lead over each register write to 3 to 4 core cycles, the
range the real register CDC gives (`harness/replay/AUDIT_01.md`):

```
TOP=conf_rtl PARAMS="MAX_DC_RESN=0 MIN_SKEW=3 MAX_SKEW=4" harness/formal/run_conf.sh rtl_m_real 44 live CHECKER_MASTER PLAIN_ONLY
python3 harness/formal/validate_rtl_witness.py build/formal/rtl_m_real master
```

| Quantity | Value |
|---|---|
| `c_reject` reached | step 22 |
| `c_reject_clean` reached | step 28 |
| Solver wall time | 3 min 49 s |
| Witnesses | 2; both confirmed false alarms by the four checks (`results/e03/rtl_m_real_witnesses.json`) |
| Witness parameters | `CNTR_EN` at cycle 6, `PWM_EN` at cycle 23 (gap 17), lead 4 and 4, period 2, duty 50% |

The class is therefore reachable under realistic timing, at the pulse period the audit identified
as the only one the regression can reach.

## 4. Corrections to earlier claims

A first run of this experiment produced two witnesses that were artefacts: the wrapper obtains
`start_cntr` through a hierarchical reference that Yosys does not resolve, so the signal was
undriven and chosen by the solver. Those witnesses are discarded. `start_cntr` is now expressed at
the wrapper boundary for formal use (equivalence covered by `rtl_harness/check_sv2v.py`), and
`run_conf.sh` aborts on any undriven or implicitly declared wire.

## 5. Scope

1. The first run's witnesses have a scoreboard lead of 0 and 1 cycles; Section 3.1 repeats the
   search at the realistic lead of 3 to 4.
2. The run covers plain mode at pulse period 2 only.
3. The bound is 40 cycles.

## 6. Next steps

1. Exclude the late-enable class (`X_LATE_EN`) and search again. A reached cover is a second,
   distinct class; an unreached cover is a bounded guarantee for the stated configuration space.
2. Widen to blink and heartbeat modes and to larger periods, using the additional solvers in the
   Docker image.

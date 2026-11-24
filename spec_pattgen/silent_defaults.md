# PATTGEN: silent defaults

## 1. Purpose

1.1 A silent default is a value the oracle adopts where the documentation is silent or where two
documents of one version disagree. A deviation from a silent default sets `silent_viol` and the
matching bit of `silent_id` (`silent_id[i]` corresponds to S-(i+1)). It never sets `spec_viol`.

1.2 The default reading is: start latency `LAT_DEF = 1`; register inactive levels (`pcl =
inact_pcl`, `pda = inact_pda`) before the enable, after completion and after disable; the
inactive levels present from trace line 0; disable latency `DIS_DEF = 1`; `intr_done` high
exactly from the first END cycle and never falling.

1.3 A cycle records a silent deviation when a pin or `intr_done` differs from the default reading
and the specification layer reports no violation in that cycle or earlier. Both outputs are
sticky. After a specification violation the silent layer stops.

1.4 The default reading reproduces the inactive-level figure of the programmer's guide without
any silent deviation, in both versions (`SELFCHECK.md`, D4).

## 2. Defaults

| Id | Default | Why the documentation does not decide | Related |
|----|---------|----------------------------------------|---------|
| S-01 | The pattern starts `LAT_DEF = 1` cycle after the first cycle with `enable = 1`. | No sentence states the latency. The inactive-level figure shows one column; the polarity figure shows none; a registered output admits two. | REQ-10, A-01 |
| S-02 | While disabled (before the enable and after the disable window), `pcl = inact_pcl`. | HJ states the inactive level for a disabled channel. ToO derives `pcl` from the reset internal clock and `polarity`, and the polarity figure draws `pcl` high before the enable with `POLARITY = 1`. | REQ-08, A-03 |
| S-03 | earlgrey_1.0.0 only: `pda = inact_pda` whenever the channel is inactive. | ToO-E: *"the `pda` data lines reset to zero"*. HJ and PG of the same version: `pda` follows `INACTIVE_LEVEL_PDA`. | REQ-07, REQ-08, A-04 |
| S-04 | earlgrey_1.0.0 only: `pcl = inact_pcl` after completion. | ToO-E does not mention `pcl` in the END sentence; the general `pcl` sentence gives `polarity`; HJ and PG give `inact_pcl`. | REQ-07, A-05 |
| S-05 | After `enable` falls in cycle `F`, the pins keep their running value in cycle `F` and show the default disabled levels from `F + 1`. | No sentence or figure gives the disable latency. | REQ-12, A-08 |
| S-06 | `intr_done` is 0 before the first END cycle of the default reading and 1 from that cycle on (checked until `enable` falls). | The interrupt event is tied to the END transition without a cycle count; the port is the state bit. | REQ-13, REQ-14, A-10 |
| S-07 | Once `intr_done` has been 1 it stays 1. | The bit is `rw1c`; the scenario does not state whether it is cleared. | A-12 |
| S-08 | The pins show the default disabled levels from trace line 0. | The scenario does not fix the distance between the configuration write and line 0. | A-09 |

## 3. Attribution

3.1 Pin deviations from the default reading are attributed as follows, in this order.

| Condition | Id |
|-----------|----|
| `enable` has fallen, inside the disable window | S-05 |
| `enable` has fallen, after the window | S-02 (`pcl`), S-03 (`pda`) |
| the hypothesis `L = LAT_DEF` has been contradicted by the pins | S-01 |
| the default reading is in END | S-04 (`pcl`), S-03 (`pda`) |
| the default reading is in IDLE, `t < SETTLE` | S-08 |
| the default reading is in IDLE, `t >= SETTLE` | S-02 (`pcl`), S-03 (`pda`) |

3.2 `intr_done` deviations: S-06 while `enable` has not fallen; S-07 at any time.

3.3 Once the hypothesis `L = LAT_DEF` is dead, S-01 and S-06 are the only informative bits; the
first cycle of S-01 is the cycle in which the default latency was refuted.

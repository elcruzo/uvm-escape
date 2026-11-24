# PATTGEN: silent defaults (revision 2)

## 1. Purpose

1.1 A silent default is a value the oracle adopts where the documentation is silent or where two
documents of one version disagree. A deviation from a silent default sets `silent_viol` and the
matching bit of `silent_id` (`silent_id[i]` corresponds to S-(i+1)). It never sets `spec_viol`
unless `STRICT = 1`.

1.2 The default reading is: start latency `LAT_DEF = 1`; register inactive levels (`pcl =
inact_pcl`, `pda = inact_pda`) before the enable, in the latency interval, after completion and
after disable; pins settled by trace line `SETTLE = 2`; `pda` changes in the cycle of the `pcl`
edge; inactive levels from active cycle `k = T`; disable latency `DIS_DEF = 1`; `intr_done` high
exactly from `k = T` and never falling; no `intr_done` for a pattern halted before `k = T`.

1.3 Every bound that revision 1 enforced in the specification layer without documentary support
is a silent default in revision 2: S-08 (settle), S-09 (latency bound), S-10 (completion
instant), S-11 (`pda` alignment), S-12 (disable bound), S-06 (done deadline and done after a
halted pattern).

1.4 A cycle records a silent deviation when a pin or `intr_done` differs from the default reading
and the specification layer reports no violation in that cycle or earlier. Both outputs are
sticky. After a specification violation the silent layer stops. With `STRICT = 1` the silent
outputs stay 0 and the deviations set `spec_viol` (`requirements.md` 9.3).

1.5 The default reading reproduces the inactive-level figure of the programmer's guide without
any silent deviation, in both versions (`SELFCHECK.md`, D4).

## 2. Defaults

| Id | Default | Why the documentation does not decide | Related |
|----|---------|----------------------------------------|---------|
| S-01 | The pattern starts `LAT_DEF = 1` cycle after the first cycle with `enable = 1`. | No sentence states the latency. The figures show 0 and 1 column of one half period. | REQ-10, A-01 |
| S-02 | While not sending (before the enable, in the latency interval, after a disable), `pcl = inact_pcl`. | HJ states the inactive level. ToO derives `pcl` from the reset internal clock and `polarity`, and the polarity figure draws `pcl` high before the enable with `POLARITY = 1`. | REQ-08, A-03, A-13 |
| S-03 | `pda = inact_pda` whenever the channel is inactive. Reachable in earlgrey_1.0.0 only (in master the other value is a specification matter). | ToO-E: *"the `pda` data lines reset to zero"*. HJ and PG of the same version: `pda` follows `INACTIVE_LEVEL_PDA`. | REQ-07, REQ-08, A-04 |
| S-04 | earlgrey_1.0.0 only: `pcl = inact_pcl` after completion. | ToO-E does not mention `pcl` in the END sentence; the general `pcl` sentence gives `polarity`; HJ and PG give `inact_pcl`. | REQ-07, A-05 |
| S-05 | After `enable` falls in cycle `F`, the pins keep their running value in cycle `F` and show the default inactive levels from `F + 1`. | No sentence or figure gives the disable latency. | REQ-12, A-08 |
| S-06 | `intr_done` is 0 before active cycle `k = T` of the default reading and 1 from that cycle on; a pattern halted before `k = T` raises no `intr_done`. | The interrupt event is tied to the END transition without a cycle count or deadline; no sentence addresses a halted pattern. | REQ-13, REQ-14, A-10, A-14 |
| S-07 | Once `intr_done` has been 1 it stays 1. | The bit is `rw1c` (REQ-15); the scenario does not state whether it is cleared. | REQ-15, A-12 |
| S-08 | From trace line `SETTLE = 2` until the enable, each pin is at an admissible inactive level. | The scenario does not fix the distance between the configuration write and line 0. | REQ-08, A-09 |
| S-09 | The start latency is at most `max(LAT_MAX, PREDIV + 1)`, default `max(3, PREDIV + 1)`. | No sentence bounds the latency; the bound covers every value a figure or the register argument supports. | REQ-10, A-01 |
| S-10 | The inactive levels appear at active cycle `k = T`. | *"When this reset occurs, the FSM transitions to the `END` state"* gives no cycle. | REQ-07, A-06 |
| S-11 | `pda` changes in the same cycle as the `pcl` edge. | The text states the edge, not the cycle. | REQ-03, A-07 |
| S-12 | The pins are at admissible inactive levels from `F + DIS_MAX` (default 3). | No sentence bounds the disable latency. | REQ-12, A-08 |

## 3. Attribution

3.1 Pin deviations from the default reading are attributed as follows, in this order.

| Condition | Id |
|-----------|----|
| `enable` has fallen, `t < F + DIS_MAX` | S-05 |
| `enable` has fallen, later, pins inside the REQ-08 sets | S-02 (`pcl`), S-03 (`pda`) |
| `enable` has fallen, later, a pin outside its set | S-12 |
| before the enable, `t < SETTLE` | none |
| before the enable, `t >= SETTLE`, pin inside its set | S-02 (`pcl`), S-03 (`pda`) |
| before the enable, `t >= SETTLE`, pin outside its set | S-08 |
| the hypothesis `L = LAT_DEF` has been contradicted by the pins | S-01 |
| default reading active (`pda` inside the lag window) | S-11 |
| default reading at `k = T .. T+END_MAX-1`, pin inside its REQ-07 set | S-04 (`pcl`), S-03 (`pda`) |
| default reading at `k = T .. T+END_MAX-1`, pin outside its set | S-10 |
| default reading after that window | S-04 (`pcl`); `pda`: S-11 in the lag cycle, else S-03 |
| default reading in the latency interval | S-02 (`pcl`), S-03 (`pda`) |

3.2 `intr_done` deviations: S-06 at any time; S-07 when `intr_done` falls.

3.3 S-09 is set while `enable` is high and no hypothesis with `L <= max(LAT_MAX, PREDIV+1)` is
alive.

3.4 A single observation cannot always separate two defaults. A trace with a latency of 2 or
more and `data[0] != inact_pda` differs from the default reading first inside the lag window of
the default hypothesis and is reported with S-11 one cycle before S-01. A lagging `pda` at
completion is reported with S-10. The first cycle of each id is reported; the ids are not
individually established.

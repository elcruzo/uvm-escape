# PATTGEN monitor sampling: which trace line supplies `pda` at a `pcl` edge

Date: 2026-11-23. Status: **binding** for every PATTGEN component of this repository (checker
models, product machine, replay engine). This file settles the open point of
`harness/pattgen/INTERFACE_CHECKER.md`. Evidence labels follow `AGENTS.md` Section 3.1.

## 1. Question

`pattgen_monitor::get_pattgen_bit` executes

```systemverilog
get_pcl_edge(channel);              // @(posedge cfg.vif.pcl_tx[channel]) or @(negedge ...)
bit_o = cfg.vif.pda_tx[channel];
```

without a clocking block (`pattgen_monitor.sv:131-132`). The trace convention is: line *i* holds
the pin values during core-clock cycle *i* (`INTERFACE.md` Section 3). When `pcl` has its
sampling edge between line *i*-1 and line *i*, the monitor reads `pda` either of line *i* or of
line *i*-1. Reading the source does not decide this.

## 2. Decision

**At a sampling edge of `pcl` on line *i*, the monitor reads `pda` of line *i*.**

Definitions:

| Term | Meaning |
|---|---|
| Sampling edge on line *i* | `pcl[i-1] = 0` and `pcl[i] = 1` if `cfg.polarity[0]` = 0; `pcl[i-1] = 1` and `pcl[i] = 0` if `cfg.polarity[0]` = 1. |
| `pcl[-1]` | 0: the value of the pin before line 0 (reset value of the output flop). |
| Bit sampled | `pda[i]`. |

For a synchronous model that reads line *i* at the rising clock edge ending cycle *i*: keep a
register `pcl_prev` (reset 0, updated with `pcl` every cycle); when `pcl_prev` and `pcl` form a
sampling edge, capture the `pda` input of the same line. No delay register for `pda` is used.

Checker-side events (register accesses, `cfg.channel_done`, the INTR_STATE read) that
`replay.py` places on line *i* take effect after the monitor has processed the pins of line *i*.
A bit sampled on line *i* is therefore in the item before a `done_seen` on line *i* is acted on.

## 3. Experiment

1. Trace (`validation/traces/<version>/sampling_pol0.txt`): `len=3 reps=0 data=0xa`, `enable`
   from line 4, `pcl` rising on lines 6, 8, 10, 12, and `pda` toggling on exactly those lines:

   ```
   line  4 5 6 7 8 9 10 11 12 13 14
   pcl   0 0 1 0 1 0  1  0  1  0  0
   pda   0 0 1 1 0 0  1  1  0  0  0
   ```

   `pda[i]` at the four edges is 1,0,1,0; `pda[i-1]` is 0,1,0,1. `sampling_pol1.txt` has
   `polarity=1` and `pcl` inverted on lines 5 to 12, so that the falling edges are on the same
   four lines.
2. The item observer of the testbench prints the bits the monitor collected, independent of the
   scoreboard.
3. The testbench drives the two pins as two flops with nonblocking assignments at `posedge clk`,
   connected to `pattgen_if` by the continuous assignments of `dv/tb.sv:60-63` (the structure of
   the real bench: `pcl_o` and `pda_o` are flops of `pattgen_chan`). The experiment is run with
   both textual orders of the two nonblocking assignments (`--drv-pda-first`).
4. Command: `.venv/bin/python harness/replay_pattgen/validate.py master` (and `eg`), lines
   beginning `SAMPLING`.

## 4. Result

Verified 2026-11-23 (`validation/RESULTS.txt`, eight `SAMPLING` lines):

| Version | Polarity | Order of the two flop assignments | Item bits | `pda` read |
|---|---|---|---|---|
| master | 0 | pcl, pda | 1010 | line *i* |
| master | 0 | pda, pcl | 1010 | line *i* |
| master | 1 | pcl, pda | 1010 | line *i* |
| master | 1 | pda, pcl | 1010 | line *i* |
| eg | 0 | pcl, pda | 1010 | line *i* |
| eg | 0 | pda, pcl | 1010 | line *i* |
| eg | 1 | pcl, pda | 1010 | line *i* |
| eg | 1 | pda, pcl | 1010 | line *i* |

The scoreboard's expectation for `data=0xa` is 0101, so each of these runs ends in an item
mismatch; that is the intended construction of the experiment, not a finding.

## 5. Scope and limits of the decision

1. The result is a property of the original monitor source executed by Verilator 5.050. Both
   pins change in the nonblocking-assignment region of the clock edge; the monitor process
   resumes afterwards and reads the updated `pda`.
2. In an event-driven simulator the order between the continuous assignment that updates
   `pattgen_if.pda_tx` and the resumption of the process waiting on `pattgen_if.pcl_tx` is not
   fixed by IEEE 1800. If `pda` and `pcl` change at the same clock edge, the real bench has a
   race, and another simulator may read line *i*-1. This is a hypothesis about the real bench;
   test: the same experiment on the simulators the bench is developed for.
3. The real RTL does not exercise the race: `pda` changes when `bit_cnt_q` advances, on the
   falling edge of `pcl_int`, and the monitor samples on the rising edge of `pcl_int` (after the
   polarity inversion). Measured: the 26 real RTL traces per
   version of `validation/` contain 645 sampling edges; `pda` differs from the previous line on
   none of them (`RESULTS.txt`, SUMMARY).
4. Consequence for results. A trace in which `pda[i] != pda[i-1]` on a line *i* with a sampling
   edge is *race-dependent*. A candidate (formal counterexample) that is race-dependent is
   labelled as such; its replay verdict under this decision is valid for this replay engine and
   is not claimed for the real bench without the test of item 2.
5. The decision covers the bit sample only. The monitor's pcl period check (`mon_pcl`, active
   only with `cfg.chk_prediv`, which no regression sequence sets) counts `posedge clk_i` between
   edges with a `#1` delay; its counter convention is fixed by execution in the same way and is
   exercised by the `pcl_stretch+chk_prediv` validation class.

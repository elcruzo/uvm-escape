# PATTGEN conformance interface (v1, single channel, single pattern)

Target: OpenTitan PATTGEN, channel 0. Two pinned versions under `artifacts/opentitan_pattgen/`
(`master`, `earlgrey_1.0.0`). All formal models are single-clock, synthesizable SystemVerilog
(Yosys-compatible, 2-state, `default_nettype none`) and share this port list.

This file contains nothing derived from the RTL or the DV code and may be read by the author of
the documentation-only oracle. Checker-side timing is specified separately in
`INTERFACE_CHECKER.md`, which the oracle author must not read.

## 1. Scenario

1. Reset (`rst_n` low for at least one cycle). The static configuration below is then written
   while the channel is disabled and held constant for the rest of the trace.
2. `enable` is `CTRL.ENABLE_CH0` as seen in the core clock domain. It is low after reset, rises
   once at a free cycle, and falls at most once at a later free cycle.
3. `pcl` and `pda` are the observed pins `cio_pcl0_tx_o` and `cio_pda0_tx_o`.
4. `intr_done` is the DUT-reported "pattern done" event for channel 0 (interrupt state bit). It is
   a design output; the oracle must not use it as a time reference, and may check it only where
   the documentation defines it.

## 2. Ports

```
input  logic        clk,
input  logic        rst_n,
// static configuration (constant after reset; written while the channel is disabled)
input  logic [31:0] prediv,        // PREDIV_CH0.CLK_RATIO   (harness constrains to small values)
input  logic [5:0]  len,           // SIZE.LEN_CH0
input  logic [9:0]  reps,          // SIZE.REPS_CH0          (harness constrains to small values)
input  logic [63:0] data,          // {DATA_CH0_1, DATA_CH0_0}
input  logic        polarity,      // CTRL.POLARITY_CH0
input  logic        inact_pcl,     // CTRL.INACTIVE_LEVEL_PCL_CH0  (tie to 0 if absent in a version)
input  logic        inact_pda,     // CTRL.INACTIVE_LEVEL_PDA_CH0  (tie to 0 if absent in a version)
// dynamic
input  logic        enable,        // CTRL.ENABLE_CH0 (core domain)
input  logic        intr_done,     // design-reported done event for channel 0
input  logic        pcl,           // observed pin
input  logic        pda            // observed pin
```

Oracle outputs (two verdict layers, as in the PWM oracle revision 2):
`spec_viol`, `req_viol[N-1:0]` — violated under every admissible reading of the documentation;
`silent_viol`, `silent_id[M-1:0]` — deviation from a default adopted where the documentation is
silent; `exp_pcl`, `exp_pda`, `exp_valid`.

## 3. Sampling convention (binding)

Trace line *i* holds the signal values during core-clock cycle *i* (after the rising edge that
starts cycle *i*). A synchronous model reads line *i* at the rising edge that ends cycle *i*.
Line 0 is the first cycle after reset release.

## 4. Canonical trace format

`key=value` configuration lines (`prediv`, `len`, `reps`, `data`, `polarity`, `inact_pcl`,
`inact_pda`), a line `---`, then one line per cycle:

```
<enable> <intr_done> <pcl> <pda> [<done_seen> <eot>]
```

The two optional columns are checker-side events (`INTERFACE_CHECKER.md`). The reader/writer is
`tools/pattgen_trace.py`.

## 5. Rules carried over from the PWM work

1. A trace is a specification violation only if it violates the documentation under every
   admissible reading. Behaviour the documentation does not define belongs to the silent layer.
2. Write orders and timings must follow what the real regression sequences do; any scenario the
   regression cannot produce is labelled as such.
3. No result is claimed until it is replayed on the real, unmodified UVM classes.

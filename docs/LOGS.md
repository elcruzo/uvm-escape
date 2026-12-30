# Simulator choices and log analysis

## Simulator choices

The tutorial replay runs with Verilator 5 and its UVM fork. Run
`make demo` to build and execute it locally. It uses a reduced testbench.

The OpenTitan full bench uses DVSim to orchestrate the build and simulation.
The [OpenTitan DV guide](https://opentitan.org/book/doc/getting_started/setup_dv.html)
documents mature support for Synopsys VCS and Cadence Xcelium. VCS is the
default and Xcelium is selected with `--tool xcelium`. The PWM configuration
in the pinned OpenTitan source selects Xcelium. Commercial simulator access
is needed for that documented full bench path. Verilator support for this
project's reduced replay does not establish support for the complete bench.

## Read an existing log

```sh
python3 scripts/analyze_uvm_log.py results/e11/logs/env_seq-orig_gap-0_sb-instr_mon-orig_mut-1.log
python3 scripts/analyze_uvm_log.py path/to/simulation.log
```

The reader processes a single simulation log. It reads the UVM severity
summary and, when present, the replay's `RESULT` record. It also counts
tutorial messages with `[compare] Test: Fail!` at INFO severity. Other
message formats may require adaptation. Concatenated runs or missing summaries
are inconclusive.

The stored E11 faulty run contains 15 INFO comparison failures, 15 oracle
value mismatches and zero UVM errors or fatals. The severity control reports
15 UVM errors for the same fault. These are reduced tutorial runs.
The unmodified tutorial log has no oracle record, so the reader cannot infer
specification conformance from its severity counts.

## Reconstruct tutorial pins

The tutorial supports `+TRACE` to print a sample at each falling clock edge.
The reader decodes the serial operands and result frames, computes the sums
and checks the counts against `RESULT` when it is present. It can also
use tutorial comparison messages when the final `RESULT` is absent.

This decoder assumes the simpleadder protocol and complete, evenly spaced
samples. It flags unknown values, gaps and partial frames. Missing samples
at the beginning or end may be undetectable. A candidate escape still needs
review of the stimulus, trace boundaries and checker activity. Other DUTs
need their own protocol decoder.

Run the decoder checks with
```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
```

## Reconstruct saved tutorial records

Older E11 logs include `ORACLE_OP` and `ORACLE_FRAME` records. The reader
recomputes sums from the operands and compares them with the recorded frames.
When raw pins are also present, it checks both reconstructions. These records
still depend on the simulator's sampling and the tutorial protocol. Missing
records at the end of a truncated log may resemble missing results.

## Full bench evidence

Ordinary logs can establish reported severity, test identity and any logged
comparisons. Establishing an escape also requires evidence of a specification
violation and checker acceptance on the same run. Capture the seed, source
commit, configuration and relevant DUT observations or waveforms. A false
alarm requires evidence that the rejected behavior is legal. The PWM
reproduction plan is in [FULL_BENCH](FULL_BENCH.md).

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

\`\`\`sh
python3 scripts/analyze_uvm_log.py results/e11/logs/env_seq-orig_gap-0_sb-instr_mon-orig_mut-1.log
python3 scripts/analyze_uvm_log.py path/to/simulation.log
\`\`\`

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

## Full bench evidence

Ordinary logs can establish reported severity, test identity and any logged
comparisons. Establishing an escape also requires evidence of a specification
violation and checker acceptance on the same run. Capture the seed, source
commit, configuration and relevant DUT observations or waveforms. A false
alarm requires evidence that the rejected behavior is legal. The PWM
reproduction plan is in [FULL_BENCH](FULL_BENCH.md).

# uvm-escape

**Can your UVM scoreboard pass a design that violates its specification?**

A passing regression only tells you that the checker reported no errors on the
stimulus it saw. uvm-escape compares a checker with a separately written
specification oracle and searches for traces where they disagree.

## See an escape

In a small UVM adder tutorial, the scoreboard logs mismatches at INFO severity.
In our reduced replay, a faulty DUT produces 16 wrong results and the run still
has zero UVM errors or fatals. Raising the mismatch severity makes the control
fail. This is a guided replay example, not an escape discovered by formal search.

## Quick demo

Requirements: Git, Bash, curl, unzip, shasum, Python 3, Verilator 5 with
a C++ compiler and make. Network access is needed on the first run.

```sh
make demo
```

The command fetches pinned tutorial and UVM sources, builds the replay and runs
a clean baseline, the fault and a severity control. It prints the checker and
oracle verdicts. The first build may take a few minutes. Logs are in
`build/demo/`. The demo uses the original scoreboard comparison with logging
added through a factory override. The demo also reconstructs results from
pin samples and checks them against the simulation summary. See [demo details](docs/DEMO.md).

## Read a simulation log

```sh
python3 scripts/analyze_uvm_log.py results/e11/logs/env_seq-orig_gap-0_sb-instr_mon-orig_mut-1.log
```

The reader also accepts a path to a UVM log. An escape requires an oracle
verdict and a passing checker with observed activity. Without the demo's
`RESULT` record, the reader reports the available UVM counts and leaves
specification conformance unknown. See [log guide](docs/LOGS.md).

## How the research works

For OpenTitan targets, a handwritten checker port and a documentation-derived
oracle observe the same inputs. Bounded formal search proposes disagreements;
replay on the real classes in a reduced environment is required to count a
witness. Bounds and scenario assumptions limit every result. Full OpenTitan
`dvsim` reproduction has not been established.

- [Research record and detailed setup](RESEARCH.md): results, audits, scope and tooling.
- [Simulator choices and log analysis](docs/LOGS.md).
- [Full bench reproduction plan](docs/FULL_BENCH.md): prerequisites and experiment gates.
- [Human review brief](docs/HUMAN_REVIEW.md): a focused review of the evidence.
- [Contributing](CONTRIBUTING.md) and [license](LICENSE).

The research record preserves the original numbered sections and historical
status tables. Consult each result and its audit for the latest standing.

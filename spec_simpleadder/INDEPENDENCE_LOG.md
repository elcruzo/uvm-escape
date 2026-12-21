# Independence log, spec_simpleadder

| Date | Event |
|---|---|
| 2026-12-20 | Requirements R1 to R5 written by the E11 agent after it had read every file of the target, including `simpleadder_monitor.sv` and `simpleadder_scoreboard.sv`. The oracle is therefore not documentation-only in the sense of `AGENTS.md`, Section 3.3. Mitigation: R1 to R4 restate the serial protocol and unsigned addition, and the oracle was calibrated against the unmodified RTL (16 of 16 operand pairs, 0 violations; `results/e11/matrix.tsv`, row `exh 0 instr orig mut=0`). |

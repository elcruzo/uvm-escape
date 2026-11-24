# SPI Host specification oracle: independence log

## 1. Files read

1.1 `artifacts/opentitan_spi_host/master/`: `README.md`, `doc/theory_of_operation.md` (in full,
including "Design Details" and "Appendices"; see section 3), `doc/programmers_guide.md`,
`doc/interfaces.md`, `doc/registers.md` (lines 95 to 420: `CONTROL` to `ERROR_STATUS`),
`data/spi_host.hjson` (parameter list, pin list, and the lines shown by a `diff` against
earlgrey_1.0.0).

1.2 `artifacts/opentitan_spi_host/earlgrey_1.0.0/`: the same six files as a `diff` against
master. Every difference is listed in `requirements.md` section 8.

1.3 `harness/spi_host/INTERFACE.md`, in full.

1.4 Style references: `tools/pattgen_trace.py` (in full), `tools/trace.py` (first 30 lines).

1.5 Worked examples for other IPs: `spec_pattgen/AUDIT_01.md` (in full),
`spec_pattgen/requirements.md` (lines 1 to 120 and 300 to 349), `spec_pattgen/silent_defaults.md`
(in full), `spec_pattgen/SELFCHECK.md` (in full), `spec_pattgen/INDEPENDENCE_LOG.md` (in full),
`spec_pattgen/test_oracle_equiv.py` (lines 1 to 110), `spec_pattgen/pattgen_spec_oracle.sv` (lines
1 to 75); `spec/AUDIT_01.md` (in full); `docs/AUDIT_E06.md` section 6 (lines 376 to 435) and
section 9.2.

## 2. Forbidden files

2.1 No file under any `rtl/`, `dv/`, `spi_agent/`, `checker_models/`, `rtl_harness/`,
`third_party/`, `bench/`, `paper/`, `results/` or `experiments/` directory was opened. Not opened:
`harness/spi_host/INTERFACE_CHECKER.md`, `SCENARIO.md`, `HYPOTHESES.md`, `EFFORT.md`,
`docs/TARGET_SURVEY.md`, `harness/replay*`, `MEMORY.md`, `AGENTS.md`, `docs/GLOSSARY.md`,
`docs/REPORT_TEMPLATE.md`, the two testplan files, `doc/checklist.md` of either version. No
network access was used. No SPI Host RTL or DV source was consulted in any form.

2.2 Exposure to names and sizes only.

| Command | What it exposed |
|---|---|
| `ls` of the two `doc/` directories; `wc -c` over `doc/*.md` | the name and byte count of `doc/checklist.md` (not opened) |
| `ls spec_pattgen spec tools` | file names of the PATTGEN and PWM deliverables and of `tools/` |

2.3 Exposure beyond the permitted sections of a permitted file. A search for heading lines in
`docs/AUDIT_E06.md` (`grep '^## \|^### '`) printed the titles of all its sections, of which only
sections 6 and 9 were permitted. Titles seen outside those sections: "Scope and method",
"Per-class verdict table", "The upstream TODO and what F1 and F2 amount to", "Regression
reachability of the escape classes", "Duplicates and the status of the escape enumeration",
"Mapping to mechanisms", "What the 56-cell partition is", "Closure by exclusion at the reference
bounds", "Mutant re-measurement", "Completeness-direction guarantees that are justified" with
three subsection titles, "Prior-art comparison", "What survives, as claims a paper may make",
"Required corrections". The file concerns PATTGEN. No body text outside sections 6 and 9.2 was
read. Nothing in this deliverable derives from those titles.

## 3. Use of "Design Details" and "Appendices" of the theory of operation

INTERFACE.md section 9 permits reading this part and requires each use to be entered here. A
statement from it is used only where it concerns a pin, a register or a documented status bit.

| # | Statement (ToO-DD section) | Used in | Role |
|---|---|---|---|
| 3.1 | "Idle state: In this initial reset state, The `SCK` signal is low, and all `CSB` lines are high" (Basic Operation) | REQ-01, A-05 | pin levels after reset; agrees with RG `CONFIGOPTS.CPOL` for CPOL = 0 and with IF for CSB |
| 3.2 | "making it possible to immediately transition out of the idle state as soon as a new command appears" (Clock Divider) | REQ-08, A-01, S-01 | supports "no stated latency"; the literal reading gives the silent default `CMD_LAT_DEF = 0`; no bound is derived |
| 3.3 | "hold `SCK` low for at least `csnlead` + 1 timeslices" (Basic Operation) | A-02 | agrees with the minimum reading of the user-level text; adds nothing |
| 3.4 | "Transient stalls only occur for Quad-mode segments", "no known mechanism for transient stalls at these speeds" (Bubbles in the Data Pipeline) | A-04 | the reading "no pause in the slice"; kept on the silent layer (S-05, S-12) |
| 3.5 | "the FSM immediately stalls" at a byte transfer (Stall) | requirements 11.3 | named as not enforced |
| 3.10 | timeslice formula and the text "repeatedly counts down from `CONFIGOPTS.CLKDIV` to 0", with its figure (Clock Divider) | A-03 (iv) | fourth, self-contradictory statement of the half period; discarded |
| 3.6 | "`full_cyc_i`: ... input data are sampled from `sd_i` whenever new data is shifted out to `sd_o`" (Shift Register) | A-08 | agrees with the figure of "Full-Cycle Sampling"; adds nothing |
| 3.7 | Figure "Shift Register During Standard SPI Transaction": `sd_o[0]`, `sd_i[1]`, `rx_data_o` 0xcf | self-test D8, A-19 | numeric example reproduced (pins only) |
| 3.8 | Figure of "Basic Operation": lead, trail and idle of two columns | self-test D11 | timing relation reproduced. The figure states no configuration; the self-test assumes `CSNLEAD = CSNTRAIL = CSNIDLE = 1`. Under `CSN* = 0` the same figure shows margins above the minimum. The check supports neither reading over the other. |
| 3.9 | "It is assumed that the input data-words and byte enables have already been byte-swapped at the IP top level" (Byte Select) | A-19 | explains why 3.7 does not contradict REQ-09 |

Not used: the FSM state diagram and state names, the counters (`clk_cntr_q`, `wait_cntr_q`,
`bit_cntr_q`, `byte_cntr_q`), the milestone signals, the Byte Select and Byte Merge timing, the
`ConfigSwitch` and `IdleCSBActive` states, the appendix on transient stalls. The oracle's phase
names (`LEAD`, `HI`, `LO`, `TRAIL`) are its own; they describe intervals between pin edges and
were chosen after reading the documented state names (`WaitLead`, `InternalClkHigh`,
`InternalClkLow`, `WaitTrail`). The oracle has no counterpart of `WaitIdle`, `Idle` or the
divided-clock enable: it measures intervals between observed pin edges in core-clock cycles.

## 4. Content exposure through permitted files

4.1 `spec/AUDIT_01.md` restates one RTL-derived fact about the PWM IP; `docs/AUDIT_E06.md`
section 6 states RTL-derived facts about PATTGEN and about a TL-UL adapter (two bus handshakes
are at least two cycles apart; a register write reaches a PATTGEN pin three cycles later). They
concern other IPs. No SPI Host latency was derived from them: the oracle contains no latency
value in the specification layer, and the silent default `CMD_LAT_DEF = 0` is the literal reading
of the SPI Host text.

4.2 `harness/spi_host/INTERFACE.md` names the four forbidden harness files and states that
checker-side timing exists. It states that the second command may be written while the first is
in progress and that the environment polls slowly. These are used as scenario definitions.

## 5. Accidental openings

None.

## 6. Tools

Yosys, Verilator, Icarus Verilog and SymbiYosys were run on `spi_host_spec_oracle.sv` and on test
benches written for this deliverable only. No simulation of any other design was run.

## 7. Revision 2

7.1 Additional file read: `spec_spi_host/AUDIT_01.md` (the audit of revision 1), in full. It
contains documentation-derived content and the results of probes run on the revision 1 oracle; no
RTL or DV content.

7.2 Correction to 1.5. The permission to read `docs/AUDIT_E06.md` sections 6 and 9 came from the
commissioning brief, not from INTERFACE.md section 9, which does not list that file. The audit
could not verify it from the files open to it (audit 6.3). The exposure is as described in 2.3
and 4.1.

7.3 Passages of the documentation re-read for the revision: ToO-DD "Clock Divider" (formula and
figure, for A-03); ToO "Stall Conditions"; PG "Per-target Configuration" in both versions; the
`diff` of the two `spi_host.hjson` files and of the two `README.md` files (for D-12..D-16).

7.4 No forbidden file was opened during the revision. No network access was used.

# SPI Host specification oracle: self-check record (revision 1)

All commands are run from the repository root. Tools: Yosys 0.71, SymbiYosys with `abc bmc3`,
Verilator 5.050, Icarus Verilog 13.0, Python 3.13.7. Every result below was obtained with the
delivered files in their final state.

## 1. Static checks

| # | Command | Result |
|---|---------|--------|
| 1.1 | `yosys -p 'read_verilog -sv -formal spec_spi_host/spi_host_spec_oracle.sv; prep -top spi_host_spec_oracle'` | 0 warnings, 0 errors |
| 1.2 | `verilator --lint-only -Wall spec_spi_host/spi_host_spec_oracle.sv` | clean |
| 1.3 | `verilator --lint-only -Wall -GDOC_VERSION=1 -GSTRICT=1 -GCMD_LAT_DEF=3 -GRX_CHECK=0 -GSTRETCH=0 -GSD_SKEW=0 -GRX_AMB=0 -GEOT_CHECK=0 spec_spi_host/spi_host_spec_oracle.sv` | clean |
| 1.4 | `verilator --lint-only -Wall -GSD_SKEW=0 -GCMD_LAT_DEF=14 spec_spi_host/spi_host_spec_oracle.sv` | clean |
| 1.5 | `yosys -p 'read_verilog -sv -formal spec_spi_host/spi_host_spec_oracle.sv; synth -top spi_host_spec_oracle; stat'` | 302 flip-flops, 2272 cells (defaults) |
| 1.6 | as 1.5 with `chparam -set RX_CHECK 0 spi_host_spec_oracle;` before `synth` | 171 flip-flops, 1376 cells |
| 1.7 | as 1.5 with `chparam -set STRICT 1 spi_host_spec_oracle;` | 270 flip-flops, 2073 cells |
| 1.8 | as 1.5 with `chparam -set RX_CHECK 0 -set STRICT 1 spi_host_spec_oracle;` | 156 flip-flops, 1302 cells |
| 1.9 | `python3 spec_spi_host/check_quotes.py` | 130 quotations; 112 in both versions, 7 master only, 8 earlgrey only, 3 INTERFACE.md; 0 not found |

State of the default build: two TXDATA words (64), two pairs of RX candidate words (128), 19 + 14
+ 6 sticky verdict bits, and 71 bits of counters, phase and flags. No hypothesis is enumerated by
latency: the latency from a COMMAND write to the pins is unbounded in the specification layer and
needs no state. Parallel readings held in state: two (the two sampling instants of FULLCYC = 1,
one candidate word each per command). All other readings are admitted through lower bounds and
unjudged lines.

## 2. Documentation self-test

Command: `python3 spec_spi_host/spi_host_spec_model.py`. Result: `54/54 checks passed`,
`SELFTEST OK`. Each trace is built by the default reading and must be accepted with no silent
deviation, in addition to the stated comparison.

| Id | Documentation example | Check | Result |
|----|-----------------------|-------|--------|
| D1 | RG `CONFIGOPTS.CLKDIV`: `T(sck) = 2*(CLK_DIV+1)*T(core)`; README: SCK toggles at 1/2 the core clock frequency | period and 50 % duty for CLKDIV 0, 1 | 2/2 |
| D2 | ToO figure "Impact of CSNLEAD, CSNTRAIL and CSNIDLE": lead, trail, idle of 4 ticks; labels "minimum (CSN*+1)" | figure lead = 4 ticks; exact 4 (CLKDIV+1) lines with CSN* = 3; one line shorter gives REQ-05 / REQ-06 / REQ-07; longer is clean with silent ids; CLKDIV 0, 1 | 11/11 |
| D3 | ToO "Idle Time Delays": CLKDIV 2, CSNIDLE 2 gives 9 clocks; CLKDIV 1, CSNIDLE 1 gives 4 clocks | `(CSNIDLE+1)(CLKDIV+1)`; `IDLEMIN` of the oracle | 3/3 |
| D4 | ToO figure "Standard SPI transaction (1 byte)": SCK for CPOL 0 and 1, CSB, SD[0] for CPHA 0 and 1, sampling events for FULLCYC 0 and 1 | column-exact `sck` and `csb`; `sd_o[0]` change columns; sampling columns of FULLCYC 0 and, one half period later, of FULLCYC 1; read word; pins identical with FULLCYC = 1; four CPOL/CPHA combinations | 20/20 |
| D5 | ToO figure "Serial bit ordering for 32-bit data words", ByteOrder=1 | serial order `t[7..0], t[15..8], t[23..16], t[31..24]`; TX stream; RX word | 3/3 |
| D6 | PG: `W = {A[7:0], A[15:8], A[23:16], C[7:0]}` sends the command code first and the address MSB first | serial stream equals `{C, A[23:0]}` | 1/1 |
| D7 | ToO figures "Flash Read" and "Fast read": first byte `0x03`, `0x0b` on SD[0] | `sd_o[0]` per column from the fall of CSB | 2/2 |
| D8 | ToO-DD figure "Shift Register During Standard SPI Transaction": bytes `0x12`, `0x34` on `sd_o[0]`; `sd_i[1]` gives `rx_data_o` = `0xcf` | 24 columns of `sd_o[0]`; first received byte | 2/2 |
| D9 | ToO "Command Length and Alignment in DATA": zero padding in the most significant bytes | padded word accepted; non-zero pad gives REQ-14 | 2/2 |
| D10 | RG `CONFIGOPTS.CPOL`: idle level and pulse polarity | idle and active levels for CPOL 0, 1 | 2/2 |
| D11 | RG `COMMAND.LEN`: LEN + 1 bytes; ToO-DD figure of "Basic Operation": lead, trail, idle of 2 columns | 8, 16, 32 pulses; 2/2/2 lines with CSN* = 1 | 4/4 |
| D12 | INTERFACE.md section 7: trace format and its example | round trip with opaque columns and an unknown header key; the syntax example parses | 2/2 |

Examples of the documentation outside the slice, not reproduced: every Dual or Quad waveform
(the Quad transaction figure, the Fast Read Quad I/O figure, the Quad bit-ordering figure, the
four-segment alignment figure beyond its Standard segment), multi-segment and dummy-cycle parts
of the flash figures, the configuration-change figures (two chip-selects, CSID change), the
`CLKDIV` = 3 timeslice figure (the harness constrains `CLKDIV` to 0..1), the Byte Select, Byte
Merge, milestone-signal, `IdleCSBActive` and appendix figures (internal signals, Dual speed or
`CSAAT` = 1).

## 3. Probe traces

Run by `python3 spec_spi_host/test_oracle_equiv.py --probes-only` in SV (Icarus Verilog) and
Python, in both documentation versions, under the default parameters and under `STRICT = 1`:
208 runs of 52 probes, all PASS, SV equal to Python on every line. Base configuration: all
`CONFIGOPTS` fields 0 unless stated. Outcomes are those of master; earlgrey_1.0.0 is identical
except where noted.

### 3.1 One probe per silent default: specification-clean under defaults, flagged under STRICT

| Probe | Trace | Default | STRICT |
|-------|-------|---------|--------|
| P-S01 | fall of `csb` 2 lines after the COMMAND write (default 0) | clean; S-01 | REQ-04 at line 3 |
| P-S01b | fall of `csb` 40 lines after the COMMAND write | clean; S-01 | REQ-04 at line 3 |
| P-S02 | idle time exceeded by 2 lines with the second command pending | clean; S-02 | REQ-07 at line 22 |
| P-S03 | lead time one line above `(CSNLEAD+1)` half periods | clean; S-03 | REQ-05 at line 4 |
| P-S04 | trail time 3 lines above `(CSNTRAIL+1)` half periods | clean; S-04 | REQ-06 at line 20 |
| P-S05 | one SCK phase lengthened by 2 lines | clean; S-05 | REQ-02 at line 10 |
| P-S06 | `sd_o[0]` changes one line after the launch edge (CLKDIV = 1) | clean; S-06 | REQ-09, REQ-10 at line 3 |
| P-S06b | `sd_o[0]` changes one line before the launch edge (CLKDIV = 1) | clean; S-06 | REQ-09, REQ-10 at line 6 |
| P-S06c | `sd_o[0]` does not hold the last bit until the rise of `csb` | clean; S-06 | REQ-09, REQ-10 at line 19 |
| P-S07 | `sd_en[2:1]` = 11 on an idle line | clean; S-07 | REQ-11 at line 1 |
| P-S07b | CPHA = 1: `sd_en[0]` = 0 on the line of the fall of `csb` | clean; S-07 | REQ-11 at line 3 |
| P-S08 | CPOL = 1: `sck` = 0 on line 0, 1 from line 1 | clean; S-08 | REQ-01 at line 0 |
| P-S09 | CPOL = 1, CSNIDLE = 3: `sck` rises 2 lines before the first fall of `csb` | clean; S-08, S-09 | REQ-01 at line 0 |
| P-S10 | `st_active` = 0 on the first line with `csb` = 0 | clean; S-10 | REQ-18 at line 3 |
| P-S11 | second command written during the first; `st_active` falls between the transactions | clean; S-11 (earlgrey: clean, no silent id) | REQ-18 at line 20 (earlgrey: clean) |
| P-S12 | `st_txstall` = 1 on one line of the transaction | clean; S-12 | REQ-17 at line 7 |
| P-S13 | FULLCYC = 1: the read word holds the values one half period after the sampling edges | clean; S-13 | REQ-13 at line 28 |
| P-S14 | bidirectional command, no read before `eot`, `EOT_CHECK = 0` | clean; S-14 | REQ-16 at line 35 |
| P-S14b | the same with `EOT_CHECK = 1` (default) | REQ-16 at line 35 | REQ-16 at line 35 |

S-09 cannot occur without S-08 (`silent_defaults.md` 3.4). S-11 exists for master only (D-1).

### 3.2 Requirements and failure patterns

| Probe | Trace | Default | STRICT |
|-------|-------|---------|--------|
| P-DEF | default reading, one bidirectional byte | clean | clean |
| P-DEF2 | default reading, two commands back to back, CPOL = CPHA = FULLCYC = 1, CLKDIV = 1 | clean | clean |
| P-R01a | CPOL = 0: `sck` = 1 on line 0 (the level before the first command is judged) | REQ-01 at line 0 | REQ-01 at line 0 |
| P-R01b | CPOL = 1: `sck` returns from 1 to 0 before the first command | REQ-01 at line 2 | REQ-01 at line 0 |
| P-R01c | `sck` pulse while `csb` = 1 between two commands | REQ-01 at line 22 | REQ-01 at line 22 |
| P-R02 | CLKDIV = 1: an active SCK phase of one line | REQ-02 at line 14 | REQ-02 (with REQ-09, REQ-10) at line 14 |
| P-R03a | 7 SCK pulses for LEN = 0 | REQ-03 at line 20 | REQ-02 at line 18 |
| P-R03b | ninth SCK pulse for LEN = 0 | REQ-03 at line 20 | REQ-03 at line 20 |
| P-R04a | `csb` = 0 before any COMMAND write | REQ-04 at line 1 | REQ-04 (with REQ-18) at line 1 |
| P-R04b | second assertion of `csb` with one command issued | REQ-04 at line 24 | REQ-04 at line 24 |
| P-R05 | lead time one line below the minimum | REQ-05 at line 5 | REQ-05 at line 5 |
| P-R06 | trail time one line below the minimum | REQ-06 at line 21 | REQ-06 at line 21 |
| P-R07 | idle time one line below the minimum | REQ-07 at line 22 | REQ-07 at line 22 |
| P-R08 | second command never executed | REQ-08 at line 72 (`eot`) | REQ-04 at line 24 |
| P-R09 | `sd_o[0]` wrong on a sampling-edge line | REQ-09, REQ-10 at line 10 | same |
| P-R09b | bytes of the TXDATA word sent most significant byte first | REQ-09, REQ-10 at line 5 | same |
| P-R09c | CSNLEAD = 0, CLKDIV = 0: `sd_o[0]` wrong on the line of the fall of `csb` (deferred check) | REQ-09, REQ-10 at line 4 (wrong line: 3) | REQ-09, REQ-10 at line 3 |
| P-R09d | CSNLEAD = 1: `sd_o[0]` takes the first bit one line after the fall of `csb` | clean; S-06 | REQ-09, REQ-10 at line 3 |
| P-R11a | `sd_en[0]` = 0 on a sampling-edge line | REQ-11 at line 14 | same |
| P-R11b | `sd_en[1]` = 1 during the segment | REQ-11 at line 14 | same |
| P-R12 | `sd_en[3]` = 1 during the segment | REQ-12 at line 14 | same |
| P-R13 | one bit of the read word differs from `sd_i[1]` (FULLCYC = 0) | REQ-13 at line 28 | same |
| P-R13b | read word bit-reversed within the byte | REQ-13 at line 28 | same |
| P-R14 | non-zero padding in the read word | REQ-14 at line 28 | same |
| P-R15a | RXDATA word after a TX-only command | REQ-15 at line 29 | same |
| P-R15b | RXDATA word read before the last bit of its segment is sampled | REQ-15 at line 64 | same |
| P-R17a | `st_active` = 1 before any COMMAND write | REQ-17 at line 1 | same |
| P-R17b | `st_rxstall` = 1 on line 0 | REQ-17 at line 0 | same |
| P-R18 | `st_active` never 1 | REQ-18 at line 44 (`eot`) | REQ-18 at line 3 |
| P-O1 | CLKDIV = 2 | `cfg_oob` O1 | `cfg_oob` O1 |
| P-O4 | `eot` 13 lines after the last activity | `cfg_oob` O4 | `cfg_oob` O4 |
| P-O5 | read 5 lines after the first rise of `csb` | `cfg_oob` O5 | `cfg_oob` O5 |
| P-O6 | `sd_i[1]` changes on a sampling edge | `cfg_oob` O6 | `cfg_oob` O6 |

### 3.3 Failure patterns named in the commissioning brief

| Pattern | Treatment | Evidence |
|---------|-----------|----------|
| invented latency bounds | none in the specification layer; a latency of 40 lines is clean | P-S01b |
| settle windows inconsistent between phases | the single admitted change of `sck` (CPOL = 1) is admitted on every line before the first fall of `csb`, before and after the COMMAND write | P-S08, P-S09, P-R01b |
| levels before the first enable left unjudged | `sck` (CPOL = 0), `csb`, `st_active`, `st_txstall`, `st_rxstall` are judged from line 0 | P-R01a, P-R04a, P-R17a, P-R17b |
| requirements enforced before the outputs have settled | with CPOL = 1 the idle level is enforced only on the lines `F - 1` and `F` and after the first transaction | P-S08 |
| a "minimum" treated as an exact value | CSNLEAD, CSNTRAIL, CSNIDLE and the half period are lower bounds; equality is S-02..S-05 | P-S02..P-S05, D2 |

## 4. SV against Python

4.1 Command: `python3 spec_spi_host/test_oracle_equiv.py --n 120 --seed 1` (Icarus Verilog; 3 min
52 s wall clock). Result: `EQUIV OK`; 10973 random traces plus the probes; 0 failures. Six
parameter sets, each under both documentation versions:

| Set | Parameters |
|-----|------------|
| P0 | defaults |
| P1 | `STRICT=1` |
| P2 | `CMD_LAT_DEF=2` |
| P3 | `STRETCH=0, SD_SKEW=0, RX_AMB=0, EOT_CHECK=0` |
| P4 | `STRICT=1, CMD_LAT_DEF=3` |
| P5 | `RX_CHECK=0, CMD_LAT_DEF=1, EOT_CHECK=0` |

4.2 Counts for P0 (master / earlgrey_1.0.0) and P1 (master / earlgrey_1.0.0).

| Class | Requirement | P0 traces | P0 with spec_viol | P1 traces | P1 with spec_viol |
|-------|-------------|-----------|-------------------|-----------|-------------------|
| ACCEPT | one admissible reading drawn at random (latency -`CMD_LAT_DEF`..19 lines, lead, trail and idle margins 0..4, up to 3 lengthened phases, launch skew -1/0/+1, undefined pin values random, three output-enable windows, pre-command `sck` level, four `st_active` alignments, FULLCYC instant per bit, read and `eot` placement); no spec_viol, no cfg_oob | 120 / 120 | 0 / 0 | 120 / 120 | 0 / 0 |
| DEFAULT | the default reading; no spec_viol, no silent_viol, no cfg_oob | 120 / 120 | 0 / 0 | 120 / 120 | 0 / 0 |
| FLIP | one determined pin bit inverted; first spec_viol on that line | 120 / 120 | 120 / 120 | 120 / 120 | 120 / 120 |
| SFLIP | STRICT: one pin predicted by `exp_valid` inverted; first spec_viol on that line, or cfg_oob at or before it | n/a | n/a | 120 / 120 | 112 / 112 |
| FLIPDC | one undetermined pin bit inverted on a line with `csb` = 0; agreement only | 120 / 120 | 32 / 35 | 120 / 120 | 0 / 0 |
| RXFLIP | one bit of a read word inverted (FULLCYC = 0); REQ-13 or REQ-14 on that line | 42 / 45 | 42 / 45 | 32 / 44 | 32 / 44 |
| EVENT | event mutation; agreement only | 120 / 120 | 11 / 13 | 120 / 120 | 12 / 14 |
| RANDOM | random pins and events; agreement only | 120 / 120 | 92 / 83 | 120 / 120 | 83 / 89 |
| NOISE | legal trace with a random burst; agreement only | 120 / 120 | 84 / 90 | 120 / 120 | 103 / 95 |

In every parameter set and version: every ACCEPT and DEFAULT trace is accepted, every FLIP trace
is rejected on the flipped line, every RXFLIP trace is rejected on the read line, and SV and
Python agree on every line of every trace. The SFLIP traces without spec_viol (8 of 120 in each
version) are those in which the inverted `sck` or `csb` value makes the trace violate INTERFACE.md
section 5 or section 1, item 6 on or before that line (`cfg_oob`).

4.3 Compared per line for every trace: `exp_valid`, `exp_csb`, `exp_sck`, `exp_sd0` (during the
line); `spec_viol`, `req_viol`, `silent_viol`, `silent_id`, `cfg_oob`, `oob_id` (after the line).

4.4 "Determined" (FLIP) is computed by `spi_host_spec_model.det_mask`: a pin bit is determined on
a line if its inversion alone sets `spec_viol` on that line. Share of determined (`csb`, `sck`,
`sd_o[0]`) line-pins in the ACCEPT traces: 64 % under the defaults, 79 to 80 % with `STRETCH = 0,
SD_SKEW = 0`, 86 to 87 % under `STRICT`. An undetermined pin is either unjudged (section 11.2 of
`requirements.md`) or its inversion is one of the admitted readings on that line (a longer phase,
a later edge) and is judged on a later line: 32 of 120 FLIPDC traces of P0 master end in a
specification violation after the flipped line.

4.5 Coverage of identifiers: REQ-01..REQ-18 and S-01..S-14 were each reported at least once
(REQ-19 has no check).

4.6 Sensitivity of the test. Twelve single-line mutations of the SV were run with
`SPI_HOST_ORACLE_SV=<mutant> python3 spec_spi_host/test_oracle_equiv.py --n 10 --seed 4`; each
was detected.

| Mutation | Failures (of about 900 random traces; probes not counted) |
|----------|----------|
| lead minimum lowered by one line | 6 |
| bit order within a byte reversed | 710 |
| trail minimum not checked | 9 |
| RX: a mismatch with either candidate is a violation | 110 |
| contract condition O5 at 7 lines | 4 |
| second transaction uses the first TXDATA word | 348 |
| idle minimum raised by one line | 143 |
| launch skew admitted at CLKDIV = 0 | 12 |
| `exp_csb` never predicts the rise | 620 |
| S-11 evaluated for earlgrey_1.0.0 | 27 |
| one pulse short accepted | 649 |
| deferred fall-line check removed | 2 |

## 5. Formal sanity

| # | Command | Result |
|---|---------|--------|
| 5.1 | `sby -f -d /tmp/spi_sby_bmc spec_spi_host/formal/bmc.sby` | PASS, depth 40, all inputs free: `spec_viol == |req_viol`, `silent_viol == |silent_id`, `cfg_oob == |oob_id`, `req_viol[18] == 0`, the verdict and the silent ids are frozen after `spec_viol`, `exp_valid == 0` after `spec_viol` or `cfg_oob` |
| 5.2 | `sby -f -d /tmp/spi_sby_reach spec_spi_host/formal/reach.sby` | the assertion "no clean verdict" FAILS in frame 46 as expected (`expect fail`; 3 s): a trace with one executed command, one read, `eot`, no `spec_viol`, no `silent_viol`, no `cfg_oob` is reachable |

These two runs show that the module passes through the model-checking flow and that its
assumptions are not vacuous. No property of the oracle against the documentation was proven.

## 6. Limits of this evidence

6.1 Sections 3 and 4 show that two implementations by one author agree, and that the oracle
accepts the readings its author enumerated. They do not show that either agrees with the
documentation; only section 2 and the quotation check 1.9 bear on that. The trace builder is by
the same author as the oracle.

6.2 The model and the oracle were not run against any RTL, testbench or checker model.

6.3 Findings to be re-examined before they are reported as specification violations:
* REQ-08 or REQ-16 alone: reproduce with a later `eot` (`requirements.md` 11.4); with
  `EOT_CHECK = 0` both are silent.
* REQ-12 alone: the requirement rests on figures (class R).
* REQ-09/REQ-10 on a launch-edge line with `CLKDIV = 0` after a lengthened phase
  (`requirements.md` 11.5).
* REQ-18 alone: the requirement states existence only; its class is R.
Findings that carry only S-ids are not specification violations.

6.4 Blind spots of the default specification layer: the lines listed in `requirements.md` 11.2;
the position and length of lengthened SCK phases (11.3); a read word that mixes the two FULLCYC
instants (11.6); any latency from a COMMAND write to the fall of `csb`.

6.5 The silent default `CMD_LAT_DEF = 0` has no numeric support in the text. S-01 is expected to
be set on traces of a design with a command FIFO; the parameter is to be set by the harness after
calibration, and it never affects `spec_viol` unless `STRICT = 1`.

# SPI Host conformance interface (v1: Standard mode, one chip-select, one or two single-segment commands)

Target: OpenTitan SPI Host. Two pinned versions under `artifacts/opentitan_spi_host/` (`master`,
`earlgrey_1.0.0`). All formal models are single-clock, synthesizable SystemVerilog
(Yosys-compatible, 2-state, `default_nettype none`) and share this port list.

This file contains nothing derived from the RTL or the DV code beyond signal and register names
that appear in the documentation. It may be read by the author of the documentation-only oracle
and is that author's only technical input besides the documentation listed in Section 9.
Checker-side timing is specified in `INTERFACE_CHECKER.md`; the scenario decision is recorded in
`SCENARIO.md`; candidate checker defects are listed in `HYPOTHESES.md`; effort is estimated in
`EFFORT.md`. **The oracle author must not read those four files.**

## 1. Scenario

1. Reset (`rst_n` low for at least one cycle). After reset release and before trace line 0 the
   environment writes, in this order: `CONFIGOPTS` (the static configuration of Section 2);
   `CONTROL` with `SPIEN` = 1, `OUTPUT_EN` = 1, `SW_RST` = 0; `CSID` = 0. `ERROR_ENABLE`,
   `EVENT_ENABLE` and `INTR_ENABLE` hold arbitrary values. None of these registers is written
   again. The IP parameters are `NumCS` = 1 and `ByteOrder` = 1.
2. From line 0 on, the environment issues `N_CMD` commands, `N_CMD` in {1, 2}. For each command
   it performs one write to the `TXDATA` window and then one write to `COMMAND`. The `COMMAND`
   value has `SPEED` = 0 (Standard), `CSAAT` = 0, `DIRECTION` in {2 (TX only), 3 (bidirectional)}
   and `LEN` in {0, 1, 3}. The `TXDATA` write carries exactly `LEN + 1` enabled bytes, in the
   low-order byte lanes (`tx_be` = `0001`, `0011` or `1111`).
3. Each command is therefore a complete SPI transaction of one segment. The second command may be
   written while the first is in progress or after it has ended.
4. The environment reads the `RXDATA` window once for every word the IP reports as available
   (`STATUS.RXQD`), and not otherwise. The number of read events in a trace is therefore the
   number of words the IP made available before the end of the trace. The environment polls
   slowly: no read is issued earlier than 8 lines after the first rising edge of `csb` in the
   trace.
5. The environment causes no error condition: it writes `COMMAND` at most twice, never writes
   `TXDATA` beyond the two words above, and reads `RXDATA` only as stated in item 4. It applies
   no reset and no register write other than those listed.
6. `eot` marks the end of the test. The environment sets it on one line, at least 16 lines after
   the last line on which `csb` = 0, `st_active` = 1 or an event occurred. No event follows it.
   A trace without `eot` has no verdict.
7. Device side. `sd_i` is the level at the IP's four data input pins. The harness admits only
   traces that satisfy the device assumption of Section 5.
8. `st_txstall`, `st_rxstall` and `st_active` are the values of `STATUS.TXSTALL`,
   `STATUS.RXSTALL` and `STATUS.ACTIVE`. They are design outputs. The oracle must not use them as
   a time reference and may check them only where the documentation defines them.

## 2. Ports

```
input  logic        clk,
input  logic        rst_n,
// static configuration (written before line 0; constant afterwards)
input  logic        cpol,          // CONFIGOPTS.CPOL
input  logic        cpha,          // CONFIGOPTS.CPHA
input  logic        fullcyc,       // CONFIGOPTS.FULLCYC
input  logic [3:0]  csnlead,       // CONFIGOPTS.CSNLEAD   (harness constrains to 0..3)
input  logic [3:0]  csntrail,      // CONFIGOPTS.CSNTRAIL  (harness constrains to 0..3)
input  logic [3:0]  csnidle,       // CONFIGOPTS.CSNIDLE   (harness constrains to 0..3)
input  logic [15:0] clkdiv,        // CONFIGOPTS.CLKDIV    (harness constrains to 0..1)
// register-side events (at most one of tx_wr, cmd_wr, rx_rd, eot per line)
input  logic        tx_wr,         // a write to the TXDATA window completes
input  logic [31:0] tx_wdata,      //   write data
input  logic [3:0]  tx_be,         //   byte enables
input  logic        cmd_wr,        // a write to COMMAND completes
input  logic [19:0] cmd_len,       //   COMMAND.LEN       (9 bits in earlgrey_1.0.0; upper bits 0)
input  logic [1:0]  cmd_dir,       //   COMMAND.DIRECTION
input  logic [1:0]  cmd_speed,     //   COMMAND.SPEED
input  logic        cmd_csaat,     //   COMMAND.CSAAT
input  logic        rx_rd,         // a read of the RXDATA window completes
input  logic [31:0] rx_rdata,      //   data returned by the IP
input  logic        eot,           // end of test (Section 1, item 6)
// design-reported status (per line)
input  logic        st_txstall,    // STATUS.TXSTALL
input  logic        st_rxstall,    // STATUS.RXSTALL
input  logic        st_active,     // STATUS.ACTIVE
// pins (per line)
input  logic        sck,           // pin sck
input  logic        csb,           // pin csb[0]
input  logic [3:0]  sd_o,          // pins sd[3:0]: value driven by the IP
input  logic [3:0]  sd_en,         // pins sd[3:0]: output enable of the IP (1 = the IP drives the line)
input  logic [3:0]  sd_i           // pins sd[3:0]: level at the IP's inputs
```

Meaning of an event on line *i*: the bus access has completed at the clock edge that starts
cycle *i*. The IP may react to it from line *i* on. This file states no latency from an event to
a pin; whatever the documentation states about it is for the oracle author to establish.

## 3. Oracle outputs

| Output | Meaning |
|---|---|
| `spec_viol` | Sticky. The trace so far violates the documentation under every admissible reading. |
| `req_viol[N-1:0]` | Sticky, one bit per numbered requirement of the oracle's `requirements.md`. |
| `silent_viol` | Sticky. The trace deviates from a default adopted where the documentation is silent, without violating the specification layer. |
| `silent_id[M-1:0]` | Sticky, one bit per numbered default of `silent_defaults.md`. |
| `cfg_oob` | Sticky. The configuration, the events or `sd_i` are outside Sections 1, 2 and 5 (list in Section 6). A verdict on such a trace is outside the contract. |
| `oob_id[K-1:0]` | Sticky, one bit per condition of Section 6. |

Requirements that can be judged only when the test ends (for example a transaction that never
completes) are evaluated on the line with `eot` = 1. The verdict of a trace is the value of the
outputs on the `eot` line.

The oracle is delivered as a synthesizable module with the ports of Section 2 and as a Python
model with the same per-line outputs, as for the two earlier targets.

## 4. Sampling convention (binding)

Trace line *i* holds the signal values during core-clock cycle *i* (after the rising edge that
starts cycle *i*). A synchronous model reads line *i* at the rising edge that ends cycle *i*.
Line 0 is the first cycle after the configuration writes of Section 1, item 1. An edge of `sck`
or `csb` "on line *i*" means that the value on line *i* differs from the value on line *i*-1. No
edge is defined on line 0; the harness guarantees that `csb` = 1 on line 0 and that no event
occurs on line 0.

The IP has one clock. `sck`, `csb`, `sd_o` and `sd_en` are outputs of the IP and change only at
edges of `clk`. The IP reads `sd_i` at rising edges of `clk`; an input read at the edge that ends
cycle *i* has the value of line *i*.

## 5. Device assumption

`sd_i[1]` changes only on a line on which one of the following holds:

1. `csb` = 1 on that line or on the previous line (the device is deselected, or has just been
   selected);
2. `sck` has, on that line, the edge on which data is asserted: the trailing edge if `cpha` = 0,
   the leading edge if `cpha` = 1. "Leading" and "trailing" are the terms of the section
   "SPI Protocol Basics": with the configured `cpol` as the idle level, a leading edge is a
   change of `sck` from `cpol` to the opposite level and a trailing edge is the change back.

`sd_i[i]` for a line *i* that the IP drives (`sd_en[i]` = 1) is not constrained by this file.
The oracle takes received data from `sd_i[1]` and makes no assumption about `sd_i[0]`, `sd_i[2]`,
`sd_i[3]`.

Rationale: a serial device changes its output in response to clock and chip-select edges and at
no other time. The oracle may strengthen what it requires of the device only on the basis of the
documentation, and reports a received-data requirement as violated only if it is violated for
every sampling instant the documentation admits.

## 6. Conditions that raise `cfg_oob`

| ID | Condition |
|---|---|
| O1 | `csnlead`, `csntrail` or `csnidle` above 3, or `clkdiv` above 1 |
| O2 | `cmd_speed` != 0, `cmd_csaat` != 0, `cmd_dir` not in {2, 3}, or `cmd_len` not in {0, 1, 3} on a `cmd_wr` line |
| O3 | more than two `cmd_wr`; a `cmd_wr` not preceded by its own `tx_wr`; more `tx_wr` than commands; `tx_be` not the low `cmd_len + 1` lanes of the command that follows |
| O4 | more than one event on a line; an event after `eot`; `eot` placed against Section 1, item 6 |
| O5 | `rx_rd` earlier than 8 lines after the first rising edge of `csb` |
| O6 | `sd_i[1]` changes against Section 5 |

The harness of the formal search assumes `!cfg_oob` on every line.

## 7. Canonical trace format

Reader and writer: `tools/spi_host_trace.py` (to be written with the first component; every
component uses it).

```
# comment lines start with '#'
version=master            # or eg
cpol=0
cpha=0
fullcyc=0
csnlead=0
csntrail=0
csnidle=0
clkdiv=0
---
<sck> <csb> <sd_o> <sd_en> <sd_i> <st_txstall> <st_rxstall> <st_active> [<event>]
```

1. One line per core-clock cycle from line 0. `sck`, `csb` and the three status values are one
   binary digit each. `sd_o`, `sd_en`, `sd_i` are one hexadecimal digit each (bit 3 is the most
   significant).
2. `<event>` is absent or one of:

   | Token | Event |
   |---|---|
   | `T:<data>:<be>` | `tx_wr`; `<data>` 8 hexadecimal digits, `<be>` 1 hexadecimal digit |
   | `C:<len>:<dir>:<speed>:<csaat>` | `cmd_wr`; decimal fields |
   | `R:<data>` | `rx_rd`; `<data>` 8 hexadecimal digits |
   | `E` | `eot` |

3. Header keys are decimal or `0x` hexadecimal. `version` selects the documentation and the
   checker version; it does not change the format.
4. Example of the syntax (line 0, three lines with or without events while the bus is idle, and
   the last line; the lines with bus activity are omitted and no timing is implied):

   ```
   0 1 0 0 f 0 0 0
   0 1 0 0 f 0 0 0 T:000000a5:1
   0 1 0 0 f 0 0 0
   0 1 0 0 f 0 0 0 C:0:2:0:0
   ...
   0 1 0 0 f 0 0 0 E
   ```

## 8. Rules carried over from the PWM and PATTGEN work

1. A trace is a specification violation only if it violates the documentation under every
   admissible reading. Behaviour the documentation does not define belongs to the silent layer.
2. Each numbered requirement cites the documentation passage it formalises, for both versions.
   Where the two versions of the documentation differ, the oracle has a version parameter and the
   difference is recorded.
3. Every ambiguity found is recorded with its admissible readings; none is resolved by guessing
   what the design does.
4. Write orders and timings follow what the real regression sequences do; a scenario the
   regression cannot produce is labelled as such by the harness, not by the oracle.
5. No result is claimed until it is replayed on the real, unmodified UVM classes.
6. Every exposure of the oracle author to a forbidden source is recorded in the oracle's
   independence log.

## 9. Documentation relevant to the slice

The oracle author may read, for each version `<v>` in {`master`, `earlgrey_1.0.0`}:

| File | Sections relevant to v1 |
|---|---|
| `artifacts/opentitan_spi_host/<v>/README.md` | all |
| `artifacts/opentitan_spi_host/<v>/doc/theory_of_operation.md`, from the start to the heading "Design Details" (master lines 1-659, earlgrey lines 1-648) | "SPI Protocol Basics"; "Command Interface"; "Creating a SPI Command from multiple segments"; "About Command Segments"; "CSID Register"; "Configuration Options" with "Clock rate selection", "Chip-select Timing Control", "Clock Phase and Polarity", "Full-Cycle Sampling"; "Idle Time Delays When Changing Configurations"; "Special Command Fields"; "Chip Select Masks"; "Back-to-back Segments"; "Data Formatting" with "Input and Output Byte Ordering" and "Command Length and Alignment in DATA"; "SPI Events and Event Interrupts" with "Stall Conditions"; "Status Indicators"; "SPI_HOST Enable"; "SPI_HOST Output Enable" |
| `artifacts/opentitan_spi_host/<v>/doc/theory_of_operation.md`, "Design Details" and "Appendices" | Describes the implementation. It may be read. A statement taken from it is a requirement only if it concerns a pin, a register or a documented status bit, and each use is entered in the independence log. |
| `artifacts/opentitan_spi_host/<v>/doc/programmers_guide.md` | "Initializing the IP"; "Issuing Transactions" with "Loading TX data", "Byte-ordering Conventions", "Specifying the Segments", "Reading Back the Device Response" |
| `artifacts/opentitan_spi_host/<v>/doc/registers.md`, `artifacts/opentitan_spi_host/<v>/data/spi_host.hjson` | `CONTROL`, `STATUS`, `CONFIGOPTS`, `CSID`, `COMMAND`, `RXDATA`, `TXDATA`; parameters `NumCS`, `ByteOrder` |
| `artifacts/opentitan_spi_host/<v>/doc/interfaces.md` | pin and port list |
| `docs/GLOSSARY.md`, `docs/REPORT_TEMPLATE.md`, `AGENTS.md` | process |

The oracle author may not read: `artifacts/opentitan_spi_host/<v>/rtl/`, `dv/` (all of it),
`spi_agent/`, `data/spi_host_testplan.hjson`, `data/spi_host_sec_cm_testplan.hjson`,
`doc/checklist.md`; `harness/spi_host/` other than this file; and every path that
`AGENTS.md` Section 3.3 forbids to an oracle author.

Not in v1 and not to be formalised now: Dual and Quad speed, RX-only and dummy segments,
`CSAAT` = 1, more than one chip-select, pass-through, interrupts and error events, `SPIEN` or
`OUTPUT_EN` changes, software reset, changes of `CONFIGOPTS` after line 0.

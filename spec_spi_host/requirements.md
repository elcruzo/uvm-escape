# OpenTitan SPI Host: requirements for the v1 slice (revision 1)

## 1. Sources and conventions

1.1 Sources. For each version `V` in {`master`, `earlgrey_1.0.0`}:
`artifacts/opentitan_spi_host/V/doc/theory_of_operation.md` (ToO), `doc/programmers_guide.md`
(PG), `doc/registers.md` (RG), `doc/interfaces.md` (IF), `README.md` (RM),
`data/spi_host.hjson` (HJ); and `harness/spi_host/INTERFACE.md` (INT: port list, scenario,
sampling convention, contract conditions). No other source contributes content. A suffix selects
the version (ToO-M, ToO-E). A source cited without suffix has the quoted text in both versions.
Quotations are verbatim with link markup removed (`[text](target)` becomes `text`) and white
space normalised. ToO-DD marks a quotation from the part "Design Details" of ToO; each such use is
entered in `INDEPENDENCE_LOG.md` section 3.

1.2 Slice (INT section 1). `NumCS` = 1, `ByteOrder` = 1, `CSID` = 0, `SPIEN` = `OUTPUT_EN` = 1.
One or two commands; each is one TXDATA write followed by one COMMAND write with `SPEED` = 0,
`CSAAT` = 0, `DIRECTION` in {2, 3}, `LEN` in {0, 1, 3}. The configuration is static.

1.3 Verdict layers (`spi_host_spec_oracle.sv`, `spi_host_spec_model.py`).

* `spec_viol` / `req_viol`: the trace contradicts the documentation under every admissible
  reading. `req_viol[i]` corresponds to REQ-(i+1), REQ-01..REQ-19.
* `silent_viol` / `silent_id`: deviation from the default reading of `silent_defaults.md`
  (S-01..S-14) without a specification violation. Never a specification violation.
* `cfg_oob` / `oob_id`: the trace is outside INT sections 1, 2 and 5 (O1..O6). From the line on
  which `cfg_oob` rises no verdict of either layer is produced.
* `STRICT = 1`: the default reading is the only reading (section 9.3).

1.4 Classification.

* **F** (forced): a sentence or a figure states it and no other reading is admissible.
* **R** (reasonable reading): derived from sentences and figures that agree; no alternative
  reading is supported by a sentence or a figure. Enforced in the specification layer.
* **I** (interpretation): the documentation gives no value, or supports several. The
  specification layer admits every supported reading; one default is checked on the silent layer.

A requirement with several parts carries one class per part. Only the F and R parts reach
`spec_viol` under the default parameters.

1.5 Notation. Trace line `t` is core-clock cycle `t` (INT section 4). An edge on line `t` is a
difference between line `t` and line `t-1`.

* `H = CLKDIV + 1` (lines per half SCK period); `LEADMIN = (CSNLEAD+1) H`,
  `TRAILMIN = (CSNTRAIL+1) H`, `IDLEMIN = (CSNIDLE+1) H`.
* Command `j` (j = 1, 2): `x_j` line of its `tx_wr`, `a_j` line of its `cmd_wr`, `W_j` its TXDATA
  word, `B_j = LEN_j + 1` its byte count, `N_j = 8 B_j` its bit count.
* Transaction `j`: the `j`-th interval of lines with `csb = 0`. `F_j` line of the falling edge of
  `csb`, `R_j` line of the rising edge.
* Leading edge: `sck` changes from `cpol` to `!cpol`. Trailing edge: the change back (INT section
  5, ToO "SPI Protocol Basics"). `L_{j,n}`, `T_{j,n}`: lines of the leading and trailing edge of
  pulse `n` (n = 0 .. N_j-1) of transaction `j`.
* Sampling edge of bit `n`: `E_n = L_n` (`cpha = 0`), `E_n = T_n` (`cpha = 1`). Launch edge of
  bit `n`: `cpha = 0`: `F` for n = 0 and `T_{n-1}` for n > 0; `cpha = 1`: `L_n`.
* Serial bit `n` of a word `W`: `bit(W, n) = W[8 (n div 8) + 7 - (n mod 8)]`.

## 2. Serial clock

**REQ-01 SCK idle level.** Class F (level while idle; `cpol = 0` from line 0), R (`cpol = 1`
before the first transaction: envelope, A-05). Versions: both.
RG `CONFIGOPTS.CPOL`: *"The polarity of the sck clock signal. When CPOL is 0, sck is low when
idle, and emits high pulses. When CPOL is 1, sck is high when idle, and emits a series of low
pulses."* ToO "SPI Protocol Basics": *"Some devices expect the clock line to be low when the host
is idle, thus the clock should come as a sequence of positive pulses (`CPOL = 0`)."* *"On the
other hand, some devices expect `CPOL = 1`, meaning that the clock line is inverted: *high* when
idle with sequences of *negative* pulses."* ToO "Chip-select Timing Control": *"To avoid spurious
clock signals, changes to the `CONFIGOPTS` parameters take effect only at the end of a command
segment and only when all `CSB` lines are deasserted."* ToO "Idle Time Delays When Changing
Configurations": *"For example, if two devices have different requirements for `CPOL`, the clock
polarity should not toggle except when `CSB` is high (inactive) for all devices."* ToO-DD "Basic
Operation": *"Idle state: In this initial reset state, The `SCK` signal is low, and all `CSB`
lines are high (i.e., inactive)."*
Restatement.
(a) On every line `t >= F_1` with `csb = 1`: `sck = cpol`.
(b) On line `F_j` and on line `F_j - 1`: `sck = cpol`.
(c) Before `F_1`, `cpol = 0`: `sck = 0` on every line from line 0. The reset level and the
configured level coincide; no settling is involved.
(d) Before `F_1`, `cpol = 1`: `sck` is 0 or 1 on line 0, never changes from 1 to 0, and therefore
changes at most once, from 0 to 1. Two readings are admissible (A-05): the configured polarity
reaches the pin after the CONFIGOPTS write, or with the first command.

**REQ-02 SCK half period.** Class F (lower bound), I (equality: A-04, S-05). Versions: both.
RG-M `CONFIGOPTS.CLKDIV`: *"Core clock divider. Slows down subsequent SPI transactions by a factor
of (CLKDIV+1) relative to the SPI_HOST core clock frequency. The period of sck, T(sck) then
becomes `2*(CLK_DIV+1)*T(core)`."* RG-E: *"Core clock divider. Slows down subsequent SPI
transactions by a factor of (CLKDIV+1) relative to the core clock frequency. The period of sck,
T(sck) then becomes `2*(CLK_DIV+1)*T(core)`"*. ToO "Clock rate selection": *"For this reason the
maximum `SCK` frequency is at most one half the SPI_HOST core frequency."* RM: *"SPI SCK line
typically toggles at 1/2 the core clock frequency"*. ToO "Stall Conditions": *"During a stall
event, `CSB` remains active, and there are no `SCK` clock ticks until there is more data to
transmit or there is some space to receive more data."* *"The exact conditions for these
*transient* stall conditions are implementation dependent, and described in detail in the Design
Details section."* The formula of ToO "Clock rate selection" and the foot line of the timing
figure contradict RG; A-03 records why the RG value is the only admissible one.
Restatement. Inside a transaction every interval between two consecutive edges of `sck` (each
active phase `T_n - L_n` and each idle phase `L_{n+1} - T_n`) is at least `H` lines.
Specification layer: at least `H` (`STRETCH = 1`, default), exactly `H` (`STRETCH = 0`). Silent
default S-05: exactly `H`.

**REQ-03 Segment length.** Class F. Versions: both.
RG `COMMAND.LEN`: *"The number of bytes (or dummy cycles) in the segment will be equal to
`COMMAND.LEN` + 1."* RG `COMMAND.SPEED`: *"The speed for this command segment: "0" = Standard SPI.
"1" = Dual SPI. "2"=Quad SPI, "3": RESERVED."* ToO "Input and Output Byte Ordering": *"Finally
*within a given byte*, the most significant bits are transmitted and received first."* ToO
"Command Interface": *"The IP will automatically control the chip-select for each segment, by
asserting it at the start of a segment and desasserting it at the end."* RG `COMMAND.CSAAT`: *"If
`COMMAND.CSAAT` = 0, the chip select line is raised immediately at the end of the command
segment."* The figure "Standard SPI transaction (1 byte)" of ToO "Full-Cycle Sampling" shows 8
pulses for one byte.
Restatement. Transaction `j` contains exactly `N_j = 8 (LEN_j + 1)` pulses of `sck`: `csb` does
not rise before `T_{j,N_j-1}`, and `sck` has no edge between `T_{j,N_j-1}` and `R_j`.

## 3. Chip select

**REQ-04 CSB inactive level and causality.** Class F. Versions: both.
IF-M: *"Chip Select# (One hot, active low). There is one line per chip select."* IF-E: *"Chip
Select# (One hot, active low). The size of this port should match NumCS."* ToO "SPI Protocol
Basics": *"The assertion and deassertion of the target device's chip-select mark the beginning and
end of each command."* *"Bus traffic is composed of 'commands', each of which is initiated by the
host and targets a single device."* RG `CSID`: *"Controls which device to target with the next
command. This register is passed to the core whenever `COMMAND` is written. The core then asserts
cio_csb_o[`CSID`] during the execution of the command."* ToO "SPI_HOST Enable": *"Before any
commands are processed, the block must be enabled by writing one to the `CONTROL.SPIEN`
register."* ToO "Special Command Fields": *"The `COMMAND` register must be written once for each
command segment."*
Restatement. `csb = 1` on every line before `a_1`. The `j`-th falling edge of `csb` satisfies
`F_j >= a_j`. There are at most as many falling edges as COMMAND writes. With `CSID` = 0 and
`NumCS` = 1 the line is `csb[0]`, the only chip-select line on the interface (A-16).

**REQ-05 Lead time.** Class F (lower bound), I (equality: A-02, S-03). Versions: both.
ToO "Chip-select Timing Control": *"T<sub>LEAD</sub>: The minimum time between each falling edge
of `CSB` and the first leading edge of `SCK`."* *"This time delay is a half `SCK` cycle by default
but can be extended to as long as eight `SCK` cycles by setting the `CONFIGOPTS.CSNLEAD`
register."* Figure label: *"A<->B minimum (CSNLEAD+1)"*; foot: ticks of one half SCK period.
*"These settings are all minimum bounds, and delays in the FSM implementation may create more
margin in each of these timing constraints."* RG `CONFIGOPTS.CSNLEAD`: *"CS_N Leading Time.
Indicates the number of half sck cycles, CSNLEAD+1, to leave between the falling edge of cs_n and
the first edge of sck. Setting this register to zero corresponds to the minimum delay of one-half
sck cycle"*.
Restatement. `L_{j,0} - F_j >= LEADMIN`; `sck = cpol` on the lines `F_j .. L_{j,0} - 1`. No upper
bound is enforced. Silent default S-03: equality.

**REQ-06 Trail time.** Class F (lower bound), I (equality: A-02, S-04). Versions: both.
ToO: *"T<sub>TRAIL</sub>: The minimum time between the last trailing edge of `SCK` and the
following rising edge of `CSB`."* *"This time delay is a half `SCK` cycle by default but can be
extended to as long as eight `SCK` cycles by setting the `CONFIGOPTS.CSNTRAIL` register."* Figure
label: *"C<->D minimum (CSNTRAIL+1)"*. RG `CONFIGOPTS.CSNTRAIL`: *"CS_N Trailing Time. Indicates
the number of half sck cycles, CSNTRAIL+1, to leave between last edge of sck and the rising edge
of cs_n. Setting this register to zero corresponds to the minimum delay of one-half sck cycle."*
ToO: *"Typically the `CSB` line is automatically deasserted after the last edge of `SCK`."*
Restatement. `R_j - T_{j,N_j-1} >= TRAILMIN`. No upper bound is enforced (REQ-08 covers a
transaction that never ends). Silent default S-04: equality.

**REQ-07 Idle time.** Class F (lower bound), I (equality with a pending command: A-02, S-02).
Versions: both.
ToO: *"T<sub>IDLE</sub>: The minimum time between each rising edge of `CSB` and the following
falling edge."* *"This time delay is a half `SCK` cycle by default but can be extended to as long
as eight `SCK` cycles by setting the `CONFIGOPTS.CSNIDLE` register."* Figure label: *"D<->E
minimum (CSNIDLE+1)"*. RG `CONFIGOPTS.CSNIDLE`: *"Minimum idle time between commands. Indicates
the minimum number of sck half-cycles to hold cs_n high between commands. Setting this register to
zero creates a minimally-wide CS_N-high pulse of one-half sck cycle."* Unit check, ToO "Idle Time
Delays When Changing Configurations": `CLKDIV` 2, `CSNIDLE` 2 gives *"9 idle clocks"*; `CLKDIV` 1,
`CSNIDLE` 1 gives *"4 clocks"*; both equal `(CSNIDLE+1)(CLKDIV+1)`.
Restatement. `F_2 - R_1 >= IDLEMIN`. The requirement does not apply before `F_1`: no rising edge
of `csb` precedes it (A-15).

**REQ-08 Every command is executed.** Class R (A-10). Versions: both. Judged on the `eot` line.
ToO "Command Interface": *"A SPI transaction always consists of at least one segment, and the
Command Interface will begin to enact a new segment as soon as the previous segment has
completed."* ToO "Creating a SPI Command from multiple segments": *"Setting `COMMAND.CSAAT` to
zero indicates the end of a transaction, prompting the IP to raise `CSB` at the end of the
segment."* ToO-DD "Clock Divider": *"making it possible to immediately transition out of the idle
state as soon as a new command appears."* INT section 3: *"Requirements that can be judged only
when the test ends (for example a transaction that never completes) are evaluated on the line with
`eot` = 1."*
Restatement. On the `eot` line the number of rising edges of `csb` equals the number of COMMAND
writes. The documentation states no latency; the only deadline is the end of the test as INT
defines it. `EOT_CHECK = 0` moves this requirement to the silent layer (S-14).

## 4. Transmitted data

**REQ-09 Bit and byte order on `sd_o[0]`.** Class F. Versions: both.
ToO "SPI Protocol Basics": *"For example, in a Standard SPI command a number of instruction-,
address- or data-bytes are transmitted on `SD[0]`, and response bytes are received on `SD[1]`."*
ToO "Input and Output Byte Ordering": *"32-bit words placed in `TXDATA` are transmitted in
first-in-first-out order."* *"By default (`ByteOrder = 1`, for Little-Endian processors), the LSB
of `TXDATA` (i.e bits 7 though 0) is transmitted first, and the other bytes follow in order of
increasing significance."* *"Finally *within a given byte*, the most significant bits are
transmitted and received first."* RG `TXDATA`: *"Individual bytes are always transmitted with the
most significant bit first."* PG "Segmenting Considerations": *"Data words are *not* shared across
segments."* *"For the next TX segment, the transmitted data will start with the following *word*
from the TX FIFO."* PG "Byte-ordering Conventions": *"After this word are loaded into the `TXDATA`
window, the LSB (i.e., `W[7:0] = D[0][7:0]`) is transmitted first, by virtue of the `ByteOrder ==
1` configuration."* The figure "Serial bit ordering for 32-bit data words" lists, for ByteOrder=1,
`t[7] t[6] .. t[0] t[15] .. t[8] t[23] .. t[16] t[31] .. t[24]`.
Restatement. Bit `n` of transaction `j` is `bit(W_j, n)`; transaction `j` uses the word of the
`j`-th TXDATA write. The lines on which `sd_o[0]` must show it are those of REQ-10.

**REQ-10 Launch and sampling edges.** Class F (the bit is present on the line before its sampling
edge and on the line of the edge), I (cycle alignment of the change with the launch edge: A-06,
S-06). Versions: both.
ToO "SPI Protocol Basics": *"Devices with `CPHA = 0` expect that both the host and device will be
sampling data on the *leading* edge, and asserting data on the *trailing* edge."* *"When `CPHA =
0` the first output bit is asserted with the falling edge of `CSB`."* *"Conversely, if `CPHA = 1`
data is always asserted on the leading edge of `SCK` and sampled on the trailing edge of `SCK`."*
RG `CONFIGOPTS.CPHA`: *"The phase of the sck clock signal relative to the data. When CPHA = 0, the
data changes on the trailing edge of sck and is typically sampled on the leading edge. Conversely
if CPHA = 1 high, data lines change on the leading edge of sck and are typically sampled on the
trailing edge."*
Restatement. For every bit `n` of every transaction, `sd_o[0] = bit(W, n)` on the forced lines:

| `cpha` | Forced lines of bit `n` (`SD_SKEW = 1`, default) | Additional forced lines with `SD_SKEW = 0` |
|---|---|---|
| 0 | every line after the launch edge up to and including `E_n = L_n`; when `H = 1`, also the line of the launch edge `T_{n-1}` (n > 0); for n = 0, the line `F` when `L_0 = F + 1` (checked on line `L_0`) | the line of the launch edge (`F`, `T_{n-1}`) |
| 1 | every line after the launch edge `L_n` up to and including `E_n = T_n`; when `H = 1`, also line `L_n` | line `L_n` |

In every case the line `E_n - 1` and the line `E_n` are forced: the device samples on the edge
between them. The remaining lines of a bit (the line of the launch edge when the following phase
is longer than one line, and the lines after `E_n`) are not judged in the specification layer:
the text names the edge, not the cycle (A-06). When `H = 1` a shift of one line would place the
change on a sampling edge, which contradicts both quoted sentences; exact alignment is then
forced. Silent default S-06: `sd_o[0]` changes on the line of the launch edge and holds the last
bit until `R - 1`.

**REQ-11 Output enables of `sd[0]` and `sd[1]`.** Class F (inside the forced range), I (extent of
the enable window outside it: A-09, S-07). Versions: both.
ToO "SPI Protocol Basics": *"Therefore, for Standard-mode commands `SD[0]` is always configured as
an output and `SD[1]` is always an input."* ToO "About Command Segments": *"For a device using
"Standard" SPI commands, each command is very consistent in structure: the host transmits data on
`SD[0]`, and always receives data on `SD[1]`."* RG `CONTROL.OUTPUT_EN`: *"Enable the SPI host
output buffers for the sck, csb, and sd lines."*
Restatement. `sd_en[0] = 1` and `sd_en[1] = 0` on every line from the first forced line of bit 0
(REQ-10) to the last sampling edge `E_{N-1}` of the transaction, inclusive. Silent default S-07:
`sd_en[1:0] = 01` on every line with `csb = 0`.

**REQ-12 Output enables of `sd[3:2]`.** Class R (three figures; no sentence). Versions: both.
ToO "About Command Segments": *"many commands require that some segments are transmitted in
Standard-mode (only on `SD[0]`), while the bulk of the data is transmitted in Dual- or
Quad-mode."* The figures "Example Quad SPI transaction" (ToO "Command Interface"), "Serial bit
ordering for 6 bytes transmitted" (ToO "Command Length and Alignment in DATA") and the Fast Quad
Read figure of PG draw `SD[2]` and `SD[3]` as `z` during the Standard-mode segment.
Restatement. `sd_en[3:2] = 00` on the lines of the REQ-11 range. Silent default S-07: `sd_en[3:1]
= 000` on every line.

## 5. Received data

**REQ-13 Received bits.** Class F (order, source line `sd_i[1]`, sampling edge for `fullcyc` = 0),
I (sampling instant for `fullcyc` = 1: A-08, S-13). Versions: both.
ToO "About Command Segments": *"For bidirectional segments, the SPI_HOST IP will store one byte in
the RX FIFO for each byte transmitted from the TX FIFO."* ToO "Input and Output Byte Ordering":
*"Similarly, the first byte received is packed into the LSB of `RXDATA`, and the subsequent bytes
of each `RXDATA` word are packed in order of increasing significance."* *"Likewise, words received
from the SPI data lines are made available for reading from `RXDATA` in first-in-first-out
order."* RG `RXDATA`: *"(Though within each byte the most significant bit is always pulled from
the bus first.)"* ToO "Full-Cycle Sampling": *"In order to support these fastest data rates, the
SPI_HOST IP offers a modified "Full-cycle" (`CONFIGOPTS.FULLCYC`) timing mode where data can be
sampled a *full* cycle after the target device asserts data on the SD bus."* RG
`CONFIGOPTS.FULLCYC`: *"Rather than sampling the SD bus a half cycle after shifting out data, the
data is sampled a full cycle after shifting data out."*
Restatement. Let the `r`-th `rx_rd` belong to the `r`-th bidirectional command, with word `X`.
For each bit `n < N`: `X[8 (n div 8) + 7 - (n mod 8)]` equals `sd_i[1]` at an admissible sampling
instant of bit `n`.

| `fullcyc` | Admissible sampled values of bit `n` |
|---|---|
| 0 | `a_n` = `sd_i[1]` on line `E_n`. Under INT section 5 the lines `E_n - 1` and `E_n` carry the same value, so the instant within the pair is immaterial. |
| 1 | `a_n`, or `b_n` = `sd_i[1]` on the line of the next launch-type edge: `T_n` for `cpha = 0`; `L_{n+1}` for `cpha = 1`, and line `T_{N-1} + H` for the last bit. With `RX_AMB = 0`: `a_n` only. |

A violation is reported only if a bit matches neither admissible value. The two instants are
admitted per bit (A-18). Silent default S-13: `a_n`.

**REQ-14 Padding of a partial word.** Class F. Versions: both.
ToO "Command Length and Alignment in DATA": *"For RX (or Bidirectional) segments, if the last few
bytes received do not fill an entire DATA word, the partial word will be zero-padded and inserted
into the RX FIFO once the segment is completed."* *"If ByteOrder=1 (the default, Little-Endian
case), this padding will fill the unused most-significant bytes of the final RX DATA word,
otherwise the padding will fill the unused least-significant bytes."*
Restatement. `X[31 : 8 B] = 0` for `B < 4`.

**REQ-15 Origin of an RXDATA word.** Class F (a TX-only segment stores nothing; first-in
first-out), R (not before the last bit is sampled). Versions: both.
ToO "About Command Segments": *"Therefore, for such commands software may choose to specify the
entire segment as "TX Only", in which case data placed in the TX FIFO will be transmitted
throughout the write command, but signals received from the device will be ignored and will not
fill the RX FIFO."* PG "Issuing Transactions": *"Meanwhile, the RX data is only available after
the command format has been specified and processed by the state machine."* PG "Reading Back the
Device Response": *"Once an RX segment descriptor has been submitted to the SPI_HOST, the received
data will be available in the RX FIFO after the first word has been received."*
Restatement. The `r`-th `rx_rd` occurs only if at least `r` bidirectional commands have been
written, and on a line later than the sampling edge `E_{N-1}` of the last bit of the `r`-th of
them. The environment reads once per word the IP reports (INT section 1, item 4), so a read
without such a command is a word the documentation does not allow.

**REQ-16 Every bidirectional command yields one word.** Class R (A-10). Versions: both. Judged on
the `eot` line.
Quotations: REQ-13 first sentence, REQ-14 first sentence. INT section 1, item 4: *"The number of
read events in a trace is therefore the number of words the IP made available before the end of
the trace."*
Restatement. On the `eot` line the number of `rx_rd` events equals the number of bidirectional
commands. With `B <= 4` each such command yields exactly one word. `EOT_CHECK = 0` moves this
requirement to the silent layer (S-14).

## 6. Status

**REQ-17 Status before the first command.** Class F. Versions: both.
RG `STATUS`: *"When high, indicates the SPI host is processing a previously issued command."*
*"If high, signifies that an ongoing transaction has stalled due to lack of data in the TX
FIFO"*. *"If high, signifies that an ongoing transaction has stalled due to lack of available
space in the RX FIFO"*. Reset value of each field: `0x0` (RG table).
Restatement. `st_active = 0`, `st_txstall = 0` and `st_rxstall = 0` on every line before `a_1`.

**REQ-18 ACTIVE is asserted for each command.** Class R. Versions: both.
ToO "Special Command Fields": *"Once the command is issued, the core will immediately deassert
`STATUS.READY`, and once the command has started `STATUS.ACTIVE` will go high."* *"The command is
complete when `STATUS.ACTIVE` goes low."* ToO "Status Indicators": *"The register `STATUS.ACTIVE`
indicates whether a command segment is currently being processed by the FSM."*
Restatement. (a) `st_active = 1` on at least one line in `a_1 .. F_2`. (b) If every command has
been executed on the `eot` line, `st_active = 1` on at least one line `>= a_last`. The alignment
of `st_active` with the pins is not defined (A-11) and is not enforced; silent defaults S-10 and
S-11.

## 7. Requirement without a check

**REQ-19 FULLCYC does not alter the transmitted signals.** Class F. Versions: both.
ToO "Full-Cycle Sampling": *"This full cycle mode has no effect on any of the signals transmitted,
only on the timing of the sampling of the incoming signals."*
Restatement. REQ-01..REQ-12 do not depend on `fullcyc`. The requirement is met by construction
of the oracle; `req_viol[18]` is never set.

## 8. Differences between the documentation versions

| # | Place | master | earlgrey_1.0.0 | Effect on the oracle |
|---|---|---|---|---|
| D-1 | ToO "Special Command Fields" | adds *"Note that if firmware enqueues multiple commands back to back, `STATUS.ACTIVE` will only go low when the entire queue of commands has been handled."* | sentence absent | Silent default S-11 is evaluated for master only. The only use of `DOC_VERSION`. |
| D-2 | RG / HJ `COMMAND` | `LEN` 20 bits at 24:5, `DIRECTION` 4:3, `SPEED` 2:1, `CSAAT` 0 | `LEN` 9 bits at 8:0, `CSAAT` 9, `SPEED` 11:10, `DIRECTION` 13:12 | None: INT delivers decoded fields; `LEN <= 3`. |
| D-3 | RG / HJ `CONFIGOPTS`, ToO "Configuration Options", PG | one register for all chip-selects: *"All target devices attached to the chip-select lines share a single set of configuration parameters stored in `CONFIGOPTS`."* | multi-register, one per chip-select: *"The `CONFIGOPTS` multi-register contains seperate configuration entries for each chip select."* | None with `NumCS` = 1. |
| D-4 | ToO "CSID Register" | no statement for `NumCS` = 1 | *"However in this case the `CSID` value is ignored."* | None: `CSID` = 0 (A-16). |
| D-5 | RG `CONFIGOPTS.CLKDIV` | *"relative to the SPI_HOST core clock frequency"*, reference to "Clock rate selection" | *"relative to the core clock frequency"* | None. |
| D-6 | ToO "Back-to-back Segments" | adds the depth of the command FIFO (4) | absent | None. |
| D-7 | ToO "Idle Time Delays When Changing Configurations" | the sentence on a single-device configuration precedes the figure | follows the figure, worded for the *"most recently used device"* | None: the configuration is static (S-09 cites it). |
| D-8 | ToO "Chip Select Masks", "Pass-through Mode"; IF; RM | `CSB[0]` in pass-through; output-enable paragraph; `lsio_trigger`, RACL ports | shorter | None: outside the slice. |
| D-9 | ToO "SPI Events and Event Interrupts" | RXWM *"greater than or equal to"* | *"currently exceeds"* | None: interrupts are outside the slice. |
| D-10 | RG `CONTROL.SW_RST`, `ALERT_TEST` | reworded; `regwen` bit | earlier wording | None. |
| D-11 | Spelling and wording (ToO line 25, PG lines 6, 28, 87) | | | None. |

No pin-level requirement differs between the versions. `DOC_VERSION` selects D-1 only.

## 9. Attribution

9.1 `req_viol` is set on the line on which the violation is established and holds the union of
the bits below for that line. After the first violation the verdict state is frozen: `spec_viol`
and `req_viol` hold, the silent layer stops, `exp_valid` = 0.

| Observation | Bits |
|---|---|
| `sck` at the wrong idle level, or changing 1 to 0 before `F_1` with `cpol = 1`, or not at `cpol` on `F - 1`, `F` | REQ-01 |
| a phase of the pulse train shorter than `H` (longer, with `STRETCH = 0`) | REQ-02 |
| `csb` rises before the last trailing edge; an edge of `sck` after it | REQ-03 |
| `csb` falls without a pending command | REQ-04 |
| first leading edge earlier than `F + LEADMIN` | REQ-05 |
| `csb` rises earlier than `T_{N-1} + TRAILMIN` | REQ-06 |
| `csb` falls earlier than `R_1 + IDLEMIN` | REQ-07 |
| on `eot`: fewer completed transactions than commands | REQ-08 |
| `sd_o[0]` differs from the bit on a forced line | REQ-09 and REQ-10 |
| `sd_en[1:0] != 01` on a line of the forced range | REQ-11 |
| `sd_en[3:2] != 00` on a line of the forced range | REQ-12 |
| a read bit matches no admissible sample | REQ-13 |
| a padding bit is 1 | REQ-14 |
| a read without a completed bidirectional reception | REQ-15 |
| on `eot`: fewer reads than bidirectional commands | REQ-16 |
| `st_active`, `st_txstall` or `st_rxstall` high before `a_1` | REQ-17 |
| `st_active` never high for a command (on `F_2`, on `eot`) | REQ-18 |

9.2 REQ-09 and REQ-10 are reported together; the bits are not individually established. One
check is deferred by one line: with `SD_SKEW = 1`, `cpha = 0` and `L_0 = F + 1`, a wrong
`sd_o[0]` or `sd_en` on line `F` is reported on line `F + 1`.

9.3 `STRICT = 1`. The silent defaults become requirements and `silent_id` stays 0. Charged bits:
S-01 gives REQ-04; S-02 REQ-07; S-03 REQ-05; S-04 REQ-06; S-05 REQ-02; S-06 REQ-09 and REQ-10;
S-07 REQ-11; S-08 and S-09 REQ-01; S-10 and S-11 REQ-18; S-12 REQ-17; S-13 REQ-13; S-14 REQ-08 or
REQ-16. `STRICT` implies `STRETCH = 0`, `SD_SKEW = 0`, `RX_AMB = 0`, `EOT_CHECK = 1`.

## 10. Parameters

| Parameter | Default | Meaning | Admits every supported reading at |
|---|---|---|---|
| `DOC_VERSION` | 0 | 0 master, 1 earlgrey_1.0.0 (D-1) | n/a |
| `STRICT` | 0 | single default reading | 0 |
| `STRETCH` | 1 | lengthened SCK phases are specification-clean (A-04) | 1 |
| `SD_SKEW` | 1 | `sd_o[0]` may change one line off the launch edge when the adjacent phase exceeds one line (A-06) | 1 |
| `RX_AMB` | 1 | both sampling instants of `fullcyc` = 1 (A-08) | 1 |
| `EOT_CHECK` | 1 | REQ-08 and REQ-16 in the specification layer on `eot` (A-10) | see 11.4 |
| `RX_CHECK` | 1 | REQ-13 and REQ-14 evaluated; 0 removes 131 flip-flops | n/a |
| `CMD_LAT_DEF` | 0 | S-01: lines from a COMMAND write to the fall of `csb`; silent layer only | any |

No parameter introduces a numeric bound into the specification layer. Every number in the
specification layer is a value of the text: `CLKDIV+1`, `CSNLEAD+1`, `CSNTRAIL+1`, `CSNIDLE+1`,
`8 (LEN+1)`; the one-line tolerance of `SD_SKEW` widens the admitted set.

## 11. Exclusions and known limits

11.1 Excluded by INT section 9 and not formalised: Dual and Quad speed, RX-only and dummy
segments, `CSAAT` = 1, more than one chip-select, pass-through, interrupts and error events,
changes of `SPIEN`, `OUTPUT_EN` or `CONFIGOPTS`, software reset. `STATUS.READY`, `CMDQD`, `RXQD`,
`TXQD` and the FIFO flags are not on the interface.

11.2 Not judged in either layer, because the documentation defines no value and no default is
adopted: `sd_o[0]` while `csb = 1`; `sd_o[0]` between `F` and the first leading edge when `cpha =
1`; `sd_o[3:1]`; `sd_en[0]` while `csb = 1`; `sd_i[0]`, `sd_i[3:2]`; the pins after the `eot`
line.

11.3 With `STRETCH = 1` a phase of any length is admitted, at any position of the pulse train.
The documentation ties stalls to byte transfers (ToO-DD "Stall") but gives no pin-level rule; a
finding that needs the position of a stall is outside the specification layer.

11.4 REQ-08 and REQ-16 use the end of the test as a deadline. The text gives none. A finding that
carries only REQ-08 or REQ-16 is to be reproduced with a longer trace (later `eot`) before it is
reported as a specification violation; with `EOT_CHECK = 0` both are silent (S-14).

11.5 When `H = 1` exact alignment of `sd_o[0]` with the launch edge is forced also in a
lengthened phase. A design that lengthens every phase and launches one line late would be
reported; such a design contradicts REQ-02's period statement in every unlengthened phase, and no
reading of the text supports it (A-06, item 4).

11.6 REQ-13 admits the two instants of `fullcyc` = 1 independently per bit. A read word that
mixes the instants is accepted in the specification layer (S-13 reports any use of `b_n`).

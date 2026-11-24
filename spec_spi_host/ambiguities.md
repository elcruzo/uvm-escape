# OpenTitan SPI Host: ambiguities and admissible readings (revision 2)

## 1. Method

1.1 A reading is admissible unless a sentence or a figure of the same documentation version
contradicts it. Where several readings are admissible the specification layer accepts all of
them and one default is checked on the silent layer (`silent_defaults.md`). No ambiguity is
resolved by an assumption about the implementation.

1.2 Abbreviations and quotation rules as in `requirements.md` 1.1. "Handling" states what
`spec_viol` enforces and what the silent layer reports.

1.3 Summary.

| Id | Subject | Class of the default | Specification layer | Silent layer |
|---|---|---|---|---|
| A-01 | latency from a COMMAND write to the pins | I | unbounded; causality only (REQ-04) | S-01 |
| A-02 | CSNLEAD, CSNTRAIL, CSNIDLE: minimum or exact | I | minimum (REQ-05..07) | S-02, S-03, S-04 |
| A-03 | four statements of the SCK period | R (resolved) | `2 (CLKDIV+1)` clocks, lower bound | S-05 |
| A-04 | lengthened SCK phases (stall) in the slice | I | admitted (`STRETCH`) | S-05, S-12 |
| A-05 | SCK level before the first command, CPOL = 1 | I | envelope (REQ-01 d) | S-08, S-09 |
| A-06 | cycle alignment of `sd_o[0]` with the launch edge | I | lines `E - 1` and `E` only (REQ-10) | S-06 |
| A-07 | `sd_o[0]` outside the bit windows | undefined | not judged | S-06 (hold after the last bit only) |
| A-08 | sampling instant with FULLCYC = 1 | I | two instants per bit (REQ-13) | S-13 |
| A-09 | extent of the output-enable window; `sd_en[3:2]` | I; R with `SD32_CHECK` | forced range (REQ-11, REQ-12) | S-07 |
| A-10 | deadlines: completion, RX word, return to idle | I | none by default (`EOT_CHECK = 0`); no verdict where unjudgeable | S-14 |
| A-11 | alignment of `STATUS.ACTIVE` with the pins | I | existence only (REQ-18) | S-10, S-11 |
| A-12 | stall status in the slice | I | low before the first command (REQ-17) | S-12 |
| A-13 | width of `COMMAND.LEN` | none | not applicable | none |
| A-14 | instant at which an RX word becomes available | R | not before the last sampling edge (REQ-15) | none |
| A-15 | idle time before the first transaction | none | not applicable | S-09 |
| A-16 | `CSID` with `NumCS` = 1 | none | not applicable | none |
| A-17 | unit of the CSN* fields under CLKDIV | F (resolved) | `(CLKDIV+1)` clocks per tick | none |
| A-18 | FULLCYC instant: per bit or per transaction | I | per bit | S-13 |
| A-19 | byte order in the shift-register figure | F (resolved) | `ByteOrder = 1` order of REQ-09 | none |

## 2. Entries

### A-01 Latency from a COMMAND write to the first pin activity

2.1.1 Text. ToO "Command Interface": *"the Command Interface will begin to enact a new segment as
soon as the previous segment has completed."* ToO "Special Command Fields": *"Whenever a command
segment is written to `COMMAND`, the contents of the `CONFIGOPTS`, `CSID`, and `COMMAND` registers
are passed through the Config/Command FIFO to the SPI_HOST core FSM."* ToO-DD "Clock Divider":
*"making it possible to immediately transition out of the idle state as soon as a new command
appears."* PG "Issuing Transactions": *"If the SPI_HOST does not find any data to transmit it will
simply stall until data is inserted."* INT section 2: *"This file states no latency from an event
to a pin"*.

2.1.2 No sentence or figure gives a number of clock cycles from the COMMAND write to the falling
edge of `csb`. The command passes through a FIFO of unstated latency. No figure shows a register
write together with a pin.

2.1.3 Readings: every latency of zero or more lines. Handling: the specification layer enforces
`F_j >= a_j` (REQ-04) and nothing else; a command that is never executed is REQ-08 on `eot`.
Silent default S-01: `F_j = a_j + CMD_LAT_DEF`, `CMD_LAT_DEF = 0` (the literal reading of
"immediately"), or the end of the idle time if later. The default has no documentary support as a
number; it is a parameter of the silent layer only.

### A-02 CSNLEAD, CSNTRAIL, CSNIDLE: minimum or exact

2.2.1 Text. ToO "Chip-select Timing Control" defines each time as *"The minimum time between"*
two edges and adds: *"These settings are all minimum bounds, and delays in the FSM implementation
may create more margin in each of these timing constraints."* RG `CONFIGOPTS.CSNLEAD`:
*"Indicates the number of half sck cycles, CSNLEAD+1, to leave between the falling edge of cs_n
and the first edge of sck."* RG `CONFIGOPTS.CSNIDLE`: *"Indicates the minimum number of sck
half-cycles to hold cs_n high between commands."* ToO-DD "Basic Operation": *"The purpose of this
state is to hold `SCK` low for at least `csnlead` + 1 timeslices, before the first rising edge of
`SCK`."*

2.2.2 Readings. (a) Exact: the time equals `(field + 1)` half periods (RG CSNLEAD, CSNTRAIL
wording "the number ... to leave"). (b) Minimum: at least that many (ToO, explicit). Reading (b)
contains (a). Handling: (b) in the specification layer, with no upper bound; (a) on the silent
layer as S-03 (lead), S-04 (trail) and, when the next command is pending, S-02 (idle).

2.2.3 RG CSNLEAD and CSNTRAIL say "first edge of sck" and "last edge of sck"; ToO says "first
leading edge" and "last trailing edge". Both name the same edges.

### A-03 Four statements of the SCK period

2.3.1 Text. (i) RG `CONFIGOPTS.CLKDIV`: *"The period of sck, T(sck) then becomes
`2*(CLK_DIV+1)*T(core)`"*. (ii) ToO "Clock rate selection", formula (transliterated):
`T_SCK,0 = (1/2) T_clk / (CONFIGOPTS.CLKDIV + 1)`. (iii) Foot of the figure "Impact of CSNLEAD,
CSNTRAIL and CSNIDLE": all ticks are in units of `(1/2) T_SCK = (1/2) T_clk x (CLKDIV+1)`.

(iv) ToO-DD "Clock Divider", formula (transliterated): `T_timeslice = T_clk / (clkdiv + 1)`, one
timeslice being one half SCK period.

2.3.2 Each statement is tested against its own section first.

| Statement | Half period at CLKDIV 0 / 1 / 2 (core clocks) | Contradicted by |
|---|---|---|
| (i) RG | 1 / 2 / 3 | nothing |
| (ii) ToO formula | 1/4, 1/8, 1/12 (as a period: 1/2, 1/4, 1/6) | the sentence of its own section *"For this reason the maximum `SCK` frequency is at most one half the SPI_HOST core frequency."*; not realisable by an IP whose pins change only at clock edges (INT section 4) |
| (iii) figure foot | 1/2, 1, 3/2 | at CLKDIV 0 the same sentence (period of one core clock) and INT section 4; at CLKDIV 1 and 2 the numeric example of the same chapter (`CLKDIV` 1, `CSNIDLE` 1: 4 clocks, not 2; `CLKDIV` 2, `CSNIDLE` 2: 9 clocks, not 4.5) |
| (iv) DD timeslice | 1, 1/2, 1/3 | its own figure (`clkdiv` 3: one timeslice of four clocks) and its own text (*"repeatedly counts down from `CONFIGOPTS.CLKDIV` to 0"*) |

2.3.3 (i) alone is free of contradiction. It agrees with the README (*"SPI SCK line typically
toggles at 1/2 the core clock frequency"*), with every waveform that draws `clk_i` with `SCK`
(one half period per `clk_i` period at the default divider), with the numeric idle example and
with the figure of (iv). At `CLKDIV` = 1 statement (iii) gives a realisable value (one clock per
half period) that is shorter than (i); it is excluded by the numeric example and by the fact that
the same formula is unrealisable at `CLKDIV` = 0, not by the frequency sentence. The lower bound
`H = CLKDIV + 1` of REQ-02 is therefore the value of the only statement that survives; because
the result is a resolution of contradictory text and not a single uncontradicted sentence, REQ-02
is class R. No statement that survives gives a shorter half period, so the specification layer
enforces nothing that a surviving formula would allow (probe P-A7: one-line phases at `CLKDIV` =
1 are REQ-02).

### A-04 Lengthened SCK phases in the slice

2.4.1 Text for a pause. ToO "Stall Conditions": *"The SPI_HOST IP will temporarily suspend
operations if it detects a potential overflow of the RX FIFO or an attempted underflow of the TX
FIFO."* *"Due to implementation details the SPI_HOST IP will also pause, and signal a stall
condition, if there are delays related to packing or unpacking the SPI_DATA into 32-bit words."*
ToO "Command Length and Alignment in DATA": *"Filtering out disabled bytes consumes clock cycles
in the data pipeline, and can create bubbles in the transmission of SPI_DATA."* *"The longest
delays occur whenever a word is loaded into the TX FIFO with only one byte enabled."* The slice
contains one-byte and two-byte TXDATA writes.

2.4.2 Text against a pause in the slice. ToO-DD "Bubbles in the Data Pipeline": *"Transient
stalls only occur for Quad-mode segments, and only when transmitting or receiving words with only
one valid byte."* *"Dual- and Standard-mode segments can tolerate byte-to-byte delays of 7 or 15
clocks, so there are no known mechanism for transient stalls at these speeds."* The TX data of a
command is written before the command, and the RX FIFO cannot fill with two words.

2.4.3 Readings. (a) No pause occurs in the slice: every phase is exactly `CLKDIV + 1` clocks.
(b) A pause may occur: a phase may be longer. The latency from a TXDATA write to the shift
register is not stated, the conditions are called implementation dependent, and "no known
mechanism" is not a guarantee. Both are admissible. Handling: `STRETCH = 1` admits (b) in the
specification layer (lower bound only); (a) is S-05. `STRETCH = 0` enforces (a).

2.4.4 The position of a pause (ToO-DD "Stall": at a byte transfer) and its indication on the
stall bits are not enforced. `STRETCH = 1` therefore also admits a divider that is wrong in the
slow direction; requirements 11.3 states this blind spot and the review rule for S-05.

### A-05 SCK level before the first command with CPOL = 1

2.5.1 Text. RG: *"When CPOL is 1, sck is high when idle"*. ToO "Chip-select Timing Control": *"To
avoid spurious clock signals, changes to the `CONFIGOPTS` parameters take effect only at the end
of a command segment and only when all `CSB` lines are deasserted."* ToO "Special Command Fields":
the contents of `CONFIGOPTS` *"are passed through the Config/Command FIFO to the SPI_HOST core
FSM"* *"Whenever a command segment is written to `COMMAND`"*. ToO "Idle Time Delays When Changing
Configurations": *"the SPI_HOST IP will only swap the clock polarity once the first `CSB` line,
`CSB[0]`, has been high for at least 9 clocks, and will continue to hold the second `csb` line,
`csb[1]`, high for 4 additional clocks before starting the next transaction."* ToO (both
versions; placed before the figure in master and after it in earlgrey_1.0.0, D-7): *"For
instance, even in a SPI_HOST configured for one device, changes to `CONFIGOPTS`, will trigger this
extended idle time behavior to ensure that the change in configuration only occurs in the middle
of a long idle period."* ToO-DD: *"In this initial reset state, The `SCK` signal is low"*.

2.5.2 Readings. (a) The register value drives the idle level: `sck = 1` from the CONFIGOPTS
write, that is from line 0 or after an unstated settling time. (b) The configuration reaches the
FSM with the first command: `sck = 0` (reset level) until then, one change to 1 while `csb = 1`,
and at least the idle time of the new configuration before `csb` falls.

2.5.3 Handling. Specification layer (REQ-01 d): `sck` may be 0 or 1 from line 0, may change once
from 0 to 1 at any line up to and including `F_1`, never from 1 to 0, and equals 1 on line
`F_1`. The single change is admitted on both sides of the COMMAND write, so the allowance is the
same in every phase before the transaction. A change on line `F_1` itself (coincident with the
fall of `csb`) is against *"the clock polarity should not toggle except when `CSB` is high"* as a
reasonable reading only; it is S-09, not a violation. Silent layer: S-08 (reading (a)
without settling: `sck = 1` from line 0); S-09 (reading (b) timing: at least `IDLEMIN` lines from
the change to `F_1`; includes the coincident change). With `cpol = 0` both readings give `sck = 0` from line 0 and the level is
enforced from line 0 (REQ-01 c).

### A-06 Cycle alignment of `sd_o[0]` with the launch edge

2.6.1 Text: the quotations of REQ-10. The text names the edge on which data is asserted. It does
not state that the data pin and the clock pin change in the same core-clock cycle; the pins are
outputs of one clock (INT section 4), and a difference of one cycle between the data path and the
clock path contradicts no sentence as long as the data does not change on a sampling edge.

2.6.2 Readings: `sd_o[0]` changes (a) on the line of the launch edge, (b) one line later, (c) one
line earlier. Admissibility: (b) and (c) are admissible only if the changed value is present on
the line before the sampling edge and on the line of the sampling edge.

2.6.3 Handling. Specification layer (REQ-10, `SD_SKEW = 1`): the bit must be present on the line
before its sampling edge and on the line of the edge, and nowhere else. This admits (a), (b), (c)
wherever they leave those two lines intact, and it admits data that appears late in a lengthened
lead or SCK phase: the stall text has `csb` active and no clock *"until there is more data to
transmit"*, a state in which the next bit need not be on the pin. Where a phase lasts one line
the launch line is the line before the sampling edge and exact alignment follows without a
separate rule. Silent default S-06: reading (a) on every line. `SD_SKEW = 0` enforces (a) from
the launch edge to the sampling edge.

2.6.4 The line before a sampling edge is identified only when the edge arrives. The check is
made one line late and attributed to its own line (`viol_prev`, requirements 9.2).

2.6.5 First bit, `cpha = 0`: *"the first output bit is asserted with the falling edge of `CSB`"*.
The sentence is not cycle-exact (same three readings) and a lead longer than its minimum may show
the bit late; line `F` is forced only when it is `L_0 - 1`.

2.6.6 Blind spot: with `SD_SKEW = 1` a one-line misalignment at `CLKDIV = 1` is S-06 only
(requirements 11.3).

### A-07 `sd_o[0]` outside the bit windows

2.7.1 No sentence gives the value of `SD[0]` while `CSB` is high, between the falling edge of
`CSB` and the first leading edge when `CPHA = 1`, or after the last bit. The figures draw `x`, an
unlabelled value, or the last bit held (figure of "Full-Cycle Sampling": `out0` held to the end
of the figure).

2.7.2 Handling: not judged in the specification layer. The silent layer checks only that the last
bit is held until `R - 1` (part of S-06, from the figure). No default is adopted for the other
intervals; they are not judged in either layer, also under `STRICT`.

### A-08 Sampling instant with FULLCYC = 1

2.8.1 Text. ToO: *"data can be sampled a *full* cycle after the target device asserts data on the
SD bus"*. RG: *"This means that if CPHA = 0, data is shifted out on the trailing edge, and sampled
a full cycle later. If CPHA = 1, data is shifted and sampled with the trailing edge, also
separated by a full cycle."* ToO-DD "Shift Register": *"`full_cyc_i`: Indicates full-cycle
operation (i.e., input data are sampled from `sd_i` whenever new data is shifted out to
`sd_o`)"*. The figure of "Full-Cycle Sampling" draws the FULLCYC = 1 sampling event one column
(half period) after the FULLCYC = 0 event: on the next trailing edge for CPHA = 0, on the next
leading edge for CPHA = 1, and in the column of the rising edge of CSB for the last bit with
CPHA = 1.

2.8.2 The RG sentence for CPHA = 1 ("shifted and sampled with the trailing edge") contradicts the
CPHA definition of the same register (*"if CPHA = 1 high, data lines change on the leading edge of
sck"*) and the figure. The figure and ToO are followed: one full SCK period after the launch
edge.

2.8.3 The instant coincides with the edge on which a device obeying INT section 5 changes its
output. Readings: (a) the IP captures the value present before that edge (line `X - 1`, equal to
the value on the sampling edge of FULLCYC = 0); (b) it captures the value on the line of the edge
(line `X`). A cycle-sampled trace cannot separate them from the text. Handling: REQ-13 admits
both per bit (`RX_AMB = 1`); S-13 reports the use of (b). `RX_AMB = 0` enforces (a).

2.8.4 With FULLCYC = 0 the lines `E - 1` and `E` carry the same value under INT section 5; the
requirement is determinate.

### A-09 Extent of the output-enable window

2.9.1 Text: the quotations of REQ-11 and REQ-12; ToO "About Command Segments": *"In such cases it
is not strictly necessary to the manage the impedance of the `SD[0]` and `SD[1]` lines."* No
sentence states the enables while `CSB` is high, nor the cycle at which `SD[0]` starts or stops
being driven relative to the edges of `CSB`.

2.9.2 Handling. Specification layer: `sd_en[1:0] = 01` (class F) and `sd_en[3:2] = 00` (class R,
from three figures) on the lines on which the data line is needed, from the first forced line of
bit 0 to the last sampling edge. Silent default S-07: `sd_en[1:0] = 01` on every line with `csb =
0` and `sd_en[3:1] = 000` on every line. `sd_en[0]` while `csb = 1` has no default.

2.9.3 `sd_en[3:2] = 00` rests on figures only. The figures agree in both versions and no sentence
supports another value for a Standard-mode segment; the class is R. Because no sentence states
it, it has the parameter `SD32_CHECK` (default 1); with 0 the observation is S-07.

### A-10 Deadlines

2.10.1 The text gives no time by which a command is executed after the COMMAND write, by which
`CSB` rises after the last clock edge, or by which a received word is readable. INT section 3
defines the `eot` line as the place where such requirements are judged, and INT section 1, item 6
places `eot` at least 16 lines after the last activity.

2.10.2 Handling. The 16-line quiet interval is a number of the harness contract, not of the
documentation. With `EOT_CHECK = 0` (default) no deadline reaches the specification layer: an
unexecuted command, an unread word and a missing `ACTIVE` on `eot` are S-14. With `EOT_CHECK = 1`
they are REQ-08, REQ-16, REQ-18 (b) under the binding rule of requirements 11.4.

2.10.3 Return to idle. The text forces that `csb` rises at the end of a `CSAAT` = 0 segment and
that `ACTIVE` goes low when the command is complete, without a time. INT admits no `eot` while
either is active, so a trace in which one of them never returns has no verdict. The oracle makes
this visible (`verdict_valid = 0`, `open_id`; requirements 7a) and reports no violation.

### A-11 Alignment of `STATUS.ACTIVE` with the pins

2.11.1 Text: the quotations of REQ-18; ToO-M: *"Note that if firmware enqueues multiple commands
back to back, `STATUS.ACTIVE` will only go low when the entire queue of commands has been
handled."* (absent from ToO-E). No sentence relates the edges of `ACTIVE` to the edges of `CSB`.
INT section 1, item 8 forbids its use as a time reference.

2.11.2 Handling. Specification layer: `ACTIVE` is low before the first command (REQ-17) and is
seen high for each command (REQ-18). The two windows of REQ-18 ("by `F_2`", "by `eot`") are
chosen by the author, not stated by the text; the second follows `EOT_CHECK`. Silent layer: S-10 (`st_active = 1` on every line with `csb
= 0`); S-11, master only (no falling edge of `st_active` between a second COMMAND write that
precedes `R_1` and `F_2`). "Back to back" is read as: the second COMMAND write precedes the rise
of `csb` of the first transaction. In earlgrey_1.0.0 no default is adopted for the interval
between the transactions.

2.11.3 The master sentence is not promoted to a requirement (audit 3.1). Whether the second
command was "enqueued back to back" depends on whether the first was still being handled when the
write arrived, which the IP decides internally; the only observable reference is the pin `csb`,
and no sentence relates the completion of a command, or `ACTIVE`, to a pin edge (INT section 1,
item 8 forbids the status bits as a time reference). A second COMMAND write shortly before `R_1`
followed by a fall of `st_active` is therefore not contradicted under every reading.

### A-12 Stall status in the slice

2.12.1 Text: RG `STATUS.TXSTALL`, `STATUS.RXSTALL` (REQ-17); ToO "SPI Events and Event
Interrupts": *"`RXSTALL`: The RX FIFO is full, and the SPI_HOST is stalled and waiting for
firmware to remove some data."* *"`TXSTALL`: The TX FIFO is not only empty, but the SPI_HOST is
stalled and waiting for firmware to add more data."* and the transient-stall sentences of A-04.

2.12.2 Handling. Before the first command no transaction exists: both bits are 0 (REQ-17, F).
Afterwards a stall indication is admissible under reading (b) of A-04; the silent default S-12 is
"both bits 0 on every line". The bits are not related to the pins in either layer.

### A-13 Width of `COMMAND.LEN`

2.13.1 ToO "About Command Segments" lists `LEN` with size 8 and values `[0:255]` in both
versions; RG gives 9 bits (earlgrey_1.0.0) and 20 bits (master). The slice uses `LEN <= 3`; no
reading affects it.

### A-14 Instant at which an RX word becomes available

2.14.1 Text: PG *"the received data will be available in the RX FIFO after the first word has
been received"*; ToO *"inserted into the RX FIFO once the segment is completed"* (partial word).
"Completed" is not tied to a pin event. Handling: REQ-15 uses the earliest instant any reading
allows, the sampling edge of the last bit; a read on or before that line is a violation, class R.
No upper bound (A-10).

### A-15 Idle time before the first transaction and after a configuration update

2.15.1 T<sub>IDLE</sub> is defined between a rising edge of `CSB` and the following falling edge.
No rising edge precedes the first transaction; REQ-07 does not apply to it. The configuration
update idle time (A-05, reading (b)) is S-09.

### A-16 `CSID` with `NumCS` = 1

2.16.1 RG: the core *"asserts cio_csb_o[`CSID`]"*. ToO-E adds *"However in this case the `CSID`
value is ignored."* The scenario writes `CSID` = 0; both statements select `csb[0]`.

### A-17 Unit of the CSN* fields under CLKDIV

2.17.1 RG states the fields in "half sck cycles"; the figure foot contains the inconsistent
formula of A-03 (iii). The numeric example (9 and 4 idle clocks) fixes one tick as `CLKDIV + 1`
core clocks. `LEADMIN`, `TRAILMIN`, `IDLEMIN` of requirements 1.5 follow. Class F.

### A-18 FULLCYC instant per bit or per transaction

2.18.1 A design uses one of the readings of A-08 for all bits. The oracle admits either reading
independently for each bit. This is weaker than tracking two transaction-wide hypotheses and
never reports a legal trace; it accepts a word that mixes the two instants (requirements 11.5).

### A-19 Byte order in the shift-register figure

2.19.1 ToO-DD "Shift Register" draws TX FIFO data `0x123456XX` sent as `0x12`, `0x34`, `0x56`,
most significant byte first. ToO-DD "Byte Select": *"It is assumed that the input data-words and
byte enables have already been byte-swapped at the IP top level, as needed."* The figure shows
the internal word after the swap; it does not contradict REQ-09. The self-test reproduces the
serial stream of the figure from a TXDATA word whose low byte is `0x12`.

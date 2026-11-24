# SPI Host specification oracle: independent audit 01

## 1. Scope and method

1.1 Object. `spec_spi_host/` revision 1 (`requirements.md` REQ-01..19, `ambiguities.md`,
`silent_defaults.md` S-01..14, `spi_host_spec_oracle.sv`, `spi_host_spec_model.py`,
`test_oracle_equiv.py`, `SELFCHECK.md`, `INDEPENDENCE_LOG.md`, `check_quotes.py`, `formal/`) and
`tools/spi_host_trace.py`.

1.2 Sources read by the examiner. `spec_spi_host/`, `harness/spi_host/INTERFACE.md` (INT),
`tools/spi_host_trace.py`, and for both versions `README.md`, `doc/theory_of_operation.md` (ToO, in
full, including "Design Details", DD), `doc/programmers_guide.md` (PG), `doc/registers.md` (RG),
`doc/interfaces.md` (IF), `data/spi_host.hjson` (as a diff). No `rtl/`, `dv/`, `spi_agent/`,
harness file other than INT, `docs/`, or other forbidden path was opened. No RTL simulation was
run. `spec/AUDIT_01.md` and `spec_pattgen/AUDIT_01.md` were not opened. `doc/checklist.md` was not
opened (name and size were listed).

1.3 Order of work. The documentation of both versions was read before any file of the
deliverable. The examiner's list of what the documentation requires for the slice is section 1.4.
Waveforms of section 7 were produced by a generator written by the examiner from the
documentation (`build/audit_spi_oracle/x7_hand.py`); the deliverable's `build_trace` was not used.

1.4 Examiner's list (both versions unless stated).

| # | Statement | Source |
|---|---|---|
| E1 | `sck` idle level = CPOL; pulses of the opposite level | RG CPOL; ToO "SPI Protocol Basics" |
| E2 | `T(sck) = 2 (CLKDIV+1) T(core)`; 1/2 core frequency at most | RG CLKDIV; ToO "Clock rate selection" sentence; README |
| E3 | `LEN+1` bytes, 8 clock pulses per byte in Standard mode | RG LEN; "Full-Cycle Sampling" figure |
| E4 | `csb` high at rest, asserted for the command, raised at the end of a `CSAAT`=0 segment | ToO "Command Interface"; RG CSAAT, CSID; DD "Basic Operation" |
| E5 | lead: at least `CSNLEAD+1` half SCK cycles from the fall of `csb` to the first (leading) edge | ToO "Chip-select Timing Control" (T_LEAD "minimum time"; figure "A<->B minimum (CSNLEAD+1)"); RG CSNLEAD ("the number of half sck cycles, CSNLEAD+1, to leave") |
| E6 | trail: at least `CSNTRAIL+1` half cycles from the last (trailing) edge to the rise of `csb` | same section; RG CSNTRAIL |
| E7 | idle: at least `CSNIDLE+1` half cycles of `csb` high between commands | same section; RG CSNIDLE; numeric example 9 and 4 clocks |
| E8 | "These settings are all minimum bounds, and delays in the FSM implementation may create more margin" | ToO, same section |
| E9 | CPHA=0: data changes on the trailing edge, sampled on the leading edge; first bit asserted with the fall of `csb`. CPHA=1: asserted on leading, sampled on trailing | ToO "SPI Protocol Basics"; RG CPHA |
| E10 | TX on `SD[0]`, RX on `SD[1]`; `SD[0]` "always configured as an output", `SD[1]` "always an input" in Standard mode | ToO "SPI Protocol Basics", "About Command Segments" |
| E11 | ByteOrder=1: low byte of the word first; most significant bit of each byte first; words FIFO; a segment starts with a new word | ToO "Input and Output Byte Ordering"; RG TXDATA; PG "Segmenting Considerations" |
| E12 | Bidirectional: one RX byte per TX byte, first byte into the low byte, zero padding in the high bytes; TX-only stores nothing | ToO "About Command Segments", "Command Length and Alignment in DATA" |
| E13 | FULLCYC changes only the sampling instant (one half cycle later, per the figure) | ToO "Full-Cycle Sampling"; RG FULLCYC |
| E14 | Stall: `csb` stays active, no `sck` ticks; transient stalls are implementation dependent; one-byte words give the longest pipeline delays | ToO "Stall Conditions", "Command Length and Alignment in DATA" |
| E15 | `STATUS.ACTIVE` goes high once a command has started and low when it is complete; master only: it goes low only when the whole queue has been handled | ToO "Special Command Fields" |
| E16 | Configuration changes take effect only while all `csb` are high; clock polarity does not toggle otherwise | ToO "Chip-select Timing Control", "Idle Time Delays ..." |
| E17 | Not stated anywhere: any latency from a register write to a pin; any upper bound on lead, trail, idle; `SD` values and enables while `csb` is high; `SD[0]` before the first leading edge with CPHA=1 and after the last sampling edge; `SD[3:2]` enables in Standard mode (figures only: `z`); alignment of `ACTIVE` with pins; any completion deadline | |

## 2. Requirement-by-requirement table

2.1 Quotations. `check_quotes.py` reproduces (130 quotations, 0 not found). It tests presence
anywhere in the corpus, not the cited section or version. The examiner checked the section of
every quotation of REQ-01..REQ-19 by reading and, for ten of them, mechanically: all are at the
cited place in the cited version. One labelling error outside the requirements: A-05 marks
"For instance, even in a SPI_HOST configured for one device ..." as ToO-M; the sentence is in both
versions (D-7 states this correctly).

2.2 Classes: F forced; R reasonable reading; I interpretation not forced; U unsupported.

| REQ | Quotation present at cited place | Restatement | Examiner's class | Remark |
|---|---|---|---|---|
| 01 | yes | (a), (c) follow. (b) adds line `F-1`. (d) is an envelope | (a) F; (b) F on line `F`, R on line `F_1 - 1`; (c) F; (d) I, admitted permissively | 4.5 |
| 02 | yes (RG-M and RG-E separately) | lower bound follows from RG; equality on the silent layer | R (resolution of contradictory formulas; author says F) | 4.3, 4.10 |
| 03 | yes | follows | F | |
| 04 | yes | follows (`F_j >= a_j` uses INT section 2) | F | |
| 05 | yes | follows; lower bound only | F, given 02 | 4.11 |
| 06 | yes | follows; the remark "REQ-08 covers a transaction that never ends" is false | F, given 02 | 4.2 |
| 07 | yes | follows; "+1" taken from figure label and numeric example | F, given 02 | 4.11 |
| 08 | yes | adds a deadline (the `eot` line) that the documentation does not contain | I, parameterised (`EOT_CHECK`) | 4.2 |
| 09 | yes | follows | F | |
| 10 | yes | lines `E_n - 1`, `E_n`: follows. "Every line after the launch edge": added content when the phase is longer than its minimum | F for `E_n - 1`, `E_n`; I, not parameterised, for the remainder of a lengthened phase | 4.1 |
| 11 | yes | narrower than the text ("always"); follows | F | 3.4 |
| 12 | figures only; the one sentence quoted says "only on `SD[0]`" | follows from three figures | R, not parameterised | 4.9 |
| 13 | yes | FULLCYC=0 follows under INT section 5; FULLCYC=1 admits two instants | F; I admitted permissively | 4.7 |
| 14 | yes | follows | F | |
| 15 | yes | follows | F; R for "not before the last sampling edge" | |
| 16 | yes | adds the `eot` deadline and depends on the environment's polling | I, parameterised (`EOT_CHECK`) | 4.2 |
| 17 | yes (RG STATUS table) | follows from reset values and field definitions | F | |
| 18 | yes | existence only; windows "by `F_2`" and "by `eot`" are the author's | R | 4.8 |
| 19 | yes | no check (two-trace property) | F, unenforced | |

2.3 No requirement is unsupported.

## 3. Missing requirements

Statements with behavioural content for the slice that have neither a requirement nor an explicit
exclusion. Each is an under-enforcement; none makes legal behaviour a violation.

3.1 Master, ToO "Special Command Fields": "`STATUS.ACTIVE` will only go low when the entire queue
of commands has been handled." Formalised only as S-11. A falling edge of `st_active` after a
second COMMAND write that precedes `R_1`, followed later by `F_2`, contradicts the sentence under
every reading of "back to back" the author lists. It could be a master-only requirement.

3.2 ToO: "The command is complete when `STATUS.ACTIVE` goes low." No check that `st_active` ever
falls. INT section 1 item 6 makes `eot` inadmissible while `st_active` = 1, so such a trace has no
verdict (probe X16: O4).

3.3 RG: the period "becomes `2*(CLK_DIV+1)*T(core)`" is an exact statement. Only the lower bound
is in the specification layer (see 4.3).

3.4 ToO: `SD[0]` "always configured as an output", `SD[1]` "always an input" for Standard-mode
commands. Enforced only between the first forced line of bit 0 and the last sampling edge;
elsewhere with `csb` = 0 it is S-07.

3.5 ToO "Stall Conditions": the IP "will also pause, and signal a stall condition". No relation
between a lengthened phase and `st_txstall`/`st_rxstall` is formalised (requirements 11.3 names the
position of a stall, not its indication).

## 4. Silence converted into violations, and bounds/windows

4.1 **REQ-09/10 forced range inside a lengthened phase (correction required).** The oracle admits
a lead longer than the minimum and, with `STRETCH = 1`, any lengthened SCK phase, on the ground
that stalls are documented (A-04 reading (b)). It nevertheless forces `sd_o[0]` on every line from
one line after the launch edge. The documentation names edges only; its stall text has `csb`
active and no clock "until there is more data to transmit", which is a state in which the next
data is not yet available. Probes: CPHA=0, CLKDIV=0, lead of 4 lines, bit 0 present on `L_0 - 1`
and `L_0` but absent on `F..F+2`: REQ-09, REQ-10 (X1b; X1c likewise). LEN=1, low phase after bit 7
lengthened by 3 lines, bit 8 present only on the line before its sampling edge: REQ-09, REQ-10
(X2b). Requirements 11.5 concedes the `H = 1` case. Only the sentence "the first output bit is
asserted with the falling edge of `CSB`" supports forcing the lead lines, and A-06 already treats
that sentence as not cycle-exact. Safe setting: in any phase longer than its minimum, force only
`E_n - 1` and `E_n` (the two lines requirements.md itself identifies as forced "in every case")
and move the other lines to S-06; alternatively a parameter, default permissive. `SD_SKEW` does
not control this.

4.2 **`eot` as deadline: REQ-08, REQ-16, REQ-18(b).** The documentation gives no deadline ("as soon
as", no number). The 16-line quiet interval is a harness number that reaches the specification
layer through `EOT_CHECK = 1`; the statement of requirements section 10 that no numeric bound
enters the specification layer holds only for the oracle's own parameters. A design with more than
16 quiet lines of command latency would be reported (X6). REQ-16 further depends on the
environment's polling and on `STATUS.RXQD`, which RG says "may an underestimate due to
synchronization delays". Conversely the deadline hides the case named in INT section 3 and in
REQ-06: a `csb` that never rises makes `eot` inadmissible (O4) and the trace has no verdict (X17).
Safe setting: `EOT_CHECK = 0`; with `EOT_CHECK = 1` the re-run rule of requirements 11.4 is
mandatory before any claim, and the sentence in REQ-06 is to be corrected.

4.3 **`STRETCH`.** Default 1 is the safe setting for the governing principle. It hides a wrong
divider in the slow direction: CLKDIV=0 with every phase 3 lines is specification-clean, S-05 only
(X4), although RG states the period exactly and the documented pause is one that is signalled. An
S-05 finding with both stall bits low throughout is a candidate specification finding and is to be
reviewed as such.

4.4 **`SD_SKEW`.** One line early or late at `H = 2` is admitted (X9a, X9b: S-06 only); two lines
late is REQ-09/10 (X9c). The figures draw exact alignment; no sentence gives the cycle. Default 1
is the safe setting; it can hide a one-line misalignment. Exact alignment at `H = 1` is forced by
the text and is correct outside the case of 4.1.

4.5 **CPOL=1 pre-command envelope.** Both readings of A-05 have textual support; the envelope is
the safe setting and S-08/S-09 report the default. REQ-01(b) on line `F_1 - 1` makes a polarity
change coincident with the fall of `csb` a violation (X3a); a change one line earlier is clean
(X3b). The text ("should not toggle except when `CSB` is high") supports this as a reasonable
reading, not as a forced one; it is to be labelled R.

4.6 **Deferred first-bit check.** With `SD_SKEW = 1`, line `F` is judged only when `L_0 = F + 1`
and the verdict appears on `F + 1`. Supported by the text (the line before the sampling edge). The
reported line is one late (P-R09c); attribution only.

4.7 **`RX_AMB`.** Two instants for FULLCYC=1 are supported by the figure and by the RG sentence;
default 1 is the safe setting (X10: S-13 only; the same word with FULLCYC=0: REQ-13). Per-bit
mixing is accepted (requirements 11.6); it can hide an inconsistent word.

4.8 **REQ-18 windows.** "At least one line by `F_2`" and "at least one line after the last COMMAND
write by `eot`" are author-chosen and weak; a lag of two lines is clean (X12). No legal behaviour
is at risk short of a status lag longer than a whole transaction.

4.9 **REQ-12.** `sd_en[3:2]` = 00 rests on three figures and no sentence, and reaches the
specification layer without a parameter (X7). A parameter with the present value as default is
required by the rule that an interpretation is not enforced unparameterised.

4.10 **SCK period.** The three statements are as the author reports: RG `2*(CLK_DIV+1)*T(core)`;
ToO formula `T = (1/2) T_clk / (CLKDIV+1)`; figure foot `(1/2) T_SCK = (1/2) T_clk x (CLKDIV+1)`. A
fourth exists: DD "Clock Divider", `T_timeslice = T_clk / (clkdiv+1)`, contradicted by its own
figure (clkdiv 3, four clocks per timeslice). The choice of RG is correct: it alone agrees with
"at most one half the SPI_HOST core frequency", the README, the numeric idle example (CLKDIV 2: 3
clocks per tick) and the DD figure. At CLKDIV=1 the figure-foot reading is excluded by the numeric
example and by consistency across CLKDIV, not by the frequency sentence alone; the class is R.

4.11 **CSNLEAD / CSNTRAIL / CSNIDLE.** Verified in both versions (texts identical apart from
indentation). ToO: "The minimum time between each falling edge of `CSB` and the first leading edge
of `SCK`", "... between the last trailing edge of `SCK` and the following rising edge of `CSB`",
"... between each rising edge of `CSB` and the following falling edge"; each "a half `SCK` cycle
by default but can be extended to as long as eight `SCK` cycles"; figure labels "minimum
(CSNLEAD+1)", "minimum (CSNTRAIL+1)", "minimum (CSNIDLE+1)" in ticks of half an SCK period; "These
settings are all minimum bounds". RG: "the number of half sck cycles, CSNLEAD+1, to leave between
the falling edge of cs_n and the first edge of sck"; the same form for CSNTRAIL ("last edge of
sck"); CSNIDLE "the minimum number of sck half-cycles to hold cs_n high" with no "+1" in the
sentence, zero giving "one-half sck cycle". Unit: half SCK cycles, `field + 1`, `(CLKDIV+1)` core
clocks each. The author's treatment (lower bounds in the specification layer, equality as S-02,
S-03, S-04) is supported; an exact reading would contradict the "minimum bounds" sentence.
`CMD_LAT_DEF` affects the silent layer only.

4.12 Other points examined and found supported: idle level and first/last edge for each
CPOL/CPHA (first edge after the fall is leading, last before the rise is trailing, in all four
modes); FULLCYC leaves the transmitted signals unchanged; bit and byte order; `sd_en[1:0]` = 01
for both TX-only and bidirectional; between two commands only `csb` high for the idle minimum and
`sck` at CPOL are required; before the first command `csb` = 1, the three status bits 0, and `sck`
per 4.5.

## 5. Version differences

5.1 The claim "no pin-level requirement differs between the versions" is confirmed. Every
sentence quoted for a pin requirement is identical in both versions except RG CLKDIV and IF `csb`,
which the author quotes separately and which do not differ in content.

5.2 `DOC_VERSION` has one use in the SV (line 484) and one in the Python model (line 458): the
S-11 condition. Confirmed by X8 (master: S-11; earlgrey: no id).

5.3 Differences not in the author's table D-1..D-11, none with effect on the slice: README
regression table and tape-out note; hjson version block, `commit_id`, `racl_support`, interrupt
attributes, `csb` width `"1"` against `"NumCS"`; COMMAND reset mask; PG earlgrey sentence that
CONFIGOPTS "can be programmed once at initialization" (removed in master); TXWM wording.

## 6. Independence assessment

6.1 No requirement or default requires knowledge outside the documentation and INT. Each numeric
value in the specification layer is a value of the text. The one-line tolerance of `SD_SKEW`, the
unforced line `F`, and the CPOL=1 envelope are choices that documentation silence explains; all are
permissive. From the documents alone it cannot be excluded that they were shaped by knowledge of an
implementation, and nothing indicates it.

6.2 Use of "Design Details" is permitted by INT section 9 and is logged per use; the uses were
checked against the text and are corroborative, except self-test D11, which assumes `CSN*` = 1 for
a DD figure that states no configuration.

6.3 `docs/AUDIT_E06.md`. The examiner did not open the file; the assessment rests on the log. The
titles listed concern a different IP and contain no SPI Host behaviour or number; they cannot have
shaped a requirement. The permitted section 6 of that file is the larger exposure: per log 4.1 it
states RTL-derived register-write-to-pin latencies of a shared bus adapter. The oracle contains no
latency in the specification layer and `CMD_LAT_DEF = 0` does not match those values, so no effect
is visible. INT section 9 does not list that file among the permitted sources; the permission is
not verifiable from the files open to the examiner.

## 7. Implementation spot-checks and reproduction

7.1 SV. REQ-01, REQ-03, REQ-04, REQ-05, REQ-06, REQ-07 (and REQ-18(a), `leadmin`/`trailmin`/
`idlemin` at lines 138-141) were read against requirements.md and the Python model: they agree.

7.2 Hand waveforms (default reading, latency 0), judged with `judge_trace`. Expected by hand: no
requirement, no silent id. Result: all 12 agree.

| Waveform | Result |
|---|---|
| one-byte TX-only, CPOL/CPHA 00, 01, 10, 11, each with CLKDIV 0 and 1 (8 traces) | clean, no silent id |
| two-byte bidirectional | clean, no silent id |
| FULLCYC=1, CPHA=1, CLKDIV=1, bidirectional | clean, no silent id |
| CSNLEAD=2, CSNTRAIL=1, CSNIDLE=3, CLKDIV=1, two commands | clean, no silent id |
| two back-to-back commands (second written during the first), CPOL=CPHA=1, CSNIDLE=1 | clean, no silent id |

7.3 Single-cycle deviations, applied to each of the 12 waveforms. Forbidden by the text: `sck`
off its idle level on a line with `csb` = 1 (REQ-01 in 12/12); `sd_o[0]` wrong on the line before
a sampling edge (REQ-09, REQ-10 in 12/12); `csb` high for one line inside the pulse train (REQ-03
in 12/12). Unconstrained by the text: `sd_o[0]` on a line with `csb` = 1; `sd_o[2]` during the
transaction; `sd_en[0]` = 1 on a line with `csb` = 1: no specification violation and no silent id
in 12/12. The two layers respond as the principle requires on these 72 cases. The exceptions are
the multi-line cases of 4.1.

7.4 Further probes (`build/audit_spi_oracle/x7_probe.py`): X1..X17 as cited in sections 3 and 4;
trail one line short: REQ-06; CLKDIV=1 with one-line phases: REQ-05; `st_active` never high:
REQ-18; trail 12 lines long: S-04 only.

7.5 Reproduction.

| Command | Result |
|---|---|
| `python3 spec_spi_host/spi_host_spec_model.py` | 54/54, `SELFTEST OK` |
| `python3 spec_spi_host/check_quotes.py` | 130 quotations; ME 112, M 7, E 8, I 3; 0 not found |
| `python3 spec_spi_host/test_oracle_equiv.py --n 8 --seed 7` | 736 traces, 0 failures, `EQUIV OK`; every REQ (except 19) and every S id reported |

The formal runs of SELFCHECK section 5 and the mutation table 4.6 were not re-run.

7.6 The random ACCEPT class of `test_oracle_equiv.py` draws lengthened phases with the data
present from the launch edge; it does not contain the traces of 4.1 and therefore does not test
that case.

## 8. Verdict

Fit with listed corrections.

Required:

1. 4.1: restrict the forced range of REQ-09/10 in a phase longer than its minimum to `E_n - 1`
   and `E_n`, or parameterise it with a permissive default; add the corresponding ACCEPT traces.
2. 4.2: treat REQ-08, REQ-16 and REQ-18(b) as conditional on the harness deadline (default
   `EOT_CHECK = 0`, or the re-run rule made binding); correct the sentence of REQ-06; record that a
   `csb` or `st_active` that never returns yields no verdict.
3. 4.9: parameterise REQ-12.
4. Reclassify REQ-02 (lower bound) and REQ-01(b) on line `F_1 - 1` as R; correct the ToO-M label
   in A-05; note the fourth period formula in A-03.

Recommended: 3.1 (master-only requirement for S-11); 4.3 (review rule for S-05 with no stall
indication); 5.3 (complete the difference table).

# SPI Host: checker blind spots visible by inspection within slice v1

Date: 2026-11-24. Status: **every entry is a HYPOTHESIS.** Each was obtained by reading the
cited lines; none has been executed on the real classes, and none is a result
(`AGENTS.md` Section 3.1, rules 1 and 2). An entry is phrased as the documentation requirement
that would be violated, so that the oracle, the port and the replay can test it. The oracle
author must not read this file.

Citation keys: `SCENARIO.md` Section 0. `D` m:*a* / e:*b* gives the line of
`doc/theory_of_operation.md` in master and in earlgrey. `J` m:*a* / e:*b* gives the line of
`data/spi_host.hjson`. "Half period" means `(CLKDIV+1)` core-clock cycles.

## 1. Summary

| ID | Requirement at stake | master | earlgrey | Query | In v1 |
|---|---|---|---|---|---|
| H-1 | lead time is at least `CSNLEAD+1` half periods | no lower bound; upper bound in the code | no check | escape | yes |
| H-1a | same | the upper bound is vacuous: nanoseconds divided by picoseconds | — | escape; refutes the false-alarm half of H-1 | yes |
| H-1b | same | the measured interval ends at the first data-launch edge, not the first edge | — | none while H-1a holds | yes |
| H-2 | trail time is at least `CSNTRAIL+1` half periods | upper bound only | no check | escape | yes |
| H-2b | the three settings are minimum bounds | a longer trail is rejected | — | incomplete query, free pins only | yes |
| H-3 | `SCK` period is `2 (CLKDIV+1)` core cycles | not checked | not checked | escape | yes |
| H-4 | `TXSTALL`/`RXSTALL` report a stall; CSB is raised at the end of the segment | each stalled cycle read by backdoor is not counted | no check | escape | yes, through the free status columns |
| H-5 | `SD[0]` is driven by the host in Standard mode | `sd_en` unobserved; pull-up reads 1 | same | escape | yes |
| H-6 | `STATUS.ACTIVE` and the other status bits | captured, not compared | same | escape | `ACTIVE`, stall bits |
| H-7 | exactly `LEN+1` bytes are clocked | one extra edge tolerated for `CPHA` = 1; `csaat` = 1 unchecked | extra clocks and bytes never examined | escape | yes (`csaat` = 0 part) |
| H-8 | all segments are checked | tally of two counters updated in one loop | same | — | no |
| H-9 | idle time is at least `CSNIDLE+1` half periods | checked with the documented direction | no check | escape (earlgrey); control (master) | M3 |
| H-10 | CSB stays low for the whole segment | a deassertion at a byte boundary is accepted if the idle time is respected | accepted | escape | yes |
| H-11a | data stable during the sampling half cycle | bound SVA disabled outside reset | — | precondition of H-5, H-16 | outside the models |
| H-11b | same | — | bound SVA clocked by an undriven implicit net | precondition | outside the models |
| H-16 | data is asserted one half period before it is sampled, and changes only on the asserting edge | single sample after the edge | same | escape | yes |
| H-17 | `FULLCYC` moves the sampling instant by a half period | not observable with the bench's device timing | same | escape | no (needs a device-delay extension) |
| H-18 | `SCK` idles at the level `CPOL` | the monitor's edge choice follows the sequence; data-dependent detection | same | escape for byte values 0x00 and 0xFF | yes |
| H-19 | (bench) pending timing checks at the end of the test | threads end unreported after 100 clocks | — | — | no (`CLKDIV`, `CSN*` above the bounds) |

## 2. Entries

### H-1 (survey SH-1). Lead time: the code bounds it from above; the documentation gives a minimum

1. Requirement: "T<sub>LEAD</sub>: The minimum time between each falling edge of `CSB` and the
   first leading edge of `SCK`"; "A<->B minimum (CSNLEAD+1)"; "These settings are all minimum
   bounds" (`D` m:256, 266, 281 / e:262, 272, 287; `J` m:392 / e:354).
2. Master: `check_csn_lead` raises `uvm_fatal` when `actual_clk_ticks > csnlead + 1`
   (`mS`:172-180). No statement rejects a small value. The only other report is
   `end_time <= start_time` (`mS`:182-183), which requires CSB to rise before the start edge plus
   a quarter period.
3. Earlgrey: no lead check exists. `run_phase` forks `compare_tx_trans`, `compare_rx_trans`,
   `get_plain_txn` (`eS`:69-80); `csnlead` is stored for coverage (`eS`:400-401).
4. Predicted: a lead of one core cycle with `CSNLEAD` = 3 is accepted by both versions (escape).
   The survey also predicts that master rejects a lead of `CSNLEAD+3` half periods; H-1a predicts
   the opposite.
5. Test: two traces at `CLKDIV` = 0, `CSNLEAD` = 3: lead 1 line; lead 12 lines.

### H-1a. The lead comparison divides nanoseconds by picoseconds

1. `start_time` and `end_time` are `$time` values (`mS`:153, 163). The bench is compiled with
   `timescale 1ns/1ps` and the environment declares no time unit (`SCENARIO.md` Section 2 item
   4), so both are in ns. The divisor `spi_clk_half_period` is
   `(clkdiv + 1) * clk_period_ps` (`mS`:487), in ps.
2. `actual_clk_ticks = (end_time - start_time) / spi_clk_half_period` (`mS`:173) is therefore
   smaller than the number of half periods by a factor of 1000. At 100 MHz and `CLKDIV` = 0 it
   is 0 for every lead below 10000 cycles.
3. Predicted: master rejects no lead length that a bounded trace can contain. C8 reduces to the
   order test of `mS`:182-183.
4. Evidence so far: probe B (`INTERFACE_CHECKER.md` Section 6.2, K4) reproduces the arithmetic
   outside UVM: `start` = 45, `end` = 70, quotient 0 for a lead of 2 cycles. The real classes have
   not been run.
5. Test: Question Q9, then the 12-line trace of H-1; expected ACCEPT. A replay built with a 1 ps
   time unit would REJECT and would not represent the bench.

### H-1b. The lead interval ends at the first data-launch edge

1. `wait_start_sck_edge` waits for the falling edge of `sck` when `cpol == cpha` and for the
   rising edge otherwise (`mS`:190-195). For `CPHA` = 0 that is the trailing edge of the first
   pulse, one half period after the first leading edge.
2. With consistent units the comparison would give `CSNLEAD+2` for `CPHA` = 0 on the unmodified
   RTL (`mF`:253-257, 474-475, 544-545) and reject it. The regression passes, which is consistent
   with H-1a.
3. Test: none separate from H-1a. Recorded so that a correction of H-1a alone is not taken to
   repair C8.

### H-2 (survey SH-2). Trail time: upper bound only

1. Requirement: "T<sub>TRAIL</sub>: The minimum time between the last trailing edge of `SCK` and
   the following rising edge of `CSB`"; "C<->D minimum (CSNTRAIL+1)" (`D` m:258, 266 / e:264,
   272; `J` m:400 / e:362).
2. Master: `check_csaat` with `csaat` = 0 leaves its loop as soon as CSB is high
   (`mS`:424-426), and its third thread ends the check at the rising edge of CSB
   (`mS`:460-463). The only failures are CSB still low at the end of the window (`mS`:445-448)
   and two further edges of `sck` (`mS`:450-459).
3. Earlgrey: no trail check (`eS`:241 stores `prev_csaat`; nothing reads it).
4. Predicted: CSB rising on the line of the last sampling edge, or one line after it, with
   `CSNTRAIL` = 3, is accepted by both versions.
5. Test: one trace per `CPHA`, `CLKDIV` = 0, `CSNTRAIL` = 3, CSB rising 1 line after the last
   sampling edge.

### H-2b. A trail longer than the window is rejected

1. Requirement: as H-2, with "These settings are all minimum bounds, and delays in the FSM
   implementation may create more margin in each of these timing constraints" (`D` m:281 /
   e:287). The register description gives the number without the word "minimum"
   (`J` m:400-404 / e:362-366); whether an exact reading is admissible is for the oracle to decide.
2. Master: CSB still low after `(csntrail+2)(clkdiv+1)+1` clock waits and a quarter period is
   fatal (`mS`:389-390, 401-448). By `INTERFACE_CHECKER.md` Section 1.4 and Question Q3 the
   window ends on line `s + (csntrail+2)(clkdiv+1)`, which for `CPHA` = 0 is the line on which the
   unmodified RTL raises CSB: no slack. For `CPHA` = 1 the slack is one half period.
3. Predicted: a trace with one additional half period of trail is rejected by master and is
   legal under the minimum reading. The unmodified RTL does not produce it; by
   `docs/GLOSSARY.md` it is not a false alarm.
4. Test: unmodified-RTL trace with CSB delayed by 1 line (`CPHA` = 0) and by `clkdiv+2` lines
   (`CPHA` = 1).

### H-3 (survey SH-3). `SCK` period and duty cycle are unchecked

1. Requirement: "The period of sck, T(sck) then becomes `2*(CLK_DIV+1)*T(core)`"
   (`J` m:416-421 / e:378-383); the clock-rate formula (`D` m:232 / e:238).
2. Both versions: the monitor is triggered by edges of `sck` and measures no time
   (`M`:126-135; `A`:111-134). Master uses `spi_clk_half_period` to size delays and in the
   vacuous quotient of H-1a (`mS`:34, 118, 161, 173, 439-442, 487). Earlgrey does not use
   `clkdiv` outside coverage (`eS`:404-405).
3. Master constraint that remains: after the last sampling edge, CSB must rise within the C9
   window, and two more edges of `sck` are fatal. The clocking of the bytes themselves is free.
4. Predicted: a trace with `CLKDIV` = 1 configured and `sck` toggling every core cycle, correct
   data, lead and trail as for `CLKDIV` = 1, is accepted by both versions. A trace with every
   second half period stretched is accepted as well.
5. Test: those two traces at M2.

### H-4 (survey SH-4). Stall bits read by backdoor extend the trail window

1. Requirements: "`TXSTALL`: The TX FIFO is not only empty, but the SPI_HOST is stalled and
   waiting for firmware to add more data" (`D` m:582 / e:571; `J` m:283 / e:244); CSB is raised
   at the end of a segment with `CSAAT` = 0 (`D` m:94, 119, 236 / e:94, 119, 242).
2. Master: each loop iteration reads `STATUS` by backdoor and, when `txstall` or `rxstall` is
   set, does not count the cycle (`mS`:404, 416-422, 430-431). The reference of the check is a
   DUT output.
3. Predicted: a trace in which CSB stays low for `N` lines after the last byte while
   `st_txstall` = 1 is accepted for every `N` up to the end of the test; the same trace with
   `st_txstall` = 0 is rejected.
4. Status of the requirement: the documentation gives no upper bound for the trail time
   (H-2b). The specification-layer violation is the status bit: `TXSTALL` = 1 while the TX FIFO
   is not empty or no data is awaited. Whether the oracle can state it at this interface is open.
5. Regression reachability: Question Q8.
6. Test: the two traces of item 3 with `N` = 20.

### H-5 (survey SH-5). Output enables are not observed

1. Requirement: "for Standard-mode commands `SD[0]` is always configured as an output and `SD[1]`
   is always an input" (`D` m:29 / e:29).
2. Both versions: the scoreboard decodes `sio` (`mS`:272-276; `eS`:160-163). `sio[i]` is the
   DUT value when the enable is set and a pull-up otherwise (`mT`:105-110; `eT`:98-103).
3. Predicted: `sd_en[0]` = 0 throughout a segment whose TX bytes are all 0xFF is accepted;
   `sd_en[0]` = 0 on the bit times of 1-bits only is accepted for any data.
4. Precondition: H-11a (master), H-11b (earlgrey). The bound SVA watches `cio_sd_en_o`.
5. Test: mutant trace with `sd_en[0]` forced to 0 on 1-bits.

### H-6 (survey SH-6). Status values are captured and not compared

1. Requirement: "`STATUS.ACTIVE` indicates whether a command segment is currently being
   processed by the FSM" (`D` m:629 / e:618).
2. Both versions: the `status`, `error_status` and `intr_state` branches assign fields and sample
   coverage (`mS`:748-801; `eS`:507-557). The generic read check of the base scoreboard applies
   the predicted mask of each register (`B/cip_lib/cip_base_scoreboard.sv`:228-232); whether any
   `STATUS` field has a prediction is not established.
3. Predicted: `st_active` = 0 during a transaction is accepted by the monitor and scoreboard.
   The sequence uses `ACTIVE` to end the test (`SCENARIO.md` Section 3.1 step 9), so the effect
   on a test is a premature end, with C10 as the remaining check.
4. Test: trace with `st_active` = 0 throughout and `eot` 16 lines after the transaction.

### H-7 (survey SH-7). Extra clock edges and extra bytes

1. Requirement: "The number of bytes ... in the segment will be equal to `COMMAND.LEN + 1`"
   (`J` m:453-463 / e:440-450).
2. Master: after the last expected byte the second thread of `check_csaat` reports the second
   further edge of `sck` (`mS`:450-459). For `CPHA` = 1 the last sampling edge is the last
   legal edge, so one further edge is tolerated. Samples left in `plain_item` are never examined
   (`mS`:199-205, 817-831).
3. Earlgrey: no thread observes `sck` after the last expected byte (`eS`:187-247); `check_phase`
   does not examine `plain_item` (`eS`:575-589).
4. Predicted: earlgrey accepts a transaction of `LEN+2` bytes. Master accepts one extra edge with
   `CPHA` = 1 and rejects a full extra byte.
5. Test: `LEN` = 0 commanded, 2 bytes clocked; `CPHA` = 1 with one extra edge before CSB rises.

### H-8 (survey SH-8). Segment tally

`in_tx_seg_cnt` and `checked_tx_seg_cnt` are incremented in the same loop iteration
(`mS`:312, 371; `eS`:200, 243) and compared at the end (`mS`:820; `eS`:578). The comparison
detects a segment in flight at the end of the test and nothing else. Software reset zeroes both
(`mS`:633-634; `eS`:380-381). Not a pin-level query; outside v1.

### H-9. Idle time

1. Requirement: "T<sub>IDLE</sub>: The minimum time between each rising edge of `CSB` and the
   following falling edge"; "D<->E minimum (CSNIDLE+1)" (`D` m:254, 266 / e:260, 272).
2. Master: `check_csn_idle` samples CSB at `2 (csnidle+1)` quarter periods after each rising edge
   and reports a low value (`mS`:112-127). By `INTERFACE_CHECKER.md` Section 1.4 the last sample
   reads line `r + (csnidle+1)(clkdiv+1) - 1`: CSB falling on line `r + (csnidle+1)(clkdiv+1)` is
   accepted and one line earlier is rejected. This is the documented bound.
3. Earlgrey: no idle check.
4. Predicted: escape on earlgrey; agreement on master. The master case is the control of the
   port and of the oracle: a disagreement there indicates a modelling error first.
5. Test (M3): two commands, CSB high for `(csnidle+1)(clkdiv+1) - 1` lines between them.

### H-10. CSB deasserted inside a segment

1. Requirement: the IP asserts CSB at the start of a segment and deasserts it at the end
   (`D` m:94 / e:94); the edges of CSB delimit a command (`D` m:16-21 / e:16-21).
2. Both versions: `compare_tx_trans` waits for CSB low before each byte (`mS`:317; `eS`:205). The
   monitor starts a new `plain_item` at each falling edge (`M`:50-62) and the scoreboard takes it
   (`mS`:199-205; `eS`:86-91). A deassertion between two bytes loses no sample.
3. Master: C7 applies to the high phase; C8 applies to the second falling edge and reduces to
   the order test (H-1a).
4. Predicted: with `LEN` = 1, CSB high for `(csnidle+1)(clkdiv+1)` lines between the two bytes is
   accepted by both versions.
5. Test: that trace.

### H-11a. Master: the bound stability assertions are disabled outside reset

1. `posedge_no_change_check_p` and `negedge_no_change_check_p` are written
   `disable iff (rst_ni)` (`mA`:95, 100). `rst_ni` is the active-low reset, so the properties are
   disabled whenever the design is out of reset.
2. Predicted: neither assertion can fail during a test.
3. Test: compile `mA` with a 10-line driver that changes `signal2check_i` at a sampling edge with
   `rst_ni` = 1; expected: no failure.

### H-11b. Earlgrey: the stability checker is clocked by an undriven net

1. `spi_host_data_stable_sva` connects `.sck_o (sck_o)` on both checker instances
   (`eA`:43, 54). The module has no port or declaration named `sck_o`; its clock port is
   `cio_sck_o` (`eA`:7). `sck_o` is an implicit, undriven net.
2. Every evaluation is triggered from edges of that net (`eA`:89-95, 99-129).
3. Predicted: neither assertion is ever evaluated.
4. Test: compile `eA`; expected: an implicit-declaration warning for `sck_o` and no assertion
   activity in any simulation.

### H-16. Launch timing of transmitted data

1. Requirements: "each side asserts outgoing data on one edge of the clock ... and samples data
   in the next edge"; "When `CPHA = 0` the first output bit is asserted with the falling edge of
   `CSB`"; "if `CPHA = 1` data is always asserted on the leading edge of `SCK` and sampled on the
   trailing edge" (`D` m:13, 39-42 / e:13, 39-42; `J` m:368-377 / e:330-339).
2. Both versions: the monitor reads `sio` once per bit, in the time step of the sampling edge,
   after the pins have taken their new values (`M`:131-133; Question Q4). Nothing observes the
   line between two samples.
3. Predicted: a trace in which `sd_o[0]` takes each bit value on the line of the sampling edge
   itself (zero set-up time) is accepted. A trace in which `sd_o[0]` changes one line after the
   sampling edge and before the asserting edge (`CLKDIV` = 1) is accepted.
4. Precondition: H-11a, H-11b do not cover `cio_sd_o` in any case; the bound checker watches
   `cio_sd_i` and `cio_sd_en_o` only (`mA`:43-63; `eA`:40-60).
5. Test: the two traces of item 3.

### H-17. Full-cycle sampling is not observable with the bench's device

1. Requirement: with `FULLCYC` = 1 "data can be sampled a *full* cycle after the target device
   asserts data on the SD bus" (`D` m:291-292 / e:297-298; `J` m:380-389 / e:342-351).
2. Both versions: `fullcyc` is stored and sampled for coverage (`mS`:645; `eS`:398-399); the
   device agent's copy is written and not read by the monitor (`mV`:490; `A`:37). The device
   drives each bit on the asserting edge and holds it for a full period
   (`spi_agent/spi_device_driver.sv`, master :81-90), so the half-cycle and the full-cycle sample
   are equal.
3. Predicted: a design that ignores `FULLCYC` passes every test.
4. Outside v1: the device assumption of `INTERFACE.md` Section 5 has the same effect. Deciding
   H-17 needs a slice in which `sd_i[1]` becomes valid later than the half-cycle sample.

### H-18. Clock polarity

1. Requirement: "When CPOL is 0, sck is low when idle, and emits high pulses" (`J` m:360-365 /
   e:322-327).
2. Both versions: the idle level of `sck` is not read. The sampling edge is chosen from the
   agent configuration written by the sequence (`A`:111-134; `mV`:488-489; `eV`:354-355). A design
   that uses the opposite polarity is sampled on its asserting edge; the samples are then the
   following bits, and a mismatch is reported unless the data make the shifted bytes equal.
3. Predicted: accepted for TX bytes 0x00 and 0xFF with `sd_i[1]` constant.
4. Test: inverted `sck` with TX data 0xFFFFFFFF.

### H-19. Timing checks pending at the end of the test (outside v1)

The sequence ends 100 clocks after the bus is idle (`SCENARIO.md` Section 3.1 step 9). A
`check_csaat` window is `(csntrail+2)(clkdiv+1)+1` cycles, up to 273 at the regression maximum of
`CLKDIV` = 15. Threads still running when the run phase ends report nothing. Whether the
monitor's end-of-test hold (`M`:417-423) prevents this for CSB low is part of the question. Not
reachable within the bounds of v1.

## 3. Relation to the prior art

`docs/PRIOR_ART_VERIFIED.md` Section 3.6 quotes arXiv:2611.26588: "The SPI Host scoreboard
compares only the transmitted and received bytes; chip-select timing parameters are never
checked", for commit 5f6c2406, with 14 of 16 candidate escapes confirmed (Table II). H-1, H-2 and
H-9 for earlgrey restate that sentence. The master entries H-1a, H-1b, H-2b, H-9 (control),
H-11a and the earlgrey entry H-11b are not stated there. No comparison of individual mutants has
been made.

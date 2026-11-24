# CSRNG checker blind spots visible by inspection (scenario v1)

Date: 2026-11-24. Scope: scenario v1 of `SCENARIO.md` Section 6 (one hardware application
interface, enabled throughout). Access: checker side; **not to be read by the oracle author**.

Every entry below is labelled **HYPOTHESIS**. Under `AGENTS.md` Section 3.1 none is a result:
each becomes a result only after (a) the oracle has been calibrated against the unmodified RTL of
the version, and (b) the trace has been replayed on the real, unmodified UVM classes. Four
entries (H2, H3, H5, H8) rest on a mechanism that phase 1 executed on the real `master` monitor
in a probe (`INTERFACE_CHECKER.md` Section 7, probe B; the monitor file unmodified, two patches
outside it). The mechanism is then labelled "mechanism verified (execution)". The entry remains
a hypothesis: no oracle exists, no trace in canonical form was replayed, the scoreboard was not
part of probe B, and `earlgrey_1.0.0` was not executed.

Conventions:

| Term | Meaning |
|---|---|
| `M mon`, `E mon` | `artifacts/opentitan_csrng/{master,earlgrey_1.0.0}/csrng_agent/csrng_monitor.sv` |
| `M scb`, `E scb` | `artifacts/opentitan_csrng/{master,earlgrey_1.0.0}/dv/env/csrng_scoreboard.sv` |
| `M doc`, `E doc` | `artifacts/opentitan_csrng/{master,earlgrey_1.0.0}/doc/theory_of_operation.md` |
| L1, L2, L3 | The three checker layers of `SCENARIO.md` Section 2.4: monitor and scoreboard; interface assertions; sequence self-check and test timeout |
| Direction | *escape*: a documentation violation that L1 accepts. *false alarm*: a documentation-conformant trace that L1 rejects |
| Reach | *regression*: the trace has `scn_oob = 0`. *off-regression*: some `scn_oob` bit is set. In both cases an escape needs a faulty design; "mutant" names the design fault that would produce the trace |

## 1. Summary

| ID | Direction | Reach | Documentation requirement violated (short) | L2 | L3 | Rank |
|---|---|---|---|---|---|---|
| H1 | escape | regression | A Generate returns exactly `glen` words | silent | silent | 1 |
| H2 | escape | regression | Each command is answered by one single-cycle acknowledgement, and none occurs without a command | silent | partly | 2 |
| H3 | escape; false alarm | regression; free-pin | The status is given in the acknowledgement cycle | silent | catches the escape on hardware ports | 3 |
| H4 | false alarm | off-regression | Error statuses for erroneous command sequences | n/a | n/a | 8 |
| H5 | escape | regression | A word is transferred when valid and ready coincide; it is the word then on the bus | catches bus changes and valid drops | silent | 5 |
| H6 | escape | regression | `genbits_fips` belongs to the transferred word | **silent** | silent | 4 |
| H7 | escape | regression | Commands complete; words requested are delivered | silent | timeout only | 7 |
| H8 | false alarm | free-pin | The `genbits` bus behaves like a FIFO with back pressure | n/a | n/a | 9 |
| H9 | escape (blinding) | regression, needs a design fault inside the arbiter | Any later requirement | silent | silent | 6 |
| H10 | escape | regression | `es_req` only for seeded Instantiate and Reseed | silent | silent | 6 |
| C1 | calibration risk | regression | FIPS flag after a deterministic Instantiate followed by a seeded Reseed | | | n/a |

## 2. Hypotheses

### H1. Surplus generated words are not observed

**HYPOTHESIS.** Documentation requirement: "The `glen` field defines how many 128-bit words are
to be returned to the application interface" (`M doc:248`, `E doc:247`). A design that returns
`glen + k` words for a Generate, `k >= 1`, violates it. The monitor leaves its collection loop
after `glen` rising edges of `genbits_valid` (`M mon:78-82`, `E mon:83-87`) and writes the item
(`M mon:93`, `E mon:94`); it then waits for the next command word (`M mon:62-63`,
`E mon:63-64`). The scoreboard compares indices `0..glen-1` only (`M scb:677-680`,
`E scb:659-662`). No process observes `genbits_valid` between the `glen`-th rising edge and the
next Generate. L2 checks only that each `valid` is held until `ready`; L3 checks only the
status. If the surplus word arrives after the next Generate has been accepted it is counted as
that request's first word and the data comparison fails; the escape therefore needs the surplus
word before the next Generate header, or no further Generate.

Deciding test: replay of a trace with `glen = 1` and two `genbits` handshakes carrying tags 0
and 1 before the acknowledgement. Mutant: genbits word counter terminal value off by one.

### H2. The acknowledgement is not observed

**HYPOTHESIS.** Documentation requirement: "Once a command has been completed, successfully or
unsuccessfully, the CSRNG responds with a single cycle pulse on the `csrng_rsp_ack` signal"
(`M doc:288`, `E doc:286`). The monitor forks the Generate collection against
`wait_cmd_ack_or_rst_n()` and continues when *either* ends (`M mon:76-85`, `E mon:81-90`). For
Instantiate, Reseed, Update and Uninstantiate the first branch is an `if` whose condition is
false, so it ends in zero time; for a Generate it ends at the `glen`-th rising edge. In neither
case does the monitor wait for, count, or measure the acknowledgement. Mechanism verified
(execution): `INTERFACE_CHECKER.md` Section 7, probe B. Violations L1 accepts:

| Variant | Violation | L3 |
|---|---|---|
| H2a | Acknowledgement pulse two or more cycles wide | silent: the sequence returns at the first cycle (`M base_vseq:127-130`, `E base_vseq:121-124`) |
| H2b | A second acknowledgement pulse for one command, or a pulse with no command outstanding | silent unless it falls after the next command's last word, where the sequence takes it for that command's acknowledgement |
| H2c | No acknowledgement at all | the sequence blocks; the test ends by timeout. L1 reports nothing (`check_phase` is empty: `M scb:440-443`, `E scb:429-432`) |
| H2d | Acknowledgement of a Generate before the last word has been transferred, when all `glen` rising edges have already occurred with `genbits_ready` low | silent |

Deciding test: one replay per variant. Mutants: acknowledgement register not cleared; duplicate
acknowledgement on the genbits FIFO pop.

### H3. The status is read outside the acknowledgement cycle

**HYPOTHESIS.** Documentation requirement: "If the command is successful, the `csrng_rsp_sts`
signal will indicate the value 0 (`SUCCESS`) in the same cycle" as the acknowledgement
(`M doc:289`, `E doc:287`); the waveforms draw `csrng_rsp_sts` as undefined in every other cycle
(for example `M doc:367`, `E doc:334`: wave `x...|.5x`). The monitor assigns `cs_item.status` from the clocking block
immediately after the `join_any` of H2 (`M mon:87`, `E mon:91`), which is the cycle of the last
command word or of the `glen`-th rising edge. The scoreboard compares that value with `cmd_sts`
(`M scb:643`, `E scb:629`). Mechanism verified (execution): in probe B the item of a command
acknowledged with status 3 carries status 0, and the item of the *next* command carries
status 3. Consequences:

| Variant | Direction | Statement |
|---|---|---|
| H3a | escape | A wrong status in the acknowledgement cycle of command N is visible to L1 only as the value still present when command N+1 is accepted. A design whose status output returns to 0 after the acknowledgement cycle hides every wrong status from L1. L3 catches it on hardware ports (`M base_vseq:130`, `E base_vseq:124`). |
| H3b | escape | The status of the last command of a trace is never read by L1. |
| H3c | false alarm (free-pin) | A design that acknowledges every command with `SUCCESS` and drives a non-zero value on `csrng_rsp_sts` in some non-acknowledgement cycle in which a command word is accepted is rejected. The documentation does not define the value there, so the verdict belongs to the silent layer. Both RTL versions hold the last status in a register (`M/rtl/csrng_cmd_stage.sv:563-570`, `E/rtl/csrng_cmd_stage.sv:534-540`), so the unmodified RTL does not produce this trace while all statuses are `SUCCESS`. |

Deciding test: replay of (a) a wrong status in one acknowledgement cycle, 0 elsewhere; (b) a
wrong status on the final acknowledgement; (c) status 0 at every acknowledgement and 1 in the
cycle of a later header. Mutant for H3a: status output gated by the acknowledgement.

### H4. The expected status is wrong after the first error (off-regression)

**HYPOTHESIS.** Documentation requirement: error statuses for erroneous command sequences
(`M doc:288-295`, `E doc:286-293`; `SW_CMD_STS.CMD_STS` in `registers.md`). `cmd_sts[app]` is set
when the model processes an erroneous command (`M scb:469,505,531,564-570,702`;
`E scb:459,495,548,702`) and is restored to `SUCCESS` only by a disable or a reset (`M scb:134`,
`E scb:96`). It is compared before the model processes the item (`M scb:643`, `E scb:629`). With
the monitor behaviour of H3 the two one-command lags cancel for exactly one command after an
error. For a documentation-conformant design: second Instantiate (acknowledged with
`INVALID_CMD_SEQ`), then two further legal commands; the third item carries the `SUCCESS` of the
second command's acknowledgement and is compared with the stale `INVALID_CMD_SEQ`: false alarm.
A Generate acknowledged with an error before any word is the opposite case: its item carries
its own status (the acknowledgement branch ends first) and is compared with the previous
expectation: false alarm at once. `earlgrey_1.0.0` in addition never sets an error for Reseed or
Generate on an uninstantiated instance (`E scb:509-526,546-549`; contrast `M scb:530-532,
563-565`).

Reach: every such trace has `scn_oob[0] = 1`. The three tests that send these sequences run
with the scoreboard disconnected (`SCENARIO.md` Section 3.3). This entry explains why; it is not
a regression finding. Deciding test: replay only.

### H5. Words are captured at the rising edge of valid, not at the handshake

**HYPOTHESIS.** Documentation requirement: "The `genbits_bus` data is considered successfully
transmitted whenever `genbits_valid` and `genbits_ready` are asserted in the same clock cycle"
(`M doc:349`, `E doc:316`). The monitor captures `genbits_bus` and `genbits_fips` in the cycle
in which the sampled `genbits_valid` rises (`M mon:79-81`, `E mon:84-86`) and never reads
`genbits_ready`. Mechanism verified (execution): probe B produced complete Generate items with
`genbits_ready` low throughout. In the regression `genbits_ready` is a pulse train with gaps of
0 to 70 cycles (`SCENARIO.md` Section 3.4), so rising edge and handshake are usually different
cycles.

| Variant | Violation L1 accepts | L2 |
|---|---|---|
| H5a | The word on the bus at the handshake differs from the word at the rising edge | catches: data-stable assertion on `genbits_bus` (`M/push_pull_agent/push_pull_if.sv:120-121`) |
| H5b | `genbits_valid` withdrawn before `genbits_ready`; the word is never transferred, and the request ends with fewer than `glen` transfers | catches: valid-until-ready assertion (`:124-125`) |
| H5c | A word transferred without a rising edge is not counted: see H8 | |

H5a and H5b are scoreboard escapes and not bench escapes. They are kept because the project's
object is L1 and because H6 is the same mechanism without the L2 cover.

### H6. The FIPS flag is unprotected while a word waits for ready

**HYPOTHESIS.** Documentation requirement: the 129-bit bus "consists of 128-bits,
`genbits_bus`, ... along with a single bit flag, `genbits_fips`" (`M doc:331`, `E doc:298`); the
flag is part of the transferred word. A design that presents the correct flag in the cycle of
the rising edge and a different flag in the cycle of the handshake delivers a wrong flag. L1
compares the flag captured at the rising edge (`M mon:81`, `M scb:680`; `E mon:86`, `E scb:662`).
L2 does not cover it: `csrng_if` connects only `genbits_bus` to the data of the asserted
push interface (`M/csrng_agent/csrng_if.sv:50`, `E/csrng_agent/csrng_if.sv:50`), so the
data-stable assertion does not see the flag. L3 does not read it. All three layers are silent.

Deciding test: replay with `genbits_ready` low for two cycles and `genbits_fips` toggling in the
second. Mutant: FIPS flag taken from the live state database instead of the genbits FIFO.

### H7. Nothing is checked at the end of the test

**HYPOTHESIS.** Documentation requirement: every command completes with an acknowledgement
(`M doc:288`, `E doc:286`) and a Generate returns `glen` words (`M doc:248`, `E doc:247`).
`check_phase` contains no check (`M scb:440-443`, `E scb:429-432`). A Generate that delivers
fewer than `glen` rising edges and is never acknowledged leaves the monitor in its loop
(`M mon:78-84`, `E mon:83-89`); no item is written and L1 reports nothing. For every command
other than Generate the item is written at acceptance (H2), so whether the design ever executes
the command is unknown to L1 unless a later Generate shows a data mismatch. L3 turns a missing
acknowledgement into a timeout. A final Uninstantiate, Update or Reseed that is acknowledged
but not executed is invisible to L1, L2 and L3 in v1; in the full regression the internal-state
read-out at the end of `csrng_cmds` (`M/dv/env/seq_lib/csrng_cmds_vseq.sv:203-207`) covers part
of it and is outside v1 (`SCENARIO.md` X9).

Deciding test: replay of Instantiate, Generate with `glen = 2` and one word, no acknowledgement,
`eot`. Expected: `chk_err = 0`, `n_ignored > 0`.

### H8. Two words without a low cycle of valid are counted as one

**HYPOTHESIS.** Documentation statement: the `genbits` bus "operates like a FIFO, and the
receiving module can provide back pressure" (`M doc:126`, `E doc:125`). The documentation does
not require `genbits_valid` to fall between two words. A design that keeps `genbits_valid`
high across two consecutive transfers yields one rising edge; the monitor counts one word
(`M mon:79`, `E mon:84`), the acknowledgement ends the collection early, the item carries fewer
than `glen` words, and the scoreboard compares a missing queue entry with a predicted block
(`M scb:678`, `E scb:660`): false alarm. Mechanism verified (execution): probe B, third command.
Layer: silent (the documentation neither requires nor forbids the low cycle). The unmodified RTL
is not expected to produce the trace: its genbits FIFO has depth 1 and the next block is
requested only when the FIFO can accept (`M/rtl/csrng_cmd_stage.sv:65`, state `GenReq`;
`E/rtl/csrng_cmd_stage.sv:57`).

Deciding test: replay; then RTL simulation with `genbits_ready` held high to confirm that the
RTL always inserts a low cycle.

### H9. A wrong arbiter index silences the checker for the rest of the test

**HYPOTHESIS.** The scoreboard queues each seed for the instance named by the DUT register
`cmd_arb_idx_q` at the time the seed item arrives (`M scb:603,617-619`; `E scb:582,597-607`).
A seeded Instantiate or Reseed of the observed instance then waits for a seed in its own queue
(`M scb:655-667` with `:140-160`; `E scb:640-654` with `:107-124`). If the register names
another instance, the wait does not end: its timeout is 1 s of simulated time, "practically
forever" in the code's own words (`M scb:152,158`). Every later item of the instance stays in
the fifo; no check runs; `check_phase` is empty. Any documentation violation after that point
is an escape. With an index of 3 the scoreboard stops with a fatal error instead
(`M scb:618-622`, `E scb:608-610`).

Reach: needs a design fault that changes `cmd_arb_idx_q` and nothing else, or a value of the
register that differs from the active instance in the unmodified RTL (not established:
`SCENARIO.md` Section 9, item 1). In the formal product machine `arb_idx` is a free input; every
escape found with `arb_idx != 0` belongs to this one class. Results are reported with the
assumption `A_ARB` (`arb_idx = 0` at every seed) on and off.

Deciding test: replay with `arb_idx = 1` at the seed of a seeded Instantiate, then a Generate
with wrong tags. Mutant: arbiter index register not updated on grant.

### H10. Seeds are matched to commands by queue order, not by time

**HYPOTHESIS.** Documentation requirement, `master`: "For `instantiate` and `reseed` commands
with `flag0` not set, CSRNG asserts `es_req`" (`M doc:438`). `earlgrey_1.0.0` has no such
sentence; the requirement there rests on the seed table alone ("Seed of zero is used (no entropy
source seed used)", `E doc:226`; same table `M doc:227`), which is weaker, so the
`earlgrey_1.0.0` verdict may belong to the silent layer. A design that requests and receives a
seed when no seeded Instantiate or Reseed is in progress violates the `master` sentence. The scoreboard stores the seed (`M scb:619`, `E scb:600`) and reports nothing. The
seed is consumed by the next seeded command of that instance (`M scb:665`, `E scb:651`), whose
own seed then stays queued; the model state then differs from the design's and the next
Generate fails the data comparison. If no seeded command or no Generate follows, L1 is silent.
L2 checks only the `req`/`ack` shape (`M/push_pull_agent/push_pull_if.sv:157-166`).

Deciding test: replay of Instantiate with `flag0` true, a spurious seed handshake, Generate,
Uninstantiate. Mutant: entropy request raised on every Instantiate regardless of `flag0`.

## 3. Calibration risk (not a checker hypothesis)

### C1. FIPS flag after a deterministic Instantiate and a seeded Reseed

The documentation warns that the use of `flag0` "will render the instance non-FIPS compliant
until it is re-instantiated" (`M doc:218`, `E doc:217`). The scoreboard sets the expected flag
from the seed of the most recent Instantiate *or Reseed* (`M scb:536-538`, `E scb:522-524`).
Instantiate with `flag0` true followed by Reseed with `flag0` false and a FIPS-qualified seed is
legal in `csrng_cmds`. A literal oracle expects flag 0; the scoreboard expects 1. If the RTL
agrees with the scoreboard, the oracle reports `spec_viol` on the unmodified RTL. That is a
calibration finding about documentation and design (as E01 was for PWM) and is to be triaged
before any escape or false alarm on F7 is reported. Deciding test: RTL simulation of that stream.

## 4. What is hidden by the data abstraction and therefore absent from this list

1. The two scoreboards disagree on when additional data of a Generate is applied before the
   blocks: `master` tests `clen != 0` (`M scb:572`), `earlgrey_1.0.0` tests whether the
   additional data value is non-zero (`E scb:550`). The difference needs an all-zero additional
   data word string of non-zero length. It is a data-value condition and cannot be expressed
   with tags (`SCENARIO.md` Section 5, item 5). Deciding test: one replay with concrete data,
   outside the formal flow.
2. Any disagreement between the scoreboard's CTR_DRBG and NIST SP 800-90A.
3. Byte order of seed, additional data and generated words.

## 5. Hypotheses of the survey that fall outside v1

| Survey ID | Subject | Scenario |
|---|---|---|
| CS-2, CS-6 | `GENBITS` and status registers read through TL | v3 (software instance) |
| CS-7 | Disable flushes pending expectations | v2 |
| CS-8 | Interrupt pin check gated by coverage switch | not planned |
| CS-1 in its two-instance form | Two concurrent seeded commands | v3 |

# OpenTitan CSRNG: requirements for one hardware application interface (revision 1)

## 1. Sources and conventions

1.1 Sources. For each version `V` in {`master`, `earlgrey_1.0.0`}:
`artifacts/opentitan_csrng/V/doc/theory_of_operation.md` (ToO), `doc/programmers_guide.md` (PG),
`doc/registers.md` (RG), `doc/interfaces.md` (IF), `README.md` (RM), `data/csrng.hjson` (HJ); and
`harness/csrng/INTERFACE.md` (ports, scenario, obligations E1..E4, sampling convention, tag
abstraction). No other source contributes content. A suffix selects the version: ToO-M, ToO-E,
RG-M, RG-E. A source cited without suffix has identical text in both versions at the quoted
place. Quotations are verbatim with link markup removed; HTML tags of the source tables are kept.
`INDEPENDENCE_LOG.md` lists what was read.

1.2 Slice. Control conformance of one hardware application interface port with the entropy
source hardware interface; CSRNG enabled from trace line 0; every other port idle; no halt, no
abort, no internal-state access (INTERFACE.md section 2). Data values are abstract: the oracle
never computes a DRBG output (section 11).

1.3 Verdict layers. The oracle (`csrng_spec_oracle.sv`, `csrng_spec_model.py`) reports two
verdicts and one status.
* `spec_viol` / `req_viol`: the observation contradicts every admissible reading. Bit `i` of
  `req_viol` corresponds to REQ-(i+1), REQ-01..REQ-26.
* `silent_viol` / `silent_id`: deviation from the default reading (`silent_defaults.md`,
  S-01..S-19). This is never a specification violation. The silent layer stops at the first
  specification violation.
* `cfg_oob`: `enable = 0`. No state and no verdict changes while it is set.
* `STRICT = 1` makes the default reading the only reading: a deviation from S-k sets the REQ
  bit of section 12.3 and the silent outputs stay 0.

1.4 Classification.
* **F** (forced): a sentence, table or figure states it; no other reading is admissible.
* **R** (reasonable reading): derived from sentences that agree; every alternative reading is
  contradicted by a quoted sentence. Enforced in the specification layer; the alternative and
  the contradicting sentence are recorded in `ambiguities.md`.
* **I** (interpretation): the documentation gives no value or admits several readings. The
  specification layer admits every reading; one default is checked on the silent layer.

1.5 Rules applied throughout.
1. No latency is bounded. No requirement has the form "within n cycles".
2. An output is judged only under its qualifier: `rsp_sts` in a cycle with `rsp_ack = 1`;
   `gb_tag` and `gb_fips` in a cycle with `gb_valid = 1`, and in the specification layer only in
   a transfer cycle.
3. A design output is used as a time reference for another design output only where a quoted
   sentence ties the two (REQ-16, REQ-18, REQ-23 state the tie).
4. Liveness is not judged. "An acknowledgement arrives" and "`es_req` is asserted" are judged
   only through safety consequences (REQ-03, REQ-25).
5. All requirements are judged from trace line 0. The idle state before the first command is
   defined by the text (REQ-04, REQ-18, REQ-23) and is judged.

1.6 Notation.
* `t` is the clock cycle, equal to trace line `t`.
* A *word transfer* is a cycle with `req_valid = 1` and `req_ready = 1` (REQ-01).
* A *header* is the first word transferred after reset or after the last word of the previous
  command. Its fields: `acmd = req_bus[3:0]`, `clen = req_bus[7:4]`, `flag0 = req_bus[11:8]`,
  `glen = req_bus[23:12]`.
* A command is *open* from the cycle of its header transfer `h` to the cycle `a` of its
  acknowledgement, both inclusive. `w` is the cycle of its last word transfer (`w = h` for
  `clen = 0`).
* `T4`, `F4`: the encodings of `kMultiBitBool4True`, `kMultiBitBool4False` (parameters
  `MUBI_TRUE = 0x6`, `MUBI_FALSE = 0x9`; `ambiguities.md` A-16).
* Commands: INS (0x1), RES (0x2), GEN (0x3), UPD (0x4), UNI (0x5); every other `acmd` is
  *reserved*.
* Status values: 0 SUCCESS, 1 INVALID_ACMD, 2 INVALID_GEN_CMD, 3 INVALID_CMD_SEQ,
  4 RESEED_CNT_EXCEEDED (RG `SW_CMD_STS.CMD_STS`).
* Tracked instance state (REQ-15): `inst` (instantiated), `cnt` (successful Generate commands
  since the last successful Instantiate or Reseed), `C` (compliance flag), `N =
  reseed_interval`.
* A command is *undefined* when the documentation does not define its behaviour: `clen > 12`
  (A-14), INS or RES with `flag0` neither `T4` nor `F4` (A-13), and, in earlgrey_1.0.0 only,
  GEN with `glen = 0` (A-06).

## 2. Command transfer

**REQ-01 Word transfer.** Class F. Versions: both. Definition; raises no verdict.
ToO "Handshaking signals": *"The application interface signal `csrng_req_t` comprises a
`csrng_req_valid` bit, which is asserted by the requester when the command request on
`csrng_req_bus` is valid."* *"CSRNG may stall incoming commands by de-asserting the
`csrng_req_ready` bit of the `csrng_rsp_t` signal."* *"A command is considered received whenever
both `csrng_req_valid` and `csrng_req_ready` are asserted in the same clock cycle."*
Restatement: a command word is transferred in cycle `t` if and only if `req_valid(t) = 1` and
`req_ready(t) = 1`. `req_ready` may be 0 in any cycle; no cycle requires `req_ready = 1`.

**REQ-02 Command format.** Class F. Versions: both. Definition; raises no verdict by default
(STRICT: S-12, S-13).
ToO "General Command Format": *"The general format for the application interface is a 32-bit
command header, optionally followed by additional data, such as a personalization string,
typically twelve 32-bit words in length."* *"However, in general, the additional data can be any
length as specified by the command length field."* ToO "Command Header", `clen`: *"Command
Length: Number of 32-bit words that can optionally be appended to the command."* *"A value of
zero will only transfer the command header."* *"A value of <tt>4'hc</tt> will transfer the header
plus an additional twelve 32-bit words of data."* `flag0`: *"Setting this field to
kMultiBitBool4True will enable flag0 to be enabled."* *"Note that <tt>flag0</tt> is used for the
<tt>instantiate</tt> and  <tt>reseed</tt> commands only, for all other commands its value is
ignored."* `acmd`: *"Application Command: Selects one of five operations to perform."* ToO
"Command Description", last row: *"Unused and reserved."* (for `0x0,0x6-0xf`).
Restatement: a command is a header and the `clen` words that follow it (obligation E3). The
header fields are those of 1.6. `flag0` has no effect on UPD, GEN, UNI and reserved commands.

**REQ-03 No further command before the response.** Class F. Versions: both.
ToO "Handshaking signals": *"**NOTE**: Between the command request handshake involving
`csrng_req_valid/ready` and between signaling the command response on `csrng_rsp_ack/sts`, the
application interface does not accept further commands."* RG `CMD_REQ`: *"The application
interface must wait for the "ack" to return before issuing new commands."*
Restatement: no header is transferred in a cycle `t` with `h < t < a` of an open command.
Violation: a header transfer in a cycle in which a command is open and `rsp_ack = 0`.
Reachability: under obligation E2 `req_valid` is 0 in these cycles and the requirement cannot be
violated; it is reached only by a trace that breaks E2. The level of `req_ready` in these cycles
is not fixed by the text (A-01, S-01).

## 3. Acknowledgement

**REQ-04 An acknowledgement answers a command.** Class F. Versions: both.
ToO "Command Response": *"Once a command has been completed, successfully or unsuccessfully, the
CSRNG responds with a single cycle pulse on the `csrng_rsp_ack` signal associated with the same
application interface port."* ToO, introduction: *"Finally, an `ack` response and status will be
returned to the application interface once the command has been completely processed."*
Restatement: `rsp_ack(t) = 1` requires a header transfer at some cycle `<= t`. Violation:
`rsp_ack = 1` in a cycle before or without any header transfer. Judged from line 0.

**REQ-05 One single-cycle acknowledgement per command.** Class F. Versions: both.
Quotation: REQ-04, first sentence (*"a single cycle pulse"*).
Restatement: between the acknowledgement of a command and the header transfer of the next
command `rsp_ack = 0`. This covers a second acknowledgement of one command and a pulse wider
than one cycle. Violation: `rsp_ack(t) = 1`, some command has been opened before, and no command
is open in cycle `t`.
The lower bound (every command is acknowledged) is liveness and is not judged (1.5 rule 4); its
safety consequence is REQ-03.

**REQ-06 The acknowledgement follows the reception of the command.** Class I. Versions: both.
Specification layer: never set by default. Silent layer: S-02.
Quotations: REQ-04; all five request waveforms of ToO "Waveforms" draw `csrng_rsp_ack` after the
last word.
Restatement of the default: `a > w`. The text does not state that a command which is rejected or
whose additional data is ignored (*"since any additional data will be ignored"*, UNI) cannot be
completed before its last word; the specification layer therefore admits `h <= a <= w` (A-02).

## 4. Instance state

**REQ-15 Instance state.** Class F (transitions), R (no effect of a rejected command).
Versions: both. Raises no verdict by itself; REQ-07..REQ-14 are judged against this state
(STRICT: S-18).
ToO "Working State Values": *"Set when instantiated."* (Status) *"Set when FIPS/CC compliant
entropy was used to seed this instance."* (Compliance) ToO "Command Description", Instantiate:
*"When the <tt>Instantiate</tt> command is completed, the active bit in the CSRNG working state
will be set."* Uninstantiate: *"Resets an instance in CSRNG."* *"Values in the instance are zeroed
out."* *"When the <tt>Uninstantiate</tt> command is completed, the <tt>Status</tt> bit in the
CSRNG working state will be cleared."* Update: *"the <tt>Update</tt> command does not reset the
reseed counter."* RG `RESEED_COUNTER`: *"The per-instance reseed counter indicates the number of
Generate requests that have been completed since new entropy input has been obtained with an
Instantiate or a Reseed command."* RG `RECOV_ALERT_STS.CMD_STAGE_INVALID_CMD_SEQ_ALERT`: *"The
invalid command is ignored and CSRNG continues to operate."* RG
`RECOV_ALERT_STS.CMD_STAGE_RESEED_CNT_ALERT`: *"The invalid generate command is ignored and CSRNG
continues to operate."* RG `RECOV_ALERT_STS.CMD_STAGE_INVALID_ACMD_ALERT`: *"The invalid command is
ignored and CSRNG continues to operate."*
Restatement. After reset `inst = 0`, `cnt = 0`. The state changes only in the acknowledgement
cycle of a command and only if `rsp_sts = 0`:

| Command acknowledged with SUCCESS | Effect |
|---|---|
| INS | `inst := 1`, `cnt := 0`, `C` per REQ-22 |
| RES | `cnt := 0`, `C` per REQ-22 |
| GEN | `cnt := cnt + 1` |
| UPD | none on `inst`, `cnt` |
| UNI | `inst := 0`, `cnt := 0` |

A command acknowledged with a status other than 0 leaves the state unchanged (the "ignored"
sentences). The alternative reading (an error leaves the instance in an error condition until it
is uninstantiated) is A-09; parameter `ERR_TAINT = 1` adopts it.
Where the documentation does not determine the state the oracle stops judging the affected
property instead of guessing: after an undefined command (1.6) and, in earlgrey_1.0.0, after an
acknowledgement with status 2 for a command other than GEN (A-06). Section 12.1 lists these
"unknown" flags.

## 5. Status

The status is judged in the acknowledgement cycle only. For every command the oracle forms the
set `A` of statuses that some admissible reading allows; `rsp_sts` outside `A` is a violation.
`exp_sts_valid = 1` when `A` (without the earlgrey widening of REQ-14) has one element.

| Command | State | `A` (master) | Default | REQ if violated |
|---|---|---|---|---|
| reserved `acmd` | `inst = 1` | {1} | 1 | 08, 14 |
| reserved `acmd` | `inst = 0` | {1, 3} | 1 (S-17) | 08, 14 |
| INS | `inst = 0` | {0} | 0 | 07 |
| INS | `inst = 1` | {3} | 3 | 10, 14 |
| RES, UPD | `inst = 1` | {0} | 0 | 07 |
| RES, UPD | `inst = 0` | {3} | 3 | 09, 14 |
| UNI | `inst = 1` | {0} | 0 | 11 |
| UNI | `inst = 0` | {0, 3} | 3 (S-08) | 11 |
| GEN | `inst = 0` | {3} and 2 if `glen = 0`, 4 if REQ-13 admits it | 3 (S-19) | 09, 14 |
| GEN | `inst = 1`, `glen = 0` | {2} and 4 if REQ-13 admits it | 2 (S-19) | 12, 14 |
| GEN | `inst = 1`, `glen > 0` | per REQ-13: {0}, {0, 4} or {4} | per S-09 | 07, 13, 14 |
| undefined command | any | all values | S-11, S-12, S-13 | none |

earlgrey_1.0.0: status 2 is added to `A` for every command other than GEN (REQ-14, S-10); GEN
with `glen = 0` is undefined (REQ-12).
Attribution of a status outside `A`: `rsp_sts = 0` although an error is forced: the REQ of the
forced cause (08, 09, 10, 12, 13). `rsp_sts != 0` for UNI: REQ-11. `rsp_sts != 0` where `A` =
{0}: REQ-07. Any other value outside `A`: REQ-14.

**REQ-07 SUCCESS.** Class F. Versions: both.
ToO "Command Response": *"If the command is successful, the `csrng_rsp_sts` signal will indicate
the value 0 (`SUCCESS`) in the same cycle."* *"Otherwise the application will receive an error
value on the `csrng_rsp_sts` signal as described in `SW_CMD_STS.CMD_STS`."* RG `SW_CMD_STS.CMD_STS`,
value 0x0: *"Request completed successfully."*
Restatement: a command to which none of the error causes of REQ-08..REQ-13 applies is
acknowledged with `rsp_sts = 0`. The third documented cause, *"Failure of the entropy source"*
(ToO "Command Response"), has no representation on the entropy source hardware interface of
INTERFACE.md (a seed is delivered by every `es_ack`) and does not occur in the scenario.

**REQ-08 INVALID_ACMD.** Class F. Versions: both.
ToO "Non-blocking Commands": *"When sending an unsupported or illegal command,
`CMD_STAGE_INVALID_ACMD_ALERT` will be triggered."* *"Furthermore, CSRNG will respond with the
appropriate error status response on the relevant interface."* RG `SW_CMD_STS.CMD_STS`, value 0x1:
*"Request completed with an invalid application command error. This error indicates that the
issued application command doesn't represent a valid operation."*
Restatement: a command with a reserved `acmd` is not acknowledged with status 0. With `inst = 1`
the status is 1. With `inst = 0` the status is 1 or 3, because the sequence rule of REQ-09 is
worded for *"any command other than instantiate"* (A-08).

**REQ-09 INVALID_CMD_SEQ for a command sent to an instance that is not instantiated.** Class F.
Versions: both.
RG `SW_CMD_STS.CMD_STS`, value 0x3: *"This error indicates that the last command was issued out
of sequence. This happens when a command other than Instantiate was issued without sending an
Instantiate command first."* RG `RECOV_ALERT_STS.CMD_STAGE_INVALID_CMD_SEQ_ALERT`: *"This happens
when an instantiate command is sent for a state that was already instantiated or when any command
other than instantiate is sent for a state that wasn't instantiated yet."* ToO "Command Response":
*"Attempts to use an instance which has not been properly instantiated, or"*.
Restatement: RES, GEN, UPD with `inst = 0` are not acknowledged with status 0; RES and UPD are
acknowledged with status 3; GEN with status 3, or with another error status whose cause also
applies (REQ-12, REQ-13; A-10).

**REQ-10 INVALID_CMD_SEQ for an Instantiate of an instantiated instance.** Class R. Versions:
both.
Quotations: REQ-09, second quotation (*"an instantiate command is sent for a state that was
already instantiated"*), with *"This bit is set when an out of order command is received by the
main state machine."* and *"The invalid command is ignored and CSRNG continues to operate."*; RG
`SW_CMD_STS.CMD_STS`, value 0x3, first sentence.
Restatement: INS with `inst = 1` is acknowledged with status 3 and leaves `inst = 1`. The status
table does not list this case among its two examples; the alert text names it an out-of-order
command, and REQ-07 leaves no status but an error for a command that is ignored (A-07).

**REQ-11 Uninstantiate.** Class F (`inst = 1`), I (`inst = 0`). Versions: both.
ToO "Command Description", Uninstantiate: *"Uninstantiating an instance effectively resets it,
clearing any errors that it may have encountered due to bad command syntax or entropy source
failures."* *"Only a value of zero should be used for <tt>clen</tt>, since any additional data
will be ignored."* RG `SW_CMD_STS.CMD_STS`, value 0x3: *"This can also happen when an
Uninstantiate command is sent without instantiating first."*
Restatement: UNI with `inst = 1` is acknowledged with status 0, for every `clen <= 12`. UNI with
`inst = 0` is acknowledged with status 0 or 3 (*"can also happen"*; S-08 takes 3). No other
status is admissible.

**REQ-12 INVALID_GEN_CMD for a Generate with `glen = 0`.** Class F. Version: master only.
ToO-M "Command Header", `glen`: *"A value of 0 is rejected with an <tt>INVALID_GEN_CMD</tt> error
status."* ToO-M "Command Description", Generate: *"A Generate command with a <tt>glen</tt> of zero
is rejected with an <tt>INVALID_GEN_CMD</tt> error status."* RG-M `SW_CMD_STS.CMD_STS`, value 0x2:
*"Request completed with an invalid Generate command error. This error indicates that a Generate
command was issued with a `glen` field of zero. The command is ignored and no entropy is
generated."*
Restatement (master): GEN with `glen = 0` is not acknowledged with status 0; with `inst = 1` and
no cause of REQ-13 the status is 2.
earlgrey_1.0.0: none of these sentences exists. ToO-E keeps *"This field allows values between 1
and 4095."* and *"The <tt>glen</tt> field needs to be a minimum value of one."* and defines
status 2 differently (REQ-14). The behaviour for `glen = 0` is not defined: status and word
count are not judged (A-06, S-11).

**REQ-13 RESEED_CNT_EXCEEDED.** Class F (existence and direction), I (the exact count).
Versions: both.
RG `RESEED_INTERVAL`: *"Setting this field will set the number of generate requests that can be
made to CSRNG before a reseed request needs to be made."* *"This register supports a maximum of
2^32 requests between reseeds."* *"This register will be compared to a counter, which counts the
number of generate commands between reseed or instantiate commands."* *"If the counter reaches
the value of this register, the violating command will be acknowledged with a status error."* RG
`SW_CMD_STS.CMD_STS`, value 0x4: *"This error indicates that the number of generate requests
between reseeds exceeded the maximum number allowed (see `RESEED_INTERVAL`). This happens only for
Generate commands."* (RG-E writes `!!RESEED_INTERVAL`.) ToO "Command Response": *"Attempts to
generate data when an instance has exceeded its maximum seed life."*
Restatement: let `K` be the number of Generate commands that succeed after a successful
Instantiate or Reseed. The sentences admit `K = N - 1` (the command with which the counter
"reaches" `N` is the violating one), `K = N` (`N` requests "can be made") and `K = N + 1` (a
32-bit register "supports a maximum of 2^32 requests") (A-05). `K` is a property of the design
and is the same for the whole trace. A GEN received with `cnt < K` is not rejected for this
cause; a GEN received with `cnt >= K` is acknowledged with status 4 (or with another applicable
error, REQ-09, REQ-12) and leaves `cnt` unchanged. The oracle keeps the three values of `K` as
parallel hypotheses; an observed status removes the hypotheses it contradicts; a status that
contradicts every remaining hypothesis is a violation. Status 4 is admissible for GEN only.
A counter that saturates (`CNT_W < 32` or more than 2^32 - 1 Generates) makes both outcomes
admissible unless every hypothesis lies below the saturation value.

**REQ-14 An error status only for its documented cause.** Class F. Versions: both (status 2
differs).
Quotations: the status table entries quoted under REQ-08, REQ-09, REQ-12, REQ-13, and RG
`SW_CMD_STS.CMD_STS`: *"Other values are reserved."* RG-E value 0x2: *"Request completed with an
invalid counter DRBG generation command error. This error indicates that CSRNG entropy was
generated for a command that is not a Generate command. In this case the entropy should not be
considered as valid."* RG-M value 0x5: *"This bit indicates that a Generate command for this
instance was aborted via `GEN_ABORT` before returning all requested genbits."*
Restatement: status 1 only for a reserved `acmd`; status 3 only for the cases of REQ-08..REQ-11;
status 4 only for GEN under REQ-13; status 2 in master only for GEN with `glen = 0`; statuses 5,
6, 7 never (status 5 exists in master only and needs an abort, which the scenario excludes).
earlgrey_1.0.0: status 2 reports a fault that the trace cannot exclude; it is admitted in the
specification layer for every command other than GEN and never for GEN with `glen > 0`; the
default is that it does not occur (S-10). After such an acknowledgement the state of the instance
is unknown until an Uninstantiate (REQ-15).

## 6. Generate

**REQ-16 A successful Generate transfers `glen` words before its acknowledgement.** Class F.
Versions: both.
ToO "Command Description", Generate: *"The <tt>glen</tt> field defines how many 128-bit words are
to be returned to the application interface."* ToO "Command Header", `glen`: *"Generate Length:
Only defined for the generate command, this field is the total number of cryptographic entropy
blocks requested."* *"A value of 1 returns 1 * 128 bits of entropy."* ToO "Waveforms", after the
Generate waveform: *"For `generate` commands, this means the requestor has to first consume all
entropy generated from the current command."* RG `SW_CMD_STS.CMD_ACK`: *"In case of a generate
command the acknowledgement goes high after all of the requested entropy is consumed."* ToO
"Handshaking signals": *"The `genbits_bus` data is considered successfully transmitted whenever
`genbits_valid` and `genbits_ready` are asserted in the same clock cycle."*
Restatement: for GEN acknowledged with status 0 in cycle `a`, the number of cycles `t` with
`h <= t <= a` and `gb_valid(t) = gb_ready(t) = 1` equals `glen`. Violation, reported in cycle
`a`: the count differs. The last quotations tie `rsp_ack` to the genbits transfers (1.5 rule 3).
A transfer in cycle `a` itself is admitted in the specification layer (S-04: strictly before).
Not judged: GEN with `glen = 0` in earlgrey_1.0.0.

**REQ-17 No more than `glen` words.** Class F. Versions: both.
Quotations: REQ-16, first three.
Restatement: after `glen` words of an open GEN have been transferred, `gb_valid = 0` until the
acknowledgement. Violation, reported in the cycle concerned: `gb_valid = 1`, with or without
`gb_ready`. A word offered is a word returned: ToO "Handshaking signals" defines `genbits_valid`
as the qualifier of valid data (REQ-20).

**REQ-18 Generated bits only for a Generate command in progress.** Class R. Versions: both
(one clause master only).
ToO "Application Interface": *"For the `generate` application command, the obfuscated entropy will
be returned on the `genbits` bus."* ToO, introduction: *"If the command was a `generate` command,
the genbits data word will be returned to the requesting `cmd_stage` block."* RG `GENBITS_VLD`:
*"This bit is set when genbits are available on this application interface after a generate
command has been issued."*
Restatement: `gb_valid(t) = 1` requires an open GEN in cycle `t`. Violations: (a) `gb_valid = 1`
while no command is open, judged from line 0, in both versions; (b) master: `gb_valid = 1` while
a command other than GEN is open. earlgrey_1.0.0 documents (b) as a reported fault (REQ-14,
RG-E value 0x2); there it is S-10 only. The window `[h, a]` uses the acknowledgement as its end
because REQ-16 places every word before it. `gb_valid` in `h <= t <= w` is admitted (S-03).

**REQ-19 No generated bits for a rejected Generate.** Class F (master, `glen = 0`), R (other
causes). Versions: both.
Quotations: RG-M value 0x2 (REQ-12): *"The command is ignored and no entropy is generated."* RG
`RECOV_ALERT_STS.CMD_STAGE_RESEED_CNT_ALERT`: *"The invalid generate command is ignored and CSRNG
continues to operate."* RG `RECOV_ALERT_STS.CMD_STAGE_INVALID_CMD_SEQ_ALERT`: *"The invalid command
is ignored and CSRNG continues to operate."*
Restatement: for a GEN acknowledged with a status other than 0, `gb_valid = 0` in all cycles
`h..a`. Violation: `gb_valid = 1` during a GEN for which status 0 is not admissible (reported in
that cycle), or an error acknowledgement of a GEN during which `gb_valid` was 1 (reported in
cycle `a`). Not judged: GEN with `glen = 0` in earlgrey_1.0.0.

**REQ-20 Genbits handshake.** Class F (transfer), I (behaviour while `genbits_ready` is low).
Versions: both. Specification layer: definition only. Silent layer: S-05, S-06, S-07.
ToO "Handshaking signals": *"Likewise a requester must only consider data on the `genbits_bus`
signal to be valid when the `genbits_valid` signal is asserted, and should assert `genbits_ready`
whenever it is ready to accept the data on `genbits_bus`."* and the transfer sentence quoted
under REQ-16. ToO "Application Interface": *"This bus also operates like a FIFO, and the receiving
module can provide back pressure to the `genbits` bus."* ToO "Waveforms", Generate: `genbits_valid`
and `bits1` are held for two cycles while `genbits_ready` is low.
Restatement: a word is transferred in a cycle with `gb_valid = gb_ready = 1`. The text states no
rule for `gb_valid`, `gb_tag` or `gb_fips` in a cycle with `gb_valid = 1` and `gb_ready = 0`;
"like a FIFO" and one waveform support, and do not state, that all three are held (A-03).
Default: `gb_valid` stays 1 until the transfer; tag and flag are those of the word in every
valid cycle.

**REQ-21 Word order.** Class F. Versions: both.
ToO, first paragraph: *"The CSRNG block has been constructed to follow the NIST recommendation
for a DRBG mechanism based on block ciphers."* *"Specifically, it is a CTR_DRBG that uses an
approved block cipher algorithm in counter mode."* RM "Features": *"Utilizes the CTR_DRBG
construction specified in NIST SP 800-90A, qualifying it as a NIST-approved deterministic random
bit generator (DRBG)."* PG "Endianness and Known-Answer Tests": *"Note that always 4 words return
1 128-bit GENBITS block."* *"In particular, the most significant byte B<sub>1</sub> of the string
is read in Word 4 and the least significant byte B<sub>64</sub> of the string is read in Word
13."*
Restatement: the `j`-th word transferred for a request (`j` from 0) is block `Bj` of the output
stream of INTERFACE.md section 5: `gb_tag = j` in the transfer cycle, for `j <= 6`. Judged only
when the documentation defines the stream: the instance was instantiated from the not
instantiated state by a defined Instantiate, with exactly one seed if `flag0 = F4`, and no
undefined command, unknown state (REQ-15) or command with other than one seed (S-15) lies between
that Instantiate and the request. Words with index above 6 are not judged.
What the documentation requires and the slice does not check: the 128-bit value (section 11).

## 7. FIPS flag

**REQ-22 `genbits_fips`.** Class F (clauses 1 to 3), R (clauses 4, 5). Versions: both (clause 3
master only).
ToO "Generated Bits (`genbits`) Interface": *"This 129-bit bus consists of 128-bits,
`genbits_bus`, for the random bit sequence itself, along with a single bit flag, `genbits_fips`,
indicating whether the bits were considered fully in accordance with FIPS/CC standards."* *"If
`flag0` is asserted during instantiation, the resulting DRBG instance will have a fully
deterministic seed."* *"To this end, CSRNG allows forcing the FIPS flag using the
`CTRL.FIPS_FORCE_ENABLE` field and the `FIPS_FORCE` register."* ToO "Command Description",
Instantiate: *"WARNING: Though <tt>flag0</tt> may be useful for generating fully-deterministic bit
sequences, the use of this flag will render the instance non-FIPS compliant until it is
re-instantiated."* RG `FIPS_FORCE`: *"After setting a particular bit to 1, the FIPS/CC compliance
flag of the corresponding instance will be forced to true upon the next Instantiate or Reseed
command."* *"Note that for this to work, `CTRL.FIPS_FORCE_ENABLE` needs to be set to
kMultiBitBool4True."* ToO "Working State Values": *"Set when FIPS/CC compliant entropy was used
to seed this instance."* ToO-M "Entropy Source Hardware Interface": *"The `es_fips` signal
indicates whether the seed is FIPS/CC compliant."*
Restatement: `gb_fips` in a transfer cycle equals the compliance flag `C` of the instance. `C` is
set in the acknowledgement cycle of a successful command:

| # | Case | `C` | Class |
|---|---|---|---|
| 1 | INS or RES, `fips_force_en = 1` and `fips_force = 1` | 1 | F |
| 2 | INS, `flag0 = T4`, not case 1 | 0 | F |
| 3 | INS, `flag0 = F4`, one seed, not case 1 | `es_fips` of that seed (master); not determined (earlgrey_1.0.0, which has no sentence on `es_fips`) | F (master) |
| 4 | RES, not case 1 | unchanged where every reading agrees: `flag0 = T4` and `C = 0`; `flag0 = F4`, one seed, `es_fips = C` (master). Otherwise not determined | R |
| 5 | GEN, UNI, rejected commands | unchanged | R |
| 6 | UPD | not determined | I |

`C` is also not determined after an INS or RES with an invalid `flag0` encoding or with more than
one seed, unless case 1 applies. Where `C` is not determined (A-04) the first transferred word
fixes it, and every later word up
to the next successful INS, RES or UPD carries the same value (clause 5: the flag belongs to the
working state, which only these commands reseed). Violation: `gb_fips` in a transfer cycle
differs from a determined `C`. `exp_fips_valid = 1` while a GEN is open and `C` is determined.
Default for the undetermined cases: S-14.

## 8. Entropy requests

**REQ-23 `es_req` only for a command that takes an entropy source seed.** Class R. Versions:
both.
ToO, introduction: *"At this point, some seed entropy may be required depending on the command
and any flags."* *"If needed, a request to the entropy source hardware interface will be made."*
*"Once all of the prerequisites have been collected, a CTR_DRBG command can be launched."* ToO
"Command Description", seed table: *"Only entropy source seed is used."* *"Entropy source seed is
xor'ed with provided additional data."* *"Seed of zero is used (no entropy source seed used)."*
*"Only provided additional data will be used as seed."* Update: *"only the additional data
provided will be used in the update function (i.e. no physical entropy is gathered), and"*.
ToO-M "Entropy Source Hardware Interface": *"For `instantiate` and `reseed` commands with `flag0`
not set, CSRNG asserts `es_req` and keeps it asserted until ENTROPY_SRC returns a 384-bit seed on
`es_bits` with a single cycle pulse on `es_ack`."* PG "Fully deterministic mode": *"If no
additional data is provided, CSRNG will use an all-zero seed."*
Restatement: `es_req(t) = 1` requires an open INS or RES with `flag0 != T4` in cycle `t`.
Violation, reported in the cycle concerned and judged from line 0: `es_req = 1` while no command
is open, or while a GEN, UPD, UNI, reserved command, or an INS or RES with `flag0 = T4` is open.
The tie to the acknowledgement (1.5 rule 3) is the third quotation: the seed is a prerequisite of
the command, which is complete at `a`. `es_req` for an INS or RES that is then rejected is
admitted and not required. A second request inside one command is admitted (S-15).

**REQ-24 `es_req` is held until `es_ack`.** Class F. Version: master only. earlgrey_1.0.0: class
I, silent layer S-16.
Quotation: ToO-M sentence quoted under REQ-23 (*"keeps it asserted until"*). ToO-E has no sentence
on the entropy source hardware interface; its waveform (identical in both versions, bus named
`es_bus` in ToO-E) shows `es_req` held until the `es_ack` pulse in each of three requests.
Restatement (master): if `es_req(t-1) = 1` and `es_ack(t-1) = 0` then `es_req(t) = 1`.

**REQ-25 A successful seeded command has obtained a seed.** Class F. Versions: both.
Quotations: REQ-23, seed table rows for `flag0` 0, and the introduction sentences.
Restatement: an INS or RES with `flag0 = F4` acknowledged with status 0 in cycle `a` has at least
one cycle `t`, `h <= t <= a`, with `es_req(t) = es_ack(t) = 1`. Violation, reported in cycle `a`:
none. More than one such cycle is admitted (S-15: exactly one).

## 9. Disabled operation

**REQ-26 Disabled CSRNG.** Class F. Versions: both. Not judged in v1.
RG `CTRL`: *"Setting this field to kMultiBitBool4True will enable the CSRNG module."* PG "Module
enable and disable": *"CSRNG may only be disabled if all EDNs are disabled."*
The scenario holds `enable = 1` from line 0. With `enable = 0` the oracle sets `cfg_oob` and
raises nothing. The documentation states no behaviour of the application interface outputs of a
disabled CSRNG beyond the first quotation.

## 10. Documentation differences between the versions

| # | Difference | master | earlgrey_1.0.0 | Effect on the oracle |
|---|---|---|---|---|
| D-1 | Generate with `glen = 0` | rejected with INVALID_GEN_CMD (ToO three sentences, RG status 2, RG `CMD_STAGE_INVALID_GEN_CMD_ALERT`) | no statement; RG status 2 means "entropy was generated for a command that is not a Generate command" | REQ-12 master only; earlgrey: undefined command, S-11; status 2 for other commands and `gb_valid` during other commands are S-10 (REQ-14, REQ-18) |
| D-2 | Entropy source interface text | two sentences: `es_req` held until `es_ack`; meaning of `es_fips`; bus `es_bits` | waveform only; bus `es_bus` | REQ-24 master only (earlgrey S-16); REQ-22 clause 3 master only (earlgrey S-14) |
| D-3 | Status 5 GEN_ABORTED; sections "Halting Instances", "Saving and Restoring the Internal State", "Aborting Generate Commands"; registers `INT_STATE_HALT*`, `GEN_ABORT*`, `CTRL.WRITE_INT_STATE` | present | absent | none: excluded by the scenario; status 5 is inadmissible in both |
| D-4 | Software port | last application interface port; parameter `NumApps`, fixed at 3 | port 0; parameter `NHwApp` | none |
| D-5 | RG `SW_CMD_STS.CMD_RDY`, `CMD_REQ` | polled before each word | polled before each command | none (software port) |
| D-6 | IF signals | no `cs_aes_halt`, no `otp_en_csrng_sw_app_read` | both present | none (not on the port list; no latency is bounded) |
| D-7 | IF `cs_cmd_req_done`, `fatal_alert`; ToO "Interrupts" | mention halting, FIFO errors | shorter | none |
| D-8 | ToO-E only: "For more details on how the application interface works, see the Theory of Operations section above." | absent | present | none |
| D-9 | RM: feature list (halt, save and restore, abort), "Supported Parameter Sets", block names | present | absent or older names | none |
| D-10 | PG: `INT_STATE_VAL` layout, "Internal-State Save and Restore", "Aborting Generate Commands" | present | 12-word layout only | none |
| D-11 | RG register offsets after `0x48`, `RECOV_ALERT_STS` bit positions | master layout | earlgrey layout | none |

Every other quoted sentence is identical in both versions.

## 11. Abstracted data values

The documentation requires the following; the slice does not check them. The oracle reads no
data column.

| # | Value | What the documentation requires | Slice |
|---|---|---|---|
| X-01 | `genbits_bus` | 128 bits per word; the output of CTR_DRBG (NIST SP 800-90A, AES-256, no derivation function: RM *"This block does not use a derivation function and requires full entropy from the entropy source."*) for the working state and the request | only the tag of REQ-21 |
| X-02 | Additional data words | used as stated in the seed table (xor with the seed, or sole seed) and in Update and Generate (*"Note that additional data is also supported when the <tt>clen</tt> field is set to non-zero."*); word order per PG "Endianness and Known-Answer Tests" | not checked; only their number (E3) |
| X-03 | `es_bits` | 384-bit seed; xor with a diversification value selected by `lc_hw_debug_en_i` (IF: *"A life-cycle that will select which diversification value is used for xoring with the seed from ENTROPY_SRC."*) | not checked; only the handshake and `es_fips` |
| X-04 | Seed of zero for `flag0` true and `clen = 0` | *"Seed of zero is used (no entropy source seed used)."* | only the absence of `es_req` (REQ-23) |
| X-05 | V, Key, reseed counter values | ToO "Working State Values" | not checked; `cnt` is tracked for REQ-13 only |
| X-06 | `rsp_sts` outside the acknowledgement cycle, `gb_tag`/`gb_fips` outside `gb_valid` | not defined | never judged |

Excluded behaviour (scenario): interrupts (`cs_cmd_req_done`, `cs_entropy_req`, `cs_hw_inst_exc`),
`HW_EXC_STS`, recoverable and fatal alerts, the software port and every register read, halting,
aborting, internal-state access, more than one active port, disable and re-enable, the earlgrey
`cs_aes_halt` handshake. Environment rules that the documentation places on the requester are
obligations E1..E4 of INTERFACE.md and are not judged: ToO *"A requester must always be ready to
receive `csrng_rsp_ack` and `csrng_rsp_sts` signals."*; RG `CMD_REQ` (REQ-03).

## 12. Implementation notes

12.1 State (parameter defaults). 96 state bits and 45 sticky verdict bits; with `CNT_W = 4`,
68 state bits.

| Group | Bits | Content |
|---|---|---|
| Reception | 18 | command open; any header seen; words due (4); `acmd`, `clen`, `flag0` (4 each) |
| Header `glen` | 12 | |
| Instance | 7 + `CNT_W` | `inst`; state unknown; count unknown; stream undefined; three hypotheses on `K`; `cnt` (saturating) |
| Compliance | 3 | determined, value, default-reading value |
| Per command | 16 | words transferred (12), `gb_valid` seen, seeds received (2, saturating), `es_fips` of the last seed |
| Previous cycle | 8 | `gb_valid`, transfer, `gb_fips`, `gb_tag` (3), `es_req`, `es_ack` |

12.2 Events in one cycle. Response-side signals of cycle `t` are judged against the command that
was open at the start of the cycle; if none was open and a header is transferred in `t`, against
that command (zero latency is admitted, S-02, S-03). State effects (REQ-15) follow the observed
status, also when that status is a violation.

12.3 STRICT mapping (silent id to REQ bit).

| S | REQ | S | REQ | S | REQ | S | REQ |
|---|---|---|---|---|---|---|---|
| 01 | 03 | 06 | 21 | 11 | 12 | 16 | 24 |
| 02 | 06 | 07 | 22 | 12 | 02 | 17 | 08 |
| 03 | 18 | 08 | 11 | 13 | 02 | 18 | 15 |
| 04 | 16 | 09 | 13 | 14 | 22 | 19 | 14 |
| 05 | 20 | 10 | 18 | 15 | 23 | | |

12.4 Attribution is coarse in two places. A Generate that must be rejected and is served
reports REQ-19 at the first word and the status requirement at the acknowledgement. A status
outside `A` is attributed by the rules of section 5; the bit names one requirement of the
violated set, not a diagnosis.

12.5 Requirements by class. F: 01, 02, 03, 04, 05, 07, 08, 09, 12 (master), 14, 16, 17, 21, 24
(master), 25, 26; F with an I part routed to the silent layer or to hypotheses: 11, 13, 15, 19,
20, 22; R: 10, 18, 23; I (silent layer only): 06.

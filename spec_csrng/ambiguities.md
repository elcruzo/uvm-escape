# OpenTitan CSRNG: ambiguities and their treatment (revision 2)

## 1. Method

1.1 A reading is admissible unless a sentence, table or figure of the same version contradicts
it. Where two admissible readings differ in an observable way the specification layer admits
both (as a set, as parallel hypotheses, or by not judging the affected cycles) and the default
reading is checked on the silent layer (`silent_defaults.md`). Where every alternative is
contradicted by a quoted sentence the reading is class R and is enforced; the contradiction is
stated here. An alternative that is unsupported but not contradicted keeps the reading out of
the specification layer (revision 2, `AUDIT_01.md` 1.4).

1.2 Abbreviations as in `requirements.md` 1.1. Quotations are verbatim with link markup removed.

1.3 Summary.

| A | Subject | Class of the adopted treatment | Specification layer (default parameters) | Silent id | Parameter |
|---|---|---|---|---|---|
| 01 | `req_ready` while a command is in progress | I | not judged | S-01 | |
| 02 | Earliest cycle of the acknowledgement and of the first response activity | F (SUCCESS not before the data), I (rest) | REQ-06 clause a; else from the header cycle on | S-02, S-03, S-04 | |
| 03 | `genbits_valid`, data and flag while `genbits_ready` is low | I | transfer cycle only | S-05, S-06, S-07, S-23 | |
| 04 | Compliance flag after Reseed, Update, a seed; constancy | I | forced value only | S-14, S-24 | `FIPS_CONST` |
| 05 | Number of Generates admitted by `RESEED_INTERVAL` | I | three hypotheses, per seeding command | S-09 | |
| 06 | earlgrey: Generate with `glen = 0`; meaning of status 2 | I | not judged | S-10, S-11 | version |
| 07 | Instantiate of an instantiated instance | F (rejected), I (code) | status 1 or 3 | S-19 | `INST_SEQ_ONLY` |
| 08 | Reserved command on an instance that is not instantiated | I | status 1 or 3 | S-17 | |
| 09 | State of an instance after an error | I | both readings admitted | S-18 | `ERR_TAINT` |
| 10 | Several error causes at once | I | any applicable code | S-19 | |
| 11 | Uninstantiate of an instance that is not instantiated | I | status 0 or 3 | S-08 | |
| 12 | Number of seeds per command; `es_req` after `es_ack` | I | one or more | S-15 | |
| 13 | `flag0` other than false | I | command undefined | S-12, S-20 | `MUBI_TRUE` (silent layer) |
| 14 | `clen` 13 to 15 | I | command undefined | S-13 | |
| 15 | earlgrey: `es_req` before `es_ack`; meaning of `es_fips` | I | not judged | S-16, S-14 | version |
| 16 | Encodings of `kMultiBitBool4True` / `False` | false: derived; true: not documented | only false is used | S-20 | `MUBI_FALSE`, `MUBI_TRUE` |
| 17 | Extra genbits word offered and not taken | I | not judged | S-23 | |
| 18 | `es_req` outside a seeded command | R (Update), I (rest) | request begun during an Update | S-22, S-20 | |
| 19 | Signal name `csrng_rsp_fips` in the Generate waveform | R | read as `genbits_fips` | | |
| 20 | Failed Generates and the reseed counter | I | not assumed (covered by A-09) | S-18 | `ERR_TAINT` |
| 21 | Order of the generated words | R, rests on the standard | not judged | S-21, S-06 | |
| 22 | Width of the acknowledgement | F | two adjacent cycles are a violation | | |

## 2. Entries

### A-01 `req_ready` while a command is in progress

2.1.1 Text. ToO "Handshaking signals": *"**NOTE**: Between the command request handshake involving
`csrng_req_valid/ready` and between signaling the command response on `csrng_rsp_ack/sts`, the
application interface does not accept further commands."* Waveforms: in the Instantiate, Reseed,
Update and Uninstantiate waveforms `csrng_req_ready` is low from the cycle after the last word
to the acknowledgement cycle and high from the cycle after it. In the Generate waveform
`csrng_req_ready` is high in every cycle.

2.1.2 Readings. (a) "Does not accept" means `req_ready = 0`. (b) It means that no command is
taken; `req_ready` may be high while `req_valid` is low. The Generate waveform contradicts (a)
for Generate; nothing contradicts (b).

2.1.3 Treatment. The level of `req_ready` is not judged. A transfer of a header before the
acknowledgement violates both readings (REQ-03). Default S-01: `req_ready = 0` in the cycles
`w < t <= a` of every command other than Generate; this default reproduces all five waveforms.

### A-02 Earliest cycle of the acknowledgement and of the first response activity

2.2.1 Text. ToO "Command Response": *"Once a command has been completed, successfully or
unsuccessfully, the CSRNG responds with a single cycle pulse on the `csrng_rsp_ack` signal"*. RG
`SW_CMD_STS.CMD_ACK`: *"In case of a generate command the acknowledgement goes high after all of
the requested entropy is consumed."* No sentence gives a latency. The waveforms draw the
acknowledgement several cycles after the last word.

2.2.2 Readings. (a) Every response-side event of a command (acknowledgement, `genbits_valid`,
`es_req`) lies strictly after the cycle of its last word. (b) An event may share the cycle of
the header or of a data word: a rejected command, or one whose additional data is ignored, can
be completed without its data. No sentence excludes (b); INTERFACE.md 3.1 rule 4 forbids a
latency bound.

2.2.3 Treatment. What the text forces about the earliest acknowledgement: (1) not before the
header (REQ-04); (2) with SUCCESS, for a command that uses its additional data, not before the
last data word: *"Once all of the prerequisites have been collected, a CTR_DRBG command can be
launched."* (REQ-06 clause a); (3) for a successful Generate, not before the last genbits
transfer (REQ-16); (4) for a successful seeded command, not before a seed (REQ-25). Nothing else
is forced: the specification layer admits every other cycle `t >= h`. A genbits transfer before
`h` is a violation (REQ-18). Defaults: S-02 (acknowledgement after `w`), S-03 (`genbits_valid`
after `w`), S-04 (acknowledgement after the cycle of the last genbits transfer; "after" in the
`CMD_ACK` sentence admits the same cycle only under a loose reading).

2.2.4 An acknowledgement in `h <= a < w` closes the command; the remaining words are still
counted as its additional data (E3), and the next header is the word after them.

2.2.5 Blind spots that remain (`requirements.md` 12.6, B-1, B-2): an error acknowledgement or
the acknowledgement of an Uninstantiate before the last word; any acknowledgement in the cycle
of the last word or of the last genbits transfer.

### A-03 `genbits_valid`, data and flag while `genbits_ready` is low

2.3.1 Text. ToO "Handshaking signals": *"Likewise a requester must only consider data on the
`genbits_bus` signal to be valid when the `genbits_valid` signal is asserted, and should assert
`genbits_ready` whenever it is ready to accept the data on `genbits_bus`."* *"The `genbits_bus` data
is considered successfully transmitted whenever `genbits_valid` and `genbits_ready` are asserted
in the same clock cycle."* ToO "Application Interface": *"This bus also operates like a FIFO, and
the receiving module can provide back pressure to the `genbits` bus."* Generate waveform: `bits1`
and `genbits_valid` are held for the cycle in which `genbits_ready` is low.

2.3.2 Readings. (a) FIFO semantics: once `genbits_valid` is 1 it stays 1, with the same data and
flag, until the transfer. (b) Only the transfer cycle is defined: the first sentence restricts
the requester, the second defines the transfer, and neither states what CSRNG does in a cycle
without `genbits_ready`. "Like a FIFO" is an analogy and the waveform is one example; neither
states (a) as a rule.

2.3.3 Treatment. Specification layer: transfer cycles only: the number and place of transfers
(REQ-16, REQ-17, REQ-18, REQ-19) and the forced flag (REQ-22 clause 1). Silent layer: S-05
(`genbits_valid` falls without a transfer), S-06 (tag in a waiting cycle differs from the word,
or changes), S-07 (flag likewise), S-23 (`genbits_valid` without `genbits_ready` where no word
is due: after `glen` transfers, outside a Generate, during a rejected Generate).

### A-04 Compliance flag after Reseed, after Update, and in earlgrey after a seed

2.4.1 Text. ToO "Working State Values": *"Set when FIPS/CC compliant entropy was used to seed
this instance."* ToO "Command Description": *"the use of this flag will render the instance
non-FIPS compliant until it is re-instantiated."* ToO "Generated Bits (`genbits`) Interface":
*"There are two cases when the sequence will not be FIPS compliant:"* (boot seed; `flag0` during
instantiation). RG `FIPS_FORCE`: *"will be forced to true upon the next Instantiate or Reseed
command."* ToO "Command Description", Update: *"This command does the same function as the
<tt>Reseed</tt> command, except that:"*. ToO-M only: *"The `es_fips` signal indicates whether the
seed is FIPS/CC compliant."*

2.4.2 Readings for Reseed, previous flag `p`, seed flag `e`.

| Case | "replace" | "non-compliant until re-instantiated" | "set when compliant entropy was used" |
|---|---|---|---|
| `flag0` false | `e` | `p AND e` | `p OR e` |
| `flag0` true | 0 | 0 | `p` |

The three columns agree for `flag0` false when `p = e`, and for `flag0` true when `p = 0`.

2.4.3 Readings for Update. (a) The flag is unchanged: `FIPS_FORCE` names Instantiate and Reseed
only. (b) Update is a Reseed without physical entropy and clears the flag like a deterministic
Reseed.

2.4.4 earlgrey_1.0.0 has no sentence on `es_fips`; only the signal name and the waveform tie it to
the flag.

2.4.5 Treatment. `C` is determined only where all readings agree (REQ-22 table). Otherwise the
first transferred word fixes the reference value. Default S-14: "replace" for Instantiate and
Reseed with the `es_fips` of the seed in both versions, 0 for `flag0 = MUBI_TRUE`; unchanged by
Update.

2.4.6 Constancy. That the flag does not change between two successful seeding commands follows
from its being a stored state bit; no sentence states it, and no sentence contradicts a flag
that differs between two words. It is class R without a contradicted alternative and is kept out
of the specification layer: a word whose flag differs from the determined or learned value is
S-24. Parameter `FIPS_CONST = 1` enforces constancy and clause 3 as REQ-22. The forced value
(clause 1) is enforced in both settings: RG states that the flag "will be forced to true".

### A-05 Number of Generates admitted by `RESEED_INTERVAL`

2.5.1 Text: the four `RESEED_INTERVAL` sentences and status 4 quoted under REQ-13. RG
`RESEED_COUNTER`: *"Reseed Counter indicating the number of completed Generate requests since the
last Instantiate or Reseed command."* ToO "Working State Values": *"Value required and defined by
NIST's SP 800-90A to be held in the state instance. It keeps track of the number of pseudorandom
bits requested since the last instantiation or reseeding."*

2.5.2 Readings for a counter of commands, `N = RESEED_INTERVAL`, `K` = number of Generates that
succeed after a seeding command.

| Reading | Support |
|---|---|
| `K = N` | "the number of generate requests that can be made ... before a reseed request needs to be made"; "exceeded the maximum number allowed" |
| `K = N - 1` | "If the counter reaches the value of this register, the violating command will be acknowledged with a status error", with a counter that counts the command being issued |
| `K = N + 1` | "supports a maximum of 2^32 requests", the register being 32 bits wide with reset value 0xffffffff |

2.5.3 Treatment. Three hypotheses (REQ-13). Default S-09: `K = N`. `N = 0` gives `K <= 0` under
two readings (no Generate succeeds) and `K = 1` under the third.

2.5.4 Assumptions that no sentence states, and their treatment.

| # | Assumption | Status |
|---|---|---|
| a | `K` is the same after an Instantiate and after a Reseed | not assumed: one set of hypotheses for each (a design with `N` after Instantiate and `N - 1` after Reseed is specification-clean) |
| b | Each of the two values is constant over the trace | assumed, class R: the limit is described as one comparison of one register with one counter; a limit that varies between two seed periods of the same kind contradicts "This register will be compared to a counter" |
| c | A rejected Generate is not counted | not assumed with `ERR_TAINT = 1`: a rejection suspends all status checks until an Uninstantiate (A-09, A-20). Assumed with `ERR_TAINT = 0` |
| d | The counter counts commands | assumed, class R: see 2.5.5 |

2.5.5 The "bits requested" sentence. Read literally, the ToO working-state sentence describes a
counter in units of bits, which would make the limit depend on `glen`. This fourth reading is
excluded: RG `RESEED_INTERVAL` states that the register is compared with a counter that "counts
the number of generate commands", RG `RESEED_COUNTER` reports "completed Generate requests", and
status 4 speaks of "the number of generate requests". The ToO sentence stands alone against
three RG sentences; the contradiction inside the documentation is recorded here.

2.5.6 NIST SP 800-90A. Revision 1 cited the standard as support for `K = N`. The working-state
sentence defers the definition of the stored value, not of `RESEED_INTERVAL`; `K = N` has
OpenTitan support of its own; the citation is withdrawn. No requirement or default rests on it.

### A-06 earlgrey_1.0.0: Generate with `glen = 0`; meaning of status 2

2.6.1 Text. ToO-E "Command Header": *"This field allows values between 1 and 4095."* ToO-E
"Command Description": *"The <tt>glen</tt> field needs to be a minimum value of one."* RG-E status
0x2: *"Request completed with an invalid counter DRBG generation command error. This error
indicates that CSRNG entropy was generated for a command that is not a Generate command. In this
case the entropy should not be considered as valid."* The master sentences on `glen = 0`
(REQ-12) are absent.

2.6.2 Treatment of `glen = 0`. No sentence states what CSRNG does. The command is undefined:
its status, the number of words and the tags are not judged; afterwards the generate count and
the output stream of the instance are treated as unknown; the instance stays instantiated or not
as it was. Default S-11: the master behaviour (status 2, no word), chosen because the status
name fits; it has no other support.

2.6.3 Treatment of status 2. In earlgrey the status reports that entropy was generated for a
command other than Generate. Whether this occurred inside CSRNG is not observable. The
specification layer admits status 2 for every command other than Generate and admits
`genbits_valid` during such a command; default S-10: neither occurs. After such an
acknowledgement the state is unknown until an Uninstantiate acknowledged with 0 or 3. Status 2
for a Generate with `glen > 0` contradicts the description and is a violation (REQ-14).

### A-07 Instantiate of an instantiated instance

2.7.1 Text: RG `RECOV_ALERT_STS.CMD_STAGE_INVALID_CMD_SEQ_ALERT` (REQ-09, REQ-10); RG status 0x3
lists two other cases with "This happens when" and "This can also happen when"; RG status 0x1:
*"This error indicates that the issued application command doesn't represent a valid
operation."*

2.7.2 Readings. (a) Status 3, command ignored. (b) Status 1: an Instantiate of an instantiated
instance is not a valid operation. (c) Status 0. Reading (c) is contradicted: the alert text
calls the command "invalid" and "ignored", and ToO "Command Response" gives status 0 to a
successful command only. (b) is not contradicted; (a) rests on the identity of the alert name
and the status name.

2.7.3 Treatment: a status other than 0 is forced (REQ-10); statuses 1 and 3 are admitted; default
3 (S-19). Parameter `INST_SEQ_ONLY = 1` admits status 3 only.

### A-08 Reserved command on an instance that is not instantiated

2.8.1 Text: status 0x1 (REQ-08) and the sequence rule *"any command other than instantiate is sent
for a state that wasn't instantiated yet"*.

2.8.2 Treatment: both codes describe the command; statuses 1 and 3 are admitted; default S-17:
status 1.

### A-09 State of an instance after an error

2.9.1 Text. Three alert descriptions: *"The invalid command is ignored and CSRNG continues to
operate."* (twice) and *"The invalid generate command is ignored and CSRNG continues to operate."*
ToO "Command Description", Uninstantiate: *"Uninstantiating an instance effectively resets it,
clearing any errors that it may have encountered due to bad command syntax or entropy source
failures."*

2.9.2 Readings. (a) A rejected command changes nothing; the next command is judged against the
unchanged state. (b) An instance can hold an error condition until it is uninstantiated, and the
status of later commands is then not determined.

2.9.3 Assessment. (a) is stated three times. (b) is supported by the Uninstantiate sentence and
contradicted by none: "ignored" describes the rejected command, not the commands after it.
Neither reading is excluded; the choice between them is class I (revision 1 classed (a) as R).

2.9.4 Treatment. Default `ERR_TAINT = 1`: after an acknowledgement with a status other than 0 no
status is judged until an Uninstantiate acknowledged with 0 or 3. Status 3 for an Uninstantiate
does not start the suspension: the command that clears errors has just run. Reading (a) is the
silent default S-18 and is enforced with `ERR_TAINT = 0`. The requirements that do not depend on
the instance state stay in force during the suspension (acknowledgement count and width, word
count against the observed status, REQ-06, REQ-23, REQ-24, REQ-25).

### A-10 Several error causes at once

2.10.1 The documentation gives no priority among error causes (for example a Generate with
`glen = 0` for an instance that is not instantiated). Every code whose cause applies is admitted.
Default S-19: INVALID_CMD_SEQ, then INVALID_GEN_CMD, then RESEED_CNT_EXCEEDED.

### A-11 Uninstantiate of an instance that is not instantiated

2.11.1 Text: status 0x3 *"This can also happen when an Uninstantiate command is sent without
instantiating first."*; alert text *"any command other than instantiate"*; ToO *"Uninstantiating an
instance effectively resets it"*.

2.11.2 Treatment: "can" admits both outcomes; statuses 0 and 3 are admitted; default S-08:
status 3 (the alert text is unconditional). The state is the same after either.

### A-12 Number of seeds per command; `es_req` after `es_ack`

2.12.1 Text. ToO: *"If needed, a request to the entropy source hardware interface will be made."*
ToO-M: *"keeps it asserted until ENTROPY_SRC returns a 384-bit seed on `es_bits` with a single
cycle pulse on `es_ack`"*. Waveform: `es_req` is low in the cycle after each `es_ack`.

2.12.2 Treatment. "A request" and "a 384-bit seed" describe one seed; no sentence forbids
`es_req` in the cycle after `es_ack` or a second request. At least one seed is forced (REQ-25).
Default S-15: `es_req = 0` after the first seed of a command. A command with other than one seed
leaves the compliance flag and the output stream undetermined.

### A-13 `flag0` other than false

2.13.1 Text. ToO: *"Setting this field to kMultiBitBool4True will enable flag0 to be enabled."* RG
`RECOV_ALERT_STS.ACMD_FLAG0_FIELD_ALERT`: *"This bit is set when the FLAG0 field in the Application
Command is set to a value other than kMultiBitBool4True or kMultiBitBool4False."*

2.13.2 Two unknowns. (1) For an encoding that is neither true nor false the text states an alert
and no status and no seed selection. (2) Which 4-bit value is "true" is stated by no permitted
file (A-16). From the header alone the documentation therefore determines the behaviour of an
Instantiate or Reseed only for `flag0 = 0x9`.

2.13.3 Treatment. Specification layer: Instantiate and Reseed with `flag0 != 0x9` are undefined
commands: status not judged; `es_req` admitted and not required; compliance flag undetermined
(unless forced); the instance state follows the observed status. Silent layer, with
`MUBI_TRUE`: `flag0 = MUBI_TRUE` is read as true (no entropy request, flag 0, normal status;
S-20, S-14); any other value is read as false and the command is otherwise normal (S-12). For
other commands `flag0` is ignored (REQ-02) and the command is defined.

### A-14 `clen` 13 to 15

2.14.1 Text. *"A value of <tt>4'hc</tt> will transfer the header plus an additional twelve 32-bit
words of data."*; seed table rows *"1-12"*; Reseed: *"a maximum of twelve 32 bit words"*; against
*"in general, the additional data can be any length as specified by the command length field"*.

2.14.2 Treatment. The number of words is `clen` (E3). The use of more than twelve words is not
defined: status not judged, output stream undetermined. Default S-13: handled as a defined
command.

2.14.3 Common rule for undefined commands (A-06, A-13, A-14). Acknowledged with status 0, the
command has the effect of its `acmd` on the tracked state, except that a command other than
Instantiate sent to an instance that is not instantiated leaves it not instantiated (only an
Instantiate sets the Status bit). Acknowledged with another status it has no effect. The requirements that do not depend on the
undefined part stay in force: one acknowledgement (REQ-04, REQ-05), the word count of a Generate
acknowledged with SUCCESS and the absence of words for one acknowledged with an error (REQ-16,
REQ-17, REQ-19; not for `glen = 0` in earlgrey), `es_req` only for Instantiate and Reseed
(REQ-23).

### A-15 earlgrey_1.0.0: entropy source interface

2.15.1 ToO-E contains the waveform and no sentence. The hold of `es_req` (REQ-24) is S-16 in
earlgrey; the meaning of `es_fips` is A-04.

### A-16 Encodings of `kMultiBitBool4True` and `kMultiBitBool4False`

2.16.1 False. HJ, register `CTRL`, each field: `mubi: true` and `resval: false`. RG `CTRL`: reset
value 0x9 for each 4-bit field (*"Reset default: `0x99999`"* in RG-M, *"Reset default: `0x9999`"* in
RG-E). A multi-bit boolean field whose reset value is "false" and whose reset pattern is 0x9
gives `kMultiBitBool4False = 0x9`. The derivation uses permitted files only.

2.16.2 True. No permitted file gives the value. 0x6 is the OpenTitan-wide definition known to the
author from outside the reading list (`INDEPENDENCE_LOG.md` 3.3). It is the default of the
parameter `MUBI_TRUE`.

2.16.3 Dependency. No specification verdict depends on `MUBI_TRUE`: the specification layer
tests `flag0` against 0x9 only (A-13). `MUBI_TRUE` enters the silent ids S-12, S-14, S-20, S-21,
S-22 and, through them, `STRICT`. A finding on one of these ids for a command with
`flag0 != 0x9` is conditional on the value 0x6. Probe: `SELFCHECK.md` section 4, I10.

### A-17 Extra genbits word offered and not taken

2.17.1 `gb_valid = 1` after `glen` transfers, or outside a Generate, without `gb_ready`,
transfers nothing. Revision 1 reported it (REQ-17, REQ-18, REQ-19) on the reading that a word
offered is a word returned. That reading is the "offer" reading which A-03 declines to enforce;
the text defines the transfer only. Revision 2 judges transfers in the specification layer and
reports the level without transfer as S-23.

### A-18 `es_req` outside a seeded command

2.18.1 The text states when a seed is used and, in master, for which commands `es_req` is
asserted. Neither version states that `es_req` is low otherwise.

2.18.2 Treatment by case.

| Case | Contradicting sentence | Layer |
|---|---|---|
| Request begun during an Update | *"only the additional data provided will be used in the update function (i.e. no physical entropy is gathered), and"* | specification (REQ-23, class R) |
| Request during an Instantiate or Reseed with `flag0` true | *"Seed of zero is used (no entropy source seed used)."*; the encoding of "true" is not documented | silent (S-20) |
| `es_req` while no command is open, or during a Generate, an Uninstantiate, a reserved command | none | silent (S-22) |
| Request of a seeded command still held after the acknowledgement of that command | none; master requires the hold (REQ-24) | clean on both layers |

2.18.3 REQ-23 is judged on the beginning of a request and not on the level, so that a request
held over from an earlier seeded command (REQ-24) is never reported during a later Update.

### A-19 `csrng_rsp_fips` in the Generate waveform

2.19.1 The waveform has a row named `csrng_rsp_fips` that follows `genbits_valid`. No such signal
appears in the text or in IF. It is read as `genbits_fips` of a compliant instance.

### A-20 Failed Generates and the reseed counter

2.20.1 RG `RESEED_INTERVAL` counts "generate commands"; RG `RESEED_COUNTER` counts requests "that
have been completed"; ToO "Command Response" calls a rejected command "completed ...
unsuccessfully". A rejected Generate is "ignored" (three alert texts, RG-M status 2). Both
"counted" and "not counted" have a sentence.

2.20.2 Treatment. With the default `ERR_TAINT = 1` neither is assumed: after a rejected Generate
no status is judged until an Uninstantiate, which zeroes the counter. With `ERR_TAINT = 0` the
rejected Generate is not counted (reading (a) of A-09). In earlgrey a Generate with `glen = 0`
is undefined and makes the count unknown (A-06).

### A-21 Order of the generated words

2.21.1 Text: the quotations of REQ-21. The documentation gives the block order for the software
register and relative to a byte string defined by reference to the standard.

2.21.2 Treatment: silent layer only (S-21 in transfer cycles, S-06 in waiting cycles). The
clauses of the standard that would have to be checked before the order can be enforced are
listed in `INDEPENDENCE_LOG.md` 3.1.

### A-22 Width of the acknowledgement

2.22.1 Text: *"a single cycle pulse on the `csrng_rsp_ack` signal"*.

2.22.2 Readings. (a) One acknowledgement per command, each one cycle wide, and therefore never
two adjacent high cycles. (b) Two commands may be acknowledged in adjacent cycles (the second
with zero latency in its header cycle), giving two adjacent high cycles. Under (b) the signal
carries a pulse of two cycles, which the sentence excludes for the signal itself.

2.22.3 Treatment: (a), class F; `rsp_ack = 1` in two consecutive cycles is REQ-05. This removes
the case in which the second cycle of a wide acknowledgement was read as a zero-latency
acknowledgement of the next command.


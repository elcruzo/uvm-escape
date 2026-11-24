# OpenTitan CSRNG: ambiguities and their treatment (revision 1)

## 1. Method

1.1 A reading is admissible unless a sentence, table or figure of the same version contradicts
it. Where two admissible readings differ in an observable way the specification layer admits
both (as a set, as parallel hypotheses, or by not judging the affected cycles) and the default
reading is checked on the silent layer (`silent_defaults.md`). Where every alternative is
contradicted by a quoted sentence the reading is class R and is enforced; the contradiction is
stated here.

1.2 Abbreviations as in `requirements.md` 1.1. Quotations are verbatim with link markup removed.

1.3 Summary.

| A | Subject | Class of the adopted treatment | Specification layer | Silent id | Parameter |
|---|---|---|---|---|---|
| 01 | `req_ready` while a command is in progress | I | not judged | S-01 | |
| 02 | Earliest cycle of the acknowledgement and of the first response activity | I | from the header cycle on | S-02, S-03, S-04 | |
| 03 | `genbits_valid`, data and flag while `genbits_ready` is low | I | transfer cycle only | S-05, S-06, S-07 | |
| 04 | Compliance flag after Reseed, Update, and in earlgrey after a seed | I | learned from the first word, then constant | S-14 | |
| 05 | Number of Generates admitted by `RESEED_INTERVAL` | I | three hypotheses | S-09 | |
| 06 | earlgrey: Generate with `glen = 0`; meaning of status 2 | I | not judged | S-10, S-11 | version |
| 07 | Instantiate of an instantiated instance | R | status 3 | | |
| 08 | Reserved command on an instance that is not instantiated | I | status 1 or 3 | S-17 | |
| 09 | State of an instance after an error | R | unchanged | S-18 | `ERR_TAINT` |
| 10 | Several error causes at once | I | any applicable code | S-19 | |
| 11 | Uninstantiate of an instance that is not instantiated | I | status 0 or 3 | S-08 | |
| 12 | Number of seeds per command; `es_req` after `es_ack` | I | one or more | S-15 | |
| 13 | `flag0` encodings other than true and false | I | command undefined | S-12 | |
| 14 | `clen` 13 to 15 | I | command undefined | S-13 | |
| 15 | earlgrey: `es_req` before `es_ack`; meaning of `es_fips` | I | not judged | S-16, S-14 | version |
| 16 | Encodings of `kMultiBitBool4True` / `False` | R | 0x6 / 0x9 | | `MUBI_TRUE`, `MUBI_FALSE` |
| 17 | Extra genbits word offered and not taken | R | violation | | |
| 18 | `es_req` outside a seeded command | R | violation | | |
| 19 | Signal name `csrng_rsp_fips` in the Generate waveform | R | read as `genbits_fips` | | |
| 20 | Failed Generates and the reseed counter | R | not counted | | |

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

2.2.3 Treatment. The specification layer admits every cycle `t >= h`. Before `h` the events are
violations (REQ-04, REQ-18, REQ-23), because a response to a command that has not been received
contradicts both readings. Defaults: S-02 (acknowledgement after `w`), S-03 (`genbits_valid`
after `w`), S-04 (acknowledgement after the cycle of the last genbits transfer; "after" in the
`CMD_ACK` sentence admits the same cycle only under a loose reading).

2.2.4 An acknowledgement in `h <= a < w` closes the command; the remaining words are still
counted as its additional data (E3), and the next header is the word after them.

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

2.3.3 Treatment. Specification layer: tag (REQ-21) and flag (REQ-22) in transfer cycles; the
number of transfers (REQ-16, REQ-17). Silent layer: S-05 (`genbits_valid` falls without a
transfer), S-06 (tag in a waiting cycle differs from the word, or changes), S-07 (flag likewise).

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
first transferred word fixes `C`; later words must agree with it until the next successful
Instantiate, Reseed or Update. Default S-14: "replace" for Instantiate and Reseed with the
`es_fips` of the seed in both versions; unchanged by Update.

2.4.6 The flag is taken to be constant between two successful seeding commands (class R). The
alternative, a flag that changes between two words without a seeding command, is contradicted by
the working-state description: the flag is a stored value that is "set when ... used to seed".

### A-05 Number of Generates admitted by `RESEED_INTERVAL`

2.5.1 Text: the four `RESEED_INTERVAL` sentences and status 4 quoted under REQ-13. ToO "Working
State Values": *"Value required and defined by NIST's SP 800-90A to be held in the state instance.
It keeps track of the number of pseudorandom bits requested since the last instantiation or
reseeding."*

2.5.2 Readings, `N = RESEED_INTERVAL`, `K` = number of Generates that succeed after a seed.

| Reading | Support |
|---|---|
| `K = N` | "the number of generate requests that can be made ... before a reseed request needs to be made"; "exceeded the maximum number allowed"; SP 800-90A (reseed required when `reseed_counter > reseed_interval`, counter starting at 1) |
| `K = N - 1` | "If the counter reaches the value of this register, the violating command will be acknowledged with a status error", with a counter that counts the command being issued |
| `K = N + 1` | "supports a maximum of 2^32 requests", the register being 32 bits wide with reset value 0xffffffff |

2.5.3 Treatment. Three hypotheses, consistent over the trace (REQ-13). Default S-09: `K = N`.
`N = 0` gives `K <= 0` under two readings (no Generate succeeds) and `K = 1` under the third.

2.5.4 NIST SP 800-90A is used here on the strength of the working-state sentence quoted in 2.5.1
(`INDEPENDENCE_LOG.md` 3.1). It supports one of three readings and decides nothing.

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
lists two other cases with "This happens when" and "This can also happen when".

2.7.2 Readings. (a) Status 3, command ignored. (b) Status 0: the status table does not list the
case. Reading (b) is contradicted: the alert text calls the command "invalid" and "ignored", and
ToO "Command Response" gives status 0 to a successful command only. No other error code
describes the case.

2.7.3 Treatment: class R, status 3 (REQ-10).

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

2.9.3 Assessment. (b) rests on one subordinate clause with "may". No sentence states an effect of
a held error on a later command; the working-state table has no error field; `RESEED_INTERVAL`
names a Reseed, not an Uninstantiate, as the remedy for status 4; master states the one case in
which an error changes the instance explicitly (status 5: *"The instance has been uninstantiated
as a result"*). (a) is stated three times.

2.9.4 Treatment: class R, reading (a), in the specification layer. Parameter `ERR_TAINT = 1`
adopts (b): after an acknowledgement with a status other than 0 for an instantiated instance no
status is judged until an Uninstantiate acknowledged with 0 or 3; reading (a) is then the silent
default S-18. A finding that follows an earlier error acknowledgement in the same instantiation
can be re-run with `ERR_TAINT = 1` to see whether it depends on this reading.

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

### A-13 `flag0` encodings other than true and false

2.13.1 Text. ToO: *"Setting this field to kMultiBitBool4True will enable flag0 to be enabled."* RG
`RECOV_ALERT_STS.ACMD_FLAG0_FIELD_ALERT`: *"This bit is set when the FLAG0 field in the Application
Command is set to a value other than kMultiBitBool4True or kMultiBitBool4False."*

2.13.2 Treatment. The text states an alert and no status and no seed selection. Instantiate and
Reseed with such a `flag0` are undefined commands: status not judged; `es_req` admitted and not
required; compliance flag and output stream undetermined; the instance state follows the
observed status. Default S-12: the value is read as false and the command is otherwise normal.
For other commands `flag0` is ignored (REQ-02) and the command is defined.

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

2.16.1 The CSRNG documentation names the two constants and does not give their values. RG `CTRL`
gives the reset value 0x9 for `ENABLE`, a field that enables the module when set to
`kMultiBitBool4True`; a module that is not enabled after reset has 0x9 = false. The value 0x6 for
true is the OpenTitan-wide definition of the four-bit multi-bit boolean; it is not stated in any
file of the reading list (`INDEPENDENCE_LOG.md` 3.3). Both are parameters.

### A-17 Extra genbits word offered and not taken

2.17.1 `gb_valid = 1` after `glen` transfers, without `gb_ready`, transfers nothing. It is
reported (REQ-17): `genbits_valid` qualifies valid data (REQ-20, first quotation), and whether
the word is taken depends on the requester alone. A reading under which a word that is offered
does not count as returned would make the number of returned words depend on the environment.

### A-18 `es_req` outside a seeded command

2.18.1 The text states when a seed is used and, in master, for which commands `es_req` is
asserted. It does not state "and for no other". The implicature is enforced (REQ-23, class R):
*"If needed, a request to the entropy source hardware interface will be made."*; *"no entropy source seed used"*; *"no physical entropy
is gathered"*; PG describes operation in fully deterministic mode with ENTROPY_SRC disabled, in
which a request could not be served.

### A-19 `csrng_rsp_fips` in the Generate waveform

2.19.1 The waveform has a row named `csrng_rsp_fips` that follows `genbits_valid`. No such signal
appears in the text or in IF. It is read as `genbits_fips` of a compliant instance.

### A-20 Failed Generates and the reseed counter

2.20.1 RG `RESEED_INTERVAL` counts "generate commands"; RG `RESEED_COUNTER` counts requests "that
have been completed". A rejected Generate is "ignored" (three alert texts, RG-M status 2) and is
not counted (class R). In earlgrey a Generate with `glen = 0` is undefined and makes the count
unknown (A-06).

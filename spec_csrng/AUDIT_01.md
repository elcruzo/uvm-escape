# AUDIT_01: independent examination of the CSRNG specification oracle

Date: 2026-11-24. Object: `spec_csrng/` revision 1 and `tools/csrng_trace.py`.

## 1. Scope and method

1.1 Files read. Both pinned versions of `README.md`, `doc/theory_of_operation.md` (ToO),
`doc/programmers_guide.md` (PG), `doc/registers.md` (RG), `doc/interfaces.md` (IF),
`doc/checklist.md`, `data/csrng.hjson` (HJ): master in full; earlgrey_1.0.0 as a complete diff
against master plus its own PG and the RG sections of the slice. `harness/csrng/INTERFACE.md`,
every file of `spec_csrng/`, `tools/csrng_trace.py` (structure). `spec_pattgen/AUDIT_01.md`
headings only. No file under any `rtl/`, `dv/`, agent, checker, harness-replay, `docs/`,
`third_party/` or `build/csrng_probe/` directory was opened. No RTL simulation was run; Icarus
Verilog ran the oracle SV only (through `test_oracle_equiv.py`). NIST SP 800-90A was not opened
and nothing in this audit relies on recalled text of it.

1.2 Order. The documentation was read before the deliverable and an own list of requirements
was written for the slice (1.3). The deliverable was then compared against it.

1.3 Own reading of the documentation (M = master, E = earlgrey_1.0.0; "both" = identical text).

| Topic | What the text states |
|---|---|
| Command transfer | Both: a word is received when `csrng_req_valid` and `csrng_req_ready` are high in one cycle; CSRNG may stall. 32-bit header `acmd[3:0]`, `clen[7:4]`, `flag0[11:8]`, `glen[23:12]`, optional `clen` words. Between the request handshake and the response no further command is accepted. No sentence fixes the level of `csrng_req_ready`. |
| Acknowledgement | Both: one "single cycle pulse" on `csrng_rsp_ack` once a command has completed, successfully or not; `csrng_rsp_sts` valid "in the same cycle". No "ready" for the response. No latency anywhere. |
| Status values | Both: 0 SUCCESS, 1 INVALID_ACMD, 3 INVALID_CMD_SEQ, 4 RESEED_CNT_EXCEEDED ("only for Generate"), others reserved. Status 2: M = Generate with `glen` 0; E = "entropy was generated for a command that is not a Generate command". M only: 5 GEN_ABORTED. |
| Command order | Both: a command other than Instantiate without a prior Instantiate is out of sequence; an Uninstantiate without instantiation "can also" be; the alert text adds an Instantiate of an instantiated state and says the invalid command "is ignored". Uninstantiate clears "any errors that it may have encountered due to bad command syntax or entropy source failures". |
| Generate | Both: `glen` 128-bit words are returned; minimum 1; the requester "has to first consume all entropy generated from the current command"; RG `CMD_ACK` (software register): the acknowledgement "goes high after all of the requested entropy is consumed". M only: `glen` 0 is rejected with INVALID_GEN_CMD, "no entropy is generated"; halting and abort sentences (acknowledgement after the final block is read out; fewer words with GEN_ABORTED). |
| Genbits handshake | Both: data valid only under `genbits_valid`; transmitted when valid and ready coincide; "operates like a FIFO", back pressure possible. Neither version states that valid, data or flag are held while ready is low; one waveform draws it. |
| FIPS flag | Both: a one-bit flag accompanies the bits; the Compliance state bit is "set when FIPS/CC compliant entropy was used to seed this instance"; `flag0` at instantiation renders the instance non-compliant "until it is re-instantiated"; `FIPS_FORCE` with `CTRL.FIPS_FORCE_ENABLE` forces it to true "upon the next Instantiate or Reseed". M only: `es_fips` "indicates whether the seed is FIPS/CC compliant". No sentence on constancy; no sentence on Update. |
| Entropy requests | Both: "If needed, a request ... will be made"; seed table by `flag0` and `clen`; Update gathers no physical entropy. M only: for Instantiate and Reseed with `flag0` not set `es_req` is asserted and kept "until" `es_ack`. E: waveform only. Neither states that `es_req` is never asserted otherwise. |
| Reseed interval | Both: `RESEED_INTERVAL` is "the number of generate requests that can be made ... before a reseed"; compared with a counter of "generate commands between reseed or instantiate commands"; "If the counter reaches the value ... the violating command" gets an error; status 4 when the number "exceeded the maximum". `RESEED_COUNTER`: "completed" Generate requests. ToO working-state table: the counter tracks "the number of pseudorandom bits requested". |
| Encodings | `kMultiBitBool4True/False` are named and never given a value. RG shows reset `0x9` for the `CTRL` fields and HJ gives `mubi: true, resval: false`: false = 0x9 follows from the permitted files. True does not. |

1.4 Classification used in Section 2. **F** forced; **R** reasonable reading; **I**
interpretation not forced; **U** unsupported. Under the governing principle only F, and R whose
alternative is contradicted by a sentence, may raise `spec_viol` unparameterised.

## 2. Requirement-by-requirement table

Quotations: `check_quotes.py` finds all 143 in the files; the 14 single-version quotations are
cited with the correct version. The cited sections were checked by reading for every REQ; no
wrong location was found. The checker does not verify the section, the version suffix, or HJ.

| REQ | Quotation at cited place | Restatement | Audit class | Remark |
|---|---|---|---|---|
| 01 | yes | follows | F | definition |
| 02 | yes | follows | F | definition |
| 03 | yes | follows | F | unreachable under E2, as stated |
| 04 | yes | follows | F | |
| 05 | yes | follows | F | see 4.8(b) for a masked case |
| 06 | yes (waveforms) | default only | I, silent | under-enforces: 4.8(a) |
| 07 | yes | follows, given REQ-15 | F given state | depends on 4.4 |
| 08 | yes | follows | F (non-zero), R (exactly 1 when instantiated) | |
| 09 | yes | follows | F | |
| 10 | yes | adds "exactly status 3" | R | non-zero status follows from "invalid ... ignored"; the code 3 rests on the identity of the alert name and the status name. Status 1 ("doesn't represent a valid operation") is not contradicted by a sentence. Acceptable if reported as class R; not parameterised |
| 11 | yes | follows | F / I (admitted as a set) | correct |
| 12 | yes, M only | follows | F (M); undefined (E) | correct |
| 13 | yes | adds: `K` identical for the whole trace; rejected Generates not counted | F (existence), I as hypotheses, R (two additions) | 4.5 |
| 14 | yes | follows; E widening | F; E widening is an admitted reading | masking: 4.9 |
| 15 | yes | "rejected command changes nothing" | F (transitions); **I** (no effect of an error) | the alternative is supported, not contradicted, by a quoted sentence: 4.4 |
| 16 | yes | follows | F within the scenario | M documents legal exceptions (abort, restored state with zero remaining blocks); both excluded by INTERFACE.md section 2; the REQ text should say so |
| 17 | yes | adds "offered = returned" | F (extra transfer); **I** (valid without ready) | labelled F in `requirements.md`, R in A-17: 4.3 |
| 18 | yes | adds the converse "only" | R (transfer); **I** (valid without ready) | 4.3 |
| 19 | yes | follows | F (M, `glen` 0); R (other causes) | same caveat as 17 for valid without ready |
| 20 | yes | definition; silence stated | F / I, silent | silence is real in both versions: 4.7 |
| 21 | yes | adds the block order of the standard and its transfer to the hardware bus | R, claimed F | 5.2 |
| 22 | yes | clauses 1, 2 follow; 3 combines two M sentences; 5 adds constancy | F (1, 2); R (3, 5); 4, 6 correctly undetermined | 4.6; clause 2 depends on `MUBI_TRUE`: 5.1 |
| 23 | yes | adds the converse "and for no other command, and never while idle" | R (Update: "no physical entropy is gathered"; `flag0` true: "no entropy source seed used"); **I** (idle, Generate, Uninstantiate, reserved) | A-18 itself records that the text "does not state 'and for no other'": 4.1, 4.2 |
| 24 | yes, M only | follows | F (M); silent (E) | conflicts with REQ-23 in one case: 4.2 |
| 25 | yes | adds "obtained inside the window of this command" | R, claimed F | M: supported by the `es_req` sentence. E: rests on the walk-through and the seed table only |
| 26 | yes | not judged | F | |

No requirement is wholly unsupported. Clauses of REQ-15, REQ-17, REQ-18 and REQ-23 are
interpretations that reach `spec_viol` with the default parameters.

## 3. Missing requirements

3.1 `doc/checklist.md` (identical in both versions) contains stage checklists and links only.
It has no behavioural content. Nothing was missed by not opening it.

3.2 `data/csrng.hjson`, read in full outside the register list: descriptive paragraphs, feature
list, parameters, inter-module signals, countermeasures. One item bears on the slice: `mubi:
true` with `resval: false` for the `CTRL` fields, which together with the RG reset value `0x9`
derives `kMultiBitBool4False = 0x9` from the permitted files. A-16 cites RG only. Nothing
else was missed.

3.3 `doc/registers.md`, the parts that were keyword-searched.

| Statement | Version | Disposition |
|---|---|---|
| `INT_STATE_HALT`: "If this is the final block, the command is acknowledged after resuming, once the block has been read out." PG: "the command is only acknowledged after the instance has been resumed and the application has read out the final block." | M | second and third statement of the ordering of REQ-16; not cited; no change of the oracle |
| PG: "If the Generate flag is set but the remaining Generate block count is 0, the instance acknowledges the Generate command upon resuming without producing further blocks." ToO "Aborting": "unread blocks are discarded". | M | documented cases with fewer than `glen` words; excluded by the scenario; not named as exceptions to REQ-16 and REQ-17 |
| `GENBITS`: "a `clen` value of 4 requires this register to be read 16 times" | both | a defect of the text (`glen` is meant); software port; not recorded |
| `INT_STATE_STS.GENBITS_VLD`, `ERR_CODE.*`, `MAIN_SM_STATE`, `INT_STATE_*`, `GEN_ABORT*` | M / both | outside the slice; covered by the exclusion list |

3.4 Statements with behavioural content for the slice that have no REQ and no exclusion.

1. ToO "Working State Values", Reseed Counter: "It keeps track of the number of pseudorandom
   bits requested since the last instantiation or reseeding." The sentence is quoted in A-05
   only as the hook for the standard. Its plain content, a counter in units of bits and not of
   commands, is a fourth reading of the reseed limit and is not discussed. It is contradicted
   by RG ("counts the number of generate commands"), so its exclusion is defensible; the
   contradiction must be recorded.
2. ToO: "Once all of the prerequisites have been collected, a CTR_DRBG command can be launched",
   with the seed table. A command acknowledged with SUCCESS whose seed or additional data has
   not yet been received contradicts every reading. No REQ states it; REQ-06 moves the whole
   case to the silent layer (4.8(a)).
3. IF-E `cs_aes_halt`: "it acknowledges and until the request has dropped neither runs its AES
   nor drops the acknowledge." Excluded in `requirements.md` section 11; INTERFACE.md does not
   state that the input is idle. No effect, because no latency is bounded.

No other omission was found.

## 4. Silence converted into violations, and author choices

Trace names H and P refer to `build/audit_csrng_oracle/x7_hand.py` (Section 7).

4.1 **`es_req` outside a seeded command (REQ-23).** The documentation states when a seed is
used and, in master, for which commands `es_req` is asserted. Neither version states that
`es_req` is low otherwise. An entropy request while idle, or during a Generate, an
Uninstantiate or a reserved command, raises `spec_viol` (P1: REQ-23 at line 1, both versions).
This is silence converted into a violation. Only two sub-cases have a contradicting sentence:
Update ("no physical entropy is gathered") and, more weakly, `flag0` true ("no entropy source
seed used"). Correction: keep those two in the specification layer as class R; move the rest
to the silent layer or behind a parameter.

4.2 **REQ-23 against REQ-24 (master).** `requirements.md` admits `es_req` for an Instantiate or
Reseed that is then rejected. If the rejection is acknowledged before `es_ack`, every
continuation is a violation: holding `es_req` gives REQ-23 (P2), dropping it gives REQ-24
(P2b). Admitted behaviour therefore leads to a certain `spec_viol`. In earlgrey the same trace
gives REQ-23 or S-16. Correction: let the REQ-23 window extend to the `es_ack` that ends a
request begun inside the command, or do not judge REQ-24 after the acknowledgement.

4.3 **`genbits_valid` without `genbits_ready` (REQ-17, REQ-18, REQ-19).** A-03 holds that only
the transfer cycle is defined. REQ-17, REQ-18 and REQ-19 nevertheless judge `gb_valid` alone:
an extra word offered and never taken (H7b: REQ-17) and `gb_valid` with no command open and no
ready (P10: REQ-18). The two positions are inconsistent. A transfer beyond `glen`, or outside a
Generate, contradicts every reading. A valid level without transfer does so only under the
"offer" reading that A-03 declined to enforce. Correction: judge transfers in the
specification layer; route valid-without-ready to the silent layer or a parameter; correct the
class of REQ-17.

4.4 **State after an error (REQ-15, `ERR_TAINT`).** The default treats a rejected command as
without effect. The alternative is not contradicted: ToO says an Uninstantiate clears "any
errors that it may have encountered due to bad command syntax". By the author's own rule (1.4
of `requirements.md`) this is class I, not R. With the default, an error status for a command
that follows an earlier error is REQ-07 (P3); with `ERR_TAINT = 1` it is S-18. Correction: the
specification layer must run with `ERR_TAINT = 1`, or every finding preceded by an error
acknowledgement in the same instantiation must be confirmed under it.

4.5 **Reseed interval (REQ-13).** For a counter in units of commands the three hypotheses
`K = N - 1`, `N`, `N + 1` are the admissible set: each has a sentence, none is excluded, and no
fourth value has support. They are neither too many nor too few. Three additions are not
forced. (a) `K` is taken to be the same after Instantiate and after Reseed and over the whole
trace (P9: a design with `N` after Instantiate and `N - 1` after Reseed gets `spec_viol`); no
sentence states it; class R. (b) A rejected Generate is not counted (A-20); in master a counted
`glen = 0` Generate gives `spec_viol` (P12); "ignored" supports the choice; class R. (c) The
"bits requested" sentence of 3.4 item 1 is unrecorded. Violations of this family are attributed
to REQ-07, not REQ-13, when the first Generate that an eliminated hypothesis would admit is
rejected; the attribution is misleading.

4.6 **Compliance flag.** No sentence forces constancy. Within one Generate and across Generates
without an intervening Instantiate, Reseed or Update, constancy follows only from the flag
being a stored state bit; class R; a change is reported as REQ-22 (P5). After Reseed and Update
the oracle correctly releases the flag and re-learns it from the first word (P4: 1, Reseed with
`es_fips` 0, word with 0 accepted; a later word with 1 reported). The text does not force
constancy after a Reseed and the oracle does not assume it. Clause 3 (flag equals `es_fips`,
master) combines two sentences and is R, not F. Clause 2 depends on the outside constant (5.1).

4.7 **Transfer cycle only.** Neither version states a hold requirement for `genbits_valid`,
the data or the flag while `genbits_ready` is low. The texts are identical; "like a FIFO" and
one waveform are the only support. The silence is real and nothing stated is being missed. The
substance of the FIFO statement, that no word is lost, is covered by REQ-16 and REQ-21 at the
transfers (tags above index 6 excepted). The only hold sentence in the documentation concerns
`es_req` (master) and is enforced as REQ-24.

4.8 **`req_ready` while busy; zero latency.** Leaving both unjudged is correct: the Generate
waveform draws `csrng_req_ready` high throughout and no latency is stated. Two illegal
behaviours are hidden as a result. (a) SUCCESS acknowledged before the additional data of the
command has been received (P7: Instantiate, `flag0` true, `clen` 12, acknowledged in the header
cycle: S-02 only). (b) An acknowledgement two cycles wide whose second cycle coincides with the
next header is read as a zero-latency acknowledgement of the new command (P8: S-02 only;
REQ-05 follows only if the real acknowledgement is inside the trace).

4.9 **Status sets on a fresh instance.** Uninstantiate: {0, 3} follows "can also happen".
Reserved command: {1, 3} is justified. Both are correct. In earlgrey, status 2 is admitted for
every command other than Generate and makes the state unknown until an Uninstantiate (P11: a
wrong status and every status after it are silent only). This follows the earlgrey text and
errs on the permitted side; it masks. REQ-10 enforces exactly 3 (Section 2).

4.10 **`glen = 0`.** Verified. Master states the rejection four times; earlgrey has none of the
sentences and defines status 2 differently. Undefined in earlgrey is the correct treatment.

4.11 **Entropy interface.** Verified: two sentences in master, a waveform in earlgrey. REQ-24
master-only and S-16 are correct. REQ-25 is claimed F in both versions; in earlgrey no
sentence excludes a seed obtained before the command.

4.12 **Acknowledgement.** Both versions have the same text: "a single cycle pulse" per
completed command, status "in the same cycle". Exactly-one and the width are enforced
(H6a, H6b). The ordering against the last word rests in both versions on the ToO note and on
RG `SW_CMD_STS.CMD_ACK`, a software-register sentence; master adds the two halting sentences of
3.3. Admitting the acknowledgement in the cycle of the last transfer (S-04) is the cautious
choice.

4.13 **Cycle bounds.** The documentation bounds three things: the width of `csrng_rsp_ack`,
the coincidence of status and acknowledgement, and the width of `es_ack` (environment, E4).
All are covered. "All commands process immediately except for the generate command" gives no
number. Nothing that the text bounds has been left unbounded.

4.14 **Encoding constant and block order.** See 5.1 and 5.2.

## 5. Independence assessment (the constant, the standard, other)

5.1 **`kMultiBitBool4True = 0x6`.** A search of every permitted file of both versions finds no
definition of either encoding; `0x6` occurs only as a reserved command value. False = 0x9 is
derivable (3.2). True is outside knowledge, as the author states. Uses: `f_inv` (a `flag0`
that is neither true nor false makes the command undefined); `es_ok` (REQ-23); REQ-22 clause 2;
REQ-25 and the flag update use `MUBI_FALSE`. If the parameter is wrong, an Instantiate with
`flag0 = 0x6` that the design treats as not true produces `spec_viol` for legal behaviour (P6:
REQ-23 at the first `es_req`, REQ-22 at the first word; none with `MUBI_TRUE = 0xA`), and a
real "true" value is classified undefined, which silences status, seed and flag checks. The
specification layer therefore rests on a value not in the documentation. Correction: add the
OpenTitan document that defines the multi-bit boolean to the reading list and quote it, or
report every finding that involves `flag0 != 0x9` as conditional on A-16.

5.2 **NIST SP 800-90A, used from memory.**

| Use | Deferring sentence | What was imported | Layer | Assessment |
|---|---|---|---|---|
| Reseed counter (reseed when counter exceeds interval, counter starting at 1) | ToO working-state table: "Value required and defined by NIST's SP 800-90A to be held in the state instance." | support for `K = N` | none in the specification layer; default S-09 | The sentence defers the definition of the stored value, not of `RESEED_INTERVAL`, which is an OpenTitan register. `K = N` has OpenTitan support of its own. No requirement rests on the recalled text. The mention should be removed or verified. To verify: the CTR_DRBG instantiate, reseed and generate process specifications (initial value of the counter; the comparison with the interval). |
| Block order of the output | ToO "it is a CTR_DRBG ..."; RM "Utilizes the CTR_DRBG construction specified in NIST SP 800-90A"; PG cites Appendix A for the byte string | that the returned string is the concatenation of the output blocks in generation order, so that word `j` is block `Bj` | **specification layer, REQ-21, claimed F** | The OpenTitan text gives the block order only for the software register `GENBITS` and only relative to the byte string B1..Bn "as defined in Appendix A". The link from that string to "the j-th block the DRBG returns" is the recalled standard; the transfer to the hardware bus is an inference. REQ-21 rests on recalled text. It must be verified against the standard (the CTR_DRBG generate process, the step that builds the returned bits from successive output blocks, and the Appendix A conversion conventions) or moved to the silent layer. The clause numbers are to be taken from the document, not from this audit. |

5.3 **Other.**

1. S-08, S-17, S-19 (status priority) and S-11 (earlgrey default taken from master) have no
   documentary source. They are silent defaults and cannot raise `spec_viol`. No sign that
   they come from an implementation was found; the origin of the S-19 priority is unstated.
2. `tools/csrng_trace.py` was written by the oracle author although INTERFACE.md assigns it to
   the infrastructure builder and forbids the author to read it beyond the docstring. The file
   is a reader and writer; it contains no model. The deviation is recorded by the author.
3. The author read `docs/AUDIT_E06.md` sections 6 and 9 (statements about the PATTGEN RTL).
   Another IP; recorded; no CSRNG content found in the deliverable that could stem from it.
4. Signal names, the 3-bit status width and the tag come from the documentation and
   INTERFACE.md. No cycle count, state name or encoding of an implementation appears in the
   oracle.

## 6. Version differences

6.1 The two differences that change the oracle are verified (4.10, 4.11).

6.2 The nine listed as without effect (D-3 to D-11) are verified as present and as without
effect within the scenario. D-3 has the caveat of 3.3 (exceptions to REQ-16).

6.3 Differences not listed; none changes the oracle.

| Difference | master | earlgrey_1.0.0 |
|---|---|---|
| RM: number of instances; "debug mode" for software access to all instances | fixed at 3; absent | module parameter; present |
| RG `CTRL` layout | `WRITE_INT_STATE` added; `FIPS_FORCE_ENABLE` at 19:16 | `FIPS_FORCE_ENABLE` at 15:12; software fields gated by `otp_en_csrng_sw_app_read` |
| RG `ERR_CODE` fields; IF countermeasure list | 2 FIFO fields, `CTR_ERR` | 15 FIFO fields, `CMD_GEN_CNT_ERR`, three DRBG state-machine fields |
| RG `INT_STATE_NUM`, `INT_STATE_VAL` | 816 bits, read and write, shared pointer | 448 bits, read only |
| RG `RECOV_ALERT_STS.CMD_STAGE_INVALID_GEN_CMD_ALERT` | present | absent (belongs to D-1) |
| RG `MAIN_SM_STATE` reset value; HJ version and stages | 0x17; 3.0.0, D1/V1 | 0x4e; 2.0.0, D2S/V2S |
| IF `csrng_cmd` description | "a hardware instance, e.g., an EDN block" | "an EDN block" |

## 7. Implementation spot-checks and reproduction

7.1 SV spot-checks against `requirements.md` and the Python model: REQ-03 (line 312), REQ-05
and REQ-04 (380 to 383), REQ-13 hypotheses (143 to 157), REQ-16 (403 to 405), REQ-17 and
REQ-21 (344 to 351), REQ-23 and REQ-24 (317 to 322), STRICT mapping (521 to 538). Each agrees
with the text and with the Python model.

7.2 Hand-derived traces, `judge_trace`, both versions.

| Trace | Hand result | Oracle | Agreement |
|---|---|---|---|
| H1 Instantiate, Generate `glen` 1, Uninstantiate | clean | none / none | yes |
| H2 Generate `glen` 2 | clean | none / none | yes |
| H3 seeded Reseed, then Generate | clean | none / none | yes |
| H4 Update with 12 words, then Generate | clean | none / none | yes |
| H5a Generate before Instantiate, status 3 | clean | none / none | yes |
| H5b the same, served with SUCCESS | violation | REQ-19 (word), REQ-09 (ack) | yes |
| H6a acknowledgement two cycles wide; H6b second pulse | violation | REQ-05 | yes |
| H7a three words transferred for `glen` 2 | violation | REQ-17 | yes |
| H7b extra word offered, never taken | no specification violation (silent at most) | REQ-17 | **no** (4.3) |
| H8 one word for `glen` 2 | violation | REQ-16 at the acknowledgement | yes |

Ten of eleven agree. In every agreeing case the specification layer responds to the forced
violation and both layers stay silent on the clean traces. Probes P1 to P12 are reported in
Sections 4 and 5.

7.3 Reproduction.

| Command | Result |
|---|---|
| `python3 spec_csrng/csrng_spec_model.py` | `80/80 checks passed`, `SELFTEST OK` |
| `python3 spec_csrng/check_quotes.py` | `quotations 143, not found 0`; 14 single-version |
| `python3 spec_csrng/test_oracle_equiv.py --n 10 --seed 3` | 1933 traces, 0 SV/Python mismatches, 0 failed expectations in every class, `EQUIV OK`; REQ-02 to REQ-25 and S-01 to S-19 observed |

The figures of SELFCHECK.md sections 2 and 3 reproduce at the reduced count. The formal-sanity
run (section 5 of SELFCHECK.md) was not repeated.

## 8. Verdict

**Fit with listed corrections.** The layering, the version switch, the treatment of latency,
of the genbits handshake, of `glen = 0`, of the status sets and of the reseed hypotheses conform
to the governing principle. The quotations are present and correctly located. The following
must be corrected before a `spec_viol` of the affected requirement is reported as a finding.

| # | Correction | Affects |
|---|---|---|
| C1 | REQ-23: restrict the specification layer to Update and `flag0` true; idle, Generate, Uninstantiate, reserved to the silent layer or a parameter | 4.1 |
| C2 | Remove the REQ-23 / REQ-24 conflict for a seeded command acknowledged before `es_ack` | 4.2 |
| C3 | REQ-17, REQ-18, REQ-19: judge transfers in the specification layer; valid without ready to the silent layer or a parameter | 4.3 |
| C4 | REQ-15: `ERR_TAINT = 1` for the specification layer, or confirm under it every finding that follows an error | 4.4 |
| C5 | `MUBI_TRUE`: quote a permitted source, or mark every finding involving `flag0 != 0x9` as conditional | 5.1 |
| C6 | REQ-21: verify against the text of the standard or move to the silent layer; reclassify from F | 5.2 |
| C7 | Reclassify REQ-17 (R/I), REQ-21 (R), REQ-25 (R), REQ-22 clause 3 (R), REQ-15 no-effect clause (I); state the uniform-`K` and uncounted-rejection assumptions of REQ-13 as class R; record the "bits requested" sentence in A-05 | 2, 4.5, 4.6 |
| C8 | Add a requirement for SUCCESS before the command data is received; note the masked double acknowledgement | 4.8 |
| C9 | Name the master exceptions to REQ-16 and REQ-17 (abort, restored state) as scenario exclusions; cite HJ for false = 0x9 | 3.3, 3.2 |

Until C1 to C6 are applied, a `spec_viol` on REQ-07 (after an error), REQ-17, REQ-18, REQ-19
(valid without transfer), REQ-21, REQ-22 (with `flag0 = 0x6`), REQ-23 or REQ-24 (after a
rejected seeded command) is not by itself evidence of a specification violation.

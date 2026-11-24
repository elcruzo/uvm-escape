# OpenTitan CSRNG: silent defaults (revision 2)

## 1. Purpose

1.1 A silent default is a value the oracle adopts where the documentation is silent or admits
several readings. A deviation from a silent default sets `silent_viol` and the matching bit of
`silent_id` (`silent_id[i]` corresponds to S-(i+1)). It never sets `spec_viol` unless
`STRICT = 1`.

1.2 The default reading is: every response-side event of a command lies after its last word;
`req_ready` is low while a command other than Generate is in progress; `genbits_valid`, tag and
flag are held until the transfer; the acknowledgement of a Generate follows its last transfer;
`K = RESEED_INTERVAL` Generates succeed between seeds; one cause of error has one code, with the
priority INVALID_ACMD, INVALID_CMD_SEQ, INVALID_GEN_CMD, RESEED_CNT_EXCEEDED; a rejected command
changes nothing; the compliance flag is replaced at every Instantiate and Reseed and untouched by
Update, and constant in between; one seed per seeded command, requested once, inside the command,
and held; `es_req` and `genbits_valid` are low when no seed and no word is due; the words of a
request arrive in block order; `flag0 = 0x6` is "true"; an undefined command is handled as its
nearest defined neighbour.

1.3 The default reading reproduces all six waveforms of ToO "Waveforms" without a silent
deviation in both versions (`SELFCHECK.md` section 2).

1.4 A cycle records a silent deviation only if the specification layer has reported no violation
in that cycle or earlier. Both outputs are sticky. With `STRICT = 1` the silent outputs stay 0
and the deviation sets the REQ bit of `requirements.md` 12.3.

1.5 No silent default contains a number of cycles. The oracle has no latency parameter.

## 2. Defaults

| Id | Default | Why the documentation does not decide | Related |
|----|---------|----------------------------------------|---------|
| S-01 | `req_ready = 0` in the cycles after the last word of a command other than Generate, up to and including its acknowledgement cycle. | The NOTE says that no further command is accepted; four waveforms draw `csrng_req_ready` low, the Generate waveform draws it high. | REQ-03, A-01 |
| S-02 | The acknowledgement lies after the cycle of the last command word. | No latency is stated; a rejected command can be completed without its data. | REQ-06, A-02 |
| S-03 | `genbits_valid = 0` up to and including the cycle of the last command word of a Generate. | As S-02. | REQ-18, A-02 |
| S-04 | The acknowledgement of a Generate lies after the cycle of its last genbits transfer. | *"after all of the requested entropy is consumed"* does not exclude the same cycle. | REQ-16, A-02 |
| S-05 | Once `genbits_valid` is 1 it stays 1 until a cycle with `genbits_ready = 1`. | The text defines the transfer only; "like a FIFO" and one waveform show the hold. | REQ-20, A-03 |
| S-06 | In every cycle with `genbits_valid = 1` the tag is that of the next word to transfer and does not change while the word waits. | As S-05. | REQ-20, REQ-21, A-03 |
| S-07 | In every cycle with `genbits_valid = 1` the flag is the compliance flag and does not change while the word waits. | As S-05. | REQ-20, REQ-22, A-03 |
| S-08 | Uninstantiate of an instance that is not instantiated is acknowledged with INVALID_CMD_SEQ. | *"This can also happen when"*. | REQ-11, A-11 |
| S-09 | `K = RESEED_INTERVAL`: the Generate received with `cnt >= RESEED_INTERVAL` is rejected, earlier ones are not. | Three sentences support `N - 1`, `N`, `N + 1`. | REQ-13, A-05 |
| S-10 | earlgrey_1.0.0: status 2 is not returned for a command other than Generate, and `genbits_valid` is 0 while such a command is open. | RG-E defines status 2 as the report of that event. | REQ-14, REQ-18, A-06 |
| S-11 | earlgrey_1.0.0: a Generate with `glen = 0` is acknowledged with INVALID_GEN_CMD and transfers no word. | No sentence in this version. | REQ-12, A-06 |
| S-12 | An Instantiate or Reseed with a `flag0` that is neither true nor false is handled as with `flag0` false. | Only an alert is documented. | REQ-02, A-13 |
| S-13 | A command with `clen` 13 to 15 is handled as a defined command. | Twelve words are the documented maximum of use; the length field admits more. | REQ-02, A-14 |
| S-14 | Compliance flag: forced value if forcing is enabled; else 0 for `flag0` true; else the `es_fips` of the last seed of the command (both versions); unchanged by Update. Checked on the first word after the flag became undetermined. | Three readings for Reseed; two for Update; no `es_fips` sentence in earlgrey. | REQ-22, A-04, A-15 |
| S-15 | `es_req = 0` in the cycles of a command after its first seed. | "A request", "a 384-bit seed"; the waveform shows `es_req` low after `es_ack`; no sentence forbids more. | REQ-23, REQ-25, A-12 |
| S-16 | earlgrey_1.0.0: once `es_req` is 1 it stays 1 until a cycle with `es_ack = 1`. (master: REQ-24.) | Waveform only. | REQ-24, A-15 |
| S-17 | A reserved command for an instance that is not instantiated is acknowledged with INVALID_ACMD. | The sequence rule covers "any command other than instantiate". | REQ-08, A-08 |
| S-18 | The instance state is unchanged by a rejected command; the status of later commands follows the unchanged state. Active when the state is unknown: with `ERR_TAINT = 1` (default) after any error acknowledgement until an Uninstantiate; in earlgrey_1.0.0 after status 2 for a command other than Generate. | "ignored" against "clearing any errors that it may have encountered". | REQ-15, A-09, A-06, A-20 |
| S-19 | With several error causes the code is INVALID_CMD_SEQ, else INVALID_GEN_CMD, else RESEED_CNT_EXCEEDED. An Instantiate of an instantiated instance returns INVALID_CMD_SEQ. | No priority is documented; the code for the second Instantiate rests on a name. The priority order has no documentary source. | REQ-10, REQ-14, A-07, A-10 |
| S-20 | `flag0 = MUBI_TRUE` (0x6) on an Instantiate or Reseed is "true": no `es_req` during the command; status as for a defined command. | The encoding of `kMultiBitBool4True` is in no permitted file. | REQ-02, REQ-23, A-13, A-16 |
| S-21 | The `j`-th transferred word of a request has tag `j` (`j <= 6`), where the default reading defines the stream. | The block order rests on the standard and on the software-register description. | REQ-21, A-21 |
| S-22 | `es_req = 1` only for a request that began while an Instantiate or Reseed with `flag0` not `MUBI_TRUE` was open. | Neither version states that `es_req` is low otherwise. | REQ-23, A-18 |
| S-23 | `genbits_valid = 0` unless a word of an open Generate is due: not after `glen` transfers, not outside a Generate, not during a Generate that is rejected. | The text defines the transfer only. | REQ-17, REQ-18, REQ-19, A-03, A-17 |
| S-24 | A transferred word carries the compliance flag determined at the last seeding command (master: `es_fips` of the single seed) or learned from the first word after it; the flag does not change in between. | Constancy is not stated; clause 3 combines two sentences. With `FIPS_CONST = 1` this is REQ-22. | REQ-22, A-04 |

## 3. Attribution

3.1 Status deviations (the status is admissible and differs from the default status) are
attributed in this order: unknown state (S-18); earlgrey status 2 for a command other than
Generate (S-10); earlgrey Generate with `glen = 0` (S-11); `flag0` neither 0x9 nor `MUBI_TRUE`
(S-12); `flag0 = MUBI_TRUE` (S-20); `clen > 12` (S-13); Uninstantiate (S-08); reserved command (S-17); Generate with observed and default status
both in {0, 4} (S-09); any other (S-19).

3.2 A single observation cannot always separate two defaults. A waiting cycle with a changed tag
is reported in that cycle if the stream is defined and otherwise in the next valid cycle. S-09 is
reported at the first Generate whose status differs from `K = N`; a later status that
contradicts all three readings is REQ-13.

3.3 `req_ready` during a Generate, `es_req` for a rejected Instantiate or Reseed (including a
request held after the acknowledgement), tags of words with index above 6, and every bus
outside its qualifier have no default; they are judged on neither layer, also under `STRICT`.

3.4 S-08, S-11, S-17 and the priority of S-19 have no documentary source; they are choices made
to obtain a single default reading and cannot reach `spec_viol` without `STRICT`.

3.5 S-12, S-14, S-20, S-21 and S-22 depend on `MUBI_TRUE = 0x6` for commands with `flag0 != 0x9`
(A-16).

## 4. Probe table

One trace per default; `SELFCHECK.md` section 4 gives the measured result (no specification
violation and the silent id under the default parameters; the mapped REQ id under `STRICT = 1`).

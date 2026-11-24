# SELFCHECK: CSRNG specification oracle (revision 2)

All commands are run from the repository root. Tools: Yosys 0.71, SymbiYosys with z3, Verilator
5.050, Icarus Verilog 13, Python 3.13. Date of the runs: 2026-11-24. Revision 2 applies
`AUDIT_01.md`; every figure below was measured after the last change of the SV oracle and the
Python model.

## 1. Static checks

| Command | Result |
|---|---|
| `yosys -p 'read_verilog -sv -formal spec_csrng/csrng_spec_oracle.sv; prep -top csrng_spec_oracle'` | exit 0, 0 warnings |
| `yosys -p 'read_verilog -sv -formal -DORACLE_EG spec_csrng/csrng_spec_oracle.sv; chparam -set STRICT 1 -set CNT_W 4 csrng_spec_oracle; prep -top csrng_spec_oracle'` | exit 0, 0 warnings |
| `verilator --lint-only -Wall spec_csrng/csrng_spec_oracle.sv` | no message |
| `verilator --lint-only -Wall -DORACLE_EG spec_csrng/csrng_spec_oracle.sv` | no message |
| `verilator --lint-only -Wall -GSTRICT=1 -GERR_TAINT=0 -GFIPS_CONST=1 -GINST_SEQ_ONLY=1 -GCNT_W=4 -GDOC_VERSION=1 spec_csrng/csrng_spec_oracle.sv` | no message |
| `verilator --lint-only -Wall -GCNT_W=1 spec_csrng/csrng_spec_oracle.sv` | no message |
| `python3 spec_csrng/check_quotes.py` | `quotations 158, not found 0`; quotations found in one version only are cited with that version |

State after `prep` (default parameters): 156 flip-flop bits = 106 state bits + 26 `req_viol` +
24 `silent_id`. With `CNT_W = 4`: 78 state bits. The module is 2-state, has one clock and a
synchronous reset, and contains no latency counter.

Icarus Verilog prints `sorry: constant selects in always_* processes are not fully supported`
for the bit selects inside `always_comb`; the note concerns the sensitivity list only and the
test filters it. Any other compiler message fails the test.

## 2. Documentation self-test

Command: `python3 spec_csrng/csrng_spec_model.py`. Result: `80/80 checks passed`, `SELFTEST OK`
(40 traces, two versions, default parameters). Each row gives the violated REQ ids / the silent
ids. The same traces run through the SV oracle in section 3 (class DOC).

| Trace | Lines | master | earlgrey_1.0.0 |
|---|---|---|---|
| D1 Instantiate waveform (`flag0` 0x6, 12 words) | 21 | none / none | none / none |
| D1b Instantiate waveform with entropy source seed | 24 | none / none | none / none |
| D2 Reseed waveform | 26 | none / none | none / none |
| D3 Generate waveform (`glen` 3, back pressure on word 1, `req_ready` high throughout) | 26 | none / none | none / none |
| D4 Update waveform | 26 | none / none | none / none |
| D5 Uninstantiate waveform | 26 | none / none | none / none |
| D6 Entropy source waveform (three seeds, `es_fips` 0, 1, 1) | 26 | none / none | none / none |
| N1 `clen` = 0: header only | 6 | none / none | none / none |
| N2 `clen` = 0xc: 13 words, then acknowledgement | 17 | none / none | none / none |
| N2b `clen` = 0xc: acknowledgement in the cycle of the 13th word | 16 | none / S-02 | none / S-02 |
| N3 `glen` = 1: one word | 12 | none / none | none / none |
| N3b `glen` = 1: no word | 11 | REQ-16 / none | REQ-16 / none |
| N3c `glen` = 1: two words transferred | 13 | REQ-17 / none | REQ-17 / none |
| N4 `glen` = 4095: 4095 words | 4106 | none / none | none / none |
| N4b `glen` = 4095: 4094 words | 4105 | REQ-16 / none | REQ-16 / none |
| N5 `glen` = 0: INVALID_GEN_CMD, no word | 11 | none / none | none / none |
| N5b `glen` = 0: SUCCESS | 11 | REQ-12 / none | none / S-11 |
| N6 reserved `acmd` 0x0, 0x6, 0xf: INVALID_ACMD (three traces) | 10 | none / none | none / none |
| N6b reserved `acmd` 0x6: SUCCESS | 10 | REQ-08 / none | REQ-08 / none |
| N7 interval 2: third Generate rejected (`K = N`) | 27 | none / none | none / none |
| N7b interval 2: second and third Generate rejected (`K = N - 1`) | 21 | none / S-09, S-18 | none / S-09, S-18 |
| N7c interval 2: fourth Generate rejected (`K = N + 1`) | 28 | none / S-09 | none / S-09 |
| N7d interval 2: first Generate rejected | 10 | REQ-13 / none | REQ-13 / none |
| N7e interval 2: fourth Generate succeeds | 29 | REQ-13, REQ-19 / S-09 | REQ-13, REQ-19 / S-09 |
| N7f interval 2: rejected, then accepted without reseed | 22 | none / S-09 | none / S-09 |
| N8 Reseed, Generate, Update without Instantiate: INVALID_CMD_SEQ (three traces) | 6 | none / none | none / none |
| N8b the same acknowledged with SUCCESS (`flag0` 0x9; Reseed also REQ-25) | 6 | REQ-09 / none | REQ-09 / none |
| N9 FIPS_FORCE, `flag0` 0x6: `genbits_fips` 1 | 12 | none / none | none / none |
| N9b FIPS_FORCE, `flag0` 0x6: `genbits_fips` 0 | 12 | REQ-22 / none | REQ-22 / none |
| N9c FIPS_FORCE without FIPS_FORCE_ENABLE: `genbits_fips` 0 | 12 | none / none | none / none |
| N9d `flag0` 0x6, no force: `genbits_fips` 1 | 12 | none / S-14 | none / S-14 |
| N10 seed `es_fips` 1: `genbits_fips` 1 | 14 | none / none | none / none |
| N10b seed `es_fips` 1: `genbits_fips` 0 | 14 | none / S-24 | none / S-14 |
| N10c seed `es_fips` 0: `genbits_fips` 0 | 14 | none / none | none / none |

Notes. The waveforms draw `x` and `|` gaps; D1..D6 expand each gap to one or more cycles and
keep the drawn order of events. D6 needs one command per seed in a single-port trace. Changes
against revision 1: N7f is no longer a specification violation with the default `ERR_TAINT = 1`
(it is REQ-13 with `ERR_TAINT = 0`); N9d and N10b are silent (unknown encoding of "true";
constancy and clause 3 of REQ-22 behind `FIPS_CONST`); N7d is attributed to REQ-13.

## 3. SV against Python, random scenario traces

Command: `python3 spec_csrng/test_oracle_equiv.py --n 60 --seed 1` (about 2 minutes, one
simulator process at a time).

3.1 Parameter sets: default; `STRICT = 1`; `ERR_TAINT = 0`; `FIPS_CONST = 1, CNT_W = 2`;
`INST_SEQ_ONLY = 1, ERR_TAINT = 0`; `STRICT = 1, CNT_W = 3`; each for both documentation
versions. For every trace the SV oracle and the Python model are compared cycle by cycle on
`spec_viol`, `req_viol`, `silent_viol`, `silent_id`, `cfg_oob`, `exp_sts_valid`, `exp_sts`,
`exp_fips_valid`, `exp_fips`.

3.2 Result, seed 1: 12036 traces plus the 32 audit-correction probe runs of 4.2, 0 SV/Python
mismatches, 0 failed expectations, `EQUIV OK`. Result, seed 2 (`--n 60 --seed 2`): 11991 traces,
0 mismatches, 0 failed expectations, `EQUIV OK`.
REQ ids observed: 02 to 25 (02, 15, 20, 21 are reachable under `STRICT` only, by construction). Silent ids
observed: S-01 to S-24.

3.3 Trace classes and what each requires. Every class has 0 failures in every parameter set.

| Class | Construction | Requirement |
|---|---|---|
| DOC | section 2 | the listed ids (default parameters) |
| PROBE | section 4.1 | section 4.1 |
| DEFAULT | generator, default reading, 3 to 10 commands | no REQ id, no silent id |
| ACCEPT | generator, one admissible reading drawn per trace (3.4) | no REQ id |
| DUPACK | `rsp_ack` added in a cycle with no open command | REQ-05 (REQ-04 before the first header) in that cycle |
| NOACK | acknowledgement removed | REQ-03 at the next header transfer |
| NOACK-LAST | acknowledgement of the last command removed | no REQ id (liveness is not judged) |
| BADSTS | status replaced by a value outside the admissible set | a REQ id in the acknowledgement cycle |
| ALTSTS | status replaced by another admissible value | no REQ id in that cycle (Generate, or a change to SUCCESS: agreement only) |
| FEWER | last genbits word of a Generate removed | REQ-16 in the acknowledgement cycle |
| MORE | transfer added after `glen` words | REQ-17 in that cycle |
| MORE-OFFER | `genbits_valid` without `genbits_ready` added after `glen` words | no REQ id; S-23 |
| TAGX | tag changed in a transfer cycle, stream defined | no REQ id; S-21 (`STRICT`: REQ-21) |
| TAGX-UNDEF | the same, stream undefined or word index above 6 | no REQ id in that cycle |
| TAGW | tag changed while valid waits for ready | no REQ id; S-06 |
| FIPSX | `genbits_fips` flipped in a transfer cycle, flag forced (or determined, with `FIPS_CONST = 1`) | REQ-22 in that cycle |
| FIPSX-CONST | the same, flag determined, not forced | no REQ id; S-24 |
| FIPSX-LEARN | the same, flag not determined | no REQ id in that cycle |
| FIPSW | `genbits_fips` flipped while valid waits for ready | no REQ id; S-07 |
| GBIDLE | genbits transfer with no command open (also before the first command) | REQ-18 in that cycle |
| GBIDLE-OFFER | `genbits_valid` without `genbits_ready`, no command open | no REQ id; S-23 |
| ESIDLE | `es_req` with no command open | no REQ id; S-22 |
| ESUPD | `es_req` begun in a cycle of an open Update | REQ-23 in that cycle |
| ESDROP | `es_req` of a `flag0 = 0x9` command dropped before `es_ack` | master: REQ-24 in that cycle; earlgrey: no REQ id, S-16 |
| NOSEED | entropy handshake of a successful seeded command removed, no earlier unused seed | REQ-25 in the acknowledgement cycle |
| NOISE | one to four random changes of design-output columns | agreement only |
| RANDOM | unconstrained random lines | agreement only |
| OOB | `enable = 0` | `cfg_oob = 1`, no verdict |

Under `STRICT = 1` the classes ACCEPT and ALTSTS are agreement only; the tolerated classes must
give the REQ id of `requirements.md` 12.3; NOACK may report REQ-03 earlier through S-01.

3.4 Readings drawn by the generator for ACCEPT: `K` in {`N - 1`, `N`, `N + 1`}; status 0 or 3 for
Uninstantiate without instance; status 1 or 3 for a reserved command without instance and for a
second Instantiate; random choice among concurrent error causes; compliance flag "replace",
"and", "or" for Reseed, zero or keep for a deterministic Reseed and for Update, inverted
`es_fips` in earlgrey, a flag that changes between words (not with `FIPS_CONST = 1`); free
`req_ready`; `genbits_valid` dropped, tag or flag changed in waiting cycles; a word offered after
`glen` and never taken; acknowledgement in the cycle of the last word or of the last genbits
transfer; two seeds per command; `es_req` with and without `es_ack` while idle; the request of a
rejected seeded command held through and after the acknowledgement until `es_ack`; `flag0 = 0x6`
handled as "not true" (seed requested); earlgrey: `es_req` dropped, status 2 with or without a
spurious genbits word; undefined commands with arbitrary status and, for `glen = 0` in earlgrey,
arbitrary word count; with `ERR_TAINT = 1` arbitrary statuses after an error until an
Uninstantiate. Configurations: `reseed_interval` in {0, 1, 2, 3, 5, 0xffffffff}, both force bits
random.

3.5 Trace tool: `tools/csrng_trace.py` round trip (write, parse, compare, including the opaque
checker columns, the data columns after `|` and a trailing comment) and `judge_trace` on the
parsed trace: `trace round-trip: OK`. Checked by hand against INTERFACE.md section 6: key list
and defaults, unknown key rejected, `req_bus` 8 hex digits, `00000000` written when
`req_valid = 0`, `gb_tag` 0 when `gb_valid = 0`, `es_fips` 0 when `es_ack = 0`.

## 4. Probe tables

Command: section 3. Every probe runs in SV and Python.

4.1 One trace or more per silent default. Default parameters: no REQ id and the silent id, first
at the line given. `STRICT = 1`: the REQ id at the same line, no silent id.

| Id | Probe | Versions | Default: REQ / silent (line) | STRICT: REQ (line) |
|---|---|---|---|---|
| S-01 | `req_ready` high while an Instantiate is in progress | both | none / S-01 (3) | REQ-03 (3) |
| S-02 | acknowledgement (error status) in the header cycle | both | none / S-02 (1) | REQ-06 (1) |
| S-03 | genbits word in the header cycle of a Generate with `clen` 1 | both | none / S-03 (5) | REQ-18 (5) |
| S-04 | acknowledgement in the cycle of the last genbits transfer | both | none / S-04 (7) | REQ-16 (7) |
| S-05 | `genbits_valid` dropped while `genbits_ready` is low | both | none / S-05 (8) | REQ-20 (8) |
| S-06 | `gb_tag` differs in a waiting cycle | both | none / S-06 (7) | REQ-21 (7) |
| S-07 | `genbits_fips` differs in a waiting cycle | both | none / S-07 (8) | REQ-22 (8) |
| S-08 | Uninstantiate without Instantiate: SUCCESS | both | none / S-08 (3) | REQ-11 (3) |
| S-09 | `RESEED_INTERVAL` = 1: two Generates succeed | both | none / S-09 (15) | REQ-13 (15) |
| S-10 | Update acknowledged with INVALID_GEN_CMD | earlgrey (master: REQ-07) | none / S-10 (7) | REQ-18 (7) |
| S-11 | Generate with `glen` 0: SUCCESS | earlgrey (master: REQ-12) | none / S-11 (7) | REQ-12 (7) |
| S-12 | Instantiate with `flag0` = 0x3 acknowledged with an error | both | none / S-12 (3) | REQ-02 (3) |
| S-13 | Update with `clen` 13 acknowledged with an error | both | none / S-13 (20) | REQ-02 (20) |
| S-14 | `genbits_fips` 0 after a seed with `es_fips` 1 and an Update | both | none / S-14 (14) | REQ-22 (14) |
| S-15 | two seeds for one Instantiate | both | none / S-15 (5) | REQ-23 (5) |
| S-16 | `es_req` dropped before `es_ack` | earlgrey (master: REQ-24) | none / S-16 (4) | REQ-24 (4) |
| S-17 | reserved `acmd` without Instantiate: INVALID_CMD_SEQ | both | none / S-17 (3) | REQ-08 (3) |
| S-18 | Update rejected after an INVALID_ACMD error | both (`ERR_TAINT = 0`: REQ-07) | none / S-18 (11) | REQ-15 (11) |
| S-19 | `glen` 0 without Instantiate: INVALID_GEN_CMD | master (earlgrey: undefined command) | none / S-19 (3) | REQ-14 (3) |
| S-20 | Instantiate with `flag0` = 0x6 requests entropy | both | none / S-20 (3) | REQ-02 (3) |
| S-21 | words of a Generate in swapped order | both | none / S-21 (10) | REQ-21 (10) |
| S-22 | `es_req` while idle | both | none / S-22 (1) | REQ-23 (1) |
| S-22 | `es_req` during a Generate | both | none / S-22 (10) | REQ-23 (10) |
| S-23 | third word offered for `glen` 2, never taken (audit H7b) | both | none / S-23 (12) | REQ-18 (12) |
| S-23 | `genbits_valid` without `genbits_ready` while idle (audit P10) | both | none / S-23 (1) | REQ-18 (1) |
| S-24 | `genbits_fips` 1 then 0 inside one Generate (`FIPS_CONST = 1`: REQ-22) | both | none / S-24 (11) | REQ-22 (11) |

4.2 One probe per audit correction (class "audit-correction probes": 32 runs, 0 failed
expectations, 0 SV/Python mismatches). Traces of the audit are reconstructed from their
descriptions; `build/audit_csrng_oracle/` was not opened.

| Item | Probe | Parameters | master: REQ / silent | earlgrey: REQ / silent |
|---|---|---|---|---|
| 1 | I1 `es_req` begun during an Update | default | REQ-23 / none | REQ-23 / none |
| 1 | S-22 probes of 4.1 (idle, Generate; audit P1) | default | none / S-22 | none / S-22 |
| 2 | I2 seeded Instantiate rejected before `es_ack`, `es_req` held until `es_ack` (audit P2) | default | none / none | none / none |
| 2 | I2b the same, `es_req` dropped after the acknowledgement (audit P2b) | default | REQ-24 / none | none / S-16 |
| 3 | S-23 probes of 4.1 (audit H7b, P10) | default | none / S-23 | none / S-23 |
| 4 | I4 Update rejected after an error (audit P3) | default | none / S-18 | none / S-18 |
| 4 | I4 the same | `ERR_TAINT = 0` | REQ-07 / none | REQ-07 / none |
| 5 | I5 interval 2: two Generates after Instantiate, one after Reseed (audit P9) | `ERR_TAINT = 0` | none / S-09 | none / S-09 |
| 5 | I5b interval 2: rejected `glen` 0 Generate counted (audit P12) | default | none / S-18 | not run |
| 5 | I5b the same | `ERR_TAINT = 0` | none / S-09 | not run |
| 6 | S-24 probe of 4.1 (audit P5) | default | none / S-24 | none / S-24 |
| 6 | I6 `genbits_fips` 1 then 0 | `FIPS_CONST = 1` | REQ-22 / none | REQ-22 / none |
| 7 | I7a SUCCESS in the header cycle of an Instantiate with 12 data words (audit P7) | default | REQ-06 / none | REQ-06 / none |
| 7 | I7a2 error status in the header cycle of a Reseed with 12 data words (blind spot B-1) | default | none / S-02 | none / S-02 |
| 7 | I7b acknowledgement in the cycle before a header and in the header cycle (audit P8) | default | REQ-05 / none | REQ-05 / none |
| 9 | I9 second Instantiate acknowledged with status 1 | default | none / S-19 | none / S-19 |
| 9 | I9 the same | `INST_SEQ_ONLY = 1` | REQ-14 / none | REQ-14 / none |
| 9 | I9b second Instantiate acknowledged with SUCCESS | default | REQ-10, REQ-25 / none | REQ-10, REQ-25 / none |
| 10a | I10 `flag0` = 0x6 seeded from the entropy source, word with flag 1 (audit P6) | default | none / S-14, S-20 | none / S-14, S-20 |
| 10a | I10 the same | `MUBI_TRUE = 0xA` | none / none | none / none |
| 10b | S-21 probe of 4.1 | default | none / S-21 | none / S-21 |

Notes. I5b under `ERR_TAINT = 0`: the trace follows `K = N - 1` with an uncounted rejection as
well as `K = N` with a counted one; the oracle admits it and reports S-09. I9 under
`INST_SEQ_ONLY = 1`: the wrong code is attributed to REQ-14 (`requirements.md` section 5). Item 8
is documentation only (`requirements.md` 12.6, B-3).

## 5. Formal-flow sanity

Command: `cd spec_csrng/formal_sanity && sby -f --prefix /tmp/csrng_sby_out san.sby`.
The wrapper leaves every oracle input free except `enable = 1` and obligation E4 (`CNT_W = 3`).
Result: task `bmc` (depth 14, z3) PASS for `spec_viol == |req_viol`, `silent_viol == |silent_id`,
`cfg_oob == 0`; task `cover` PASS, three covers reached: a clean trace with a transferred word
under a forced compliance flag (step 5), REQ-06 as first violation (step 3), S-09 without a
specification violation (step 5). This shows that the module elaborates and solves in the
SymbiYosys flow; it is not a proof of the oracle.

## 6. Limits

6.1 Sections 3 and 5 compare two implementations by one author and exercise them on traces by
the same author. Agreement with the documentation rests on section 2, on the quotations, and on
`AUDIT_01.md`, which examined revision 1. Revision 2 has not been audited.

6.2 The oracle has not been calibrated against the RTL (INTERFACE.md section 8, rule 3). No RTL
was read or simulated.

6.3 Revision 2 moves six families of checks from the specification layer to the silent layer.
The specification layer is correspondingly weaker; its stated blind spots are listed in
`requirements.md` 12.6 (B-1 to B-9). The parameters `ERR_TAINT = 0`, `FIPS_CONST = 1` and
`INST_SEQ_ONLY = 1` restore the stricter readings one at a time; `STRICT = 1` restores all
defaults at once. A finding obtained only under one of these settings is a finding under that
reading, not a specification violation.

6.4 Requirements still enforced as class R (alternative contradicted by a quoted sentence):
REQ-18 and REQ-19 (transfers), REQ-23 (Update), REQ-25, and assumption (b) and (d) of REQ-13.
A finding that rests only on one of these is to be reported with its class.

6.5 `MUBI_TRUE = 0x6` is outside knowledge. No specification verdict depends on it. Silent ids
S-12, S-14, S-20, S-21, S-22 for commands with `flag0 != 0x9`, and every `STRICT` verdict derived
from them, are conditional on it.

6.6 REQ-03 is reachable only by a trace that breaks obligation E2. The harness discards verdicts
on such traces.

6.7 Attribution is coarse (`requirements.md` 12.4). The first violating cycle is exact for every
mutation class of section 3; the REQ bit names one requirement of the violated set.

6.8 `tools/csrng_trace.py` is the reader and writer only, written by the oracle author
(`INDEPENDENCE_LOG.md` section 5).

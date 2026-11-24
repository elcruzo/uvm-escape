# SELFCHECK: CSRNG specification oracle (revision 1)

All commands are run from the repository root. Tools: Yosys 0.71, SymbiYosys with z3, Verilator
5.050, Icarus Verilog 13, Python 3.13. Date of the runs: 2026-11-24.

## 1. Static checks

| Command | Result |
|---|---|
| `yosys -p 'read_verilog -sv -formal spec_csrng/csrng_spec_oracle.sv; prep -top csrng_spec_oracle'` | exit 0, 0 warnings |
| `yosys -p 'read_verilog -sv -formal -DORACLE_EG spec_csrng/csrng_spec_oracle.sv; chparam -set STRICT 1 -set CNT_W 4 csrng_spec_oracle; prep -top csrng_spec_oracle; stat'` | exit 0, 0 warnings |
| `verilator --lint-only -Wall spec_csrng/csrng_spec_oracle.sv` | no message |
| `verilator --lint-only -Wall -DORACLE_EG spec_csrng/csrng_spec_oracle.sv` | no message |
| `verilator --lint-only -Wall -GSTRICT=1 -GERR_TAINT=1 -GCNT_W=4 -GDOC_VERSION=1 spec_csrng/csrng_spec_oracle.sv` | no message |
| `verilator --lint-only -Wall -GCNT_W=1 spec_csrng/csrng_spec_oracle.sv` | no message |
| `python3 spec_csrng/check_quotes.py` | `quotations 143, not found 0`; the 14 quotations found in one version only are cited with that version |

State after `prep` (default parameters): 141 flip-flop bits = 96 state bits + 26 `req_viol` +
19 `silent_id`. With `CNT_W = 4`: 68 state bits. The module is 2-state, has one clock and a
synchronous reset, and contains no latency counter.

Icarus Verilog prints `sorry: constant selects in always_* processes are not fully supported`
for the bit selects inside `always_comb`; the note concerns the sensitivity list only and the
test filters it. Any other compiler message fails the test.

## 2. Documentation self-test

Command: `python3 spec_csrng/csrng_spec_model.py`. Result: `80/80 checks passed`, `SELFTEST OK`
(40 traces, two versions). Each row gives the violated REQ ids / the silent ids. The same traces
run through the SV oracle in section 3 (class DOC).

| Trace | Lines | master | earlgrey_1.0.0 |
|---|---|---|---|
| D1 Instantiate waveform (`flag0` true, 12 words) | 21 | none / none | none / none |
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
| N3c `glen` = 1: two words | 13 | REQ-17 / none | REQ-17 / none |
| N4 `glen` = 4095: 4095 words | 4106 | none / none | none / none |
| N4b `glen` = 4095: 4094 words | 4105 | REQ-16 / none | REQ-16 / none |
| N5 `glen` = 0: INVALID_GEN_CMD, no word | 11 | none / none | none / none |
| N5b `glen` = 0: SUCCESS | 11 | REQ-12 / none | none / S-11 |
| N6 reserved `acmd` 0x0, 0x6, 0xf: INVALID_ACMD (three traces) | 10 | none / none | none / none |
| N6b reserved `acmd` 0x6: SUCCESS | 10 | REQ-08 / none | REQ-08 / none |
| N7 interval 2: third Generate rejected (`K = N`) | 27 | none / none | none / none |
| N7b interval 2: second Generate rejected (`K = N - 1`) | 21 | none / S-09 | none / S-09 |
| N7c interval 2: fourth Generate rejected (`K = N + 1`) | 28 | none / S-09 | none / S-09 |
| N7d interval 2: first Generate rejected | 10 | REQ-07 / none | REQ-07 / none |
| N7e interval 2: fourth Generate succeeds | 29 | REQ-13, REQ-19 / S-09 | REQ-13, REQ-19 / S-09 |
| N7f interval 2: rejected, then accepted without reseed | 22 | REQ-13, REQ-19 / S-09 | REQ-13, REQ-19 / S-09 |
| N8 Reseed, Generate, Update without Instantiate: INVALID_CMD_SEQ (three traces) | 6 | none / none | none / none |
| N8b the same acknowledged with SUCCESS (three traces) | 6 | REQ-09 / none | REQ-09 / none |
| N9 FIPS_FORCE, `flag0` true: `genbits_fips` 1 | 12 | none / none | none / none |
| N9b FIPS_FORCE, `flag0` true: `genbits_fips` 0 | 12 | REQ-22 / none | REQ-22 / none |
| N9c FIPS_FORCE without FIPS_FORCE_ENABLE: `genbits_fips` 0 | 12 | none / none | none / none |
| N9d `flag0` true, no force: `genbits_fips` 1 | 12 | REQ-22 / none | REQ-22 / none |
| N10 seed `es_fips` 1: `genbits_fips` 1 | 14 | none / none | none / none |
| N10b seed `es_fips` 1: `genbits_fips` 0 | 14 | REQ-22 / none | none / S-14 |
| N10c seed `es_fips` 0: `genbits_fips` 0 | 14 | none / none | none / none |

Notes. The waveforms draw `x` and `|` gaps; D1..D6 expand each gap to one or more cycles and
keep the drawn order of events. D6 needs one command per seed in a single-port trace; the second
request of the figure starts one cycle after the first `es_ack`, which the trace reproduces with
an acknowledgement in the cycle after the seed and a header in the next cycle. The version
difference D-1 appears in N5b and D-2 in N10b.

## 3. SV against Python, random scenario traces

Command: `python3 spec_csrng/test_oracle_equiv.py --n 60 --seed 1` (about 2 minutes, one
simulator process at a time).

3.1 Parameter sets: default; `STRICT = 1`; `ERR_TAINT = 1`; `CNT_W = 2`; `STRICT = 1, CNT_W = 3`;
each for both documentation versions. For every trace the SV oracle and the Python model are
compared cycle by cycle on `spec_viol`, `req_viol`, `silent_viol`, `silent_id`, `cfg_oob`,
`exp_sts_valid`, `exp_sts`, `exp_fips_valid`, `exp_fips`.

3.2 Result, seed 1: 8787 traces, 0 SV/Python mismatches, 0 failed expectations, `EQUIV OK`.
Result, seed 2 (`--n 60 --seed 2`): 8929 traces, 0 mismatches, 0 failed expectations, `EQUIV OK`.
REQ ids observed: 02 to 25 (02, 06, 15, 20 under `STRICT` only, as designed). Silent ids
observed: S-01 to S-19.

3.3 Trace classes and what each requires (counts for seed 1, default parameters, master /
earlgrey_1.0.0; every class has 0 failures in every parameter set).

| Class | Construction | Requirement | Count |
|---|---|---|---|
| DOC | section 2 | the listed ids | 40 / 40 |
| PROBE | section 4 | section 4 | 15 / 17 |
| DEFAULT | generator, default reading, 3 to 10 commands | no REQ id, no silent id | 60 / 60 |
| ACCEPT | generator, one admissible reading drawn per trace | no REQ id | 60 / 60 |
| DUPACK | `rsp_ack` added in a cycle with no open command | REQ-05 (REQ-04 before the first header) in that cycle | 60 / 60 |
| NOACK | acknowledgement removed | REQ-03 at the next header transfer | 47 / 44 |
| NOACK-LAST | acknowledgement of the last command removed | no REQ id (liveness is not judged) | 13 / 16 |
| BADSTS | status replaced by a value outside the admissible set | a REQ id in the acknowledgement cycle | 50 / 57 |
| ALTSTS | status replaced by another admissible value | no REQ id in that cycle (Generate: agreement only) | 19 / 53 |
| FEWER | last genbits word of a Generate removed | REQ-16 in the acknowledgement cycle | 35 / 41 |
| MORE | `genbits_valid` added after `glen` words, with or without `genbits_ready` | REQ-17 in that cycle | 35 / 41 |
| TAGX | tag changed in a transfer cycle, stream defined | REQ-21 in that cycle | 26 / 29 |
| TAGX-UNDEF | the same, stream undefined or word index above 6 | no REQ id in that cycle | 9 / 12 |
| TAGW | tag changed while valid waits for ready | no REQ id; S-06 | 31 / 39 |
| FIPSX | `genbits_fips` flipped in a transfer cycle, flag determined | REQ-22 in that cycle | 32 / 36 |
| FIPSX-LEARN | the same, flag not determined | no REQ id in that cycle | 3 / 5 |
| FIPSW | `genbits_fips` flipped while valid waits for ready | no REQ id; S-07 | 31 / 39 |
| GBIDLE | `genbits_valid` with no command open (also before the first command) | REQ-18 in that cycle | 60 / 60 |
| ESIDLE | `es_req` with no command open | REQ-23 in that cycle | 60 / 60 |
| ESDROP | `es_req` dropped before `es_ack` | master: REQ-24 in that cycle; earlgrey: no REQ id, S-16 | 28 / 21 |
| NOSEED | entropy handshake of a successful seeded command removed | REQ-25 in the acknowledgement cycle | 39 / 37 |
| NOISE | one to four random changes of design-output columns | agreement only | 60 / 60 |
| RANDOM | unconstrained random lines | agreement only | 15 / 15 |
| OOB | `enable = 0` | `cfg_oob = 1`, no verdict | 6 / 6 |

Under `STRICT = 1` the classes ACCEPT and ALTSTS are agreement only; TAGW, FIPSW and the
earlgrey ESDROP must give REQ-21, REQ-22 and REQ-24; NOACK may report REQ-03 earlier through
S-01.

3.4 Readings drawn by the generator for ACCEPT: `K` in {`N - 1`, `N`, `N + 1`}; status 0 or 3 for
Uninstantiate without instance; status 1 or 3 for a reserved command without instance; random
choice among concurrent error causes; compliance flag "replace", "and", "or" for Reseed, zero or
keep for a deterministic Reseed and for Update, inverted `es_fips` in earlgrey; free `req_ready`;
`genbits_valid` dropped, tag or flag changed in waiting cycles; acknowledgement in the cycle of
the last word or of the last genbits transfer; two seeds per command; earlgrey: `es_req` dropped,
status 2 with or without a spurious genbits word, followed by arbitrary statuses until an
Uninstantiate; undefined commands with arbitrary status and, for `glen = 0` in earlgrey,
arbitrary word count; with `ERR_TAINT = 1` arbitrary statuses after an error until an
Uninstantiate. Configurations: `reseed_interval` in {0, 1, 2, 3, 5, 0xffffffff}, both force bits
random.

3.5 Trace tool: `tools/csrng_trace.py` round trip (write, parse, compare, including the opaque
checker columns, the data columns after `|` and a trailing comment) and `judge_trace` on the
parsed trace: `trace round-trip: OK`.

## 4. Probe table: one trace per silent default

Command: section 3 (class PROBE; every probe runs in SV and Python under the default parameters
and under `STRICT = 1`). Result under the default parameters: no REQ id and the silent id, first
at the line given. Result under `STRICT = 1`: the REQ id at the same line, no silent id.

| Id | Probe | Versions | Default: REQ / silent (line) | STRICT: REQ (line) |
|---|---|---|---|---|
| S-01 | `req_ready` high while an Instantiate is in progress | both | none / S-01 (3) | REQ-03 (3) |
| S-02 | acknowledgement in the header cycle | both | none / S-02 (1) | REQ-06 (1) |
| S-03 | genbits word in the header cycle of a Generate with `clen` 1 | both | none / S-03 (5) | REQ-18 (5) |
| S-04 | acknowledgement in the cycle of the last genbits transfer | both | none / S-04 (7) | REQ-16 (7) |
| S-05 | `genbits_valid` dropped while `genbits_ready` is low | both | none / S-05 (8) | REQ-20 (8) |
| S-06 | `gb_tag` differs in a waiting cycle | both | none / S-06 (7) | REQ-21 (7) |
| S-07 | `genbits_fips` differs in a waiting cycle | both | none / S-07 (7) | REQ-22 (7) |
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
| S-18 | Update rejected after an INVALID_ACMD error, `ERR_TAINT = 1` | both (`ERR_TAINT = 0`: REQ-07) | none / S-18 (11) | REQ-15 (11) |
| S-19 | `glen` 0 without Instantiate: INVALID_GEN_CMD | master (earlgrey: undefined command, S-11) | none / S-19 (3) | REQ-14 (3) |

## 5. Formal-flow sanity

Command: `cd spec_csrng/formal_sanity && sby -f --prefix /tmp/csrng_sby_out san.sby`.
The wrapper leaves every oracle input free except `enable = 1` and obligation E4 (`CNT_W = 3`).
Result: task `bmc` (depth 14, z3) PASS for `spec_viol == |req_viol`, `silent_viol == |silent_id`,
`cfg_oob == 0`; task `cover` PASS, three covers reached: a clean trace with a transferred word
under a determined compliance flag (step 5), REQ-21 as first violation (step 4), S-09 without a
specification violation (step 4). This shows that the module elaborates and solves in the
SymbiYosys flow; it is not a proof of the oracle.

## 6. Limits

6.1 Sections 3 and 5 compare two implementations by one author and exercise them on traces by
the same author. They show agreement of the SV with the Python model and of both with
`requirements.md` as the author reads it. Agreement with the documentation rests on section 2,
on the quotations, and on an independent audit, which has not taken place.

6.2 The oracle has not been calibrated against the RTL (INTERFACE.md section 8, rule 3). No RTL
was read or simulated.

6.3 Requirements enforced in the specification layer as class R (reasonable reading, alternative
contradicted by a quoted sentence): REQ-10, REQ-18, REQ-23, and the R parts of REQ-15 (a
rejected command changes nothing), REQ-19 and REQ-22 (flag constant between seeding commands).
A finding that rests only on one of these is to be reported with its class. For REQ-15,
`ERR_TAINT = 1` removes the dependence.

6.4 REQ-21 depends on the tag column, which the harness computes. The oracle judges the tag only
where the documentation defines the stream (`requirements.md` REQ-21); a labeller that defines
the stream differently for an undefined command does not reach `spec_viol`.

6.5 REQ-03 is reachable only by a trace that breaks obligation E2. The harness discards verdicts
on such traces.

6.6 Attribution is coarse (`requirements.md` 12.4). The first violating cycle is exact for every
mutation class of section 3; the REQ bit names one requirement of the violated set.

6.7 `tools/csrng_trace.py` is the reader and writer only. It contains no data labeller.

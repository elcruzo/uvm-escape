# INDEPENDENCE_LOG: CSRNG specification oracle

## 1. Files read

1.1 Documentation of the target (`artifacts/opentitan_csrng/`).

| File | master | earlgrey_1.0.0 |
|---|---|---|
| `doc/theory_of_operation.md` | read in full | read as a `diff` against master (all differing lines) |
| `README.md` | read from "Overview" to the end; the badge header by `diff` | `diff` against master |
| `doc/programmers_guide.md` | lines 1 to 70 and 175 to 260 read; the rest (internal-state save and restore, abort) seen in the `diff` only | lines 1 to 66 compared equal to master; the rest by `diff` |
| `doc/interfaces.md` | read except the countermeasure table rows above line 50, which were seen in part | `diff` against master |
| `doc/registers.md` | section list; `CTRL`, `CMD_REQ`, `RESEED_INTERVAL`, `RESEED_COUNTER`, `SW_CMD_STS`, `FIPS_FORCE`, `HW_EXC_STS`, `RECOV_ALERT_STS` in full; keyword search of the remainder | the same sections in full; keyword search of the remainder |
| `data/csrng.hjson` | keyword search (fips, reseed, instantiate, genbits, acmd, mubi, disable) and lines 95 to 150 | keyword search |
| `doc/checklist.md` | not opened (INTERFACE.md section 1 excludes it); name and size appeared in a listing | not opened |

No sentence of a section that was only searched is quoted. Every quotation was checked
mechanically against the files (`check_quotes.py`).

1.2 `harness/csrng/INTERFACE.md`: read in full.

1.3 Style references and worked examples for other IPs: `tools/pattgen_trace.py` (full),
`tools/trace.py` (first 30 lines), `spec_pattgen/AUDIT_01.md` (full),
`spec_pattgen/silent_defaults.md` (full), `spec_pattgen/requirements.md` (first 60 lines),
`spec_pattgen/pattgen_spec_oracle.sv` (first 80 lines), `spec_pattgen/test_oracle_equiv.py`
(first 60 lines), `spec/AUDIT_01.md` (lines 60 to 235), `docs/AUDIT_E06.md` (sections 6 and 9
only, extracted by heading). Sections 6 and 9 of `docs/AUDIT_E06.md` contain statements about the
PATTGEN RTL and its bus adapter; they concern another IP.

1.4 Directory listings: `artifacts/opentitan_csrng/*/doc`, `tools/`, `spec/`, `spec_pattgen/`.
File names only.

## 2. Files not opened

No file under any `rtl/`, `dv/`, `csrng_agent/`, `push_pull_agent/`, `checker_models/`,
`rtl_harness/`, `third_party/`, `bench/`, `paper/`, `results/`, `experiments/`, `build/`
directory; none of `harness/csrng/INTERFACE_CHECKER.md`, `SCENARIO.md`, `HYPOTHESES.md`,
`EFFORT.md`, `harness/replay*`, `docs/TARGET_SURVEY.md`, `MEMORY.md`, `AGENTS.md`,
`docs/GLOSSARY.md`; no `csrng_testplan.hjson`. No CSRNG RTL or DV source was looked up online; no
network access was made. No RTL simulation was run; Icarus Verilog, Verilator, Yosys and
SymbiYosys were run on the oracle only.

## 3. Knowledge from outside the reading list

3.1 NIST SP 800-90A. Not opened or downloaded at any time. Revision 1 used recalled content in
two places; revision 2 removes both from every verdict.

| Use in revision 1 | Deferring sentence of the documentation | Revision 2 |
|---|---|---|
| Reseed counter semantics as support for `K = N` | ToO "Working State Values": "Value required and defined by NIST's SP 800-90A to be held in the state instance." | withdrawn (`ambiguities.md` 2.5.6); the sentence defers the stored value, not `RESEED_INTERVAL`; nothing rests on it |
| The output of a request is the sequence of CTR_DRBG output blocks in generation order, so that word `j` is block `Bj` | ToO: "Specifically, it is a CTR_DRBG that uses an approved block cipher algorithm in counter mode."; RM: "Utilizes the CTR_DRBG construction specified in NIST SP 800-90A"; PG cites "Appendix A of NIST's SP 800-90A" for the byte string | REQ-21 is on the silent layer only (S-21, S-06); no specification verdict rests on it |

What would have to be checked in the text of the standard before REQ-21 could be enforced
(section titles as the author recalls them; the clause numbers are to be taken from the
document, not from this log): (1) the generate process of CTR_DRBG without a derivation
function ("CTR_DRBG_Generate_algorithm" in the section on CTR_DRBG, recalled as 10.2.1.5): the
steps that increment V, compute an output block with the block cipher, append it to a temporary
string, and return the leftmost requested bits of that string, which fix that the returned
bits are the output blocks in generation order; (2) the conversion conventions of Appendix A
(bit strings, byte strings and their order), to which PG refers for the byte string
B1..Bn; (3) independently of the standard, an OpenTitan statement that the hardware
`genbits_bus` delivers the blocks in the order PG states for the software register `GENBITS`;
no permitted file contains one.

3.2 Valid/ready conventions of other bus protocols were not used as a source: the hold of
`genbits_valid` and of `es_req` is enforced only where a CSRNG sentence states it (REQ-24 in
master) and is otherwise a silent default.

3.3 `kMultiBitBool4True = 0x6`. The value is stated in no file of the reading list. It is the
OpenTitan-wide definition of the four-bit multi-bit boolean, known to the author from general
knowledge of OpenTitan, not from CSRNG sources. Revision 2: no specification verdict depends on
it. The specification layer tests `flag0` against `kMultiBitBool4False = 0x9` only, which is
derived from permitted files (HJ `CTRL` fields: `mubi: true`, `resval: false`; RG `CTRL` reset
value 0x9 per field; `ambiguities.md` A-16). `MUBI_TRUE` remains a parameter of the silent layer
(S-12, S-14, S-20, S-21, S-22) and of `STRICT`; findings on these ids for commands with
`flag0 != 0x9` are conditional on it.

3.4 No other item. No requirement, default or parameter value was taken from an implementation.
The oracle contains no number of cycles. The silent defaults S-08, S-11, S-17 and the priority
of S-19 have no documentary source and no outside source; they are choices of the author.

3.5 Revision 2. Additionally read: `spec_csrng/AUDIT_01.md` (in full). The audit refers to
`build/audit_csrng_oracle/x7_hand.py`; the file was not opened (INTERFACE.md section 1 excludes
`build/`); the traces H7b, P3, P6, P7, P8, P9 and P12 were reconstructed from their descriptions
in the audit. The three master sentences on halting and abort quoted under REQ-16 were taken
from the audit's quotation and from the `diff` output of revision 1 and verified mechanically
against the files.

## 4. Accidental exposure

None.

## 5. Files created

`spec_csrng/requirements.md`, `ambiguities.md`, `silent_defaults.md`, `csrng_spec_oracle.sv`,
`csrng_spec_model.py`, `test_oracle_equiv.py`, `check_quotes.py`, `SELFCHECK.md`,
`INDEPENDENCE_LOG.md`, `formal_sanity/wrap.sv`, `formal_sanity/san.sby`; `tools/csrng_trace.py`.

Deviation from INTERFACE.md. Section 6 of INTERFACE.md assigns `tools/csrng_trace.py` to the
infrastructure builder, and section 1 forbids the oracle author to read it beyond its module
docstring because it is to contain a data labeller validated against the RTL. The file did not
exist; the commissioning brief asked the oracle author to write the reader and writer. The file
written here contains the format of INTERFACE.md section 6 and nothing else: header keys and
defaults, unknown key is an error, twelve formal columns, optional checker columns and data
columns kept as opaque strings, comments, and the writer conventions for a qualifier that is 0.
If a labeller is added to this file later, the oracle author must not read it from then on.

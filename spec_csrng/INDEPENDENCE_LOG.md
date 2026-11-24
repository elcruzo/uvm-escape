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

3.1 NIST SP 800-90A. Not opened or downloaded; used from general knowledge in two places.

| Use | Deferring sentence of the documentation | Effect |
|---|---|---|
| Reseed counter semantics (reseed required when `reseed_counter > reseed_interval`, counter starting at 1) | ToO "Working State Values": "Value required and defined by NIST's SP 800-90A to be held in the state instance." | support for one of the three readings of A-05; decides nothing |
| Output of a request is the CTR_DRBG output for the working state, in block order | ToO: "Specifically, it is a CTR_DRBG that uses an approved block cipher algorithm in counter mode."; RM: "Utilizes the CTR_DRBG construction specified in NIST SP 800-90A"; and INTERFACE.md section 5, which defines the tag by that standard | REQ-21 (tag equals word index); the oracle computes no block |

3.2 Valid/ready conventions of other bus protocols were not used as a source: the hold of
`genbits_valid` and of `es_req` is enforced only where a CSRNG sentence states it (REQ-24 in
master) and is otherwise a silent default.

3.3 `kMultiBitBool4True = 0x6`. The value is not stated in any file of the reading list. It is
the OpenTitan-wide definition of the four-bit multi-bit boolean, known to the author from
general knowledge of OpenTitan, not from CSRNG sources. `kMultiBitBool4False = 0x9` is
corroborated by the reset value of `CTRL` in RG. Both are parameters of the oracle
(`ambiguities.md` A-16).

3.4 No other item. No requirement, default or parameter value was taken from an implementation.
The oracle contains no number of cycles.

## 4. Accidental exposure

None.

## 5. Files created

`spec_csrng/requirements.md`, `ambiguities.md`, `silent_defaults.md`, `csrng_spec_oracle.sv`,
`csrng_spec_model.py`, `test_oracle_equiv.py`, `check_quotes.py`, `SELFCHECK.md`,
`INDEPENDENCE_LOG.md`, `formal_sanity/wrap.sv`, `formal_sanity/san.sby`; `tools/csrng_trace.py`.
INTERFACE.md section 1 reserves `tools/csrng_trace.py` for a later data labeller that the oracle
author must not read; the file written here is the reader and writer only.

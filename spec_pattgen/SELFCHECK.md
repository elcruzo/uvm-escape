# PATTGEN specification oracle: self-check record

All commands are run from the repository root. Tools: Yosys 0.71, Verilator 5.050, Icarus
Verilog 13, SymbiYosys with z3, Python 3.13.

## 1. Static checks

| # | Command | Result |
|---|---------|--------|
| 1.1 | `yosys -p 'read_verilog -sv -formal spec_pattgen/pattgen_spec_oracle.sv; prep -top pattgen_spec_oracle'` | 0 warnings, 0 errors |
| 1.2 | `verilator --lint-only -Wall spec_pattgen/pattgen_spec_oracle.sv` | clean |
| 1.3 | `verilator --lint-only -Wall -GDOC_VERSION=1 spec_pattgen/pattgen_spec_oracle.sv` | clean |
| 1.4 | `verilator --lint-only -Wall -GLAT_MIN=1 -GLAT_MAX=1 -GDIS_MAX=0 -GDIS_DEF=0 -GSETTLE=0 -GDONE_MAX=0 -GPREDIV_W=32 spec_pattgen/pattgen_spec_oracle.sv` | clean |
| 1.5 | `yosys -q -p 'read_verilog -sv -formal spec_pattgen/pattgen_spec_oracle.sv; synth -top pattgen_spec_oracle; stat'` | 91 flip-flops, 958 cells (default parameters, either `DOC_VERSION`) |
| 1.6 | as 1.5 with `chparam -set LAT_MIN 1 -set LAT_MAX 2 -set PREDIV_W 4 pattgen_spec_oracle;` before `synth` | 78 flip-flops, 744 cells |

State of the default configuration: reference pattern 26 bits (`PREDIV_W` + 18), delay line 23,
latency hypotheses 4, event and window tracking 11, `intr_done` tracking 6, verdict registers 23;
synthesis removes 2 redundant bits (93 declared).

## 2. Documentation self-test

Command: `python3 spec_pattgen/pattgen_spec_model.py`. Result: `69/69 checks passed`,
`SELFTEST OK`.

| Id | Documentation example | Check | Result |
|----|-----------------------|-------|--------|
| D1 | README (master) pre-divider figure, rows div = 0..3 | model `pcl` equals each row sampled once per clock (`polarity = 1`, latency 0); the complement with `polarity = 0` | 8/8 |
| D2 | `f_pcl = f_clk / (2 (CLK_RATIO+1))`, "minimum ratio: 2" | period and 50% duty for CLK_RATIO in {0, 1, 2, 5, 9} | 5/5 |
| D3 | Programmer's guide polarity figure, both channels | exact reproduction at one column = one half period of 1, 2, 3 clocks, latency 0, disabled `pcl` = `polarity`; accepted by the oracle; `pda` changes only on the documented edge; both versions | 36/36 |
| D4 | Programmer's guide inactive-level figure, columns 2..13 | exact reproduction by the default reading (latency 1, register levels) with no silent id; both versions; pins stay inactive after disable | 7/7 |
| D5 | LEN = 15 gives 16 bits; REPS = 0, 29, `10'h3ff` give 1, 30, 1024 transmissions without gaps | bit sequence, pulse count, inactive tail | 6/6 |
| D6 | lower register first, LSB first | 64-bit pattern | 1/1 |
| D7 | completion sentence of both theory-of-operation versions | register levels accepted in both; `pda = 0`, `pcl = polarity` accepted in earlgrey with S-03, S-04 and rejected in master with REQ-07 at the first END cycle | 4/4 |
| D8 | canonical trace format | round trip with the two opaque columns; `judge_trace` | 2/2 |

D3 reports S-01 for both channels (the figure shows latency 0, the default is 1) and S-02 for
channel 1 (the figure shows the disabled `pcl` at `polarity`, the default is `inact_pcl`).

## 3. SV against Python

3.1 Command: `python3 spec_pattgen/test_oracle_equiv.py` (`--n 150 --seed 1`, Icarus Verilog,
about 75 s). Result: `EQUIV OK`, 12178 traces, 0 failures. Five parameter sets, each under both
documentation versions:

| Set | Parameters |
|-----|------------|
| P0 | defaults |
| P1 | `LAT_MIN=LAT_MAX=LAT_DEF=1, DIS_MAX=DIS_DEF=1, SETTLE=0, DONE_EARLY=0, DONE_MAX=2` |
| P2 | `LAT_MIN=0, LAT_MAX=1, LAT_DEF=0, DIS_MAX=DIS_DEF=0, SETTLE=1, DONE_MAX=1` |
| P3 | `LAT_MIN=1, LAT_MAX=2, LAT_DEF=2, DIS_MAX=DIS_DEF=2, SETTLE=3, DONE_MAX=0` |
| P4 | `LAT_MIN=2, LAT_MAX=4, LAT_DEF=3, DIS_MAX=4, DIS_DEF=0, SETTLE=2, DONE_MAX=5, PREDIV_W=2` |

3.2 Second run: `python3 spec_pattgen/test_oracle_equiv.py --n 300 --seed 7` (about 150 s).
Result: `EQUIV OK`, 0 failures. Counts for P0, master / earlgrey:

| Kind | Requirement | Traces | Spec violations |
|------|-------------|--------|-----------------|
| ACCEPT | one admissible reading drawn at random; must be accepted | 300 / 300 | 0 / 0 |
| FLIP | one determined pin inverted; first violation at that cycle | 300 / 300 | 300 / 300 |
| FLIPDC | one undetermined pin inverted; agreement only | 300 / 300 | 108 / 118 |
| DONE_EARLY | `intr_done` high before `enable`; REQ-13 at that cycle | 255 / 254 | 255 / 254 |
| DONE_LATE | `intr_done` never raised; REQ-14 at the deadline | 186 / 159 | 186 / 159 |
| RANDOM | random pins; agreement only | 300 / 300 | 300 / 300 |
| NOISE | legal trace with a random burst; agreement only | 300 / 300 | 272 / 278 |
| MIX | two readings spliced; agreement only | 300 / 300 | 121 / 162 |
| EXCL_REEN | second rise of `enable`; no verdict change afterwards | 128 / 154 | 126 / 153 (before the re-enable) |
| EXCL_PREDIV | `prediv >= 2^PREDIV_W`; no verdict | 91 / 86 | 0 / 0 |

The other parameter sets show the same pattern: every ACCEPT trace accepted, every FLIP trace
rejected at the flipped cycle, zero disagreements.

3.3 Compared per cycle for every trace: `exp_valid`, `exp_pcl`, `exp_pda` (during the cycle);
`spec_viol`, `req_viol`, `silent_viol`, `silent_id` (after the cycle).

3.4 Coverage of identifiers over both runs: REQ-01..REQ-14 and S-01..S-08 were each reported at
least once.

3.5 Sensitivity of the test. Five single-line mutations of the SV were run through the same
command with `PATTGEN_ORACLE_SV=<mutant> python3 spec_pattgen/test_oracle_equiv.py --n 40`; each
was detected.

| Mutation | Failures |
|----------|----------|
| pattern length compared with `len ^ 1` | 1439 |
| earlgrey END `pcl = polarity` reading removed | 132 |
| post-disable cause REQ-12 replaced by REQ-07 | 65 |
| silent id S-05 replaced by S-01 | 285 |
| post-disable constancy check removed | 355 |

## 4. SymbiYosys smoke check

A wrapper with free inputs, the reset protocol and constant configuration was run in cover mode
(`smtbmc z3`, depth 40): `spec_viol` is reachable at step 3 and `silent_id == 8'h01` without
`spec_viol` at step 4; run time under 1 s. The wrapper is not part of the deliverable. No property
of the oracle was proven formally.

## 5. Limits of this evidence

5.1 Sections 3 and 4 show that two implementations by one author agree. They do not show that
either agrees with the documentation; only section 2 bears on that.

5.2 The model and the oracle were not run against any RTL, testbench or checker model.

5.3 The latency bounds (`LAT_MAX`, `DIS_MAX`, `DONE_MAX`), the settle window and `DONE_EARLY` are
class I parameters. A finding that rests only on REQ-10, REQ-12 (bound) or REQ-14 (deadline) is to
be re-run with the bound widened before it is reported as a specification violation.

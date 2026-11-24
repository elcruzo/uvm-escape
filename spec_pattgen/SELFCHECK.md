# PATTGEN specification oracle: self-check record (revision 2)

All commands are run from the repository root. Tools: Yosys 0.71, Verilator 5.050, Icarus
Verilog 13, Python 3.13. Revision 2 applies `AUDIT_01.md` section 4.

## 1. Static checks

| # | Command | Result |
|---|---------|--------|
| 1.1 | `yosys -p 'read_verilog -sv -formal spec_pattgen/pattgen_spec_oracle.sv; prep -top pattgen_spec_oracle'` | 0 warnings, 0 errors |
| 1.2 | `verilator --lint-only -Wall spec_pattgen/pattgen_spec_oracle.sv` | clean |
| 1.3 | `verilator --lint-only -Wall -GDOC_VERSION=1 -GSTRICT=1 -GDONE_MAX=4 -GCHECK_STICKY=1 -GLAT_OPEN=0 spec_pattgen/pattgen_spec_oracle.sv` | clean |
| 1.4 | `verilator --lint-only -Wall -GLAT_MIN=1 -GLAT_MAX=1 -GDIS_MAX=0 -GDIS_DEF=0 -GSETTLE=0 -GEND_MAX=0 -GPDA_LAG=0 -GPREDIV_W=1 spec_pattgen/pattgen_spec_oracle.sv` | clean |
| 1.5 | `yosys -q -p 'read_verilog -sv -formal spec_pattgen/pattgen_spec_oracle.sv; synth -top pattgen_spec_oracle; stat'` | 172 flip-flops, 1908 cells (defaults) |
| 1.6 | as 1.5 with `chparam -set PREDIV_W 2 pattgen_spec_oracle;` before `synth` | 135 flip-flops |
| 1.7 | as 1.5 with `chparam -set PREDIV_W 4 pattgen_spec_oracle;` | 245 flip-flops |
| 1.8 | as 1.5 with `chparam -set PREDIV_W 2 -set LAT_MAX 2 -set STRICT 1 pattgen_spec_oracle;` | 96 flip-flops |

State scales with the latency tracker: `DEPTH = LAT_MAX + 2^PREDIV_W` stages of 8 bits and one
hypothesis bit per latency `LAT_MIN .. DEPTH`. Defaults: `DEPTH = 11`, 12 tracked latency
hypotheses and 1 untracked reading (`L > DEPTH`). Revision 1 had 4 hypotheses and 91 flip-flops
with a fixed latency bound of 3.

## 2. Documentation self-test

Command: `python3 spec_pattgen/pattgen_spec_model.py`. Result: `69/69 checks passed`,
`SELFTEST OK`.

| Id | Documentation example | Check | Result |
|----|-----------------------|-------|--------|
| D1 | README (master) pre-divider figure, rows div = 0..3 | model `pcl` equals each row sampled once per clock (`polarity = 1`, latency 0); the complement with `polarity = 0` | 8/8 |
| D2 | `f_pcl = f_clk / (2 (CLK_RATIO+1))`, "minimum ratio: 2" | period and 50% duty for CLK_RATIO in {0, 1, 2, 5, 9} | 5/5 |
| D3 | Programmer's guide polarity figure, both channels | exact reproduction at one column = one half period of 1, 2, 3 clocks, latency 0, disabled `pcl` = `polarity`; accepted by the oracle; `pda` changes only on the documented edge; both versions | 36/36 |
| D4 | Programmer's guide inactive-level figure, columns 2..13 | exact reproduction by the default reading (latency 1, register levels, `prediv = 0`) with no silent id; both versions; pins stay inactive after disable | 7/7 |
| D5 | LEN = 15 gives 16 bits; REPS = 0, 29, `10'h3ff` give 1, 30, 1024 transmissions without gaps | bit sequence, pulse count, inactive tail | 6/6 |
| D6 | lower register first, LSB first | 64-bit pattern | 1/1 |
| D7 | completion sentence of both theory-of-operation versions | register levels accepted in both; `pda = 0`, `pcl = polarity` accepted in earlgrey with S-03, S-04 and rejected in master with REQ-07 at the first cycle after the END window | 4/4 |
| D8 | canonical trace format | round trip with the two opaque columns; `judge_trace` | 2/2 |

D3 and D4 read the two figures with different column units (half period, clock cycle at
`prediv = 0`). Both are one half period; the inactive-level figure equally supports a latency of
`PREDIV + 1` cycles (`ambiguities.md` A-01), which the specification layer admits.

## 3. Audit probes

Run by `python3 spec_pattgen/test_oracle_equiv.py` (section "2. audit probes"), in SV and Python,
both documentation versions, 28/28 PASS. The probes are reconstructed from the descriptions in
`AUDIT_01.md` section 4. "Default" is the outcome under default parameters; "STRICT" under
`STRICT = 1`. Silent ids are those of master; earlgrey differs only where noted.

| Probe | Audit item | Default | STRICT |
|-------|-----------|---------|--------|
| W6a latency 4, `prediv = 1` | 4.1 | clean; S-01, S-06, S-09, S-11 | violation |
| W6a2 latency 6 = one half period, `prediv = 5` | 4.1 | clean; S-01, S-06, S-11 | violation |
| W6k first half period lengthened by 3 | 4.1 | clean; S-01, S-06, S-11 | violation |
| W6d pattern continues 4 cycles after disable | 4.2 | clean; S-05, S-12 | REQ-12 |
| W6d2 pattern continues 5 cycles after disable | 4.2 | clean; S-05, S-12 | REQ-12 |
| W6b done 12 cycles after completion | 4.3 | clean; S-06 | REQ-14 |
| W6e pins reach the inactive levels at line 3 | 4.4 | clean; S-02, S-08 (earlgrey: S-02, S-03) | REQ-08 at line 2 |
| W6c one further cycle of pattern before the inactive levels | 4.5 | clean; S-10 (earlgrey: S-04) | REQ-07 |
| W6f `pda` one cycle after the `pcl` edge | 4.6 | clean; S-10, S-11 | REQ-03 |
| W6j latency cycles show `pcl = polarity` | 4.7 | clean; S-01, S-02, S-06, S-11 | REQ-08 |
| W6i done rises after a halted pattern | 4.8 | clean; S-06 | REQ-13 |
| W6g done in the last active cycle | 4.9 | clean; S-06 | REQ-13 |
| W6g2 done two cycles early | 4.9 | REQ-13 | REQ-13 |
| W6l `prediv = 256` | 4.10 | `cfg_oob = 1`, no verdict | `cfg_oob = 1`, no verdict |

W6g2 stays a specification violation (REQ-13, class R); the audit did not ask for a change
(4.9). W6l cannot be judged in either mode; the condition is now visible on `cfg_oob`.

## 4. SV against Python

4.1 Command: `python3 spec_pattgen/test_oracle_equiv.py` (`--n 120 --seed 1`, Icarus Verilog,
several minutes). Result: `EQUIV OK`, 10836 random traces plus the probes, 0 failures. Six
parameter sets, each under both documentation versions:

| Set | Parameters |
|-----|------------|
| P0 | defaults |
| P1 | `STRICT=1` |
| P2 | `LAT_OPEN=0, DONE_MAX=3, CHECK_STICKY=1, PREDIV_W=2` |
| P3 | `LAT_MIN=LAT_MAX=LAT_DEF=1, LAT_OPEN=0, DIS_MAX=DIS_DEF=1, SETTLE=0, END_MAX=0, PDA_LAG=0, DONE_EARLY=0, PREDIV_W=1` |
| P4 | `LAT_MIN=1, LAT_MAX=2, LAT_DEF=2, DIS_MAX=4, DIS_DEF=0, SETTLE=3, END_MAX=2, PREDIV_W=2` |
| P5 | `STRICT=1, LAT_DEF=2, DIS_DEF=0, SETTLE=0, PREDIV_W=2` |

4.2 Counts for P0, master / earlgrey:

| Kind | Requirement | Traces | Spec violations |
|------|-------------|--------|-----------------|
| ACCEPT | one admissible reading drawn at random (latency 0 .. `DEPTH+4`, level choices, latency-interval level, one settling change, END window, `pda` lag, disable latency 0..8, done offset); must be accepted | 120 / 120 | 0 / 0 |
| FLIP | one determined pin inverted; first violation at that cycle | 119 / 95 | 119 / 95 |
| FLIPDC | one undetermined pin inverted; agreement only | 120 / 120 | 34 / 30 |
| DONE_EARLY | `intr_done` high before `enable`; REQ-13 at that cycle | 103 / 105 | 103 / 105 |
| RANDOM | random pins; agreement only | 120 / 120 | 120 / 117 |
| NOISE | legal trace with a random burst; agreement only | 120 / 120 | 84 / 71 |
| MIX | two readings spliced; agreement only | 120 / 120 | 49 / 42 |
| EXCL_REEN | second rise of `enable`; no verdict change afterwards | 53 / 53 | 0 / 0 |
| EXCL_PREDIV | `prediv >= 2^PREDIV_W`; `cfg_oob`, no verdict | 40 / 25 | 0 / 0 |

In every parameter set every ACCEPT trace is accepted, every FLIP trace is rejected at the
flipped cycle, and SV and Python agree on every cycle. P2 additionally: DONE_LATE 67 / 71, all
REQ-14 at the deadline. Under `STRICT` (P1, P5) the ACCEPT trace is the default reading.

4.3 Compared per cycle for every trace: `exp_valid`, `exp_pcl`, `exp_pda` (during the cycle);
`spec_viol`, `req_viol`, `silent_viol`, `silent_id`, `cfg_oob` (after the cycle).

4.4 Coverage of identifiers: REQ-01..REQ-15 and S-01..S-12 were each reported at least once.

4.5 Sensitivity of the test. Six single-line mutations of the SV were run with
`PATTGEN_ORACLE_SV=<mutant> python3 spec_pattgen/test_oracle_equiv.py --n 12`; each was detected.

| Mutation | Failures |
|----------|----------|
| post-disable rule A removed from the violation condition | 6 |
| `pda` lag admits the wrong previous bit | 203 |
| untracked reading never killed | 190 |
| silent id S-10 replaced by S-11 at completion | 8 |
| pre-enable second change reported as REQ-08 | 25 |
| END window removed | 82 |

## 5. Limits of this evidence

5.1 Sections 3 and 4 show that two implementations by one author agree. They do not show that
either agrees with the documentation; only section 2 bears on that.

5.2 The model and the oracle were not run against any RTL, testbench or checker model. No
property of the oracle was proven formally in revision 2.

5.3 The audit probes are reconstructions from the audit's prose; the audit's own trace files
were not available.

5.4 Parameters that still bound the specification layer: `END_MAX` (default 1), `PDA_LAG`
(default 1), `DONE_EARLY` (default 1), `LAT_MIN` (default 0). A finding that is REQ-07 within a
few cycles of completion, or REQ-03 at a slot boundary, is to be re-run with `END_MAX` widened
before it is reported as a specification violation. Findings that carry only S-ids are not
specification violations.

5.5 Blind spots of the default specification layer are listed in `requirements.md` section 10:
with `LAT_OPEN = 1`, a trace whose pins stay inside the inactive sets for `DEPTH + 1` cycles
after `enable` is not judged further (S-09, `exp_valid = 0`); `LAT_OPEN = 0` removes this at the
price of a specification bound `L <= max(LAT_MAX, PREDIV + 1)`.

# PATTGEN RTL trace harness

Date: 2026-11-23. Scope: OpenTitan PATTGEN, channel 0, scenario of `harness/pattgen/INTERFACE.md`.
Evidence labels follow `AGENTS.md` Section 3.1. Every command is run from the repository root.

## 1. Files

| File | Content |
|---|---|
| `pattgen_rtl_wrap.sv` | Wrapper around the real, unmodified `pattgen_core`. Header comment: structure, write timing, write order with citations. |
| `trace_tb.sv` | Verilator testbench; writes one line per cycle `<enable> <intr_done> <pcl> <pda>`. |
| `run_rtl.py` | Cached build and run; variants `master`, `eg`, or a mutant directory under `mutants/`. |
| `check_sv2v.py` | Equivalence of the sv2v 0.0.13 translation (Icarus) with the original (Verilator). |
| `ptrace.py` | Re-export of `tools/pattgen_trace.py` plus column indices; local fallback implementation. |
| `fetch_eg_prims.sh` | Recreates `third_party/opentitan_eg_pattgen/hw/ip/prim/rtl` with `git show 5f6c2406:...`. |
| `mutants/<name>/` | Replacement `pattgen_chan.sv` / `pattgen_core.sv` and `base.txt` (`master` or `eg`). No mutant is registered. |

`tools/pattgen_trace.py` (written by another agent) did not exist when this harness was first
written and appeared later in the same session (2026-11-23). `ptrace.py` now re-exports it and
adds the column indices; its local implementation of `INTERFACE.md` Section 4 is used only if the
import fails. Both implementations read and write the same files (verified: the traces of
Section 6 were written by one and read by the other).

## 2. Design under simulation

| Component | Source | Status |
|---|---|---|
| `pattgen_core`, `pattgen_chan`, `pattgen_ctrl_pkg`, `pattgen_reg_pkg` | `artifacts/opentitan_pattgen/<version>/rtl/` | Real, unmodified. |
| `prim_intr_hw`, `prim_subreg`, `prim_subreg_arb`, `prim_subreg_pkg`, `prim_mubi_pkg`, `prim_assert.sv` | master: `third_party/opentitan/hw/ip/prim/rtl`; eg: `third_party/opentitan_eg_pattgen/hw/ip/prim/rtl` (extracted at 5f6c2406) | Real, unmodified. |
| Channel-0 register fields | One `prim_subreg` instance per field in the wrapper, with the parameters of `pattgen_reg_top.sv` | Real primitive; instantiated by the wrapper, not by `pattgen_reg_top`. |
| `pattgen_reg_top`, `tlul_adapter_reg`, TL-UL integrity, alert sender, `pattgen.sv` | not instantiated | Replaced by the write schedule of the wrapper. |
| Channel-1 register fields, `INTR_TEST`, `ALERT_TEST` | constant 0 (reset values) | Not exercised. |

Verified facts about the sources:

1. `rtl/pattgen_reg_pkg.sv` and `rtl/pattgen_reg_top.sv` are checked in upstream for this IP.
   The master artifacts are byte-identical to `third_party/opentitan/hw/ip/pattgen/rtl`
   (`diff -rq`); the earlgrey artifacts are byte-identical to
   `git -C third_party/opentitan show 5f6c2406:hw/ip/pattgen/rtl/<file>` for `pattgen_reg_pkg.sv`,
   `pattgen_reg_top.sv`, `pattgen_chan.sv`, `pattgen_core.sv`.
2. Not done: regeneration of the two register files with `regtool.py -r` (the generator needs
   Python modules that are absent from `third_party/regtool-venv`).
3. `pattgen_reg_top.sv` contains no `prim_reg_cdc`: PATTGEN has one clock.
4. `pattgen_core` reads only the `.q` outputs of the register fields, plus `intr_test.*.q/.qe`.
   Every `.qe` of a `prim_subreg` is unconnected in `pattgen_reg_top.sv`.
5. The two versions of `pattgen_chan.sv` differ in comments and in the factoring of one
   expression (`prediv_clk_rollover`); the earlgrey `prim_subreg` has no `reinit_i` port (the
   wrapper selects the port list with the macro `PATTGEN_EG`).

## 3. Write order and timing

The header of `pattgen_rtl_wrap.sv` is the binding statement. Summary:

| `we` in cycle | Register | Sequence source (`pattgen_base_vseq.sv`; M master, E earlgrey) |
|---|---|---|
| 0 | `INTR_ENABLE` = all ones | M:134, E:77 |
| 2 | `SIZE` | M:218, E:110-112 |
| 4 | `PREDIV_CH0` | M:219, E:113 |
| 6 | `DATA_CH0_0` | M:220, E:114 |
| 8 | `DATA_CH0_1` | M:220, E:115 |
| 10 | `CTRL` (polarity, inactive levels, enable 0) | M:221-224, E:116-120 |
| `en_at` - 1 | `CTRL` (enable 1) | M:253, E:175 |
| D + `clr_lag` - 1 | `INTR_STATE` W1C | M:304, E:223 |
| D + `dis_lag` - 1 | `CTRL` (enable 0) | M:306, E:224 |

1. A field written with `we` in cycle *t* carries the new value from line *t*+1
   (`prim_subreg.sv:58-65`). The first line with `enable` = 1 is `en_at`.
2. D is the first line with `intr_done` = 1. Measured in 480 completed runs (both versions,
   `check_sv2v.py`): D = `en_at` + 2 (PREDIV+1)(LEN+1)(REPS+1) + 1.
3. Consecutive writes are two cycles apart, the minimum of `tlul_adapter_reg`. The real bench is
   slower; the design is insensitive to the difference because the channel latches its
   configuration in every cycle with `enable` = 0 (`pattgen_chan.sv:59-66`).
4. Lower bounds from the bus protocol, by reading (hypothesis; test: simulation of the full
   bench): `clr_lag` >= 3, `dis_lag` >= `clr_lag` + 2.

## 4. Commands

| Purpose | Command |
|---|---|
| Master trace | `.venv/bin/python rtl_harness/pattgen/run_rtl.py --out build/pattgen_examples/h1.txt --clr-lag 3 --dis-lag 5 prediv=0 len=3 reps=1 data=0xA` |
| Earlgrey trace | add `--variant eg` |
| sv2v check | `.venv/bin/python rtl_harness/pattgen/check_sv2v.py --variant master --n 300` (and `--variant eg`) |
| Recreate earlgrey prims | `bash rtl_harness/pattgen/fetch_eg_prims.sh` |

`run_rtl.py` flags:

| Flag | Default | Meaning |
|---|---|---|
| `--out PATH` | required | Trace file (canonical format). |
| `--variant` | `master` | `master`, `eg`, or a mutant name. |
| `--n-cycles` | 0 | Lines recorded; 0 selects `en_at` + duration + lags + 12. |
| `--en-at` | 16 | First line with `enable` = 1; minimum 12. |
| `--clr-lag` | 0 | `intr_done` is cleared this many lines after it rose; 0 = never. |
| `--dis-lag` | 0 | `enable` falls this many lines after `intr_done` rose; 0 = never. |
| `key=value` | all 0 | `prediv len reps data polarity inact_pcl inact_pda`. |

Builds are cached in `build/pattgen_rtl_<variant>/` (about 1 MB each).

## 5. sv2v equivalence

1. Result (verified, 2026-11-23): `check_sv2v.py --variant master --n 300 --seed 1` and
   `--variant eg --n 300 --seed 1` each report 300/300 configurations identical on all four
   columns. The random space covers PREDIV 0..7, LEN 0..63, REPS 0..5, five data classes, both
   polarities, all four inactive-level combinations, `en_at` 12..29, `clr_lag` and `dis_lag`
   including 0, and 20% of runs truncated before completion.
2. The four trace columns are outputs of `pattgen_rtl_wrap`. The wrapper contains no hierarchical
   reference, so nothing a checker or oracle observes depends on Yosys resolving one.
3. The translated files are `build/pattgen_sv2v_check/pattgen_rtl_flat_<variant>.v` (about 1040
   lines). Yosys 0.71 reads the master file (`read_verilog -sv; hierarchy -top pattgen_rtl_wrap;
   proc`) without error. Not checked: a formal run on it.

## 6. Hand check against the documentation

Documentation used: `artifacts/opentitan_pattgen/master/doc/theory_of_operation.md` and
`data/pattgen.hjson` (pcl frequency = f_clk / (2 (CLK_RATIO+1)); `LEN` and `REPS` are "minus 1";
`pda` is `data[bit_cnt]` with `bit_cnt` counting from 0 and advancing on the falling edge of
`pcl_int`; polarity 0: `pda` changes on the falling edge of `pcl`, polarity 1: on the rising
edge; at the end `pda` and `pcl` take the inactive levels and an interrupt event is raised).
The traces below are the master RTL; the earlgrey RTL gives byte-identical files for all three.

### 6.1 `prediv=0 len=3 reps=1 data=0xA polarity=0` (`--clr-lag 3 --dis-lag 5`)

```
line      0         1         2         3         4
          01234567890123456789012345678901234567890123456789
enable    00000000000000001111111111111111111111000000000000
intr_done 00000000000000000000000000000000011100000000000000
pcl       00000000000000000010101010101010100000000000000000
pda       00000000000000000001100110011001100000000000000000
```

| Property | Expected from the documentation | Observed |
|---|---|---|
| pcl period | 2 (0+1) = 2 cycles | 2 (lines 17-32) |
| Number of bits | (3+1) (1+1) = 8 | 8 pcl pulses |
| Bit order | data[0..3] = 0,1,0,1, twice | pda per 2-cycle slot: 0,1,0,1,0,1,0,1 |
| pda changes on | falling pcl edge | lines 19, 21, ... (pcl 1 -> 0) |
| End | pins to inactive level 0, interrupt | line 33: pcl = pda = 0, intr_done = 1 |

### 6.2 `prediv=2 len=2 reps=0 data=0x5 polarity=1` (`--clr-lag 3 --dis-lag 5`)

```
enable    0000000000000000111111111111111111111111000000000000
intr_done 0000000000000000000000000000000000011100000000000000
pcl       0000000000000000011100011100011100000000000000000000
pda       0000000000000000011111100000011111100000000000000000
```

| Property | Expected | Observed |
|---|---|---|
| pcl period | 2 (2+1) = 6 cycles | 6 |
| Number of bits | (2+1) (0+1) = 3 | 3 |
| Bit order | data[0..2] = 1,0,1 | 1,0,1, six cycles each |
| pcl inverted | high first half, low second half | 1,1,1,0,0,0 per bit |
| pda changes on | rising pcl edge | lines 23, 29 (pcl 0 -> 1) |
| End | line 16 + 18 + 1 = 35 | intr_done rises on line 35 |

### 6.3 `prediv=1 len=0 reps=2 data=0x1 polarity=0 inact_pcl=1 inact_pda=1` (`--clr-lag 4 --dis-lag 8`)

```
enable    0000000000000000111111111111111111111000000000000
intr_done 0000000000000000000000000000011110000000000000000
pcl       0000000000000111100110011001111111111111111111111
pda       0000000000000111111111111111111111111111111111111
```

| Property | Expected | Observed |
|---|---|---|
| pcl period | 2 (1+1) = 4 cycles | 4 |
| Number of bits | (0+1) (2+1) = 3 | 3 pcl pulses |
| Data | data[0] = 1, three times | pda = 1 on lines 17-28 |
| Idle levels | 1 before enable (after the CTRL write) and after the end | 1 from line 13 to 16 and from line 29 |
| Clear and disable | intr_done falls 4 lines after it rose; enable falls 8 lines after | lines 33 and 37 |

Observation recorded as fact, not as a finding: in 6.1 the second (low) half of the last pcl
period is not distinguishable from the idle level, and in 6.3 the final high half-period merges
into the idle level. The documentation does not state how the last half-period ends.

## 7. Limits

1. The register file is driven at the `prim_subreg` boundary. Bus-level behaviour (TL-UL
   protocol, integrity, address decoding, `reg_error`) is outside the harness.
2. One channel, one pattern per trace. `enable` rises once and falls at most once.
3. Writes during an active pattern, `INTR_TEST`, and reset during a pattern are not exercised.
4. `run_rtl.py` builds with `-Wno-fatal -Wno-WIDTH -Wno-UNOPTFLAT`. A `-Wall` lint of the two
   harness files reports only `PINCONNECTEMPTY` (unconnected `qe`, `ds`, `qs` of `prim_subreg`).
5. Non-zero inactive levels with the scoreboard enabled, and the master sequence's treatment of
   `INACTIVE_LEVEL_PDA` (wrapper header, item 4), lie outside what the regression produces.

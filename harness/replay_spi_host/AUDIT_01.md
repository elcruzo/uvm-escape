# AUDIT_01: independent examination of the SPI Host replay engine

Date: 2026-11-24. Examiner: independent. Subject: `harness/replay_spi_host/` (`README.md`,
`SETTLED.md`, `replay.py`, `batch.py`, `validate.py`, `validation/RESULTS.txt`, `patches/`,
`common/`, `master/`, `eg/`) and its use of `rtl_harness/spi_host/`. Companion audit of the
checker ports: `checker_models/spi_host/AUDIT_01.md` (rules written down from the source, scenario
table, differential test, flags). Nothing under `spec_spi_host/` was read. No audited source or
result file was edited. **Side effect, disclosed:** `validate.py` has no output-directory option and
re-recorded the 104 RTL traces of `validation/traces/master/` in place (Section 9). No git command
was run; `third_party/opentitan` was read as files only. Scratch:
`build/audit_spi/` (files `xa_*`), including two private instrumented builds
(`xa_build_master/`, `xa_build_eg/`).

Citation keys: `mS`, `eS` = `dv/env/spi_host_scoreboard.sv`; `M` = `spi_agent/spi_monitor.sv`;
`A` = `spi_agent/spi_agent_cfg.sv`; `mT`, `eT` = `dv/tb.sv`; `mV`, `eV` =
`dv/env/seq_lib/spi_host_base_vseq.sv`; `mA`, `eA` = `dv/sva/spi_host_data_stable_sva.sv`; `B/` =
`third_party/opentitan/hw/dv/sv/`; `RTB` = `common/replay_tb.sv`.

## 1. Verdict

**Fit with listed corrections** as the ground-truth executor for scenario v1 (Section 11).

1. The build compiles the original monitor, scoreboard, items, agent and interface from the
   artifact directory; the one patch is never executed.
2. No stub was found to create or mask a scoreboard report on a trace that the unmodified RTL can
   produce. Three stand-ins differ from the bench in what they can carry (status columns, resolved `sio`,
   chip-select lines above `NumCS`); each is listed with its effect.
3. Q3, Q6 and Q9 were re-derived from the source and reproduced with an instrumented build. Q4
   was reproduced for this engine; the experiment cited for its order-independence does not
   discriminate (Section 6).
4. The bench time unit, on which Q9 rests, is stated by no file of the working tree (Section 7).

## 2. Build integrity

Source: `build/spi_host_replay_<version>/Vreplay_tb__ver.d`, `build.log`; executables newer than
every source file.

| Check | master | earlgrey |
|---|---|---|
| Files read from `artifacts/opentitan_spi_host/<version>/` | 19, by path | 18, by path |
| `spi_agent_cfg.sv` | read once, from `build/.../patched/`; `diff` against the artifact: lines 139 and 143 only | same |
| Replica `spi_host_env_pkg.sv` against the artifact | header comment; coverage include replaced by the stub; 3 include lines removed | same, and `LIST_OF_ALERTS[NUM_ALERTS]` |
| Replica `spi_agent_pkg.sv` against the artifact | header comment; `seq_lib/spi_seq_list.sv` include removed | same |
| Harness files read | 13 (`common/` 8, `master/` 4, `gen/` 1) | 12 |
| Base classes | `third_party/opentitan/hw/dv/sv` (checkout) | 38 files from `third_party/opentitan_eg_spi_host/`; their identity with commit 5f6c2406 was **not verified** (no git command was permitted) |
| `--timescale` | `1ns/1ps` | `1ns/1ps` |
| `` `timescale ``, `timeunit` in artifact `dv/`, `spi_agent/` and in `B/` | 0 hits (`grep -rn`) | 0 hits |

## 3. The patch to `spi_agent_cfg::swap_byte_order`

| Evidence | Result |
|---|---|
| Call sites (`grep -rn swap_byte_order` over the artifacts, `B/`, and the harness) | `spi_device_driver.sv` master :76, :116; earlgrey :84, :124. No other caller. |
| Reaching them | Both lie in `send_rx_item` / `send_flash_item`, called from `get_and_drive` after `seq_item_port.get_next_item` returns, and are guarded by `cfg.byte_order`. The replay starts no agent sequence. `spi_host_driver` is not built (device mode). |
| Instrumented run | Private build with `$display` in `swap_byte_order` and after `get_next_item` (no other change to those files). master: 160 runs (40 scenarios, 120 RTL-derived traces); earlgrey: 190 runs. `AUDIT_SWAP_CALLED` = 0, `AUDIT_DEVDRV_ITEM` = 0 in every run. |

Status: the patch is not executed in the slice. Confirmed.

## 4. Stubs: can a semantic difference create or mask a mismatch?

| Stub | Finding | Effect on a verdict |
|---|---|---|
| `csr_utils_pkg::csr_rd` (backdoor from the trace) | Read sites: `mS`:404 (every iteration of the `check_csaat` loop; iterations 0 and 1 in the time step of the last sampling edge, then one per line), `mS`:434 (value unused), `mS`:609 / `eS`:354 (`status.active` at the CONTROL write; coverage and the software-reset branch only). The original backdoor path is a zero-time function (`B/csr_utils/csr_utils_pkg.sv`:345-349, 387-419); the stub is zero-time. `replay_status` is a nonblocking assignment at the clock edge, the region of the register flops; the RTL harness records `u_reg.status_*_qs`. | **The trace can supply values the DUT cannot have.** Only `txstall` and `rxstall` are used. One line with either bit set, between *s* and *s*+`num_times`-2, sets `stall_flag`, which is never cleared (`mS`:397, 413-431): the trail bound disappears. Executed: trail +1 with `st_txstall` = 1 on line *s*+1 is ACCEPTed by master; trail +4 likewise. The unmodified RTL never sets the bits in the slice (Q8, reproduced: 0 of 104, 0 of 24). The replay reports such a trace under `off_regression` (R4) only. The verdict is faithful to the classes; the trace is not producible by the bench. |
| Resolved `sio` (`replay.py::resolve_sio`, `RTB`:127-133) | Bench: `sio[i]` = `sd_o[i]` when enabled, else pull-up 1; line 1 may be driven by the device agent (`mT`:104-110). With `sd_en[i]` = 0 the bench has no high-Z at the monitor (pull-ups), so the 2-state value 1 is exact. With contention (IP and device both driving line 1) the bench has X: `M`:176-178 reports and an X sample enters `plain_data_q`. The trace format has no device-drive column, so contention cannot be expressed; the replay takes `sd_o` and sets `wiring_ok` = false when `sd_i` differs. | No effect on a trace with `wiring_ok` = true. A trace with `wiring_ok` = false is replayed on pins the trace does not contain; port and replay then read different data. Such traces must not be used as witnesses. `spi_if.sck` is 0 instead of Z before `OUTPUT_EN`: no thread waits on `sck` before the first falling edge of CSB (`M`:50; `mS`:145, 317). |
| `spi_host_fsm_if` | One member `fast_mode` = 0; read at `mS`:114, 147, 363. Set to 1 by `spi_host_upper_range_clkdiv_vseq` only. | None in the slice. |
| `clk_rst_if` | `cb`, `wait_clks` as `repeat (n) @cb`: identical text to `B/common_ifs/clk_rst_if.sv`:104-113. | Decides Q3; Section 6. |
| `cip_base_scoreboard`, `tl_agent` | One TL thread, three FIFOs, D before A; TL error, integrity, memory and alert checks absent. Read path of the scoreboard (`mS`:748-801) contains no check. Sequence STATUS polls are not issued by default. | None on the checks of the slice. |
| Coverage, agent `seq_lib`, sequences | `en_cov` = 0; coverage reads of STATUS (`mS`:516-520, 556-561) absent. | None. |
| Chip-select lines above `NumCS` (earlgrey) | `eT`:106 drives `spi_if.csb[0]` only; `csb[1]` is X in the bench. The replay ties it to 1. Re-derived: `M`:50, `eS`:205 and `spi_if.sv`:57, 67, 74 behave the same for X and 1; `spi_monitor::monitor_ready_to_end` (`M`:417-423) does not: `ok_to_end = (csb == '1)` is X, hence 0, after the first event on `csb` in the bench, and toggles in the replay. `README.md` Section 7 item 4 discloses this exception; the comment at `RTB`:137-138 ("every reader") does not. | End-of-test hand-shake only, which the replay replaces by `check_phase` after `eot`. No effect on a scoreboard report. The end of test of the real earlgrey bench remains unsettled (SETTLED.md Section 5 item 3). |

Termination.

| Event | Bench | Replay | Verdict |
|---|---|---|---|
| `uvm_fatal` | simulation ends in the statement | the thread runs on to its next suspension, then the run ends | equal. Counter artefact: after an RX report the engine counts the whole word plus the listed bytes (`n_compared` 10 for 6, 11 for 7, 18 for 4 in the examiner's scenarios; 131 traces of the differential). |
| `uvm_error` (`mS`:123) | ends the test: `max_quit_count` = 1 (`B/dv_lib/dv_base_test.sv`:14, 115-116) | continues to `eot` | equal (REJECT is sticky). Reports and counters after the first error do not exist in the bench. |

## 5. Start-up and action order

| Question | Finding |
|---|---|
| Reset branch | `dv_base_scoreboard::monitor_reset` (`B/dv_lib/dv_base_scoreboard.sv`:32-48): `if (!rst_n)` is not taken for Z or X; `@(rst_n)` fires; the branch is taken at 0, and `reset()` runs after the rising edge. Once per reset. The bench applies one reset (`B/dv_lib/dv_base_vseq.sv`:64, 76-79; no `apply_reset` in `smoke`, `tx_rx`). The replay starts `rst_n` at 1, then 0, then 1. Instrumented: `spi_host_scoreboard::reset` executed exactly once in 160 of 160 (master) and 190 of 190 (earlgrey) runs, at 38 ns. The claim of FIDELITY.md 7.1 holds. |
| Thread restart | master `mS`:82-96: no thread before the release, none restarted. earlgrey `eS`:71-81: threads start at time 0 and restart once at the fall of `rst_n` (X to 0 in the bench, 1 to 0 in the replay); no state exists then. |
| `csr_update(CONTROL)` | `B/csr_utils/csr_utils_pkg.sv`:137 returns when `!csr.needs_update()`. `mV`:372-376, `eV`:240-244 set `spien` = 1 and `output_en` = 1; reset values 0 (`data/spi_host.hjson`, CONTROL bits 31 and 29). Never skipped in the first call after a reset. The claim of FIDELITY.md 7.3 holds for the slice. A second call of `program_spi_host_regs` with unchanged watermarks is skipped; outside the slice. |
| Statement order | Preamble actions on lines -20, -17, -14, -11, -8, -5 (A items) and -4 (`update_spi_agent_regs`), the order of `mV`:353-362 / `eV`:221-230. Each action has its own clock cycle; D items one line after their A item; the agent update follows the last D item. `TXDATA`, `COMMAND`, `RXDATA` items are placed by the trace, one line each. The PATTGEN defect (writes in one time step) is absent. |
| Limit | The preamble has one fixed placement (3 cycles between accesses). The only checker state that depends on it is the thread start of master at the CONTROL write, 17 lines before line 0. A variation was not available and was not tested. |
| Thread start (Q1) | Instrumented master: `check_csn_lead` evaluates the first falling edge in every run (224 evaluations), `check_csn_idle` and `check_csaat` act. Confirmed. |

## 6. The settled questions

Re-derivation from the source, then execution. Instrumented build: `$display` only, in private
copies of `spi_host_scoreboard.sv` and `spi_monitor.sv` placed first in the include path.

| Q | Derivation | Execution | Finding |
|---|---|---|---|
| Q3 | The thread that forks `check_csaat` is woken by the nonblocking update of `sck` (Active region after NBA). It reaches `@cb` in the same time step. IEEE 1800-2017 14.13 triggers the clocking-block event in the Observed region, after the Active/NBA iteration has emptied. The first `wait_clks(1)` returns in that time step. Final check reads line *s*+`num_times`-1. | Instrumented, trail +1 trace: iteration 0 and iteration 1 both at 1047000 ps; iterations 2, 3 at +10, +20 ns; final check at 1082000 ps, CSB 0, fatal. 32 boundary traces (`xa_tps.py`): RTL raises CSB on line *s*+(`csntrail`+2)(`clkdiv`+1) in all 8 configurations and is ACCEPTed; one line later is REJECTed `:447`. `validate.py master`: 12 of 12. | **Confirmed. No slack on the trail window**, both `CPHA`. Determined by the standard, not by this simulator. The control build `nocb` was not rebuilt. |
| Q4 | `M`:131-133 reads `sio` after the wake-up on `sck`. In the engine `sck` and `sio` are flops updated in one NBA region, so line *i* is read. | `sd_o[0]` delayed by one line on 2 fresh traces per version (data changes on the sampling line): bytes correct, ACCEPT, with and without `--drv-sio-first`. `validate.py`: 4 modes. | **Confirmed for this engine.** The `--drv-sio-first` control has no power: both orders are nonblocking assignments of one `always` block, read by a process that runs after the NBA region. In the bench the race is between the continuous assignments `mT`:104 (`spi_if.sck`) and `mT`:108 (`sio[i]`) and the wake-up of the monitor; the engine has no counterpart. SETTLED.md 3.3 item 2 should not cite "both orders" as evidence. Its label "race-dependent in the real bench" is correct. |
| Q6 | A `#` delay that ends at a clock edge resumes in the Active region of that time; the DUT outputs change in the NBA region. The old value is read for every order of the Active events. | Two commands back to back, `clkdiv` = 0, `csnidle` = 2 (even samples end on edges): RTL fall on line *r*+3 ACCEPT; one line earlier REJECT `:125`, samples 4 and 5 read CSB 0 at +25 and +30 ns. `validate.py`: `clkdiv` = 1, `csnidle` in {0, 2}. | **Confirmed.** Determined by the standard. |
| Q9 | `mS`:153, 163 take `$time`; `mS`:173 divides by `spi_clk_half_period` in ps (`mS`:487). With a 1 ns unit the quotient is below 1 for less than 1000 (`clkdiv`+1) cycles. | Instrumented: `start=407 end=442 half=10000 q=0` (35 ns over 10000). 224 lead evaluations, quotient 0 in all that reach `mS`:173. `TIMEUNIT_PROBE`: 1448 at 1448000 ps. | **Confirmed for the engine.** For the bench see Section 7. |

Other answers: Q1 Section 5; Q7, Q8, Q10 to Q13 reproduced by `validate.py master --no-controls`
(identical summary lines to `validation/RESULTS.txt`). Q5 remains untested.

## 7. Q9: the time unit of the real bench

1. No file under `artifacts/opentitan_spi_host/<version>/dv/`, `spi_agent/`, or under `B/`, or
   under `hw/ip/prim/rtl` and `hw/ip/tlul` of the checkout, contains `` `timescale ``, `timeunit`
   or `timeprecision` (0 hits). `mT`:140 sets `$timeformat` only.
2. The unit of `spi_host_env_pkg` in the bench is therefore the simulator default, set by the
   tool flow: `dv/spi_host_sim_cfg.hjson`:27-28 imports
   `hw/dv/tools/dvsim/common_sim_cfg.hjson`. **That file is not in the working tree**
   (`hw/dv/` holds `sv/` only). The value `timescale: "1ns/1ps"` cited by `SCENARIO.md` Section 2
   item 4 was obtained there by `git grep` on the commit; this audit was not permitted to repeat
   it and did not.
3. Statement. The replay runs at `1ns/1ps`. If the cited value is right, the bench and the replay
   have the same unit and precision, and the lead comparison is vacuous upstream for every lead
   below 2000 SCK half periods. **The examiner has not confirmed the bench value from a file.**
4. Corroboration that does not use the file: with a 1 ps unit the quotient for the unmodified RTL
   at `CPHA` = 0, `csnlead` = 1 is 35000 / 10000 = 3 > 2 (instrumented values), a fatal at
   `mS`:175 on legal traffic. A bench that passes `smoke` with `CPHA` = 0 cannot run at 1 ps.
   This excludes 1 ps; it does not establish 1 ns against, for example, 10 ps or 100 ps
   (quotient 0 for the RTL as well, non-vacuous for long leads).
5. Consequence: every statement "master accepts a lengthened lead" carries this dependency until
   the hjson line is read from the commit by someone permitted to.

## 8. Same-time-step races

"Engine" = Verilator 5.050 as built here. Under IEEE 1800-2017 the order of processes woken in
the Active region by different nets is not defined; in the bench the pins reach `spi_if` through
separate continuous assignments (`mT`:104, 108, 116-118), which adds orders the engine does not
have.

| # | Situation | Engine | What the standard permits | Verdict changes under another legal order |
|---|---|---|---|---|
| R1 | sampling edge on the line of the rising edge of CSB | sampled only in the first wait of `plain_sampling` | `M`:71-73 and `M`:74-76 are woken by different nets; either may run first; the sample is taken or not | Yes: one sample more or less; a byte completes or not (TX compare, end-of-test tally, `n_ignored`). |
| R2 | SCK edge on the line of the falling edge of CSB | seen by no thread | If `spi_if.csb` is updated and the waiting threads run before `spi_if.sck` is updated, monitor, `compare_tx_trans` and `check_csn_lead` see the edge | Yes: an extra first sample shifts every bit (TX mismatch); the lead start edge moves. |
| R3 | second SCK edge after *s* on the line of the rising edge of CSB | thread 3 wins, no report | Thread 2 (`mS`:453-458) may run first and execute `uvm_fatal` before thread 3 ends the fork | Yes: ACCEPT or REJECT `:458`. |
| R4 | start edge of `check_csn_lead` on the line of the rising edge of CSB | `mS`:183 | **Not a race.** Thread 2 needs a further `#` delay (`mS`:162); thread 1 ends in the time step for every order; `disable fork` precedes the end of the delay | No. |
| R5 | `sio` changes on the line of a sampling edge | new value | Old or new value (Section 6, Q4) | Yes: a late launch is accepted or rejected (TX or RX mismatch). |

Further same-step orders examined and found determined by the standard: TL item after pin
threads (clocking block of the TL monitor); backdoor STATUS read after the register update;
`#` delays that end on an edge (Q6); the final check of `check_csaat` against a rise of CSB at
that edge (`clkdiv` = 1).

The unmodified RTL exercises none of R1, R2, R3, R5 (104 of 104 real traces `race_free`,
reproduced). A perturbed or formal trace with a race line has a verdict for this engine only.

## 9. Reproduction

| Item | Command | Result |
|---|---|---|
| Validation | `validate.py master --no-controls --jobs 2`, output redirected to `build/audit_spi/` | 104 of 104 RTL traces ACCEPT. Of the 1761 output lines, 1749 are identical to the master section of `validation/RESULTS.txt` (every per-trace line and every `SUMMARY` line); the other 12 are the Q3 lines, which lack the control-build column. The 4 control-build lines of the authors' file are absent. The run rewrote `validation/traces/master/*.txt` (104 files); no earlier copy exists to compare, and the identical per-trace lines show that the recordings give the same results. `RESULTS.txt` was not touched. |
| sv2v | `check_sv2v.py --variant master --n 25 --seed 77`; same for `eg` | 25 of 25 configurations identical on all 30 columns, each variant |
| Not run | `validate.py eg`; the control builds `ps` and `nocb` (two further Verilator builds per version; replaced by the instrumented build of Section 6) | — |

## 10. Candidate findings (no oracle consulted)

Three fresh RTL recordings per class and version (`build/audit_spi/xa_pert.py`, seed 4242;
configurations (`CPOL`, `CPHA`, `CLKDIV`, `CSNLEAD`, `CSNTRAIL`, `CSNIDLE`) = (1,0,0,3,2,2),
(0,1,1,1,3,3), (0,0,0,1,1,3); two commands; files `build/audit_spi/xa_pert_<v>_<j>_<class>.txt`).
A = ACCEPT, R = REJECT with the report line. Port and replay agree on all 86 runs (80 perturbed, 6 unperturbed).

| Class | master | earlgrey | Lines responsible for an acceptance | Race-dependent |
|---|---|---|---|---|
| SCK half period stretched by one line | A A A | A A A | No period check exists; `M`:131-133 and `mS`:326 act on edges only | No |
| SCK period doubled | R:447, A, R:447 | A A A | as above; the rejections (`CPHA` = 0) come from the stretched half period after the last sample exceeding the trail bound, not from a period check | No |
| Lead shortened by one line | A A A | A A A | master `mS`:173-174 (ns divided by ps; Section 7); earlgrey has no check (`eS`:69-80) | No |
| Lead lengthened by two lines | A A A | A A A | same | No |
| Trail shortened by one line | A A A | A A A | master `mS`:461-465: the rise of CSB ends the check; no lower bound | No |
| Trail lengthened by one line | R:447 x3 | A A A | earlgrey: no check | No |
| Idle shortened by one line | R:125 x3 | A A A | earlgrey: no check | No |
| SCK idle level inverted between transactions (not on CSB-edge lines) | A A A | A A A | `M`:50, `mS`:145, 317: nothing observes SCK while CSB is high | No |
| SCK idle level inverted on every CSB-high line | A A A | A A A | same | **Yes** (R2: SCK edge on the CSB-edge lines) |
| Late launch, one line | A A A | A A A | `M`:133 samples at the edge only; bound checker dead | **Yes** for `CLKDIV` = 0 (change on the sampling line, R5); No for `CLKDIV` = 1 (change half way) |
| Late launch, two lines (`CLKDIV` = 1) | A | A | same | **Yes** (R5) |
| Output enable off between samples | A A A | A A A | `M`:133; pull-up `mT`:106-109; the check on `cio_sd_en_o` is dead | **Yes** (the line returns to the data value on the sampling line, R5) |
| Output enable off for the whole transaction | R:338 x3 | R:219 x3 | — | No |
| same, TXDATA = 0xffffffff | A A A | A A A | pull-up reads 1, `mT`:106-109 | No |

The bound stability checker.

| Version | Source | Execution | Finding |
|---|---|---|---|
| master | `mA`:95, 100: `disable iff (rst_ni)` in both properties | 4 traces (2 RTL, 2 perturbed): bound instance 0 reports, checker clock live (65 changes for 65 of `cio_sck_o`); the same module with `rst_ni` tied low: 40, 40, 40, 21 reports | **Dead**: disabled whenever the design is out of reset. Confirmed. The control instance also reports on unmodified RTL traces (40 on each), so the property with the disable inverted is not a usable reference either. |
| earlgrey | `eA`:43, 54 connect `.sck_o (sck_o)`; the module's port is `cio_sck_o` (`eA`:7); `sck_o` is an implicit, undriven net | same 4 traces: checker clock 1 value change (initialisation) for 65 and 33 of `cio_sck_o`; 0 reports; the control clocked by `cio_sck_o`: 34, 36, 34, 17 | **Dead**: no clock event ever reaches the checker. Confirmed. |

## 11. Corrections

| # | Severity | Correction |
|---|---|---|
| R1 | low | `n_compared` after an RX report is inflated by code that runs after `uvm_fatal` (`RTB` counter of the `mS`:234 message). Count from the mismatch message only, or mark the counter invalid on such runs. |
| R2 | low | `RTB`:137-138: the comment that every reader of `csb[1]` behaves with 1 as with X is false for `M`:417-423 (`README.md` Section 7 item 4 has it right). Correct the comment; keep the end of test of the real earlgrey bench recorded as open. |
| R3 | medium | SETTLED.md Q4 and 3.3 item 2: remove "both orders of the pin-flop assignments" as evidence; the experiment cannot produce the other outcome. Keep the race label. |
| R4 | medium | SETTLED.md Q9 and 3.5 item 3: state that the bench value `1ns/1ps` comes from a file outside the working tree; attach the dependency to every lead finding (Section 7). |
| R5 | medium | Status columns: report a trace with a stall bit set as not producible by the RTL in the slice in the verdict record itself (now only under `off_regression`), because one such line disables the trail check. |
| R6 | low | `README.md` 2.2, termination: state that the bench ends at the first `uvm_error` (`max_quit_count` = 1); reports after it are engine-only. |
| R7 | low | Provide a count option in `validate.py`; record the provenance check of `third_party/opentitan_eg_spi_host/` (38 files) in a results file. |
| R8 | information | `wiring_ok` = false and `race_free` = false must exclude a trace from use as a witness; state it in `README.md` Section 4. |

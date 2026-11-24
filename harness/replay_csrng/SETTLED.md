# CSRNG checker: questions settled by execution

Date: 2026-11-24. Status: **binding** for every CSRNG component of this repository (checker
port, product machine, trace tool, replay engine). This file answers the open items of
`harness/csrng/INTERFACE_CHECKER.md` Sections 6 and 10. Access: checker side; not to be read by
the oracle author.

Every row is "verified": it was produced by the original classes (with the patches of
`README.md` Section 3) in the replay engine, for both versions unless stated, by

```
.venv/bin/python harness/replay_csrng/validate.py master --only settle,patch
.venv/bin/python harness/replay_csrng/validate.py eg --only settle,patch
```

and is recorded in `validation/RESULTS.txt` on the `SETTLE` or `PATCH` line named in the row.
The traces are `validation/traces/<version>/settle_<name>.txt`. "Line *i*" is trace line *i*;
"the edge ending line *i*" is the rising clock edge at which a synchronous model reads line *i*.
Scope: one simulator, Verilator 5.050.

## 1. Summary

| ID | Question | Answer |
|---|---|---|
| Q1 | Line and status of a non-Generate item | Line of the last command word; status pin of that line. |
| Q2 | Sampling of pins that change at the clock edge | The monitors read line *i* at the edge ending line *i*, for pins written at the clock edge and for pins written mid-cycle alike. No delay register. |
| Q3 | `genbits_valid` high on, or rising on, the line of a Generate's last command word | Not captured. The first word that can be captured rises on the following line. |
| Q4 | Acknowledgement on the line of a Generate's last command word | Missed. The Generate stays open until the `glen`-th rising edge or a later acknowledgement. |
| Q5 | Initial expected status | `SUCCESS` (0). |
| Q6 | Initial model state | Uninstantiated, key and V zero. |
| Q7 | Source of `FIPS_FORCE`, `CTRL.FIPS_FORCE_ENABLE` | UVM mirror, set by the start-up writes through `process_tl_access`. |
| Q9 | `arb_idx` line read for a seed handshake on line *i* | Line *i* + 1 (replay stub; derived for the real bench, Section 5). |
| Q10 | Seed and command item in one time step | Same outcome in either order; flagged `race`. A seed that precedes its command is used by the scoreboard. |
| Q11 | Backdoor poll of `CTRL.ENABLE` | Answered from the mirror; a seeded command that arrives while the mirror is not true is skipped by the scoreboard. |
| Q13 | Correct stream accepted, wrong word rejected | Yes, both versions, 100 of 100 and 20 of 20 runs (gate G1). |
| Q14 | Clocking hazard | Section 6. |

## 2. Sampling (Q2)

1. Line *i* is on the pins during clock cycle *i*. Every monitor reads it through its clocking
   block at the rising edge that ends cycle *i*.
2. The replay testbench writes every pin with a nonblocking assignment at the rising edge that
   starts the cycle (as DUT flops and the agents' clocking-block drives do). The clocking blocks
   deliver the value of the cycle that ends, not the new value.
3. Evidence: each `SETTLE` trace was replayed in both drive modes (pins written at the clock
   edge; pins written at the falling edge inside the cycle). Items, statuses, word counts,
   reports and model events are identical in every case (`drive_mid_identical=True` on every
   `SETTLE` line, both versions).
4. Consequence for synchronous models: read line *i* at the edge ending line *i*; no delay
   register on any column.

## 3. When the monitor writes an item, and what it carries

The table is the behaviour of `csrng_monitor::collect_valid_trans` observed in the engine. The
function `ctrace.monitor_twin` implements exactly these rules; its item list (line, status,
number of words) equals the engine's on every RTL and perturbed trace of the validation
(`RESULTS.txt`, line "monitor items against the reading of the original source").

| # | Situation | Item written at the edge ending | Status carried | Words | `SETTLE` / `PATCH` line |
|---|---|---|---|---|---|
| M1 | Command other than Generate, last word on line *i* | line *i* | `rsp_sts` of line *i* | 0 | `Q1_status_lag`, `if_killed_at_once` |
| M2 | Generate, last command word on line *i*: collection starts | | | | |
| M3 | Rising edge of the sampled `genbits_valid` on line *j* > *i* (`gb_valid[j-1]` = 0, `gb_valid[j]` = 1) | | | `gb_bus`, `gb_fips` of line *j* appended; `gb_ready` is not read | `V4_ready_not_read` |
| M4 | `genbits_valid` high on line *i* or earlier and still high: no edge | | | none | `Q3a_valid_high_before_header` |
| M5 | `genbits_valid` rising on line *i* itself | | | none | `Q3b_valid_rises_on_header_line` |
| M6 | `genbits_valid` rising on line *i* + 1 | | | captured | `Q3c_valid_rises_next_line` |
| M7 | Two words on consecutive lines without a low line | | | one word (one edge) | `V4_no_low_line_between_words` |
| M8 | `glen`-th rising edge on line *j* | line *j* | `rsp_sts` of line *j* | `glen` | `if_killed_while_waiting` |
| M9 | `rsp_ack` on a line *k* > *i* before the `glen`-th rising edge | line *k* | `rsp_sts` of line *k* | those captured so far | `V6_ack_before_last_word`, `if_returns_at_ack` |
| M10 | `rsp_ack` on line *i* (the line of the last command word) | not written; the acknowledgement is missed | | | `Q4_ack_on_header_line` |
| M11 | `rsp_ack` and the `glen`-th rising edge on the same line *j* | line *j*, once | `rsp_sts` of line *j* | `glen` | `V5_ack_with_last_rise`, `if_ack_and_last_rise_same_line` |
| M12 | `rsp_ack` two lines wide | first line | | | `if_returns_at_first_ack_line` |
| M13 | Command words transferred while a Generate is open | queued; decoded in the time step in which the Generate item is written; a queued non-Generate command produces its item on that same line with the status of that line | | | `Q4_ack_on_header_line` (two items on one line) |
| M14 | Generate with `glen` = 0 | as M1 | | 0 | `OOG glen_0` |

Notes after `AUDIT_01.md`:

1. M10 is the behaviour of the original code, not of patch P2: the audit derived it from the
   unpatched source and executed the unpatched task (`AUDIT_01.md` Section 3.3.2).
2. M11 depends on the simulator's process order: both fork branches are runnable in that time
   step and IEEE 1800-2017 4.7 does not order them; another simulator may write the item with
   `glen` - 1 words. The row is the Verilator order; such traces are flagged `race`.
3. The command code is the 3-bit `acmd_e` (`M/rtl/csrng_pkg.sv:79-86`, `E :47-56`): a header
   nibble 0xB is a Generate for the monitor and the scoreboard (`SETTLE R1_acmdB_*`).

Consequences recorded for the checker port:

1. An acknowledgement produces nothing unless a Generate is open and incomplete (M9). The
   status of an acknowledgement cycle is never sampled otherwise.
2. The status of item *n* is the pin value on the line on which item *n* is written. With a
   status register that holds the previous acknowledgement's value, item *n* carries the status
   of command *n* - 1 (`Q1_status_lag`: status 3 at the acknowledgement of command 0 is reported
   at command 1).
3. Rising-edge detection is on consecutive sampled values; `gb_valid` before line 0 is 0.

## 4. Start-up state (Q5, Q6, Q7, Q11)

| Fact | Evidence |
|---|---|
| Reset sequence of the engine: `rst_n` high at time 0, low from 1 ns for four clock edges, then high; the scoreboard's reset handling runs once (`handle_disable` in `master`), the RAL is reset at the rising edge of `rst_n` | `README.md` Section 4.1; model messages with line -1 in a verbose run |
| The expected status of the first item is 0 | `Q5_initial_status`: status pin 1 on the first item's line is rejected at `csrng_scoreboard.sv:643` (`master`), `:629` (`earlgrey_1.0.0`) |
| The model is uninstantiated with key 0 and V 0 | `Q6_generate_first`: the Generate is processed without an Instantiate and its word is compared with the output of a zero state |
| `cfg.compliance` uses the mirror of `FIPS_FORCE` and `CTRL.FIPS_FORCE_ENABLE` as written before line 0 | `Q7_fips_force_mirror` accepted; `Q7_fips_force_mirror_off` (same pins, write with the bit clear) rejected at the FIPS comparison |
| `csr_update` rule: the `CTRL` write is issued; the `INT_STATE_READ_ENABLE` update is skipped because the desired value equals the mirror | `n_skipped_writes` = 1, `skipped=isre` in every run |
| The seed wait polls `CTRL.ENABLE` (mirror). A seeded Instantiate that arrives before the `CTRL` write is skipped: "Aborting wait for entropy due to CSRNG disable" (`master`), "Stopping to wait for entropy due to disable" (`earlgrey_1.0.0`) | `Q11_ctrl_write_late`, `PATCH scb_disabled_path` |
| `earlgrey_1.0.0`: `handle_disable` polls the mirror permanently; it clears the scoreboard once before the `CTRL` write (reset value false) and never afterwards in v1 | model message "CSRNG disabled, clearing scoreboard state" on line -1 only |

Binding for the checker port and the product machine: line 0 is reached with expected status 0,
model uninstantiated, seed queues empty, no Generate open, `gb_valid` history 0.

## 5. Seeds (Q9, Q10, S3)

| Fact | Evidence |
|---|---|
| An entropy item is written at the edge ending the line with `es_req && es_ack` | `seeds=[...]` on the `SETTLE` lines |
| The scoreboard reads `cmd_arb_idx_q` once per seed, in the time step of the item | `hdl_reads` in the JSON equals the number of seeds |
| Value read for a handshake on line *i*: the column `c1` of line *i* + 1 (of line *i* on the last line). The testbench publishes it at the falling edge inside cycle *i*, so that the read does not race a testbench write | `Q9_arb_next_line`: index 1 on line *i* + 1 sends the seed to instance 1 and blocks instance 0; `Q9_arb_seed_line_only`: index 1 on line *i* only has no effect; `--arb-same` inverts both |
| Basis of "line *i* + 1" for the real bench: IEEE 1800-2017 14.13 triggers the clocking-block event in the Observed region; the monitor and the scoreboard run after the design's nonblocking updates of that edge, so the backdoor read returns the post-edge register value. Label: derived (hypothesis for the real bench; test: the read on a commercial simulator). In the real RTL `cmd_arb_idx_q` is 0 on every line of the 68 survey traces (`rtl_harness/csrng/README.md` Section 6), so the choice does not affect any RTL trace of v1 | inspection; RTL survey |
| A seeded Instantiate/Reseed blocks the instance's scoreboard thread until a seed is attributed to the instance; every later item of the instance waits in the fifo and is never checked if no seed arrives | `S3_no_seed_blocks`: no checker report, `n_compared` = 1, `n_ignored` = 1, verdict `TIMEOUT` (seed wait) |
| Seed handshake on the line of the command's last word: the Instantiate executes on that line, whichever thread runs first | `Q10a_seed_with_last_word` (flagged `race`) |
| Seed handshake before the command's header: queued; the later command takes it without waiting | `Q10b_seed_before_command` (the model executes on the command's line; the trace's tag 0 is not realisable because the reference history gives that command no seed: `REJECT` on a junk word). Concretised with the scoreboard's own history the same pins are `ACCEPT` (`README.md` Section 6.6): the tag abstraction cannot express this accepted trace |

## 6. The clocking hazard (Q14)

### 6.1 Finding

The hazard of `INTERFACE_CHECKER.md` Section 7.2 is reproduced and its mechanism is identified
at the level of the generated code. The monitor is not deprived of clocking events: **Verilator
5.050 omits the update of the clocking-block inputs `mon_cb.valid` and `mon_cb.ready` of the
command-bus `push_pull_if`**, so the command-bus monitor reads a constant 0 for both and never
sees a handshake.

| # | Fact | Evidence (all verified 2026-11-24) |
|---|---|---|
| 1 | The phase 1 bench (`build/csrng_probe/pB/tb_mon.sv`, copied to `build/csrng_hazard/tb_mon.sv`) without its static statement produces 0 items in 5 of 5 runs while the pins show `valid && ready` | `build/csrng_hazard/build.sh obj_nostatic`; `./obj_nostatic/tb_mon`; `build/csrng_hazard/README.txt` |
| 2 | In that build the generated code of the 32-bit interface contains no assignment to `mon_cb__DOT__valid` or `mon_cb__DOT__ready`, and no sampling variable `__Vsampled_..._valid`; `mon_cb.ack`, `mon_cb.req`, `mon_cb.h_data`, `mon_cb.d_data` are updated. The monitor class reads `mon_cb__DOT__valid` (6 references in `...push_pull_monitor__Vclpkg__0.cpp`) | `grep "mon_cb__DOT__[a-z_]* = " build/csrng_hazard/evidence/nostatic/Vtb_mon_push_pull_if__0.cpp` (copy of the generated file; the object directory is deleted) |
| 3 | In the same build the 129-bit genbits interface keeps the updates of `mon_cb.valid` and `mon_cb.ready` and lacks those of `mon_cb.h_data` and `mon_cb.d_data` | same command on `evidence/nostatic/Vtb_mon_push_pull_if__H81__0.cpp` |
| 4 | With any additional reader of `mon_cb.valid` and `mon_cb.ready` the two updates are generated and the monitor works: the original static statement of phase 1 (which printed both signals), or a process that reads them through the monitor's virtual-interface handle (`+define+VIFPROBE`: 4 items in 3 of 3 runs) | `build.sh obj_probe +define+VIFPROBE`; `diff evidence/nostatic/Vtb_mon_push_pull_if.h evidence/probe/Vtb_mon_push_pull_if.h`: one member, `__Vsampled_..._valid`. The phase 1 statement: secondhand, `INTERFACE_CHECKER.md` Section 7.2 (8 of 8 and 10 of 10 runs) |
| 5 | A static reference to the clocking **event** alone does not help (`+define+STATICEVT`: 0 items, 5 of 5), nor a static read of the interface wires `valid` and `ready` (`+define+STATICRD`: 0 of 5), nor a reset that falls after time 0 (`+define+RESET_FALL`: 0 of 5) | same script |
| 6 | The replay engine built with neither static readers nor probe processes shows the same failure in both versions: the command-bus monitor writes 0 items for 4 handshakes in 20 of 20 runs, the genbits and entropy monitors work, and `replay.py` reports the run as `INVALID`. With the probe processes alone (`NOSTATIC`) all monitors work, 20 of 20 | `validation/PATCH_EXPERIMENTS_<version>.txt`, `BARE` and `NOSTATIC` lines (in the `BARE` build the probe counters do not exist, hence the wording "received no clocking event" in its `invalid_reason`) |

Not established: why the compiler treats these inputs as unread. The defect is not tied to a
parameterised specialisation (an earlier version of this section proposed that; withdrawn after
`AUDIT_01.md` Section 4.3): the audit reproduced the loss of a sampled clocking-block input
with an unparameterised interface whose input is read only inside an interface task called
through a virtual interface, where 196 of 400 runs lost the acknowledgement on two of three
interface instances and the generated code updated `mon_cb.ack` for one instance only; a plain
`wait_cmd_ack()` without any fork failed the same way, and a static reader of each instance's
inputs removed the failure (400 of 400). The class of the defect is therefore: **the update of
a clocking-block input that is read only through a virtual interface (from class code or from
an interface task called through one) may be omitted for some interface instances**. It can
affect `csrng_if.mon_cb.cmd_rsp` (acknowledgement, `genbits_valid`, status) as well as the
`push_pull_if` inputs.

Consequence beyond the command bus: any clocking-block input that only class code reads may be
constant in a given build. The engine therefore does not rely on which inputs happen to be
kept.

### 6.2 Containment (binding)

1. The testbench contains static readers of every clocking-block input a monitor of the checker
   chain reads: `valid`, `ready`, `h_data` of the command bus and of genbits; `req`, `ack`,
   `d_data` of the entropy interface; `cmd_rsp` of `csrng_if`. A clocking-event reference
   without a read of the inputs is not sufficient (fact 5).
2. The static readers count handshakes and hash the sampled data (command words, generated
   words with their FIPS flag, seeds, the status in every cycle). `replay.py` compares counts
   and hashes with the trace. The monitors read the same variables of the same interface
   instances.
3. Independently, the items each monitor wrote are compared with the handshakes of the trace,
   and the items of `csrng_monitor` with the number the original source prescribes
   (`README.md` Section 7.1).
4. A run that fails any of these comparisons is `INVALID`, never `ACCEPT`.

## 7. End of a run

1. A `uvm_fatal` of the scoreboard ends the run. Every data, FIPS and status comparison of
   `process_csrng_cmd_fifo` is fatal; the first failing comparison is the only report.
2. Verilator returns from `$finish` and continues to the end of the time step. The testbench
   freezes all counters and suppresses all reports after the first fatal; `replay.py` never sees
   them. (Observed before the freeze existed: a missing word produced the data report and then
   the FIPS report of the same word.)
3. There is no end-of-test check: an item never processed, a Generate still open, a command
   without acknowledgement produce no report of the checker. On the real bench a test in that
   state does not end normally: a pending command ends in the 200 ms test timeout
   (`dv_base_test.sv:15,117-118`), a scoreboard thread left in its seed wait in a `uvm_fatal`
   after 1 s (`M scb:142-159`, `E scb:109-123`). The engine reports such a run as `TIMEOUT`
   with `would_timeout`, never as `ACCEPT` (`README.md` Section 5.5). `S3_no_seed_blocks` is
   `TIMEOUT` for this reason.

## 8. Order between the command-bus monitor, the genbits path and the scoreboard

1. The command-bus `push_pull_monitor` writes one item per `req_valid && req_ready` line into
   the fifo of `csrng_monitor` at the edge ending that line. `csrng_monitor` decodes it in the
   same time step.
2. `csrng_monitor` reads `genbits_valid`, `genbits_bus` and `genbits_fips` itself, through
   `csrng_if.mon_cb`. The genbits `push_pull_monitor` (which detects `valid && ready`) is
   connected to nothing: no checker component observes a genbits handshake or `genbits_ready`.
3. A change of the sampled `genbits_valid` that belongs to the time step in which the wait
   starts is not seen (M5). This is the same in any simulator that follows IEEE 1800: the
   sampled value is updated before the clocking event wakes the command-bus monitor.
4. The scoreboard processes an item in the time step in which the monitor writes it, unless its
   thread is blocked in the seed wait (Section 5). Model events carry the line of the item
   (`model` in the JSON), or the line of the seed for a command that waited.

## 9. Layer L2

The assertions of `push_pull_if` compile and are not evaluated under Verilator 5.050
(`prim_assert.sv` selects the dummy macros). Verified: traces with `req_valid` withdrawn before
`req_ready`, `es_ack` without `es_req`, `es_req` withdrawn before `es_ack`, and `genbits_bus`
changing while valid waits produce `n_sva_real` = 0. `sva_err` in the replay output comes from
the hand-written equivalent of `README.md` Section 5.3.

## 10. Not settled

1. Q12 (unknown values): the engine is 2-state. Whether a verdict of the real bench depends on
   an X or Z is not established.
2. Q9 on an event-driven simulator (Section 5).
3. Behaviour with a reset or a disable after line 0 (outside v1; patch P2 is not equivalent
   there).

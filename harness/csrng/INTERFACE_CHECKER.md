# CSRNG checker-side interface (not to be read by the oracle author)

Date: 2026-11-24. Scope: scenario v1 of `SCENARIO.md` Section 6. Readers: the checker-port
builder, the infrastructure builder (trace tool, RTL harness, replay engine) and the lead.
Evidence labels as in `SCENARIO.md`. Path prefixes: `M/`, `E/`, `OT/` as in `SCENARIO.md`;
`P/` = `build/csrng_probe/` (scratch, not versioned; every probe is reproducible from Section 7).

## 1. Checker-side inputs

The common port list of `INTERFACE.md` Section 3, plus two per-cycle inputs carried in the
optional trace columns `c1`, `c2`:

```
input  logic [1:0]  arb_idx,   // c1: value of the DUT register u_csrng_core.cmd_arb_idx_q during this cycle
input  logic        eot        // c2: last line of the trace
```

| Input | Use | Constraint in the product machine |
|---|---|---|
| `arb_idx` | The scoreboard attributes a seed to instance `arb_idx` (`M scb:617-619`, `E scb:597-607`). It is a design-internal value; the oracle never sees it. | Free. Assumption switch `A_ARB`: `arb_idx = 0` on every line the scoreboard reads it (Section 6, Q9). Results are reported with the switch on and off. |
| `eot` | Marks the final step. The real checker has no end-of-test check (`M scb:440-443`, `E scb:429-432`); `eot` drives `n_ignored` and the "pending at end" report only. | High exactly once, on the last line. |

## 2. Events the checker port must reproduce

The binding definition is the real code; this table is the reading on which the scenario was
chosen. Each row carries the status of its timing.

| # | Event | Code | Timing |
|---|---|---|---|
| V1 | Command word: `req_valid && req_ready` on line *i* | `M/push_pull_agent/push_pull_monitor.sv:54-62` | Item at the edge ending line *i* |
| V2 | Header decode; `clen` further words collected | `M mon:62-74`, `E mon:63-79` (`E` maps `flag0` to true/false at `:69-73`) | Same time step as the last word |
| V3 | Non-Generate (and Generate with `glen = 0`): status := `rsp_sts` of line *i*; item written | `M mon:76-93`, `E mon:81-94` | Edge ending the line of the last word. Verified (execution), probe B |
| V4 | Generate: one word captured per rising edge of the *sampled* `gb_valid`; `gb_tag`, `gb_fips` of that line; `gb_ready` not read | `M mon:78-82`, `E mon:83-87` | Edge ending the first line with `gb_valid = 1` after a line with 0. Verified (execution) for pins that change between clock edges; Q2 for the replay bench |
| V5 | Generate, `glen`-th rising edge on line *j*: status := `rsp_sts` of line *j*; item written | as V3 | Edge ending line *j*. Verified (execution), probe B |
| V6 | Generate, `rsp_ack` on line *k* before the `glen`-th rising edge: status := `rsp_sts` of line *k*; item written with the words captured so far | as V3; `M/csrng_agent/csrng_if.sv:68-71` | Edge ending line *k*. Verified (execution), probe B |
| V7 | Command words transferred while a Generate is being collected queue up and are decoded afterwards | `M mon:20-21,63`; fifo is unbounded | by inspection |
| S1 | Seed: `es_req && es_ack` on line *i*; queued for instance `arb_idx`; fatal if `arb_idx >= 3` | `M scb:610-622`, `E scb:589-611` | Q9 |
| S2 | Item received: `status` compared with `cmd_sts` (fatal on mismatch) | `M scb:643`, `E scb:629` | zero time after V3/V5/V6 |
| S3 | Instantiate/Reseed with `flag0 != true`: block until the instance's seed queue is non-empty; pop the oldest | `M scb:655-668`, `E scb:640-654,681-694` | blocks all later items of the instance |
| S4 | Model step per command, including the conditions that set `cmd_sts` | `M scb:460-598`, `E scb:449-577` | zero time |
| S5 | Generate: for `i < glen`: word `i` against prediction `i`; flag `i` against `cfg.compliance` (both fatal) | `M scb:677-680`, `E scb:659-662` | zero time; a missing word reads as zero (verified by execution, probe E) |
| S6 | Expected compliance: seed FIPS bit OR (`CTRL.FIPS_FORCE_ENABLE` true AND `FIPS_FORCE` bit), set at Instantiate and Reseed, cleared at Uninstantiate | `M scb:513-515,536-538,547`, `E scb:503-505,522-524,533` | uses the UVM mirror (Q7) |

Version differences inside the slice, by inspection:

| Subject | `master` | `earlgrey_1.0.0` |
|---|---|---|
| `flag0` in the item | raw 4 bits (`mon:68`) | normalised (`mon:69-73`) |
| Reseed on an uninstantiated instance | sets `INVALID_CMD_SEQ` (`scb:530-532`) | no status effect (`scb:509-526`) |
| Generate on an uninstantiated instance; `glen = 0` | `INVALID_CMD_SEQ`; `INVALID_GEN_CMD` and no model step (`scb:563-568`) | neither (`scb:546-549`) |
| Additional data of a Generate applied when | `clen != 0` (`scb:572`) | data value non-zero (`scb:550`) |
| Item written during an interface reset | suppressed (`mon:90`) | not suppressed (`mon:94`) (outside v1) |
| Array shape of per-instance state | dynamic arrays sized at build (`scb:17-35,51-62`) | fixed arrays (`scb:12-27`) |

## 3. Checker outputs

| Output | Width | Meaning |
|---|---|---|
| `chk_err` | 1 | Sticky. The real monitor or scoreboard (L1) would have raised `uvm_error` or `uvm_fatal` by now. |
| `item_valid` | 1 | The monitor wrote an item at the edge ending this line. |
| `n_compared` | 32 | Items for which the status comparison S2 executed. |
| `n_words` | 32 | Word comparisons S5 executed. |
| `n_ignored` | 32 | Items written by the monitor and not processed by the scoreboard (queued behind S3). At `eot`: never processed. |
| `chk_blocked` | 1 | The scoreboard process of the instance is waiting in S3. |
| `gen_open` | 1 | The monitor is inside a Generate collection (V4) |
| `cfg_oob` | 1 | Static configuration outside the modelled set (v1: `enable = 0`). |
| `scn_oob` | 3 | `SCENARIO.md` Section 6.3. Computed by a small module shared by all product machines, from requester-side pins and configuration only. |
| `sva_err` | 1 | Sticky. An assertion of `push_pull_if` (L2) would have fired: `M/push_pull_agent/push_pull_if.sv:120-125` on the command bus and on `gb_valid`/`gb_ready`/`gb_tag` (tag change stands for a bus change; `gb_fips` is not covered, `M/csrng_agent/csrng_if.sv:50`), `:157-166` on the entropy interface. |
| `seq_err` | 1 | Sticky. The sequence's check (L3) would have failed: `rsp_sts != 0` in the acknowledgement cycle the sequence waits for (`M base_vseq:125-131`, `E base_vseq:119-125`). Defined only while `scn_oob[0] = 0`. |
| `seq_pending` | 1 | At `eot`: a command was accepted and the sequence is still waiting for its acknowledgement (in the real bench: test timeout). |

Verdict vocabulary for results of this target:

| Term | Condition at the final step |
|---|---|
| scoreboard escape | `spec_viol && !chk_err` |
| bench escape | `spec_viol && !chk_err && !sva_err && !seq_err && !seq_pending` |
| false alarm | `chk_err && !spec_viol` (reported with the value of `silent_viol`) |

## 4. The reference model in the formal port

1. The port contains no AES and no CTR_DRBG arithmetic. It reads `gb_tag`.
2. Word comparison S5: word `i` matches iff it was captured, its tag equals `i`, and `hist_ok`.
   A word that was not captured (queue shorter than `glen`) is a mismatch.
3. `hist_ok` (1 bit): since the last point at which the scoreboard model and the reference
   history of Section 5 were both in the uninstantiated state, the model has executed the same
   operations, with the same seed and the same additional data, as the reference history. Rules:

   | Situation | Effect |
   |---|---|
   | Start; after the model executes Uninstantiate and the reference instance is uninstantiated | `hist_ok := 1` |
   | Seeded Instantiate/Reseed: the seed popped in S3 is not the seed transferred between that command's header and its acknowledgement | `hist_ok := 0` |
   | The model executes an operation the reference history does not (examples: a second Instantiate re-keys the model at `M scb:507-511`; an Update on an uninstantiated instance) | `hist_ok := 0` |
   | The reference history contains an operation the model has not executed when a Generate is compared | cannot occur in v1 (the monitor loses no command without a reset); the port asserts it |

4. Assumption of the abstraction, stated with every result: blocks of one request are pairwise
   distinct and non-zero (`SCENARIO.md` Section 5, item 4).
5. A Python twin of the port (`checker_models/csrng/`) implements the same rules and is the
   instrument for bulk comparison against the replay engine.

## 5. The reference model in the trace tool and in the replay

### 5.1 Trace tool (`tools/csrng_trace.py`)

1. Contains a CTR_DRBG reference (AES-256, block 128, counter 32 bits, no derivation function)
   written from NIST SP 800-90A and the documentation; AES from the Python `cryptography`
   package. A 20-line instance of it reproduced the scoreboard's prediction for one seeded
   Instantiate and one Generate block in phase 1 (Section 7.1). Additional data, Reseed, Update
   and the debug-on constant are untested.
2. *Reference history* of a trace: the commands in order of the handshake of their last word;
   for a seeded Instantiate/Reseed the seed transferred between its header and its
   acknowledgement, XORed with the life-cycle constant; a command changes the reference state
   iff the documentation gives it the status `SUCCESS`. The two constants are testbench
   parameters (`M/dv/tb.sv:70-71`, `E/dv/tb.sv:51-52`; values `M/dv/env/csrng_env_pkg.sv`,
   `LC_HW_DEBUG_EN_ON_DATA`, `LC_HW_DEBUG_EN_OFF_DATA`) and the RTL harness uses the same values.
3. `label`: concrete trace (with `gb_bus`, `es_bits`) to tags. `concretise`: tags to `gb_bus`
   (tag 7 becomes a word different from blocks 0..6), with seeds and additional data taken from
   the trace or generated from a fixed seed.
4. Validation before use: (a) every word of every legal RTL trace is labelled with its
   handshake index; (b) those traces replay with `chk_err = 0`; (c) `concretise(label(t)) = t`
   on the data columns.

### 5.2 Replay: the real model

The replay engine runs the unmodified scoreboard code path `block_encrypt` ->
`sv_dpi_aes_crypt_block` -> `c_dpi_aes_crypt_block` -> `aes_encrypt_block`.

| Item | Fact | Status |
|---|---|---|
| Sources | `hw/ip/aes/dv/aes_model_dpi/{aes_model_dpi.c, aes_model_dpi.h, aes_model_dpi_pkg.sv}`, `hw/ip/aes/model/{aes.c, aes.h, crypto.c, crypto.h}`; SystemVerilog dependencies `hw/ip/aes/rtl/{aes_pkg.sv, aes_reg_pkg.sv}`, `hw/ip/prim/rtl/prim_util_pkg.sv`. Not in the sparse checkout: fetched with `git show <commit>:<path>` for both commits | verified (execution) |
| Which implementation runs | `impl_i = 0`: the C model in `aes.c` (`M scb:452`, `E scb:441`). `crypto.c` (OpenSSL EVP) is linked because `aes_model_dpi.c` references it; it is never called | verified (inspection) |
| Link | `-CFLAGS "-I<model dir> -I/opt/homebrew/opt/openssl@3/include" -LDFLAGS "-L/opt/homebrew/opt/openssl@3/lib -lcrypto"` | verified (execution), both versions |
| Result | `block_encrypt(000102..1f, 00112233..ff) = 8ea2b7ca516745bfeafc49904b496089` (FIPS-197 C.3) under Verilator 5.050, both versions | verified (execution), probe A |
| Container image `tapeout-toolchain:20261123` | OpenSSL development files not checked | not established |

No stub of the AES model is permitted in the replay. If a host cannot link it, the replay of
this target does not run on that host.

## 6. Start-up and sampling questions

"Settled" means decided by a probe of phase 1 on the original classes. "Open" items are decided
by the first runs of the replay engine and then recorded here as binding, as was done for
PATTGEN (`harness/pattgen/INTERFACE_CHECKER.md`, last section).

| ID | Question | Status |
|---|---|---|
| Q1 | On which line is the item of a non-Generate command written, and which status does it carry? | **Settled**: the line of the last command word; the status on that line. Probe B: Instantiate accepted on line 2, acknowledged on line 9 with status 3; item written at the edge ending line 2 with status 0. |
| Q2 | Does `@(posedge vif.mon_cb.cmd_rsp.genbits_valid)` under Verilator fire on the sampled value at the clock edge, as IEEE 1800 requires, or on the raw pin? | **Settled for pins driven between clock edges** (probe B: fired at the edge ending the first high line). **Open for pins written by nonblocking assignment at the clock edge**, which is how a replay bench drives them. Decide with a two-line trace; if Verilator samples the post-edge value the replay bench drives pins on the opposite clock edge. |
| Q3 | `gb_valid` already high on the line of the Generate's last command word, or rising on that very line: is a word captured? | Open. Expected from the code: no rising edge is seen for a level that is already sampled high when the wait starts. |
| Q4 | `rsp_ack` on the line of a Generate's last command word | Open. Expected: missed (`wait_cmd_ack` waits for the next clocking event first, `M/csrng_agent/csrng_if.sv:69`). |
| Q5 | Initial expected status | Settled by inspection: `SUCCESS` (`M scb:58`, `E scb:27`). |
| Q6 | Initial model state | Settled by inspection: `cfg.status`, `cfg.compliance`, key, V all zero (`M/dv/env/csrng_env_cfg.sv:82-85`). |
| Q7 | Where do `FIPS_FORCE`, `CTRL.FIPS_FORCE_ENABLE`, `RESEED_INTERVAL` come from in the scoreboard? | Settled by inspection: UVM mirror, updated in the address phase of a TL write (`M scb:183-185`, `E scb:150-152`). The replay issues the writes of `SCENARIO.md` Section 3.2 through `process_tl_access` before line 0. Not executed in phase 1. |
| Q8 | Value of a queue read past the end (`genbits_q[i]`, `fips_q[i]`) | **Settled**: zero under Verilator 5.050 (probe E). IEEE 1800 gives the same for 2-state element types. |
| Q9 | Which line's `arb_idx` does the scoreboard read for a seed handshake on line *i*? | Derived, not executed against a reference simulator: the monitor resumes after the clocking event, when the design's flops have taken their post-edge values, so `uvm_hdl_read` returns the value of line *i + 1*. The trace tool, the port and the replay stub use line *i + 1*. Probe C confirms that the read happens once per seed, in the handshake time step. |
| Q10 | Order of two items that arrive in the same time step (seed and command; seed and the item that needs it) | Open. The scoreboard processes are independent threads (`M scb:86-103`); the outcome is the same in either order unless `arb_idx` changes between them. |
| Q11 | Does the `master` seed wait need the DUT? | It polls `CTRL.ENABLE` by backdoor (`M scb:148-152`); `E scb:113-116` likewise, and `E scb:79-101` polls it permanently. In a replay without a DUT the backdoor read is answered from the UVM mirror. With the enable constant in v1 the poll never ends, which is the real behaviour. |
| Q12 | Unknown values | `rsp_sts` is `'z` in the type when undriven (`M/rtl/csrng_pkg.sv:64`); buses are X outside valid in the RTL. The trace writer substitutes 0 and counts substitutions (`INTERFACE.md` Section 6). Not established: whether any checker verdict in v1 depends on an X. |
| Q13 | Does the real scoreboard, with the real AES model, accept a correct stream and reject a wrong word? | **Settled for one stream on `master`** (Section 7.1). |
| Q14 | Does every real monitor receive its clocking events? | **Open hazard** (Section 7.2). |

## 7. Probes of phase 1 (Verilator 5.050, macOS arm64)

All probe sources are under `build/csrng_probe/`. They are feasibility experiments, not
deliverables; the infrastructure builder rewrites them under `harness/replay_csrng/`.

| Probe | Content | Command | Result |
|---|---|---|---|
| A | Original AES DPI model called exactly as `block_encrypt` calls it | `P/pA/`: `verilator --binary --timing ... prim_util_pkg.sv aes_reg_pkg.sv aes_pkg.sv aes_model_dpi_pkg.sv tb_dpi.sv aes_model_dpi.c aes.c crypto.c` with the flags of Section 5.2; `./obj_<v>/tb_dpi` | Both versions build and print `A1 8ea2b7ca516745bfeafc49904b496089` |
| B | Original `csrng_agent` (monitor, two `push_pull_agent`s, interfaces) in Host mode, active, drivers idle; pins scripted; subscriber prints items | `P/pB/build.sh tb_mon obj_master tb_mon.sv` with `PP=P/pp_patched/master CIF=P/ca_patched/master/csrng_if.sv`; `./obj_master/tb_mon +dbg` | Builds in 155 s. 8 of 8 runs identical: 4 items, timings of Section 6 Q1, Q2 and of H2, H3, H5, H8 |
| B0 | Same without the `csrng_if` patch | same without `CIF` | Builds; **segmentation fault in most runs** (`VlProcess::disableFork`) |
| C | Original `csrng_scoreboard` (two patches, Section 8.2), `csrng_env_cfg`, two `csrng_agent`s, entropy `push_pull_agent`, generated RAL, original AES DPI model; one stream on instance 0: Instantiate (`flag0` false, one seed with FIPS bit 1), Generate `glen = 1`, Uninstantiate | `P/pC/build_c.sh obj_c`; `./obj_c/tb_scb +word=<hex>` | Builds in 157 s. Correct word: no error, 5 of 5 runs. One flipped bit: `UVM_FATAL` at the data comparison (`M scb:678`), 5 of 5 runs. Details below |
| D | 70-line reduction of the monitor's fork structure, no UVM | `P/pD/nest.sv`, `+define+MASTER`, `EG`, `FLAT` | `MASTER`, `EG`: segmentation fault, 10 of 10 runs. `FLAT`: passes, 10 of 10 |
| E | Out-of-range queue read | `P/pE/q.sv` | returns 0 |
| F | 50-line reduction of a clocking event awaited through a virtual interface (nested interface, tri-state selection) | `P/pF/cb.sv`, four variants | all four variants deliver the event; the defect of Section 7.2 is **not** reproduced in reduced form |

### 7.1 Probe C in detail

1. Stream (line numbers of the probe bench, pins changed between clock edges): Instantiate
   header on line 2; seed handshake on line 6; acknowledgement on line 11; Generate header on
   line 15; `genbits_valid` on line 20; acknowledgement on line 25; Uninstantiate on line 29.
2. Observed order in the real scoreboard (messages at `UVM_MEDIUM`): "Instantiate of app 0" at
   the edge ending line 6 (the item arrived at line 2 and waited for the seed: S3);
   "Generate of app 0" at the edge ending line 20; "Uninstantiate of app 0" at line 29.
   `uvm_hdl_read` was called once.
3. The expected word was computed outside the scoreboard by `P/pC/ref_word.py` (CTR_DRBG from
   NIST SP 800-90A with the `cryptography` package): `6dff13406dc07cdf3f0d19332cef9be2`. With
   that word on `genbits_bus` and `genbits_fips = 1` the run ends without `UVM_ERROR` or
   `UVM_FATAL`. With the last bit flipped the scoreboard reports "Check failed
   cs_item[app].genbits_q[i] == prd_genbits_q[app][i] (... [0x6dff...9be3] vs ...
   [0x6dff...9be2])". The scoreboard's prediction equals the independent value.
4. Stand-ins used by the probe, to be replaced by the replay engine: the mirror of
   `CTRL.ENABLE` was set with `predict` instead of a TL write; `cfg.lc_hw_debug_en` kept its
   default (constant `LC_HW_DEBUG_EN_OFF_DATA`); `arb_idx` constant 0.
5. A run without the enable stand-in (`+noenable`) shows the Q11 behaviour: "Aborting wait for
   entropy due to CSRNG disable during INS of app 0" (`M scb:659-664`), the model stays
   uninstantiated, and the Generate fails both comparisons against a model with key 0.

### 7.2 A silent failure observed in probes B and C

In the first build of probe B and in three builds of probe C the command-bus
`push_pull_monitor` of instance 0 received no clocking event: no item, no message, no error,
while the pins carried `valid && ready` and the genbits and entropy monitors of the same build
worked. After the bench gained the statement

```
always @(csrng_if0.cmd_push_if.mon_cb) if (...) $display(...);
```

the same monitor worked in every later build (probe B: 8 of 8 runs; probe C: 10 of 10). The
cause is not established; the reduction of probe F does not show it. Consequences, binding for
the replay engine:

1. The bench contains a static reference to every clocking block a monitor waits on.
2. Every replay carries a liveness self-check: the number of items each real monitor wrote is
   compared with the number the trace implies (command words, seeds, and `genbits` handshakes
   are countable from the trace). A replay that fails the check has no verdict.
3. A "no error" verdict from a replay is evidence only together with that check. Without it a
   dead monitor is indistinguishable from an escape.

## 8. Files of a replay engine: verbatim, patched, stubbed

### 8.1 Compiled verbatim (target; "probe" marks what phase 1 compiled and ran)

| File | Location | Probe |
|---|---|---|
| `csrng_monitor.sv`, `csrng_item.sv`, `csrng_agent.sv`, `csrng_agent_cfg.sv`, `csrng_agent_cov.sv`, `csrng_sequencer.sv`, drivers, `seq_lib/`, `csrng_agent_pkg.sv` | `artifacts/opentitan_csrng/<v>/csrng_agent/` | B, C (`master`) |
| `csrng_env_cfg.sv`, `csrng_env_cov.sv`, `csrng_agents_if.sv`, `csrng_path_if.sv` | `artifacts/opentitan_csrng/<v>/dv/env/` | C (`master`) |
| `csrng_pkg.sv`, `csrng_reg_pkg.sv` | `artifacts/opentitan_csrng/<v>/rtl/` | B, C (`master`) |
| AES model and its packages (Section 5.2) | fetched per commit | A (both), C (`master`) |
| `entropy_src_pkg.sv`, `lc_ctrl_pkg.sv`, `lc_ctrl_state_pkg.sv`, `lc_ctrl_reg_pkg.sv` | fetched per commit | C (`master`) |
| `dv_base_agent_pkg` (with `dv_reactive_*`), `dv_base_reg_pkg`, `dv_utils_pkg`, `dv_macros.svh`, `cip_macros.svh`, `prim_mubi_pkg`, `prim_util_pkg`, `pins_if` | `OT/dv/sv`, `OT/ip/prim/rtl` (`master`); fetched for `earlgrey_1.0.0`, where `dv_base_agent` is part of `dv_lib` (as for PATTGEN, `harness/replay_pattgen/fetch_base.sh`) | B, C (`master`) |
| `csrng_ral_pkg.sv` | generated: `third_party/regtool-venv/bin/python third_party/opentitan/util/regtool.py -s -t <dir> artifacts/opentitan_csrng/master/data/csrng.hjson`; `earlgrey_1.0.0` needs the `regtool.py` of its commit | C (`master`) |
| UVM 1800.2-2020.3.1, Verilator fork | `third_party/uvm/verilator-uvm/src` | B, C |

### 8.2 Patched (exact diff stored and checked by the build, as in `harness/replay_pattgen/patches/`)

| File | Patch | Why unavoidable | Effect on a verdict |
|---|---|---|---|
| `push_pull_agent/*.sv` (14 files, 61 lines) | Every `#(HostDataWidth, DeviceDataWidth)` becomes `#(HostDataWidth)` | Verilator 5.050 treats `C#(W)` and `C#(W, W)` as different specialisations when the second parameter defaults to the first; the original does not elaborate ("Assign RHS expects a CLASSREFDTYPE 'push_pull_agent_cfg', got ... '__D20'") | None in this bench: every CSRNG instantiation leaves `DeviceDataWidth` at its default. `push_pull_monitor.sv` is in the checker chain; its patched lines are type names only (`:8-12,90,99,137-138`). |
| `csrng_agent/csrng_if.sv`, task `wait_cmd_ack_or_rst_n` | The `fork ... join_any; disable fork` body becomes `do @(mon_cb); while (!mon_cb.cmd_rsp.csrng_rsp_ack && rst_n === 1'b1);` | The monitor's outer `disable fork` kills this task while it is blocked in its own join; the Verilator 5.050 runtime then crashes (probe D, deterministic; probe B0) | None while `rst_n` stays high (v1). With a reset the patched task returns at the next rising clock edge instead of the next clock edge of either polarity. Must be re-examined for v2. |
| `dv/env/csrng_scoreboard.sv`, task `wait_es_item_or_disable` | Local `bit disabled_v`; `disabled_v = 1` inside the fork; `disabled = disabled_v` after the macro (3 lines) | Verilator: "Writing to an output automatic variable of a task after a timing control is not allowed" (error without a warning code; same as PATTGEN) | None |
| `dv/env/csrng_scoreboard.sv` (`master` only), `process_csrng_cmd_fifo` | `csrng_cmd_fifo[app].get(cs_item[app])` becomes a `get` into a local handle followed by `cs_item[app] = local` (3 lines) | Verilator 5.050 emits C++ that does not compile for a task output bound to an element of a dynamic array of class handles (`no viable overloaded '='` on a const reference) | None |

The scoreboard is therefore not compiled byte-for-byte. Every result states "original classes
with the patches of `INTERFACE_CHECKER.md` Section 8.2". The two scoreboard patches change no
expression that a check evaluates.

### 8.3 Stubbed or replaced

| Construct | Replay | Risk |
|---|---|---|
| `cip_base_env_cfg`, `cip_base_env_cov`, `cip_base_scoreboard` | Stubs on the PATTGEN pattern (`harness/replay_pattgen/master/cip_base_pkg.sv`) extended with `tl_intg_alert_name`, `can_reset_with_csr_accesses`, `m_tl_agent_cfg`, `get_rand_mubi4_val` | The generic CSR read check and TL error checks are absent; v1 has no TL traffic after start-up |
| `csr_utils_pkg` | Stub with `csr_rd`, `csr_wr`, `csr_spinwait`; backdoor reads answered from the UVM mirror | Q11 |
| `tl_agent_pkg` | `tl_seq_item` and `tl_agent_cfg` stubs; start-up writes injected through `process_tl_access` | Q7 |
| `uvm_hdl_check_path`, `uvm_hdl_read` | UVM compiled with `UVM_REGEX_NO_DPI` and `UVM_CMDLINE_NO_DPI` but **with** the HDL DPI; the twelve HDL/polling imports are defined in a small C file; `uvm_hdl_read` returns the `arb_idx` column published by the bench | With `UVM_NO_DPI` (the PATTGEN setting) `uvm_hdl_check_path` is fatal at time 0 (`M scb:608`). Q9. |
| `csrng_cov_if` | Stub interface with empty sample functions, `en_full_cov = 0` | None on verdicts; the original has covergroups Verilator does not support and binds into the DUT |
| `csrng_assert_if` | Stub with empty tasks | None |
| `csrng_env`, `csrng_virtual_sequencer`, all virtual sequences, tests | Not compiled; a `replay_env` repeats the `create`/`config_db`/`connect` statements of `M/dv/env/csrng_env.sv:21-86` | The sequence self-check L3 is reproduced by the bench as `seq_err`, not by the original sequence |
| Agents active, drivers idle | `is_active = 1` for all agents (a passive `push_pull_agent` dereferences a null sequencer: `OT/dv/sv/dv_base_agent/dv_reactive_agent.sv:54` with `M/push_pull_agent/push_pull_agent.sv:24`); `start_default_device_seq = 0` for the genbits and entropy agents; the bench writes `valid_int`, `h_data_int`, `ready_int`, `ack_int`, `d_data_int` of the `push_pull_if`s after reset release | The drivers assign these variables only in `reset_signals()`; a v2 bench with resets must drive through the drivers or re-assign after each reset |
| DUT | None. `csrng_rsp_t` driven from the trace through the `assign csrng_if[i].cmd_rsp = ...` statement of `M/dv/tb.sv:100` | 2-state values only (Q12) |
| L2 assertions | The original `push_pull_if` assertions compile with `--assert`; whether Verilator 5.050 evaluates `throughout` and `[->1]` (`M/push_pull_agent/push_pull_if.sv:124,165`) correctly is **not established** | If not, `sva_err` in the replay comes from a hand-written equivalent and is labelled as such |

## 9. Constructs and Verilator 5.050 with `--timing`

| Construct | Where | Expectation | Evidence |
|---|---|---|---|
| Clocking block read through a virtual interface, on a struct member | `M mon:79-81,87`; `M/csrng_agent/csrng_if.sv:52-55` | works | probe B |
| `@(posedge vif.cb.member)` | `M mon:79` | works on the sampled value for mid-cycle pin changes; Q2 open for edge-aligned changes | probe B |
| `fork ... join_any` inside `fork begin ... end join` with `disable fork` (`DV_SPINWAIT_EXIT`) | `M mon:59-99`; `OT/dv/sv/dv_utils/dv_macros.svh:371-387` | works when no killed process is itself blocked in a join; **crashes otherwise** | probes B0, D |
| Task in an interface containing `fork`, called from a class and killed from outside | `M/csrng_agent/csrng_if.sv:73-85` | **runtime crash**; patch of Section 8.2 | probes B0, D, B |
| Parameterised class whose second parameter defaults to the first | `push_pull_agent` package | **does not elaborate** when both spellings occur; patch of Section 8.2 | probe B (first build) |
| Tri-state `'z` selection in interfaces, struct-typed `wire` | `M/csrng_agent/csrng_if.sv:15-50`; `push_pull_if.sv:92-101` | works; `UNOPTFLAT` warnings | probe B |
| DPI-C `context` imports with packed multi-dimensional arguments; C with OpenSSL | AES model | works | probes A, C |
| `uvm_hdl_read` | `M scb:617` | works with user-supplied C definitions (wrapped in `extern "C"`: Verilator compiles `.c` files as C++); unusable with `UVM_NO_DPI` | probe C |
| Clocking event through a virtual interface obtained from a nested interface via `uvm_config_db` | `M/push_pull_agent/push_pull_monitor.sv:57`; `M/csrng_agent/csrng_agent.sv:63-64` | **silently dead in some builds**; static reference required (Section 7.2) | probes B, C, F |
| Dynamic array of queues of parameterised class handles; dynamic array of `uvm_tlm_analysis_fifo`; `wait (q.size() > 0)` | `M scb:17-25,44,144` | elaborates; one code-generation defect (Section 8.2, row 4) | probe C |
| Fixed-size arrays of queues (`earlgrey_1.0.0`) | `E scb:12-27` | expected to work; **not probed** | none |
| Output argument written after a timing control inside a fork | `M scb:153`, `E scb:117` | **rejected**; patch | probe C |
| Constraints with `dist`, `solve ... before`, `foreach` in `csrng_env_cfg` | `M/dv/env/csrng_env_cfg.sv:89-226` | compile; the cfg object is never randomised in a replay | probe C |
| Associative arrays | UVM, RAL, `dv_base_env_cfg` | work | PATTGEN replay; probe C |
| Covergroups with `binsof`, `intersect`, `with` | `csrng_agent_cov.sv`, `csrng_cov_if.sv` | "Unsupported" warnings, ignored; `en_cov = 0` | probe B |
| Several agents, three `push_pull_if` parameterisations (32, 129, 385 bits) | bench | works | probe C |
| Concurrent assertions `throughout`, `[->1]`, `$stable`, `$rose` | `push_pull_if.sv:120-125,157-166` | compile; evaluation not established | none |
| Build time, binary size | | 150 to 280 s per build on the reference workstation, about 3400 C++ files; one build per version, cached | probes B, C |

## 10. Open points handed to the builders

1. Q2, Q3, Q4, Q10, Q14: decide by execution in the replay bench; record here.
2. `earlgrey_1.0.0`: no class of that version was compiled in phase 1 except the AES model.
   Its `dv_base_agent`/`dv_lib` layout, its `regtool.py`, its `csrng_env_cfg`
   (`m_aes_halt_agent_cfg`, `otp_en_cs_sw_app_read_vif`: `E/dv/env/csrng_env_cfg.sv:15,18`) and
   its permanently polling `handle_disable` (`E scb:76-103`) are untested.
3. L2 under Verilator (Section 8.3, last row).
4. RTL simulation of either version: not attempted.

## Settled by execution (2026-11-24; binding)

The open questions of this document are answered in `harness/replay_csrng/SETTLED.md`, which is
binding for checker ports and harnesses. In summary: items are written on the last-command-word
line, or at the `glen`-th rising edge of `genbits_valid`, carrying that line's status, never at
the acknowledgement; a rise or acknowledgement on the last-word line is missed; start-up is
expected status 0 with the model uninstantiated; `arb_idx` is read from line i+1; no checker
component observes a genbits handshake.

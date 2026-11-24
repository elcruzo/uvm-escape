# CSRNG scenario decision record (phase 1)

Date: 2026-11-24. Target: OpenTitan CSRNG, two pinned versions under
`artifacts/opentitan_csrng/` (`master` = lowRISC/opentitan@d19cc6e4, `earlgrey_1.0.0` =
@5f6c2406). Status: decision record; no oracle, no checker port, no RTL harness and no replay
engine exists. Access: checker side. **The author of the documentation-only oracle must not read
this file** (it describes RTL and DV code).

Evidence labels follow `AGENTS.md` Section 3.1. In this file:

| Label | Meaning here |
|---|---|
| verified (inspection) | The cited lines were read on 2026-11-23 or 2026-11-24. |
| verified (execution) | Reproduced by a probe under `build/csrng_probe/` with Verilator 5.050; the command is in `INTERFACE_CHECKER.md` Section 7. The probes ran the original `master` monitor class with two patches outside the monitor file (`INTERFACE_CHECKER.md` Section 8.2). No probe ran an `earlgrey_1.0.0` class other than the AES model: a statement labelled this way for "both versions" was executed on `master` and read in `earlgrey_1.0.0`. |
| hypothesis | Conjecture about checker behaviour; listed in `HYPOTHESES.md` with its deciding test. |

Path prefixes: `M/` = `artifacts/opentitan_csrng/master/`, `E/` =
`artifacts/opentitan_csrng/earlgrey_1.0.0/`, `OT/` = `third_party/opentitan/hw/` (master
checkout, read only).

## 1. Decision

1. A slice exists that is faithful to the checker and tractable for bounded model checking. It is
   scenario **v1: one hardware application interface, CSRNG enabled throughout, control
   conformance with generated data abstracted to block-index tags** (Section 6).
2. The cipher is not modelled in any formal component. The 128-bit `genbits_bus` value is
   replaced, in the trace and in every synthesizable model, by a 3-bit tag that names which
   block of the expected output stream the word equals (Section 5). The scoreboard's data
   comparison is kept, in abstracted form; it is not excluded.
3. The replay runs the real scoreboard with the real AES reference model through DPI. The model
   links and returns the FIPS-197 test vector under Verilator 5.050 for both versions
   (verified by execution, `INTERFACE_CHECKER.md` Section 7, probe A).
4. No formal product machine contains the CSRNG RTL. Calibration of the oracle against the
   unmodified RTL (`AGENTS.md` L4) is done by simulation only. This is a stated limitation of the
   target, not of the slice.
5. The real `master` monitor and scoreboard run under Verilator 5.050 with four patches, two of
   them three-line patches inside `csrng_scoreboard.sv`; one scripted stream is accepted with the
   correct word and rejected with a one-bit error (verified by execution,
   `INTERFACE_CHECKER.md` Sections 7 and 8.2). Two runtime defects of the simulator were met;
   one has no known cause (Section 7.2 there). `earlgrey_1.0.0` classes and both RTL versions
   were not executed.
6. Recommendation and effort: `EFFORT.md`.

## 2. What the checker is

### 2.1 Components

All statements in this table are verified by inspection.

| Component | Role | `master` | `earlgrey_1.0.0` |
|---|---|---|---|
| `push_pull_monitor` (command words) | One item per cycle with `valid && ready` on the command bus | `M/push_pull_agent/push_pull_monitor.sv:54-62` | `E/push_pull_agent/push_pull_monitor.sv:53-61` |
| `csrng_monitor::collect_valid_trans` | Assembles a `csrng_item` from header and `clen` data words; for Generate collects `glen` words; samples the status; writes the item | `M/csrng_agent/csrng_monitor.sv:55-101` | `E/csrng_agent/csrng_monitor.sv:56-102` |
| `push_pull_monitor` (entropy, pull agent) | One item per cycle with `req && ack` on the entropy interface | `M/push_pull_agent/push_pull_monitor.sv:63-77` | `E/...:62-76` |
| `csrng_scoreboard::collect_seeds` | Attributes each seed to an application instance | `M/dv/env/csrng_scoreboard.sv:600-630` | `E/dv/env/csrng_scoreboard.sv:579-619` |
| `csrng_scoreboard::process_csrng_cmd_fifo` | Per hardware instance: status check, CTR_DRBG reference model, data and FIPS comparison | `M/...:632-706` | `E/...:621-706` |
| `csrng_scoreboard::process_tl_access` | Software instance (`CMD_REQ`, `GENBITS`, `SW_CMD_STS`), CSR mirror checks, disable handling | `M/...:162-432` | `E/...:126-422` |
| Connections | Entropy monitor and one `csrng_agent` monitor per hardware instance feed the scoreboard, only if `cfg.en_scb` | `M/dv/env/csrng_env.sv:70-76` | `E/dv/env/csrng_env.sv:76-82` |

Number of application interfaces: 3 in both versions (2 hardware, 1 software).
`csrng_reg_pkg::NumApps = 3` (`M/rtl/csrng_reg_pkg.sv:10`, `E/rtl/csrng_reg_pkg.sv:10`);
`NHwApps = 2` (`E/rtl/csrng.sv:15`); hardware interface array `M/dv/tb.sv:55`, `E/dv/tb.sv:35`.
The software instance has no monitor: its items are assembled inside the scoreboard from TL
accesses (`M/...:233-266,292-331`; `E/...:193-275,313-357`).

### 2.2 Where each prediction comes from

| Prediction | Source | `master` | `earlgrey_1.0.0` | Label |
|---|---|---|---|---|
| Generated blocks | CTR_DRBG written in SystemVerilog inside the scoreboard; AES-256 block encryption by DPI call `sv_dpi_aes_crypt_block(impl_i = 0, ...)`, i.e. the C model `aes.c`, not OpenSSL | `scb:446-458` (call), `:460-598` (DRBG) | `scb:435-447`, `:449-577` | verified (inspection); DPI link verified (execution, probe A) |
| Model inputs: command header, additional data | Pins, through the monitors | `mon:62-74` | `mon:63-79` | verified (inspection) |
| Model inputs: seed and seed FIPS bit | Pins of the entropy interface, through the pull monitor; XOR with a life-cycle constant | `scb:610-615,665-667` | `scb:589-595,651-653` | verified (inspection) |
| Seed-to-instance attribution | **DUT-internal signal** `tb.dut.u_csrng_core.cmd_arb_idx_q`, read with `uvm_hdl_read` at the time the seed item arrives | `scb:603,608,617-622`; signal `M/rtl/csrng_core.sv:227,891` | `scb:582,587,597-611`; signal `E/rtl/csrng_core.sv:375,1078` | verified (inspection) |
| Expected FIPS flag per word | `cfg.compliance[app]` = seed FIPS bit OR (mirror of `CTRL.FIPS_FORCE_ENABLE` is true AND mirror bit of `FIPS_FORCE`) | `scb:513-515,536-538,680` | `scb:503-505,522-524,662` | verified (inspection) |
| Expected command status | Scoreboard variable `cmd_sts[app]`, set by the model when it processes an erroneous command; reset to success only by a disable or a reset | set `scb:262,469,505,531,564-570,702`; reset `:134`; compared `:643` | set `scb:459,495,548,702` (`:266` is unreachable: guard `if (!GEN)` at `:264` is constant false); reset `:96`; compared `:629` | verified (inspection) |
| Reseed-count limit | UVM mirror of `RESEED_INTERVAL` | `scb:569` | `scb:547` | verified (inspection) |
| Disable | `master`: TL write to `CTRL` observed in `process_tl_access`. `earlgrey_1.0.0`: backdoor `csr_spinwait` on `CTRL.ENABLE` | `scb:224-231,121-136`; backdoor in the seed wait `:148-152` | `scb:76-103`; `:113-116` | verified (inspection) |
| Internal state (`INT_STATE_VAL`) | Model state `cfg.key/v/reseed_counter/compliance/status`, compared in a task of the env cfg that the sequences call | `M/dv/env/csrng_env_cfg.sv:309-373` | `E/dv/env/csrng_env_cfg.sv` (same task) | verified (inspection) |
| Interrupt pins | DUT's own `INTR_STATE` read data; only if `cov_vif.en_full_cov` | `scb:193-199` | `scb:160-166` | verified (inspection) |

### 2.3 The four survey statements

`docs/TARGET_SURVEY.md` Section 4 was written from another copy of the master tree. Each
statement was re-read in both pinned versions.

| Survey statement | Verdict | Evidence |
|---|---|---|
| Seed attribution reads the DUT-internal `cmd_arb_idx_q` | VERIFIED, both versions | Section 2.2, row 4 |
| The expected command status lags by one command | VERIFIED as stated, both versions; **incomplete**. The status of item N is compared (`M scb:643`, `E scb:629`) before the model processes item N (`M :651-703`, `E :636-704`). The survey did not record that the monitor's *observed* status also lags: see row 5 below. | inspection |
| The monitor counts `genbits_valid` rising edges, not handshakes | VERIFIED, both versions: `@(posedge cfg.vif.mon_cb.cmd_rsp.genbits_valid)` then capture of bus and flag, `glen` times (`M mon:78-82`, `E mon:83-87`). `genbits_ready` is not read by the monitor. | inspection; execution (probe B, `INTERFACE_CHECKER.md` Section 7) |
| `check_phase` is empty | VERIFIED, both versions: body is `super.check_phase` and a TODO (#19031) (`M scb:440-443`, `E scb:429-432`). `dut_shutdown` of the base sequence is empty for the same reason (`M/dv/env/seq_lib/csrng_base_vseq.sv:39-42`, `E/...:42-45`). | inspection |

Additional fact, not in the survey (row 5). The monitor does not wait for the acknowledgement
before it samples the status and writes the item. The statement

```
fork
  if (cs_item.acmd == csrng_pkg::GEN) begin ... glen rising edges ... end
  cfg.vif.wait_cmd_ack_or_rst_n();
join_any
cs_item.status = cfg.vif.mon_cb.cmd_rsp.csrng_rsp_sts;
```

(`M mon:76-87`, `E mon:81-91`) forks two processes and resumes when either ends. For every
command other than Generate the first process ends in zero time, so the status is sampled, and
the item written, in the time step of the last command-word handshake. For a Generate that
delivers `glen` words the first process ends at the `glen`-th rising edge of `genbits_valid`,
which precedes the acknowledgement. The sampled value is therefore whatever `csrng_rsp_sts`
carries *before* the acknowledgement of the current command. In both RTL versions the status
output is a register that keeps the status of the previous acknowledgement
(`M/rtl/csrng_cmd_stage.sv:563-570`, `E/rtl/csrng_cmd_stage.sv:534-540`). The monitor's lag and
the scoreboard's lag cancel for a DUT with that register. Label: the fork semantics are verified
by execution on `master` (probe B: an Instantiate accepted on line 2 and acknowledged on line 9
with status 3 yields an item at the edge ending line 2 with status 0; the item of the next
command carries status 3); the consequences are hypotheses H3 and H4.

### 2.4 Checks outside the monitor and the scoreboard

Two further layers of the regression bench judge the same pins. They are not the object of this
project, and they decide whether a scoreboard escape is also an escape of the bench.

| Layer | Check | `master` | `earlgrey_1.0.0` |
|---|---|---|---|
| L2: interface assertions of `push_pull_if` | On the command bus and on `genbits_valid/ready/genbits_bus`: `valid` held until `ready`; data stable while `valid && !ready`. On the entropy interface: `ack` only with `req`; `req` held until `ack`. `genbits_fips` is **not** connected to the asserted data: `csrng_if` assigns only `genbits_bus` to `genbits_push_if.h_data`. | `M/push_pull_agent/push_pull_if.sv:120-125,157-166`; `M/csrng_agent/csrng_if.sv:49-50` | `E/...:120-125,157-166`; `E/csrng_agent/csrng_if.sv:49-50` |
| L3: self-check of the sequence | After each hardware command the sequence waits for the acknowledgement and checks `csrng_rsp_sts == exp_sts` in that cycle (TODO #22219: "move this check to the scoreboard"). A missing acknowledgement blocks the sequence until the test times out. | `M/dv/env/seq_lib/csrng_base_vseq.sv:125-131` | `E/...:119-125` |

Every result of this target reports three verdicts: `chk_err` (monitor and scoreboard, L1),
`sva_err` (L2), `seq_err` (L3). An escape is a *scoreboard escape* if `chk_err` is silent and a
*bench escape* if all three are silent (`INTERFACE_CHECKER.md` Section 3).

## 3. The regression: clocking, order, timing

All statements verified by inspection unless labelled.

### 3.1 Clocking

1. One clock. `clk_rst_if` drives `clk` and `rst_n`; the DUT, the TL interface, both
   `csrng_if` instances and the entropy `push_pull_if` use the same `clk` (`M/dv/tb.sv:39,51-58,
   73-74`; `E/dv/tb.sv:17,30-38,54-55`). The frequency is randomised per test
   (`OT/dv/sv/dv_lib/dv_base_env_cfg.sv:96,189-190`); nothing in the slice depends on it. There
   is no clock-domain crossing and no register-CDC lead to model (contrast PWM v2).
2. Every monitor samples through a clocking block on `posedge clk` with default skew
   (`M/csrng_agent/csrng_if.sv:52-55`, `M/push_pull_agent/push_pull_if.sv:82-89`; same lines in
   `E/`). A model reading trace line *i* at the edge that ends cycle *i* needs no delay register.
3. The reset seen by the `csrng_if` instances is `rst_n` forced low while `edn_disable` is set
   (`M/dv/tb.sv:55,64`; `E/dv/tb.sv:35,44`); the entropy interface likewise with
   `entropy_src_disable` (`M :57-58,65`; `E :37-38,45`).

### 3.2 Register writes before the first command

`csrng_init` runs in `dut_init`, after reset and before any sequence body
(`M/dv/env/seq_lib/csrng_base_vseq.sv:31-37,45-63`; `E/...:33-40,48-66`). Order of TL writes:

| # | Register | Value |
|---|---|---|
| 1 | `REGWEN` | `cfg.regwen` (100 % one) |
| 2 | `FIPS_FORCE` | `cfg.fips_force` (random per instance bit) |
| 3 | `CTRL` | one write: `ENABLE`, `SW_APP_ENABLE`, `READ_INT_STATE`, `FIPS_FORCE_ENABLE` (`enable_pct = 100`, `fips_force_enable_pct = 50`: `M/dv/tests/csrng_base_test.sv` `configure_env`; `E/dv/tests/csrng_base_test.sv:26-38`) |
| 4 | `INT_STATE_READ_ENABLE_REGWEN` | random |
| 5 | `INT_STATE_READ_ENABLE` | random |

`RESEED_INTERVAL` is not written by any test that runs with the scoreboard enabled; it keeps its
reset value `0xffff_ffff` (`M/data/csrng.hjson:331-352`). It is written only in
`csrng_intr_vseq` (`M :144`, `E :145`) and `csrng_alert_vseq` (`M :377-378`, `E :323-324`).
The first command is issued after write 5 has completed. Consequence for the slice: the
configuration is static and complete before the first `csrng_req_valid`; no write order or
write-to-pin skew remains to be modelled in v1.

### 3.3 Which tests run with the scoreboard

| Test (dvsim name) | Sequence | Scoreboard | Evidence |
|---|---|---|---|
| `csrng_smoke` | software instance only: Instantiate (`flag0` true, `clen` 12), Generate (`glen` 1), Uninstantiate | on | `M/dv/env/seq_lib/csrng_smoke_vseq.sv:17-45`; `E/` same lines |
| `csrng_cmds` | all three instances concurrently, random commands, 0 to 10 disable/enable rounds | on | `M/dv/env/seq_lib/csrng_cmds_vseq.sv:98-216`; `M/dv/tests/csrng_cmds_test.sv:13-39`; `E/...cmds_vseq.sv:99-219`, `E/...cmds_test.sv:13-42` |
| `csrng_stress_all` | random mix of smoke, `intr_test`, cmds | on | `M/dv/env/seq_lib/csrng_stress_all_vseq.sv:12-41` |
| `csrng_regwen` | register locking | on | `M/dv/tests/csrng_regwen_test.sv` |
| `csrng_intr`, `csrng_err` | error statuses, fault injection | **off** (`cfg.en_scb = 0`) | `M/dv/tests/csrng_intr_test.sv:13`; `E/...:13`; `csrng_err` uses `csrng_intr_test` (`M/dv/csrng_sim_cfg.hjson`, tests list) |
| `csrng_alert` | invalid encodings, error statuses | **off** | `M/dv/tests/csrng_alert_test.sv:13`; `E/...:13` |

Fact with consequences: every command sequence that draws a non-success status from a
conformant DUT (second Instantiate, command on an uninstantiated instance, invalid `acmd`,
`glen = 0`, reseed count exceeded) is issued only by tests in which the scoreboard is
disconnected. With the scoreboard connected, every acknowledgement of a conformant DUT carries
`SUCCESS`. The scoreboard's status-prediction code is never exercised by the regression.

### 3.4 Command stream of `csrng_cmds` on one hardware instance

| Aspect | Regression behaviour | `master` | `earlgrey_1.0.0` |
|---|---|---|---|
| Grammar per enable period | Instantiate; then 0 to 20 commands from {Generate, Reseed, Update}; then Uninstantiate with probability 1/2 (`clen` 0); at the end of the test one more Uninstantiate if none was sent and `check_int_state` | `cmds_vseq:22-65,203-215`; `cmds_test:13-14` | `cmds_vseq:22-65,206-217`; `cmds_test:13-14` |
| Header fields | `clen` in 0..12; `flag0` in {true, false} for Instantiate and Reseed, random 4 bits otherwise; `glen` 1..4095, 75 % in 1..32 | `M/csrng_agent/csrng_item.sv:22-44`; `base_vseq:104-110` | `E/csrng_agent/csrng_item.sv:22-44`; `base_vseq:102-108` |
| Command words | `push_pull_host_seq` with `clen + 1` transfers; each word waits `host_delay` cycles, raises `valid`, holds it until `ready` | `base_vseq:116-124`; `M/push_pull_agent/push_pull_driver_lib.sv:120-128` | `base_vseq:110-118`; `E/...driver_lib.sv` same task |
| Next command | Issued only after the acknowledgement (or an EDN reset) | `base_vseq:125-131`; `cmds_vseq:130-139` | `base_vseq:119-125`; `cmds_vseq:126-136` |
| `genbits_ready` | A pulse train independent of `genbits_valid`: default device sequence of the genbits push agent; each pulse one cycle, preceded by 0..70 idle cycles; consecutive zero delays give a constant high | `M/push_pull_agent/push_pull_agent.sv:44-52`; `seq_lib/push_pull_device_seq.sv:41-50`; `driver_lib.sv:206-215`; `cmds_test:38-39` | `E/` same files; `cmds_test:41-42` |
| Entropy | One 385-bit seed queued per seeded Instantiate/Reseed; the pull device driver acknowledges a request after `device_delay` cycles with a one-cycle `ack` | `cmds_vseq:13-20,29-31,46-48`; `driver_lib.sv:247-261` | same |
| Disable rounds | 0..10 per test: EDN agents reset (`edn_disable`), 10..200 cycles later `CTRL.ENABLE` cleared, later the entropy agent reset; re-enable in reverse order; command queues refilled with a new Instantiate-first stream | `cmds_vseq:151-198`; `cmds_test:16-27` | `cmds_vseq:155-200`; `cmds_test:19-30` |
| AES halt (`earlgrey_1.0.0` only) | A `cs_aes_halt` request/acknowledge agent runs every 400..600 cycles in 80 % of tests | n/a (ports removed) | `E/dv/tb.sv:39,69-70`; `cmds_vseq:143-147`; `cmds_test:15-17` |

### 3.5 What the scoreboard sees, and when

| Event on the pins | Scoreboard-visible effect | Time |
|---|---|---|
| Last word of a non-Generate command accepted | Item written with header, data words, and `status` = `csrng_rsp_sts` of that cycle. The scoreboard compares the status and runs the model at once. For a seeded Instantiate/Reseed it then blocks until a seed is attributed to the instance. | Same time step as the handshake (verified by execution, probe B) |
| `genbits_valid` rises during a Generate | Bus and FIPS flag of that cycle appended to the item | At the rising edge; `genbits_ready` is not consulted |
| `glen`-th rising edge | Item written; status of that cycle; model run; `glen` comparisons | Before the last handshake and before the acknowledgement |
| Acknowledgement before the `glen`-th rising edge | Item written with fewer than `glen` words and the status of the acknowledgement cycle | Acknowledgement cycle |
| Acknowledgement in any other situation | Nothing | never |
| Entropy `req && ack` | Seed queued for the instance named by `cmd_arb_idx_q` at that time | Same time step |
| End of test | Nothing | never |

## 4. Candidate property classes for a first scenario

"BMC" is the cost of a free-pin product machine (oracle and checker port, no RTL) at the
reference bounds of Section 6.4. "Yield" is the expected number of distinct checker defects
decidable in the class, from `HYPOTHESES.md`.

| ID | Class | Needs | BMC | Regression-reachable | Yield | In v1 |
|---|---|---|---|---|---|---|
| P1 | Functional equivalence of generated bits | AES-256 in the product | infeasible | yes | n/a | no |
| P2 | Acknowledgement protocol: one single-cycle acknowledgement per accepted command, none otherwise; no acceptance while a command is outstanding | counters of 1..2 bits | trivial | yes | high (H2, H7) | **yes** |
| P3 | Number and order of `genbits` words per Generate versus `glen`; acknowledgement after the last word | 12-bit counter, tag compare | low | yes | high (H1, H5) | **yes** |
| P4 | `genbits` handshake rules: valid held, data and flag stable until ready | 3-bit tag and flag history | low | yes (`genbits_ready` delays 0..70) | medium (H5, H6) | **yes** |
| P5 | FIPS flag propagation: seed FIPS bit, `flag0`, `FIPS_FORCE` | 2 bits per instance | low | yes | medium (H6, H8, C1) | **yes** |
| P6 | Entropy-interface use: request only for seeded Instantiate/Reseed, one seed per command | 1 counter | low | yes | medium (H9, H10) | **yes** (single instance) |
| P7 | Status value at the acknowledgement for successful commands | 3 bits | trivial | yes | high (H3) | **yes** |
| P8 | Status value for erroneous command sequences | instantiated bit, reseed counter | low | **no** (scoreboard disconnected, Section 3.3) | high but off-regression (H4) | oracle and port cover it; every trace is flagged `scn_oob`; replay-only experiments |
| P9 | Behaviour around disable and re-enable | TL write event, agent reset, backdoor timing (`earlgrey_1.0.0`) | medium | yes | medium | no (v2) |
| P10 | Arbitration between instances, seed attribution with two concurrent seeded commands | two interfaces, arbiter index | medium | yes | medium (H9 in full form) | no (v3); reduced form in v1 |
| P11 | Software instance through TL registers | TL agent, RAL, backdoor `GENBITS_VLD` | medium to high (replay cost) | yes (`csrng_smoke`) | medium (survey CS-2, CS-6) | no (v3) |
| P12 | Internal-state read-out, interrupts, alerts, fault injection, halt, abort | much | high | partly | low for a first scenario | no |

Reason for the choice. P2 to P7 are decided by a handful of small counters, are reachable by
`csrng_cmds`, and contain the hypotheses with the strongest inspection evidence. P9 to P11 each
add a second time base or a second agent to the replay engine; they are ordered v2 (disable),
v3 (two instances and the software instance).

## 5. Treatment of the cipher and of the data comparison

1. **Tags.** On every trace line with `genbits_valid = 1` the trace carries `gb_tag` (3 bits):
   `k` in 0..6 if the word on `genbits_bus` equals block `k` of the reference output stream of
   the Generate request in progress, 7 otherwise. The reference stream is defined by
   NIST SP 800-90A CTR_DRBG (AES-256, no derivation function) applied to the command and seed
   history *as transferred on the pins*. Formal models never see 128-bit data.
2. **Who computes tags.** `tools/csrng_trace.py` contains a reference implementation
   (`INTERFACE_CHECKER.md` Section 5). From an RTL simulation it labels words; for a replay it
   synthesises words from tags. It is a third CTR_DRBG implementation, beside the RTL and the
   scoreboard model. It is validated in both directions before use: RTL traces of legal runs
   carry tag = handshake index on every word, and the same traces replay without `chk_err`.
3. **Checker port.** The scoreboard compares the `i`-th captured word with its `i`-th predicted
   block. The port compares the `i`-th captured tag with `i`, and additionally carries one bit
   `hist_ok`: the scoreboard model has processed the same command and seed history as the pins
   carried. With `hist_ok = 0` every comparison is a mismatch.
4. **What the abstraction assumes.** (a) AES-256 output blocks of one request are pairwise
   distinct and non-zero; a queue read past its end returns zero and is taken as a mismatch.
   Probability of a violation per comparison: 2^-128. (b) Control of the DUT and of the checker
   does not depend on data values. This holds for the checker by inspection: the only data bits
   that steer control are the header fields and the seed FIPS bit, which stay concrete.
5. **What the abstraction hides.** Any defect in the arithmetic of the scoreboard's CTR_DRBG or
   of the AES model, in either direction; any defect that needs two specific data values
   (a collision, an all-zero block compared with an empty queue slot); byte and word order of
   seed and additional data (`M/doc/programmers_guide.md`, "Endianness and Known-Answer Tests").
   These are covered by replay only to the extent that calibration traces exercise them. The
   abstraction does not fabricate a defect: every formal witness is concretised and replayed on
   the real model, and a witness whose replay verdict differs from the port's is a port defect.

## 6. Scenario v1

### 6.1 Definition

1. Reset. The static configuration (`CTRL.ENABLE` true, `CTRL.FIPS_FORCE_ENABLE`, the
   `FIPS_FORCE` bit of the observed instance, `RESEED_INTERVAL`, `lc_hw_debug_en_i`) is written
   in the order of Section 3.2 and is constant. Trace line 0 is a cycle in which the enable is
   in effect and no command has been presented.
2. Hardware application interface 0 is observed. Hardware interface 1 and the software instance
   are idle for the whole trace.
3. Free per cycle: `csrng_req_valid`, `csrng_req_bus`, `genbits_ready`, `es_ack`, `es_fips`
   (requester and entropy-source side); `csrng_req_ready`, `csrng_rsp_ack`, `csrng_rsp_sts`,
   `genbits_valid`, `genbits_fips`, `gb_tag`, `es_req` (design side); `arb_idx` (design-internal,
   checker side only).
4. No reset, no disable, no TL access, no fault injection after line 0.
5. The trace ends at a free step `eot`. No end-of-test check exists in the checker
   (Section 2.3); `eot` exists so that the product machine can state "pending at the end".

### 6.2 Observation boundary

| Interface | Observed in v1 | Signals |
|---|---|---|
| Hardware application interface 0 | yes | command request, response, genbits |
| Entropy source interface | yes | `es_req`, `es_ack`, `es_fips`; seed bits only as concrete data for replay |
| DUT-internal arbiter index | yes, checker side only | `cmd_arb_idx_q` |
| Software register interface | start-up writes only (replay sets the UVM mirror through `process_tl_access`) | `FIPS_FORCE`, `CTRL`, `RESEED_INTERVAL` |
| Hardware application interface 1 | constant idle | |
| Interrupts, alerts, `cs_aes_halt` (`earlgrey_1.0.0`) | not observed | |

### 6.3 Scenario flags

`cfg_oob`: the static configuration is outside the modelled set (Section 6.4 of
`INTERFACE.md`). `scn_oob` (three bits, sticky, computed from requester-side pins and the
configuration only):

| Bit | Meaning | Why it exists |
|---|---|---|
| 0 | The command stream leaves the grammar of Section 3.4: first command not Instantiate; a second Instantiate; any command after Uninstantiate; `acmd` outside 1..5; Generate with `glen = 0`; `clen > 12`; Uninstantiate with `clen != 0` | These draw error statuses or are never sent while the scoreboard is connected (Section 3.3) |
| 1 | Requester or entropy source breaks its side of the protocol: `csrng_req_valid` withdrawn before `csrng_req_ready`; a command presented before the previous acknowledgement; `es_ack` without `es_req` or wider than one cycle | The regression drivers never do this |
| 2 | `RESEED_INTERVAL` differs from its reset value | Never written while the scoreboard is connected |

A result is reported for `scn_oob = 0` separately from results with any bit set. A class found
only with a bit set is labelled "outside the regression".

### 6.4 Reference bounds for the first formal run

| Quantity | Bound | Legal range |
|---|---|---|
| Commands per trace | at most 4 | unbounded |
| `glen` | 1..3 (0 allowed with `scn_oob[0]`) | 0..4095 |
| `clen` | 0..2 | 0..12 (0..15 encodable) |
| Gap, handshake to acknowledgement | free, 1..6 cycles | free |
| `genbits_ready` | free | free |
| Depth | 40 cycles | |

The models implement the legal ranges; the bounds are assumptions of the product machine only
and are stated with every result (audit objection "guarantees narrower than stated").

## 7. Exclusions

Each row states whether the exclusion can hide a checker defect (a defect exists but v1 cannot
show it) or fabricate one (v1 shows a defect the regression bench does not have).

| # | Excluded behaviour of the real regression | Hide | Fabricate | Mitigation in v1 |
|---|---|---|---|---|
| X1 | Second hardware instance and software instance active concurrently (`csrng_cmds` always starts all three) | Yes: defects in seed attribution between two concurrent seeded commands; cross-instance effects of `handle_disable`; software-instance checks (survey CS-2, CS-6) | Yes, in one way: v1 lets `arb_idx` differ from 0 while only instance 0 is active. Whether the RTL can do that is not established. Results are reported with and without the assumption `arb_idx = 0 at every seed` | Assumption switch `A_ARB`; H9 labelled accordingly |
| X2 | Single-instance activity itself: no test with the scoreboard connected leaves instance 1 and the software instance idle while instance 0 works | No (scoreboard state per instance is disjoint except for seeds and disable: `M scb:17-35`, `E scb:12-30`) | Possible for RTL-level statements: latency and arbitration differ. No RTL-level claim is made from v1 without an RTL simulation of the same stream | Calibration traces generated with the other instances idle and, separately, busy |
| X3 | Interleaved commands on one interface (a command before the previous acknowledgement) | No: the regression never does it | Yes if allowed; hence `scn_oob[1]` | flag |
| X4 | Disable/enable rounds, EDN-agent reset, entropy-agent reset (0..10 per `csrng_cmds` test; 1 in 11 tests has none) | Yes: flush defects (survey CS-7), the `earlgrey_1.0.0` backdoor poll racing a command, items dropped in reset | No | v2 |
| X5 | Hard reset during operation (`stress_all_with_rand_reset`) | Yes | No | not planned |
| X6 | Alerts, fault injection, invalid multi-bit encodings, error statuses | Yes for P8; none of these runs with the scoreboard connected, so no *regression* defect is hidden | Yes if error-status traces were reported without `scn_oob[0]` | flag; replay-only experiments for H4 |
| X7 | Entropy-source timing beyond a free acknowledgement delay; entropy agent disabled while a request is pending | Yes for the disable case | No | free `es_ack` delay in v1 |
| X8 | `cs_aes_halt` handshake (`earlgrey_1.0.0`) | No for the checker (no checker reads it). It stretches DUT latency only | No | latency is free |
| X9 | TL traffic during operation (`INT_STATE_VAL` reads at the end of `csrng_cmds`, `SW_CMD_STS` polling) | Yes: internal-state comparison is the only check of the model state after the last Generate | No | v3 |
| X10 | Data values (Section 5) | Yes, as listed in Section 5 item 5 | No (replay on the real model) | tags |
| X11 | `glen` up to 4095, `clen` up to 12, 21 commands per stream | Yes if a defect needs a count above the bound (for example a 12-bit counter wrap) | No | models implement full ranges; replay and RTL simulation run long streams outside BMC |
| X12 | RTL in the formal loop | Yes: reachability of every formal witness by the unmodified RTL is not decided formally | Yes: a free-pin witness may be unreachable by any plausible design | every class carries an RTL-reachability statement: an unmodified-RTL trace, a named mutant, or "free-pin only" |
| X13 | Unknown (X/Z) values: `CMD_STS_UNDRIVEN = 'z` when the agent is not in device mode (`M/csrng_agent/csrng_if.sv:33-34`), X on buses outside valid | Yes for X-dependent behaviour | No | 2-state models; replay drives 0 where the DUT drives X; stated per result |

## 8. Lessons applied from the PWM and PATTGEN audits

| Audit objection | Applied here |
|---|---|
| Scenario the regression cannot produce (`SELF_REVIEW_01` E2; `AUDIT_E04` Section 3) | Section 3.3 establishes which tests run with the scoreboard; `scn_oob` separates the grammar of `csrng_cmds` from everything else; X1 and X2 state that single-instance activity is itself a projection |
| Unmodelled write order and timing | Section 3.2: the order is fixed, complete before the first command, single clock, zero lead |
| Start-up state | `INTERFACE_CHECKER.md` Section 6 lists the questions settled by execution and those still open |
| One transaction where the regression sends many | v1 allows 4 commands in the formal bound and unbounded streams in replay and RTL simulation |
| Classes that only restate the partition (`AUDIT_E06` Section 3) | Each class must name the checker mechanism (file and line) and one mutant or RTL trace; classes that differ only in a free parameter are merged |
| Guarantees narrower than stated | Bounds of Section 6.4 are printed with every result; no "closure" statement is made from a free-pin machine |
| Checker layers conflated | Three verdict outputs (Section 2.4) |

## 9. Not established

1. Whether the unmodified RTL can present `cmd_arb_idx_q != 0` at a seed handshake while only
   instance 0 is active. Deciding test: RTL simulation of scenario v1.
2. Whether the unmodified RTL keeps `genbits_valid` low for at least one cycle between two
   words in every case. Reading of `M/rtl/csrng_cmd_stage.sv` (genbits FIFO depth 1, `:65`; next
   block requested only when the FIFO can accept, state `GenReq`) says yes; not executed.
3. Whether the two pinned RTL versions simulate under Verilator 5.050 in this repository. Not
   attempted in phase 1 (`EFFORT.md` Section 3).
4. Which four CSRNG escapes arXiv:2611.26588 confirmed (`docs/PRIOR_ART_VERIFIED.md`, C10).
   No hypothesis of this target is taken from that paper.

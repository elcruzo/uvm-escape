# AUDIT E08: adversarial audit of the control-conformance results for the OpenTitan CSRNG UVM checker

Date: 2026-11-24. Subject: `docs/RESULTS_E08.md`, `results/e08/`, `experiments/e08_csrng.py`,
`harness/formal_csrng/`, `rtl_harness/csrng/mutants/e08_*`. Auditor: independent agent; received
the artifacts and the report under audit, not the author's reasoning beyond it. No existing file
was edited; nothing was committed.

Verdict vocabulary: CONFIRMED, CONFIRMED WITH QUALIFICATION, REFUTED. Evidence labels:
*executed* (run by the auditor in this audit), *read* (established by reading source or
documentation; a hypothesis as far as the full dvsim bench is concerned), *stored* (taken from
`results/e08/` and re-checked only as stated). Abbreviations: `mon` =
`csrng_agent/csrng_monitor.sv`, `if` = `csrng_agent/csrng_if.sv`, `scb` =
`dv/env/csrng_scoreboard.sv`, `vseq` = `dv/env/seq_lib/csrng_base_vseq.sv`, `cmds` =
`dv/env/seq_lib/csrng_cmds_vseq.sv`, `cfg` = `dv/env/csrng_env_cfg.sv` under
`artifacts/opentitan_csrng/<version>/`; prefix `M` = master (d19cc6e4), `E` = `earlgrey_1.0.0`
(5f6c2406). ToO = `doc/theory_of_operation.md`, RG = `doc/registers.md`.

## 1. Scope and method

1. Documentation (*read*): the sections "Command Response", "Generated Bits (`genbits`)
   Interface", "Handshaking signals", "Waveforms", "Command Header" and "Command Description" of
   ToO, and the entries `SW_CMD_STS`, `GENBITS_VLD`, `FIPS_FORCE`, `CTRL.FIPS_FORCE_ENABLE` of RG,
   in both versions. Every quotation in Section 2 was read at the cited line of the cited
   version. Oracle revision 2 has no independent audit; the oracle's classification was not
   relied upon.
2. Original source (*read*): `M mon:55-100`, `E mon:78-95`, `M if:40-87`, `M scb:128-136,
   440-443, 498-512, 556-570, 598-625, 632-707`, `E scb:622-632`, `M vseq:100-135`,
   `E vseq:108-126`, `M cmds:20-65, 100-217`, the corresponding `E cmds` lines,
   `csrng_stress_all_vseq.sv`, `csrng_sim_cfg.hjson`, `dv/tests/*.sv`, `cfg` (check of the
   internal state), every `mutant.diff` of the 14 `e08_*` directories.
3. Experiment code (*read*): `experiments/e08_csrng.py:195-400, 449-520`,
   `harness/formal_csrng/{e08lib,validate_cs,run_cs}.py`, `cs_conf_free.sv` in full,
   `harness/replay_csrng/{batch.py, replay.py:215-250, 377-456, 697-716}`,
   `rtl_harness/csrng/run_rtl.py:90-222`.
4. Executed, with scratch scripts and outputs under `build/audit_e08/` (not versioned):

   | # | Run | Script, log |
   |---|---|---|
   | X1 | 60 fresh in-grammar streams per version (`run_rtl.gen_scenarios(60, 2611, v)`, `max_lines` 30000): unmodified RTL, oracle, real classes; six mutants per version on the same streams; ten perturbation classes on the same baseline traces. 60 + 360 + 472 (master) and 60 + 360 + 417 (earlgrey) replays. | `aud_measure_e08.py 60 2611`, `aud_measure_2611.{log,json}` |
   | X2 | Every stored witness with a stage record (137) and every stored example trace of `results/e08/mutants/` and `results/e08/perturb/` (29) replayed again on the real classes (`batch.run_many`, tag-level witnesses with `concretise=True`). | `aud_wit_e08.py`, `aud_wit.{log,json}` |
   | X3 | The stored example of each of 12 mutants re-simulated and compared pin by pin with the stored file; the first two fresh streams of each mutant simulated twice; activation recounted on the author's 100 streams (seed 8). | inline, Section 4 |
   | X4 | Out-of-grammar: the six base streams and 40 fresh variants (`e08lib.oog_variants(40, 4711)`) per version on the unmodified RTL, oracle, real classes. | `aud_misc_e08.py`, `aud_misc.{log,json}` |
   | X5 | Arbiter index 0 to 3 on 12 fresh RTL traces per version (seed 9917), and `word_missing` with index 0 and 1. | same |
   | X6 | Free-pin candidate K1' built on real data: 8 fresh RTL traces per version (seed 5150, forcing on), a copy of the first word inserted with `genbits_fips` = 0 on the line after the header of a Generate with `clen` >= 1. | same |
   | X7 | H1 at stage `s1` on the committed oracle, port and machine: `Q_REQT`, planted-defect control, `Q_REJ`, `Q_CLEAN`, both versions; H3 and H2 as stated in Section 5. `run_cs.run` with its build directory redirected to `build/audit_e08/formal/`. | `aud_h1_e08.py`, `aud_h_{master,eg}.log` |

5. RTL simulations used the cached binaries `build/csrng_rtl_*` read-only (each was fresh by the
   rule of `run_rtl.build`; temporary files were written to `build/audit_e08/tmp/`). Replays
   used the cached `build/csrng_replay_{master,eg}/replay_tb` (fresh by the rule of
   `replay.build`; no rebuild occurred).
6. Not done. The 932-run calibration was not re-run in full; its stored JSON was re-tabulated
   and 212 fresh runs were added (X1, X4). The mutant `ack_gated` was not re-measured (its
   non-completing runs are 30,000-line traces; the first attempt was stopped for time). H2 for
   earlgrey was not reproduced. Nothing was executed in dvsim; no original sequence class was
   executed. Stages `s2`, `s3` were not re-run.
7. Incident, recorded as fact: while stopping the first attempt of X1 the auditor issued
   `pkill -f csrng_replay_master/replay_tb`. The process list taken immediately before showed
   two such processes, both children of the auditor's job; no CSRNG job of another agent was
   visible before or after. A kill by process id is the correct procedure.

## 2. Per-mechanism verdicts

Documentation sentences (identical text in both versions unless stated; line numbers `M` / `E`).

| Id | Sentence | Place |
|---|---|---|
| D1 | "Once a command has been completed, successfully or unsuccessfully, the CSRNG responds with a single cycle pulse on the `csrng_rsp_ack` signal associated with the same application interface port." | ToO 288 / 286 |
| D2 | "If the command is successful, the `csrng_rsp_sts` signal will indicate the value 0 (`SUCCESS`) in the same cycle." | ToO 289 / 287 |
| D3 | "The <tt>glen</tt> field defines how many 128-bit words are to be returned to the application interface." | ToO 248 / 247 |
| D4 | "Generate Length: Only defined for the generate command, this field is the total number of cryptographic entropy blocks requested." "A value of 1 returns 1 * 128 bits of entropy." | ToO 182, 186 / 182, 185 |
| D5 | "The `genbits_bus` data is considered successfully transmitted whenever `genbits_valid` and `genbits_ready` are asserted in the same clock cycle." | ToO 349 / 316 |
| D6 | "**NOTE**: Between the command request handshake involving `csrng_req_valid/ready` and between signaling the command response on `csrng_rsp_ack/sts`, the application interface does not accept further commands including `uninstantiate` commands. For `generate` commands, this means the requestor has to first consume all entropy generated from the current command." | ToO 403-404 / 370-371 |
| D7 | "In case of a generate command the acknowledgement goes high after all of the requested entropy is consumed." (field `SW_CMD_STS.CMD_ACK`: the software interface) | RG 283 / 279 |
| D8 | "This 129-bit bus consists of 128-bits, `genbits_bus`, for the random bit sequence itself, along with a single bit flag, `genbits_fips`, indicating whether the bits were considered fully in accordance with FIPS/CC standards." | ToO 331 / 298 |
| D9 | "After setting a particular bit to 1, the FIPS/CC compliance flag of the corresponding instance will be forced to true upon the next Instantiate or Reseed command." | RG 479 / 450 |

Fresh replay results are from X1 (60 streams per version, seed 2611); "esc" = specification
violation, unmodified RTL on the same stream specification-clean and ACCEPT, real classes
ACCEPT (not TIMEOUT, not INVALID), an item written at or after the violation line among the
compared items, run complete, not order-dependent. Entries are master / earlgrey. No fresh run
returned TIMEOUT or INVALID in the rows below.

| # | Mechanism | Documentation: violated under every admissible reading? | Fresh perturbed RTL traces: n, ACCEPT, esc, `n_compared` of esc | Original-source lines (*read*) | Regression-reachable stimulus | Verdict | Qualification |
|---|---|---|---|---|---|---|---|
| 1 | K1 surplus genbits word before the acknowledgement | Yes. D3 and D4 fix the number exactly ("defines how many", "total number", "returns 1 * 128 bits"); D5 defines a transfer. A `glen`+1-th transfer contradicts D3. | 48, 48, 43, 5 to 60 / 40, 40, 37, 5 to 47 (both `surplus_word_copy` and `surplus_word_other`) | collection loop bounded by `glen`, rising edge only: `M mon:78-82`, `E mon:83-87`; comparison of indices 0 to `glen`-1: `M scb:677-680` | Yes (in-grammar; needs a faulty design) | CONFIRMED | Pin-level edit, not design output. For the design-level realisation see row 3. |
| 2 | K1 surplus word after the acknowledgement | Yes, by the same count: the word is the `glen`+1-th of its Generate (D3). The oracle's attribution to REQ-18 (class R) is not needed. | 42, 42, 37, 6 to 60 / 37, 37, 30, 5 to 47 | as row 1; after the item is written the monitor waits on the command fifo: `M mon:62-63` | Yes | CONFIRMED | As row 1. |
| 3 | K1 realised by a design fault (mutant `gen_extra`) | as row 1 | mutant, Section 4: esc 9 of 60 / 9 of 60 | as row 1 | Yes | CONFIRMED WITH QUALIFICATION | Every escape, fresh (9, 9) and stored (14, 22), is a stream with exactly one Generate: the comparison "at or after" is a status comparison of a later Reseed, Update or Uninstantiate item, never a data comparison. The partition is exact: the mutant is REJECTed in every stream with two or more Generates (fresh 34 of 34 / 28 of 28; stored 58 of 58 / 49 of 49) and ACCEPTed in every stream with one (fresh 14 / 12; stored 22 / 25), because the surplus block advances the DRBG state. The rate is therefore the share of single-Generate streams of the harness generator (0 to 6 commands), not a property of the checker; `csrng_cmds` draws up to 20 commands per interface. The label "bench-silent" is not established: `cmds` ends with `cfg.check_internal_state(.app(i), .compare(1))` (`M cmds:203-206`, `E cmds:207-209`; `check_int_state_pct = 100`, `M dv/tests/csrng_base_test.sv:44`, `E :35`), which compares the DUT's `V`, key and reseed counter with the model (`M cfg:357-372`). The replay does not evaluate it. Of the stored escapes 1 of 14 and 6 of 22 do not end with Uninstantiate and leave a diverged state for that check (*read*). |
| 4 | K2 Generate acknowledged while its last word is offered and not yet taken | Yes. D6: the second sentence is a consequence ("this means") only if the response follows the consumption; D1 with D3 and D5: the command is complete when `glen` words are transmitted. D7 states it outright for the software interface; the oracle cites D7 without that restriction. | `ack_early_gen`: 23, 23, 20, 6 to 42 / 23, 23, 22, 5 to 47 | the acknowledgement only ends a collection with fewer than `glen` rising edges: `M mon:76-85`, `E mon:81-90`; `genbits_ready` is never read | Yes (`max_genbits_rdy_dly = 70`, `M dv/tests/csrng_cmds_test.sv:39`) | CONFIRMED | Design-level: `ack_early` esc 1 of 60 (master), 21 of 60 (earlgrey). The DRBG state and the data are unchanged by the fault, so neither a later Generate nor the end-of-test state check sees it (*read*). This is the strongest surviving mechanism. |
| 5 | K4 "FIPS flag dropped while waiting" | Only as follows: with `fips_force_en` and `fips_force` set, D9 with D8 requires flag 1 on the word that is transmitted (D5); the trace has `genbits_fips` = 0 in the transfer cycle. Nothing else is violated: no sentence requires the flag to be held while valid waits for ready (silent, S-07, S-24). The name of the class describes the silent part; the violation is the value in the transfer cycle. One identification is involved: the instance's "compliance flag" of D9 is the `genbits_fips` of D8. | `fips_change_late`: 48 traces, 48 ACCEPT, 8 specification-violating, 8 esc, 12 to 33 / 40, 40, 9, 9, 7 to 36. The other 40 / 31 are silent-layer only. | flag taken on the rising-edge line: `M mon:79-81`, `E mon:84-86`; flag not part of the bus of the interface assertion: `M if:49-50` | Yes (`fips_force_enable_pct`, ready delays) | CONFIRMED WITH QUALIFICATION | Holds in forced configurations only (17% / 23% of the fresh traces). Realising mutant is contrived (author's label, agreed). |
| 6 | K3 wrong status on the acknowledgement line only | Yes where the status is judged: D2 ("in the same cycle"). | `sts_wrong_at_ack`: 56, 56, 47, 3 to 60 / 51, 51, 42, 3 to 47 (51 / 48 specification-violating) | status sampled when the item is written, for a command other than Generate at its last word: `M mon:75-87`, `E mon:80-91`; compared against an expectation one item late: `M scb:643`, `E scb:629` | Yes | CONFIRMED WITH QUALIFICATION: a gap of the scoreboard layer, not an escape of the bench | The original sequence checks the status in the acknowledgement cycle: `` `DV_CHECK(cfg.m_edn_agent_cfg[app].vif.mon_cb.cmd_rsp.csrng_rsp_sts == exp_sts) `` at `M vseq:130`, `E vseq:124`, after `wait_cmd_ack` on the same clocking block (`M if:68-70`). `send_cmd_req` is the only way `cmds` issues a hardware command (`M cmds:137, 212`), so the check runs on every hardware command of `csrng_cmds`, also inside `csrng_stress_all` (`csrng_smoke` uses the software interface only, `csrng_smoke_vseq.sv:23-45`): the bench as a whole rejects. Upstream marks the gap ("TODO(#22219): Move this check to the scoreboard", `M vseq:129`). The replay does not execute the sequence: "L3 flags" is the verdict of a Python equivalent (`replay.py:442-454`, `validate_cs.py::seq_model`); it flagged 56 of 56 / 51 of 51 fresh traces and 60 of 60 / 60 of 60 mutant runs. The equivalence is by reading. |
| 7 | K2 acknowledgement widened or duplicated: accepted by the scoreboard | Yes: D1 ("a single cycle pulse"). | `ack_widened`, `ack_duplicated`: 56, 56, 51, 3 to 60 / 51, 51, 45, 3 to 47 | as row 4; no component observes the pulse | see row 8 | CONFIRMED (scoreboard acceptance) | |
| 8 | ... "sequence-producible, without a sequence-level failure, when at most one command follows" (30 / 44 perturbed traces; mutants 13 to 15 / 11 to 14 per 100) | n/a | subset selected by `seq_model`: 14 of 51 / 23 of 45 fresh | `M cmds:127-139, 196-213`, `M vseq:116-131` | Not established | REFUTED as an established statement | The author states it rests on source reading (open item 2). The reading stops at `M cmds:197`. Continued (*read*): the last command's `send_cmd_req` returns on the stray pulse; `cmds_sent == cmds_gen` holds while that command is in flight (`M cmds:138, 196`); `disable fork` (`M cmds:200`) ends its push sequence; with `check_int_state` = 1 the sequence then reads the internal state while the command may still execute (`M cmds:206`), and when the stream does not end with Uninstantiate it calls `send_cmd_req` again (`M cmds:207-212`), which starts the killed push sequence. Neither outcome is "no sequence-level failure" by reading; neither is executed. The subset counts are outputs of a model that omits these lines. |
| 9 | K1' free-pin candidate: a word transferred between the header and the last command word of a Generate | The transfer position is not forbidden by any sentence (S-03 is a default). The trace is forbidden through D3 (one transfer too many) and, with forcing, D9 (flag 0 on a transmitted word). | stored witnesses: ACCEPT, 3 comparisons, items on lines 0 and 5 (both versions, X2). Real-data construction X6: 8 of 8 / 8 of 8 ACCEPT, baseline clean and ACCEPT, 14 to 29 / 10 to 38 comparisons including the data words of the affected Generate; REQ-22 at the inserted line in 5 / 6, REQ-17 in 8 / 8 | Section 6 | By grammar yes; by a design no | CONFIRMED WITH QUALIFICATION (as a candidate) | It is mechanism K1 at the start of the window, not a further mechanism. No RTL produces it. |
| 10 | K5 arbiter index 1 or 2 blinds the scoreboard, 3 is fatal | n/a (state of the checker; specification-clean traces) | X5: index 0: 12 of 12 ACCEPT; 1: 12 of 12 TIMEOUT (seed wait, 1 to 6 / 3 to 6 items unprocessed); 2: the same; 3: 12 of 12 REJECT (fatal of `collect_seeds`). `word_missing`: index 0, 11 of 11 / 12 of 12 REJECT; index 1, 3 REJECT and 8 TIMEOUT / 12 TIMEOUT | `M scb:603, 617-622, 655-667` | Not testable in the slice | CONFIRMED WITH QUALIFICATION | The index is a trace column supplied to the replay stub of `uvm_hdl_read`; no RTL trace has a non-zero value. The replay verdict TIMEOUT and the author's reading "the test ends without report" (Section 3.6, item 1) are two descriptions of one end state; neither is executed in the bench. |

Stored witnesses (X2): 143 replays of non-control witnesses and examples return the stored
verdict and the stored `n_compared` without exception (92 ACCEPT, 18 REJECT, 33 TIMEOUT). The
23 planted-defect control witnesses, which the author did not replay, are rejected by the real
classes in 20 cases and INVALID in 3 (record-only `g3` controls).

## 3. Calibration, S-01 and the false-alarm accounting

### 3.1 Calibration (claim A)

1. Specification layer. Stored: 0 `spec_viol` in 932 rows of `results/e08/calib_{master,eg}.json`
   (re-tabulated). Executed: 0 in 120 fresh in-grammar runs (X1) and 0 in 92 fresh
   out-of-grammar runs (X4); all 120 in-grammar runs are ACCEPT with 1 to 60 / 1 to 47
   comparisons. Verdict: CONFIRMED.
2. "S-01 fires on every RTL trace": REFUTED as worded. It fires on 400 of 400 in-grammar
   traces of each version (stored) and 60 of 60 (fresh). It does not fire on 9 of the 66 stored
   master out-of-grammar traces (`gen_first_{0,30,40,50}`, `res_first_{1,21,51}`,
   `upd_first_{12,42}`) and on 3 of 46 fresh ones; those carry S-02 and are incomplete harness
   runs. The table of Section 3.1 of the report has the right number (51 of 60); the sentence
   "S-01 is set on all of them" (Section 3.2, item 4) is wrong.

### 3.2 What S-01 is

1. `spec_csrng/silent_defaults.md`, S-01: "`req_ready = 0` in the cycles after the last word of
   a command other than Generate, up to and including its acknowledgement cycle." Its source is
   the drawing of `csrng_req_ready` in four waveforms; the Generate waveform of the same
   section draws the signal high throughout (ToO `M` 392, `E` 359).
2. The only sentence on the matter is the NOTE (D6, first sentence, also ToO `M` 354):
   the interface "does not accept further commands". `spec_csrng/ambiguities.md` A-01 records
   two readings, (a) `req_ready` low, (b) no command taken while `req_ready` may be high, and
   states that the Generate waveform contradicts (a) for Generate and nothing contradicts (b).
3. Both RTL versions follow reading (b): master raises `req_ready` on the acknowledgement line
   (first S-01 line equals the first acknowledgement line in the three stored rows inspected); earlgrey keeps it
   high from early in the command. With `req_valid` low the level of `req_ready` transfers
   nothing.
4. Finding. S-01 is not a wrong transcription of the drawings; it is one of two readings that
   the oracle's own record leaves open, and the unmodified design of both versions takes the
   other one on every in-grammar trace. A default that the reference design never satisfies
   cannot serve as a cleanliness condition. The counting rule "both layers clean" was thereby
   unsatisfiable, and "no false alarm is counted" is an artefact of that rule, not a finding
   about the checker.

### 3.3 The accounting redone with S-01 set aside

Stored data re-tabulated; fresh data from X4. A trace counts when it is output of the unmodified
RTL, the run is complete, the specification layer is clean, no silent id other than S-01 is
set, and the real classes REJECT.

| Version | Out-of-grammar streams | REJECT | of which complete and clean apart from S-01 | of which with S-02 (master, incomplete runs) or S-11 (earlgrey) | Failing check of the clean rejections |
|---|---|---|---|---|---|
| master, stored | 66 | 50 | 35 | 15 | 33 status `M scb:643`; 2 data `M scb:678` |
| earlgrey, stored | 66 | 45 | 40 | 5 | 36 status `E scb:629`; 4 data |
| master, fresh | 46 | 35 | 28 | 7 | 24 status, 4 data |
| earlgrey, fresh | 46 | 35 | 30 | 5 | 25 status, 5 data |

The author's figures 35 of 50 and 40 of 45 are reproduced. Judgement per base stream:

| Stream | RTL behaviour documented? | Real classes (stored and fresh agree) | False alarm with respect to the documentation? |
|---|---|---|---|
| Generate first | Yes: status 3 for a command without a prior Instantiate; no word | REJECT both versions, status 3 against expected 0, 1 comparison | Yes, both versions |
| Second Instantiate with a data word | Status 3 is documented; master acknowledges before the data word (S-02: not addressed by any sentence) and the harness run is incomplete | master REJECT; earlgrey TIMEOUT | master: not counted (documentation silent on the acknowledgement position; incomplete run). earlgrey: no rejection |
| Command after Uninstantiate | as above | master REJECT (S-02, incomplete); earlgrey ACCEPT, 4 comparisons | master: not counted. earlgrey: none |
| `RESEED_INTERVAL` = 1 | Yes: status 4 on the second Generate lies inside all three readings of the interval | REJECT both, status 4 against 0 | Yes, both versions |
| Invalid `acmd` 7 | Yes: status 1 | REJECT both, last item status 0 against expected 1 | Yes, both versions |
| Generate `glen` 0 | master: yes, status 2 (ToO `M` 185, 250). earlgrey: no sentence; "The <tt>glen</tt> field needs to be a minimum value of one" (ToO `E` 248) is an obligation of the requester, and the result is undefined | master REJECT, 0 against expected 2; earlgrey REJECT on the data of the next Generate | master: yes. earlgrey: no; the stream breaks a documented precondition, so neither a rejection nor an acceptance is judged |

Result: with S-01 set aside, 35 (master) and 40 (earlgrey) of the stored out-of-grammar runs,
and 28 and 30 of the fresh ones, are rejections of unmodified RTL whose behaviour is documented
and whose trace is clean on both layers: false alarms with respect to the documentation, in the
reduced replay environment. Among the six base streams: 4 (master) and 3 (earlgrey).

Mechanism (*read*, agreed with the report): the expected status is set when the erroneous item
is processed and is restored only at reset (`M scb:134`; set at `M scb:505-506, 563-570,
700-703`); a Generate item written at an error acknowledgement carries its own status against
an expectation that still holds the previous one (`M scb:643` before `:676`); a second
Instantiate re-keys the model (`M scb:504-511`) although RG says the invalid command "is
ignored".

Off-regression: CONFIRMED (*read*). The scoreboard and its fifos are connected only
`if (cfg.en_scb)` (`M dv/env/csrng_env.sv:70`, `E :76`). `cfg.en_scb = 0` at
`dv/tests/csrng_intr_test.sv:13` and `dv/tests/csrng_alert_test.sv:13` in both versions;
`csrng_err` runs on `csrng_intr_test` (`csrng_sim_cfg.hjson:92-95`, both versions).
`csrng_cmds_vseq` begins with Instantiate, draws the further commands from Generate, Reseed
and Update, and ends with an optional Uninstantiate (`M cmds:22-62`); `RESEED_INTERVAL` is
written only by `csrng_intr_vseq.sv:144` and `csrng_alert_vseq.sv:377-378` (`E :145`, `:323-324`);
`csrng_stress_all_vseq` runs smoke, common and cmds only (`:13-15`). Not checked: the `glen`
constraint of `csrng_item.sv:35-36` for the value 0.

Required statement: "The scoreboard class rejects documented behaviour of the unmodified RTL on
command streams with an erroneous command; 35 and 40 of 66 streams per version in the reduced
environment; unreachable by the regression, which sends such streams only with the scoreboard
disconnected." It is a false-alarm class of the scoreboard code, not of the bench as used.

## 4. Mutant re-measurement

### 4.1 Diffs (*read*)

| Mutation | Change against the base RTL | Author's label | Audit |
|---|---|---|---|
| `gen_extra` | one operand: `glen + 1` (`csrng_ctr_drbg.sv` master; `csrng_cmd_stage.sv` earlgrey) | plausible | plausible single fault |
| `ack_early` | master: one condition replaced by `1'b1`; earlgrey: one disjunct added | plausible | plausible (master); earlgrey is a chosen disjunct, acceptable |
| `ack_gated` | one conjunct on the acknowledgement output | plausible | plausible single fault |
| `ack_twice` | one added assignment in a state of the FSM | plausible | a constructed addition, not a mutation-operator fault; borderline |
| `ack_wide` | one added flop and one changed assignment | plausible | **contrived**: the same footprint as `fips_wait`, which the author labels contrived for that reason. The label is inconsistent |
| `sts_ack_only` | status output multiplexed on the acknowledgement | contrived | agreed |
| `fips_wait` | one added flop and one changed assignment | contrived | agreed |

### 4.2 Authenticity of the traces (*executed*, X3)

The stored example trace of each of the 12 mutants (all but `ack_gated`) is identical, pin by
pin and word by word, to a re-simulation of the mutant RTL on the named stream, and differs from
the unmodified RTL. The number of activated streams recounted on the author's 100 streams
equals the stored number for all 12. The first two fresh streams of every mutant, simulated
twice, give identical traces.

### 4.3 Fresh rates (*executed*, X1; 60 streams per version, seed 2611)

Per-run conditions: specification violation; unmodified RTL on the same stream
specification-clean and ACCEPT (60 of 60 per version); real classes ACCEPT with a compared item
written at or after the violation line. The author's driver does not test the baseline
condition per run (`e08_csrng.py::add_replay`); it holds for every stream here, so the omission
has no effect on the numbers.

| Mutant | Activated | Spec. violating | ACCEPT / REJECT | esc of 60 (rate) | Stored: per 100 | `n_compared` of esc | Sequence-model subset (author's "bench-silent") |
|---|---|---|---|---|---|---|---|
| `gen_extra_m` | 48 | 48 | 26 / 34 | 9 (15%) | 14 | 5 to 22 | 9; all single-Generate streams |
| `ack_early_m` | 1 | 1 | 60 / 0 | 1 (2%) | 2 | 19 | 1 |
| `ack_twice_m` | 47 | 47 | 60 / 0 | 42 (70%) | 70 | 5 to 60 | 8 (Section 2, row 8) |
| `ack_wide_m` | 60 | 60 | 60 / 0 | 56 (93%) | 94 | 2 to 60 | 5 (row 8) |
| `sts_ack_only_m` | 60 | 54 | 60 / 0 | 52 (87%) | 84 | 2 to 60 | 0; Python L3 equivalent flags 60 |
| `fips_wait_m` | 15 | 7 | 60 / 0 | 7 (12%) | 13 | 12 to 33 | 7 |
| `gen_extra_e` | 40 | 40 | 32 / 28 | 9 (15%) | 22 | 5 to 13 | 9; all single-Generate streams |
| `ack_early_e` | 28 | 23 | 59 / 1 | 21 (35%) | 32 | 5 to 47 | 21 |
| `ack_twice_e` | 40 | 40 | 53 / 7 | 30 (50%) | 52 | 5 to 47 | 9 (row 8) |
| `ack_wide_e` | 60 | 60 | 60 / 0 | 51 (85%) | 92 | 2 to 47 | 6 (row 8) |
| `sts_ack_only_e` | 60 | 49 | 60 / 0 | 44 (73%) | 79 | 3 to 47 | 0; Python L3 equivalent flags 60 |
| `fips_wait_e` | 15 | 8 | 60 / 0 | 8 (13%) | 13 | 7 to 28 | 8 |

No fresh run is TIMEOUT or INVALID. Verdict on the rates: CONFIRMED; every stored rate lies
within the sampling range of the fresh one. `ack_gated`: not re-measured.

### 4.4 The replay validation's mutant list

`harness/replay_csrng/validate.py` originally took its mutant list from the content of
`rtl_harness/csrng/mutants/`. When the 14 `e08_*` directories appeared there, the replay
auditor's re-run of the validation began to build them and was stopped
(`harness/replay_csrng/AUDIT_01.md`, R7 and line 309): that audit did not complete the master
validation through the mutants. The list is now pinned (`validate.py:404`, `MUTANTS`). The
stored `harness/replay_csrng/validation/RESULTS.txt` (2026-11-24 04:52, committed in `1980f3d`)
contains no `e08_` row and its `MUTANT` rows are the five pinned mutants: no stored validation
result is affected. A residual hazard remains: `e08_csrng.py::cmd_mutants` calls
`make_mutants.make()` on every invocation and writes into the shared directory.

## 5. Bounded statements

### 5.1 Reproduction (*executed*, X7; depth 20, `abc bmc3`, files `c05cfe7f7c4c9e34` oracle, `270e03de170f87f2` / `019b609fcc2fd550` ports, `51ca558cbc2a57e4` machine)

| Statement | Version | `Q_REQT` | Planted-defect control | `Q_REJ` | `Q_CLEAN` |
|---|---|---|---|---|---|
| H1 | master | PASS (41 s) | FAIL (22 s; copy hash `c325c2ea97d28d71`, equal to the author's) | FAIL (24 s) | FAIL (30 s) |
| H1 | earlgrey | PASS (46 s) | FAIL (23 s; `fe3080fc1ef4e77d`, equal to the author's) | FAIL (23 s) | FAIL (29 s) |
| H3 | master | PASS (111 s) | FAIL (58 s; `46fcb44a1c5e8bfd`, equal to the author's) | stored | stored |
| H3 | earlgrey | PASS (135 s) | FAIL (87 s; `bf6c8d137b9f2331`, equal to the author's) | stored | stored |
| H2 | master | PASS (425 s) | FAIL (34 s; `00d5f12f1960930a`, equal to the author's) | stored | stored |
| H2 | earlgrey | not reproduced (stored: PASS, 432 s) | stored | stored | stored |

Undriven and implicit wires. The logs contain no "has no driver" and no "implicitly declared".
The AIGER back end reports "Treating a total of 53 undriven bits in cs_conf_free like $anyseq";
the 53 bits were enumerated: they are the top-level inputs of the machine (the free pins, the
static configuration and `clk`), which is the intended construction. No run is void.

The stored planted-defect witnesses are accepted by the defective copy and rejected by the real
classes (X2: 20 of 20 final-form and first-form control witnesses with a valid replay), which
is the expected behaviour of a control.

### 5.2 The line after the end of the trace

The query is evaluated at solver step `eot` + 2 (`cs_conf_free.sv:383-386`); the oracle's
sticky verdict then includes the line after `eot`, whose pins are free. (a) FAIL to PASS is not
possible: every trace of the intended query extends by an idle line (`req_valid`, `rsp_ack`,
`gb_valid`, `es_ack` low) that satisfies every assumption of the machine, leaves `first_req_q`
and `cmp_strict_q` unchanged and keeps the sticky `spec_viol`; the extended trace is a
counterexample of the query as built, and a trace of 17 lines reaches the query at step 19,
inside depth 20. (b) PASS to FAIL is possible (a violation owed to the extra line) and affects
witnesses only; the author validates witnesses on the trace cut at `eot`. The PASS results
stand. Not examined: the port's behaviour after `eot` beyond the author's statement that it is
frozen.

### 5.3 What the assumptions exclude

| Assumption | Statement | Excludes by construction |
|---|---|---|
| `A_NOWAIT` (`genbits_ready` = 1 on every line) | H1, H3 | K2 early acknowledgement of a waiting word (row 4) and K4 (row 5): with ready high the rising-edge line is the transfer line, so the monitor's capture point and the documentation's transfer coincide |
| `A_NOSTRAY` | H1, H2, H3 | K2 widened, duplicated and idle acknowledgements (rows 7, 8) and every acknowledgement on or before the last-word line |
| `A_GBLATE2` | H1, H3 | K1' (row 9) |
| `A_GBGAP` | H1, H3 | consecutive transfers that form one rising edge (second variant of Section 3.3.8 of the report) |
| `A_STSREG` | H2 | K3 (row 6): the status is held, so the late sample equals the acknowledgement-cycle value |
| `A_ARB`, `A_SEEDWIN`, `A_NORACE` | all | K5, the port defect C1, every order-dependent trace |

At the same bounds and without the statement-specific assumptions the same cells fail with
witnesses that the real classes accept (stored `s1_{m,e}_g_r16`, `r07`, `r22`; replayed again
in X2: ACCEPT with 2 or 3 comparisons). Each statement therefore holds exactly on the part of
the space from which the escape mechanism of its requirement has been removed. H1 at `glen` 1
with ready high is the statement that a Generate acknowledged with SUCCESS after no transfer is
rejected; H2 that a wrong status held until the next comparison is rejected; H3 that a forced
flag that is 0 on the line the monitor samples is rejected. These are the three control classes
that the simulation already shows rejected in every run (`word_missing`, `sts_wrong_held`,
`fips_wrong`; fresh: 44 of 44 / 39 of 39 and 51 of 51 / 45 of 45 REJECT for the first two).
The statements are correct and say little.

### 5.4 Adequacy of the bound

`glen` 1 against a regression range of 1 to 4095; 3 commands against up to 21 per interface; 17
lines; no command data word (`CLEN` = 0). At `glen` 2 no run completed; a stopped solver gives
no statement, and the partial depths reported for `s2` (14 to 19 lines at bounds that require
more lines to place four commands and two words) are not statements about stage `s2`. No
bounded statement exists for a Generate of more than one word.

### 5.5 Sentences that are justified

For the composition of oracle revision 2 (default parameters, not independently audited) with
the committed checker port of each version, no CSRNG RTL in the loop, in-grammar, arbiter index
0, traces of at most 17 lines, at most 3 commands, `glen` = 1, no command data word, at most 2
queued seeds, and the assumptions of Section 3.3.3 of the report:

1. H1. With `genbits_ready` high on every line, `genbits_valid` low on every command-word line
   and on the line after each transfer, and every acknowledgement answering a completely
   transferred command: no trace exists in which a Generate is acknowledged with SUCCESS
   without its word having been transferred (first violation REQ-16), the port reports nothing,
   the port is neither in the seed wait nor in an open collection on the last line, and the
   port compares an item on a line strictly after the violation.
2. H2. With `csrng_rsp_sts` changing only on acknowledgement lines and every acknowledgement
   answering a completely transferred command: no such trace exists whose first violation is a
   non-zero status at an acknowledgement that must carry SUCCESS (REQ-07). Reproduced for
   master (5.1); earlgrey rests on the stored run.
3. H3. With forcing on and the assumptions of H1: no such trace exists whose first violation is
   a transferred word with `genbits_fips` = 0 (REQ-22).

Each sentence is about oracle and port. It transfers to the real classes only through the
port's audited fidelity and its flags. None is a statement about the CSRNG design, about
`glen` > 1, about a waiting word, or about the regression range. Verdict for H1, H2, H3:
CONFIRMED WITH QUALIFICATION (the qualification is Section 5.3 and 5.4).

## 6. The free-pin candidate K1'

1. Stored witness `results/e08/witnesses/s2_g3_req_m_g_r22.txt` (*executed*, X2): Instantiate
   with `flag0` true and forcing on (line 0, acknowledged on line 1); Generate header `glen` 1,
   `clen` 1 on line 2; a transfer with `genbits_fips` = 0 and tag 0 on line 3; the data word of
   the command on line 4; a second transfer with flag 1 and the same tag on line 5;
   acknowledgement and end on line 6. Real classes, with the reference model's data: ACCEPT, 3
   comparisons, items on lines 0 and 5. The earlgrey witness gives the same.
2. Trace through the original monitor (*read*). `collect_valid_trans` reads `clen` + 1 items
   from `csrng_cmd_fifo` before anything else (`M mon:62-74`); the push-pull monitor writes one
   item per transferred command word, so the task blocks until line 4. Only then is the fork
   entered and `@(posedge cfg.vif.mon_cb.cmd_rsp.genbits_valid)` armed (`M mon:76-79`). The
   pulse of line 3 has ended; the rising edge of line 5 is taken as word 0, with its flag 1
   (`M mon:80-81`). The item is written with the status of that line (`M mon:87`) and the
   scoreboard compares word 0 and flag against the model (`M scb:677-680`). The earlgrey lines
   are `E mon:63-64, 81-86, 91`.
3. Real-data construction (*executed*, X6). On 8 fresh RTL traces per version a line was
   inserted after the header of a Generate with `clen` >= 1: `genbits_valid` and
   `genbits_ready` high, the data of that Generate's first word, flag 0. Oracle: REQ-17 on all
   16 (at the last regular word), REQ-22 at the inserted line on 5 / 6 (on the others clause 1 of REQ-22 does not apply at
   that line and the oracle records silent ids only). Real
   classes: ACCEPT 8 of 8 / 8 of 8, 14 to 29 / 10 to 38 comparisons, the affected Generate's
   item compared with all `glen` words; interface-assertion and sequence equivalents silent.
4. Can the RTL produce it? No evidence that it can: 0 of the calibration traces and 0 of the
   mutant traces contain a transfer before the last command word; the generated data of a
   Generate with additional data depends on that data. No mutant realises it.
5. Does the documentation forbid it? The early position alone: no sentence. The trace: yes,
   through the count (D3) and, with forcing, the flag of a transmitted word (D9, D8).
6. Verdict: CONFIRMED WITH QUALIFICATION, as a candidate. It is the surplus-word mechanism K1
   with the surplus at the start of the window; it should be reported under K1, not as a
   further finding.

## 7. Arbiter index, prior art, port versions

### 7.1 Arbiter index (claim E)

Section 2, row 10. CONFIRMED WITH QUALIFICATION.

### 7.2 Prior art (claim F)

`docs/PRIOR_ART_VERIFIED.md`, Section 3.6 (lines 203-213), records the paper's sentence: "The
CSRNG scoreboard compares the generated bits and the command status, but not the alert outputs:
its error test turns off the fatal-alert check, and only field-encoding errors are tested to
raise the recoverable alert." and notes that the paper gives no derivation and no line
reference. The record's tables give for CSRNG 12 tested, 4 confirmed escapes (lines 50-53,
151). The stated blind spot is the alert outputs; alerts are not observed in the slice. "Outside
the slice" is accurate. The report's item 3 (the first half of the paper's sentence is refined
by K1 to K4) is a statement of this project and is correctly not attributed to the paper.
Verdict: CONFIRMED.

### 7.3 Port and oracle versions of the stored runs

From the SHA-256 prefixes in the 183 records of `results/e08/stages/` and file times:

| Group | Records | Port | Oracle | Machine | Record times |
|---|---|---|---|---|---|
| Committed port (`270e03de...`, `019b609f...`), live | 112 | committed | `c05cfe7f...` (committed) | `51ca558c...` (committed) | 05:46 to 06:58 |
| Planted-defect copies of the committed port (final form, `s1` and `s2`) | 11 | copies; the hashes of the `nodata` and `nofips` copies equal those of copies made by the auditor from the committed files | committed | committed | 05:46 to 06:34 |
| Superseded port (`5c50dc8d...`, `a25698b3...`), live | 48 | superseded | committed | three superseded machine versions | 04:39 to 05:19 |
| Planted-defect copies of the superseded port (first and strict forms) | 12 | copies of the superseded port | committed | superseded | 04:39 to 05:19 |

1. Every per-REQ cell (`Q_REQ` at `s1`: 56 records), every `Q_REQT`, `Q_REJ`, `Q_CLEAN` of the
   final form and every vacuity, `Q_FA` and silent-layer record used the committed port, oracle
   and machine. The author's statement is CONFIRMED.
2. Qualification. The committed port files carry the modification time 05:26:48 and the hash
   the report calls "current". The report calls the superseded port "the 05:26 port" (Sections
   3.3.8 and 4): the records on the superseded port end at 05:19. The naming is wrong; the
   classification of the runs is right. The 60 first-form and strict-form records (48 live, 12 controls) are on the
   superseded port and superseded machine versions and are record only, as the report says.
   The sentence "All 35 runs of this table used the current port files" includes the control
   runs, which by design use modified copies.

## 8. What survives, as claims a paper may make

All claims: original `csrng_monitor`, `push_pull_monitor`, `csrng_scoreboard` with the four
replay patches, reduced replay environment, one hardware application interface, both pinned
versions; nothing established in dvsim.

| # | Claim | Basis |
|---|---|---|
| 1 | The documentation-only oracle reports no specification violation on the unmodified RTL: 932 stored and 212 fresh runs. | 3.1 |
| 2 | The monitor counts rising edges of `genbits_valid` inside a window and never reads `genbits_ready`. A transferred word beyond `glen`, before or after the acknowledgement or before the last command word, is accepted in every perturbed trace (fresh: 48 of 48 and 40 of 40; 42 of 42 and 37 of 37; 16 of 16), with a later comparison in 81% to 93% of them. | rows 1, 2, 9 |
| 3 | A design that generates one block too many is rejected in every stream with a second Generate and accepted in every stream with a single Generate (about 15% of the harness streams have a later item); the later comparisons are then status comparisons. Whether the regression's end-of-test state check reports it is not established. | row 3 |
| 4 | A Generate acknowledged while its last word still waits for `genbits_ready`, which the documentation excludes, is accepted (fresh: 20 of 23 and 22 of 23 perturbed traces with a later comparison; single-condition RTL mutant: 2% of streams on master, 35% on earlgrey). No other layer examined by reading reports it. | row 4 |
| 5 | With FIPS forcing enabled, a word transmitted with the flag 0 after waiting is accepted (fresh: 8 of 8 and 9 of 9 forced traces; contrived mutant 12% and 13%). Without forcing the documentation is silent. | row 5 |
| 6 | The scoreboard compares the status one item late and not in the acknowledgement cycle; a status wrong in that cycle only passes the scoreboard and is caught by a check in the stimulus sequence, which upstream marks for relocation. This is a layering observation, not an escape of the bench. | row 6 |
| 7 | No component checks the width or the number of acknowledgement pulses; the scoreboard accepts a widened or duplicated pulse in every run. What the regression's sequence does with such a pulse is not established. | rows 7, 8 |
| 8 | The scoreboard code rejects documented behaviour of the unmodified RTL on streams with an erroneous command (35 and 40 of 66 per version), through an expected status that is never restored; the regression sends such streams only with the scoreboard disconnected. | 3.3 |
| 9 | The three bounded sentences of Section 5.5, with their bounds, as statements about oracle and port. | 5 |
| 10 | A wrong arbiter index of 1 or 2 leaves the scoreboard in its seed wait with later items unprocessed; 3 is fatal. Trace-column edit; not design output. | row 10 |
| 11 | The blind spot the prior art states for CSRNG (alerts) is outside the slice. | 7.2 |

Not supported: "bench-silent" as an established property of any class; "no false alarm"; a
count of widened or duplicated acknowledgements that are "sequence-producible"; K1' as a
separate mechanism; any bounded statement for `glen` > 1 or with `genbits_ready` low; "S-01 on
every RTL trace"; the label "plausible" for `ack_wide`.

Count of verdicts (rows 1 to 10 of Section 2; claim A in two parts; claim B in two parts; H1,
H2, H3; prior art; port versions; mutant rates; mutant labels): CONFIRMED 8 (rows 1, 2, 4, 7;
calibration; off-regression attribution and counts of the rejections; prior art; mutant rates).
CONFIRMED WITH QUALIFICATION 9 (rows 3, 5, 6, 9, 10; H1; H2; H3; port versions). REFUTED 4
(row 8; "S-01 on every RTL trace"; "no false alarm is counted"; the label "plausible" for
`ack_wide`).

## 9. Required corrections

### 9.1 To `docs/RESULTS_E08.md` (described, not applied)

| # | Place | Correction |
|---|---|---|
| R1 | Section 3.0, counting rules; Section 3.2 item 4; Section 3.10 claim 6 and the closing paragraph | Replace "No false alarm is counted" by the accounting of Section 3.3 of this audit: 35 and 40 off-regression false alarms with respect to the documentation, S-01 set aside, with the reduced-environment and unreachability qualification in the same sentence. Remove S-01 from the cleanliness condition. |
| R2 | Section 3.2 item 4; Section 3.1 A2 where generalised | "S-01 is set on all of them" is false for 9 master out-of-grammar traces; state 57 of 66. |
| R3 | Section 3.0 end-of-test argument; every use of "bench-silent" (Sections 3.3.2, 3.3.3, 3.5, 3.8, 3.10) | State that "bench-silent" is the output of a sequence model and a reading that stop at `cmds:197`. Add the end-of-test path `cmds:196-213` (early `cmds_sent == cmds_gen`, `disable fork`, `check_internal_state(.compare(1))` with `check_int_state_pct = 100`, the final Uninstantiate) and re-derive each label. Until executed, use "no report by the layers modelled". |
| R4 | Section 3.5, `gen_extra`; Section 3.10 claim 2 | Add: every escape is a single-Generate stream; the comparison at or after the violation is a status comparison; the end-of-test state check is not evaluated; 1 of 14 and 6 of 22 escapes leave a diverged state without Uninstantiate. |
| R5 | Sections 3.3.2, 3.5, 3.8, 3.10 claim 3: widened or duplicated acknowledgement | Withdraw the counts 30 / 44, 13 / 14, 15 / 11 as "bench-silent"; state scoreboard acceptance only, and the open question with the lines of Section 2, row 8. |
| R6 | Section 3.3.1 K3; Section 3.3.2; Section 3.10 claim 4 | State that "L3 flags" is a Python equivalent (`replay.py:442-454`), not the executed sequence; classify K3 as a scoreboard-layer gap that the regression's sequence check covers. |
| R7 | Section 3.3.1 K4 and the candidate table | Rename the class to the violated requirement: "flag 0 on a transmitted word with forcing on"; state the share of forced configurations. |
| R8 | Section 3.3.1 K2, documentation column | Record that the RG sentence on the acknowledgement of a Generate (D7) describes the software register; the hardware interface rests on D6 with D1, D3, D5. |
| R9 | Section 3.3.8 | Report K1' under K1 (surplus word at the start of the window); add the real-data construction or its equivalent. |
| R10 | Section 3.4 | Add the table of Section 5.3 of this audit; state that each statement coincides with a control class of the simulation; remove the `s2` partial depths from the result paragraph or mark them as no statement. |
| R11 | Section 3.5 | Label `ack_wide` contrived, or state the criterion that separates it from `fips_wait`. State that the baseline condition is not tested per run by the driver. |
| R12 | Sections 3.3.8 and 4 | Correct "the port of 05:26": the committed port has that modification time; the superseded port's records end at 05:19. |
| R13 | Section 3.6 item 1 | Reconcile the replay verdict TIMEOUT with the reading "the test ends without report". |
| R14 | Section 3.2, table of variants | Mark the 4 master `gen_first` ACCEPT rows as vacuous (`n_compared` 0, incomplete run). |

### 9.2 Requested of `spec_csrng/` (described, not applied)

| # | Request |
|---|---|
| S1 | S-01: remove it from the silent layer or move it to the unjudged set of `silent_defaults.md` 3.3. Reading (b) of A-01 is uncontradicted and is the behaviour of both designs on 800 of 800 in-grammar traces. Repeat the calibration; criterion: no silent id on in-grammar RTL. |
| S2 | S-02: record that the master RTL acknowledges an erroneous command before its data word; decide whether the default stays. Until then the 15 master rejections with S-02 remain unclassified. |
| S3 | REQ-16: cite D6 as the sentence for the hardware interface and mark D7 as the software register's description. |
| S4 | REQ-22 clause 1: state the identification of the instance's compliance flag with `genbits_fips`, and that the judged cycle is the transfer cycle. |
| S5 | S-11 (earlgrey `glen` 0): record it as a broken precondition of the requester with no default, since the RTL returns SUCCESS and one word. |
| S6 | Commission the independent audit of revision 2 before any E08 statement is used. |

# Session report: E08, control conformance of the OpenTitan CSRNG UVM checker with the documentation

Date: 2026-11-24. Author: agent (experiment E08). Commit range: uncommitted (the files on disk were
committed by the lead as work in progress in `d41e9e3`; this report and the reruns named in
Section 4 are later).

Status: **not audited.** Every statement about what the checker accepts or rejects is for the
original `csrng_monitor`, `push_pull_monitor` and `csrng_scoreboard` classes with the four patches
of `harness/replay_csrng/README.md` Section 3, in the reduced environment of
`harness/replay_csrng/` (one hardware application interface active, no reset or disable after
line 0, sequences and `cip_base_scoreboard` stubbed, Verilator 5.050, 2-state). Nothing is
established in the dvsim bench. There is no CSRNG RTL in any formal machine of this experiment:
no formal statement about the real design is made. Evidence labels follow `AGENTS.md`
Section 3.1.

## 1. Objective

Search, in both directions, for traces on which the CSRNG UVM checker (monitor plus scoreboard,
layer L1) is wrong with respect to the documentation, inside the control-conformance slice of
`harness/csrng/SCENARIO.md` Section 6 (one hardware application interface; generated data as a
tag; no AES or DRBG arithmetic in a formal model), for `master` (lowRISC/opentitan@d19cc6e4) and
`earlgrey_1.0.0` (@5f6c2406, the version studied by arXiv:2611.26588). Completion criterion: a
calibration table per version; the rejections of real RTL characterised against the oracle; the
accepted violations defined by mechanism with original-source lines, each confirmed on the real
classes with `n_compared` and an end-of-test argument; RTL mutants with measured rates; bounded
statements with their space, vacuity evidence and planted-defect controls; a comparison with the
prior art restricted to the verified record; requested oracle corrections.

## 2. Work performed

1. Read the components and their audits. No file under `spec_csrng/`, `checker_models/`,
   `harness/replay_csrng/`, `rtl_harness/csrng/*.sv|*.py` was edited.
2. Created `harness/formal_csrng/`: `cs_conf_free.sv` (product machine oracle x port, free pins),
   `run_cs.py` (SymbiYosys runner, one assertion per run; a log with "has no driver" or
   "implicitly declared" makes the run VOID; records the SHA-256 of oracle, port and machine per
   run), `validate_cs.py` (witness to trace; sequence model; order-dependence and seed-window
   tests; validation chain), `e08lib.py` (glue to the unchanged components),
   `make_mutants.py`.
3. Created `experiments/e08_csrng.py` (subcommands `calib`, `perturb`, `formal`, `guar`, `extra`,
   `mutants`, `arb`, `tables`).
4. Calibrated the oracle on the unmodified RTL of both versions (Section 3.1) and replayed every
   calibration trace on the real classes (Section 3.2).
5. Applied 23 perturbation classes to 120 RTL traces per version (Section 3.3.2).
6. Ran the formal stages of Sections 3.3.3 and 3.4 with `abc bmc3` on the host (Yosys 0.71,
   witness replay through `aigsmt z3`), at most three solver processes of this experiment at a
   time, and validated every witness.
7. Created 14 mutant directories `rtl_harness/csrng/mutants/e08_<name>_<m|e>/` (seven
   mutations, each on both versions; `base.txt`, `DESCRIPTION.txt`, `mutant.diff`) and ran the
   campaign of Section 3.5.
8. Ran the arbiter-index experiment (Section 3.6).
9. After the audits `checker_models/csrng/AUDIT_01.md` and `harness/replay_csrng/AUDIT_01.md`
   landed and the port and the replay engine were revised: added the assumptions `A_SEEDWIN`,
   `A_NORACE`, `A_NOB`; separated would-time-out and order-dependent runs; reran calibration,
   perturbation, mutants, arbiter index and the formal stages named in Section 4.
10. Wrote `results/e08/`: `calib_<v>.json`, `calib_<v>_summary.json`, `oog/`, `calib_traces/`,
    `perturb_<v>.json`, `perturb/`, `stages/` (one record per formal run), `witnesses/`,
    `mutants.json`, `mutants/`, `arb.json`, `tables.md`.

`README.md`, `MEMORY.md` and `AGENTS.md` are not updated (not owned by this experiment);
Section 6 lists the entries they need. `make lint` covers `rtl_harness/` top level only
(`rtl_harness/csrng/README.md` Section 8 item 5); the mutant files were compiled by
`run_rtl.py` (14 of 14 build).

## 3. Results

### 3.0 Method

**Component versions.** Oracle: `spec_csrng/` revision 2 (`csrng_spec_oracle.sv` SHA-256
`c05cfe7f7c4c9e34...`; revision 1 audited, revision 2 not re-audited). Checker ports:
`checker_models/csrng/` as committed in `f4bd658` (`csrng_checker_master.sv` `270e03de170f87f2...`,
`csrng_checker_eg.sv` `019b609fcc2fd550...`). Replay engine: `harness/replay_csrng/` final form
(verdicts ACCEPT, REJECT, TIMEOUT, INVALID; `replay.py` of 2026-11-24 03:52). Section 4 states
which runs used which port.

**Oracle settings.** Default parameters (`ERR_TAINT = 1`, `FIPS_CONST = 0`, `INST_SEQ_ONLY = 0`,
`STRICT = 0`); `DOC_VERSION` follows the version under test. A result that needs another setting
is in Section 3.3.7 and is labelled with the reading it rests on. Tags of RTL and perturbed
traces are assigned from the real data by `replay.label` (the real reference model).

**Counting rules (binding for every table).**

| Term | Condition |
|---|---|
| escape (counted) | (i) the oracle's specification layer is violated with the default parameters; (ii) the unmodified RTL on the same command stream is specification-clean; (iii) the real classes return ACCEPT (not TIMEOUT, not INVALID), an item written on a line at or after the first violation line is among the items the real scoreboard compared, and the run is not order-dependent |
| bench-silent | an escape that in addition is producible by the regression sequence (below), has no failing sequence self-check (L3) and no interface-assertion equivalent (L2) |
| would time out | no checker report, and the real test cannot end: a command without the acknowledgement the sequence waits for, or the scoreboard in the seed wait (replay verdict TIMEOUT). Never an acceptance. The test timeout is 200 ms (`third_party/opentitan/hw/dv/sv/dv_lib/dv_base_test.sv:15,117-118`; earlgrey `:15,68-69`; no CSRNG test overrides it: `grep -rn test_timeout_ns artifacts/opentitan_csrng/*/dv/` is empty) and precedes the two 1 s timers of the scoreboard (`M scb:142-159`; `E scb:79-82,98-101,109-123`) |
| order-dependent | an acknowledgement on the line of the `glen`-th rising edge of `genbits_valid` of the Generate being collected (`checker_models/csrng/AUDIT_01.md` Section 6.2): reported separately, never counted |
| silent-layer observation | specification layer clean, a silent default deviates, real classes ACCEPT: not an escape |
| false alarm (counted) | the trace is output of the unmodified RTL, both oracle layers are clean, the real classes REJECT |

`M mon`, `E mon`, `M scb`, `E scb`, `M if` denote `csrng_agent/csrng_monitor.sv`,
`dv/env/csrng_scoreboard.sv`, `csrng_agent/csrng_if.sv` under
`artifacts/opentitan_csrng/{master,earlgrey_1.0.0}/`; `M vseq`, `E vseq` denote
`dv/env/seq_lib/csrng_base_vseq.sv`.

**End-of-test argument (used for every counted escape).** By reading of the original source
(hypothesis for the dvsim bench; test: one dvsim run of `csrng_cmds` with the mutant).

1. `csrng_cmds_vseq` pops the next item and calls `send_cmd_req` in the time step in which the
   previous call returns (`M/dv/env/seq_lib/csrng_cmds_vseq.sv:127-139`, `E ...:123-136`).
   `send_cmd_req` forks the command words and waits for the next sampled `csrng_rsp_ack`, then
   checks `csrng_rsp_sts == exp_sts` (`M vseq:116-131`, `E vseq:110-125`). The sequence ends
   when every command has returned (`M cmds_vseq:197`).
2. A trace is *sequence-producible* if for every command with a successor the first
   acknowledgement after the one taken for its predecessor lies after its last word, and the
   successor is presented later (`validate_cs.py::seq_model`). If the taken acknowledgement
   precedes the completion of a command with a successor, the sequence starts
   `m_edn_push_seq[app]` again while it runs, which UVM reports as fatal `SEQ_NOT_DONE`
   (`third_party/uvm/verilator-uvm/src/seq/uvm_sequence_base.svh:309-312`); such a trace is not
   what the bench produces.
3. If every command of the trace is acknowledged in this sense, the sequence ends, the test ends
   without a timeout, and `check_phase` of the scoreboard contains no check (`M scb:440-443`,
   `E scb:429-432`). The traces of this report are shorter than 30,000 lines; at the slowest
   clock of the bench (5 MHz, `dv_macros.svh:585-591`) that is 6 ms.
4. Not covered: the final Uninstantiate and internal-state read-out of `csrng_cmds`
   (`M cmds_vseq:203-215`), the two other application interfaces, disable rounds.

**Regression reachability labels** (rule 5). *regression-range*: `scn_oob = 000`, i.e. the
grammar of `csrng_cmds_vseq:22-65` with `RESEED_INTERVAL` at its reset value. *off-regression*:
`scn_oob[0]` or `[2]` set; every such stream is sent only by `csrng_intr`, `csrng_err`,
`csrng_alert`, which run with the scoreboard disconnected (`dv/tests/csrng_intr_test.sv:13`,
`dv/tests/csrng_alert_test.sv:13`, both versions; `csrng_err` uses `csrng_intr_test`,
`M/dv/csrng_sim_cfg.hjson:92-95`; the monitors are connected only `if (cfg.en_scb)`,
`M/dv/env/csrng_env.sv:70-76`, `E ...:76-82`). *untestable in the slice*: needs a second active
interface, a disable, a reset or a register read.

### 3.1 Experiment A: calibration of the oracle on the unmodified RTL

Command: `.venv/bin/python experiments/e08_csrng.py calib --n 400 --seed 8 --noog 60` (verified
2026-11-24; rerun after the replay engine was finalised; `results/e08/calib_<v>.json`). In-grammar
streams: `run_rtl.gen_scenarios(400, 8, v)`. Out-of-grammar: the six streams of the replay
validation and 60 variants in ten kinds (`e08lib.oog_variants`).

| Version | Class | Streams | Completed | Commands | Words | spec_viol | Silent ids (streams) | ERR_TAINT=0 / INST_SEQ_ONLY / FIPS_CONST spec_viol | Real classes ACCEPT / REJECT / TIMEOUT / INVALID | n_compared range | Port (exact) differs, unflagged | arb_idx != 0 lines |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| master | gram | 400 | 400 | 1785 | 4023 | 0 | {'S-01': 400} | 0 / 0 / 0 | 400 / 0 / 0 / 0 | [1, 65] | 0 | 0 |
| master | oog6 | 6 | 4 | 23 | 4 | 0 | {'S-01': 6, 'S-02': 2} | 0 / 0 / 0 | 0 / 6 / 0 / 0 | [1, 5] | 0 | 0 |
| master | oogv | 60 | 43 | 329 | 89 | 0 | {'S-01': 51, 'S-02': 17, 'S-08': 6} | 0 / 0 / 0 | 10 / 44 / 6 / 0 | [0, 12] | 0 | 0 |
| eg | gram | 400 | 400 | 1811 | 4405 | 0 | {'S-01': 400} | 0 / 0 / 0 | 400 / 0 / 0 / 0 | [1, 66] | 0 | 0 |
| eg | oog6 | 6 | 6 | 23 | 6 | 0 | {'S-01': 6, 'S-11': 1} | 0 / 0 / 0 | 1 / 4 / 1 / 0 | [1, 5] | 0 | 0 |
| eg | oogv | 60 | 60 | 329 | 134 | 0 | {'S-01': 60, 'S-08': 6, 'S-11': 6} | 0 / 0 / 0 | 8 / 41 / 11 / 0 | [1, 12] | 0 | 0 |

Results (all verified by the command above).

| # | Result |
|---|---|
| A1 | Specification layer: 0 disagreements in 932 runs (466 per version; 4,300 commands, 8,661 transferred words). The triage list of rule 2 is empty: no RTL-versus-documentation discrepancy, no oracle gap in the specification layer, no harness artifact with a verdict. The same holds with `ERR_TAINT = 0`, `INST_SEQ_ONLY = 1` and `FIPS_CONST = 1`. |
| A2 | Silent layer, in-grammar: S-01 on 400 of 400 traces of each version and no other id. Cause (verified on `rtl_harness/csrng/examples/master_ins_gen1_gen2_uni.txt`, line 65): the master RTL raises `csrng_req_ready` on the acknowledgement line; the earlgrey RTL keeps it high between the last word and the acknowledgement (`rtl_harness/csrng/README.md` Section 6). The default S-01 is satisfied by neither design on any trace: requested oracle correction O-1. |
| A3 | Silent layer, out-of-grammar. S-02 (master, 19 runs): an erroneous command with a data word is acknowledged on the line of that word (`results/e08/oog/master_second_ins.txt`, line 66). S-08 (12 runs): Uninstantiate of an uninstantiated instance returns SUCCESS in both versions. S-11 (earlgrey, 7 runs): Generate with `glen` = 0 is acknowledged with SUCCESS and transfers one word (`results/e08/oog/eg_glen_0.txt`, lines 103-105). |
| A4 | Version difference under `DOC_VERSION`. The earlgrey RTL behaviour for `glen` = 0 violates the master documentation (REQ-12, REQ-19 when judged with `DOC_VERSION = 0`) and is undefined in the earlgrey documentation (A-06). The master RTL returns status 2 and no word. This is a documented change between the versions, not a discrepancy inside one. |
| A5 | 19 of 66 master out-of-grammar runs end at the line limit with the stream incomplete. Cause: the host driver of `rtl_harness/csrng/trace_tb.sv` starts to wait for the acknowledgement after the last word and misses one on that line (`rtl_harness/csrng/README.md` Section 8 item 4). This is a harness limitation; the recorded lines are RTL output and are judged as a prefix. The real sequence starts its wait when the command is issued (`M vseq:121-127`); whether it then continues is not established. |
| A6 | `cmd_arb_idx_q` is 0 on every line of the 932 traces. |
| A7 | The Python port in exact mode agrees with the real classes on every unflagged calibration trace (0 differences). |

### 3.2 Experiment B: completeness direction, by simulation

Every calibration trace was replayed on the real classes (`replay_many`; same command).

1. **In-grammar: no rejection.** 400 of 400 traces per version are accepted, with 1 to 65
   (master) and 1 to 66 (earlgrey) comparisons, 0 TIMEOUT, 0 INVALID (verified). This widens the
   34 traces per version of the replay validation. It is a sample, not a proof.
2. **The six out-of-grammar streams.** master 6 of 6 REJECT; earlgrey 4 of 6 REJECT, 1 ACCEPT,
   1 TIMEOUT (verified; the replay audit states the same split with the earlier verdict
   vocabulary).

| Version | Stream | Acknowledgements (line, status) | Completed | spec ids | silent ids | Real classes | n_compared | Report | L3 errors | scn_oob |
|---|---|---|---|---|---|---|---|---|---|---|
| master | gen_first | [[4, 3], [66, 0], [144, 0], [152, 0]] | True | [] | ['S-01'] | REJECT | 1 | :643 Check failed cs_item[app].status == cmd_sts[app] (3 [0x3] vs 0 [0x0]) | 1 | [1, 0, 0] |
| master | second_ins | [[62, 0], [66, 3]] | False | [] | ['S-01', 'S-02'] | REJECT | 2 | :643 Check failed cs_item[app].status == cmd_sts[app] (3 [0x3] vs 0 [0x0]) | 1 | [1, 0, 0] |
| master | cmd_after_uni | [[62, 0], [70, 0], [74, 3]] | False | [] | ['S-01', 'S-02'] | REJECT | 3 | :643 Check failed cs_item[app].status == cmd_sts[app] (3 [0x3] vs 0 [0x0]) | 1 | [1, 0, 0] |
| master | reseed_interval_1 | [[62, 0], [140, 0], [144, 4], [152, 0]] | True | [] | ['S-01'] | REJECT | 4 | :643 Check failed cs_item[app].status == cmd_sts[app] (4 [0x4] vs 0 [0x0]) | 1 | [0, 0, 1] |
| master | invalid_acmd | [[62, 0], [66, 1], [144, 0], [152, 0]] | True | [] | ['S-01'] | REJECT | 5 | :643 Check failed cs_item[app].status == cmd_sts[app] (0 [0x0] vs 1 [0x1]) | 1 | [1, 0, 0] |
| master | glen_0 | [[62, 0], [66, 2], [144, 0], [152, 0]] | True | [] | ['S-01'] | REJECT | 5 | :643 Check failed cs_item[app].status == cmd_sts[app] (0 [0x0] vs 2 [0x2]) | 1 | [1, 0, 0] |
| eg | gen_first | [[4, 3], [72, 0], [161, 0], [228, 0]] | True | [] | ['S-01'] | REJECT | 1 | :629 Check failed cs_item[app].status == cmd_sts[app] (3 [0x3] vs 0 [0x0]) | 1 | [1, 0, 0] |
| eg | second_ins | [[68, 0], [72, 3], [161, 0]] | True | [] | ['S-01'] | TIMEOUT | 2 | - | 1 | [1, 0, 0] |
| eg | cmd_after_uni | [[68, 0], [134, 0], [138, 3], [206, 0]] | True | [] | ['S-01'] | ACCEPT | 4 | - | 1 | [1, 0, 0] |
| eg | reseed_interval_1 | [[68, 0], [157, 0], [161, 4], [228, 0]] | True | [] | ['S-01'] | REJECT | 4 | :629 Check failed cs_item[app].status == cmd_sts[app] (4 [0x4] vs 0 [0x0]) | 1 | [0, 0, 1] |
| eg | invalid_acmd | [[68, 0], [72, 1], [161, 0], [228, 0]] | True | [] | ['S-01'] | REJECT | 5 | :629 Check failed cs_item[app].status == cmd_sts[app] (0 [0x0] vs 1 [0x1]) | 1 | [1, 0, 0] |
| eg | glen_0 | [[68, 0], [105, 0], [193, 0], [260, 0]] | True | [] | ['S-01', 'S-11'] | REJECT | 4 | :660 Check failed cs_item[app].genbits_q[i] == prd_genbits_q[app][i] (7031166760385838089793657 | 0 | [1, 0, 0] |

Characterisation (every stream is off-regression: `scn_oob[0]` or `scn_oob[2]`).

| Stream | RTL behaviour documented? | Checker mechanism (original lines) | False alarm with respect to the documentation? |
|---|---|---|---|
| Generate first | Yes: status 3 (REQ-09), no word (REQ-19). Both layers clean apart from S-01. | The Generate item is written at the acknowledgement and carries its own status 3 (`M mon:84-87`, `E mon:89-91`); the expected status is still 0 because the model has not processed the item (`M scb:643` before `:676`; `E scb:629` before `:658`). | master, earlgrey: yes, modulo S-01. |
| Second Instantiate | Yes: status 3 (REQ-10). master in addition S-02 (acknowledgement on the data-word line). | master: the item is written on that line and carries 3 against expected 0 (`M scb:643`). earlgrey: the item carries 0; the scoreboard then waits for a seed that a conformant design never requests for a rejected Instantiate (`E scb:640-654`, `:107-124`): TIMEOUT, later items unprocessed. | master: rejection of documented behaviour; the trace deviates from the silent default S-02, so it is reported as a silent-layer case, not counted. earlgrey: not a rejection. |
| Command after Uninstantiate | Yes: status 3 (REQ-09). master S-02. | master as above. earlgrey: accepted with 4 comparisons; the status lag of the monitor and the lag of the expectation cancel. | master: silent-layer case (S-02). earlgrey: none. |
| `RESEED_INTERVAL` = 1 | Yes: status 4 on the second Generate (inside the three readings of REQ-13), no word. | As "Generate first": item written at the error acknowledgement (`M scb:643`, `E scb:629`). | Both: yes, modulo S-01. |
| Invalid `acmd` 7 | Yes: status 1 (REQ-08). | The expected status is set to 1 when the item is processed and is never returned to SUCCESS (`M scb:700-703`, reset only at `:134`; `E scb:702`, `:96`); the last item carries 0 against expected 1. | Both: yes, modulo S-01. |
| Generate `glen` 0 | master: yes, status 2 (REQ-12). earlgrey: undefined (S-11). | master: stale expectation 2 (`M scb:563-568`). earlgrey: the model steps without generating (`E scb:546-576`), the RTL generates one block; the next Generate fails the data comparison (`E scb:660`). | master: yes, modulo S-01. earlgrey: the documentation is silent; not counted. |

3. **Variants.** 44 of 60 (master) and 41 of 60 (earlgrey) are rejected.

| Version | Kind | n | REJECT | REJECT with silent ids within {S-01} | ACCEPT | TIMEOUT | Incomplete runs | Other silent ids |
|---|---|---|---|---|---|---|---|---|
| master | gen_first (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| master | second_ins (six) | 1 | 1 | 0 | 0 | 0 | 1 | {'S-02': 1} |
| master | cmd_after_uni (six) | 1 | 1 | 0 | 0 | 0 | 1 | {'S-02': 1} |
| master | reseed_interval_1 (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| master | invalid_acmd (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| master | glen_0 (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| master | gen_first | 6 | 2 | 2 | 4 | 0 | 4 | {'S-02': 4} |
| master | res_first | 6 | 3 | 0 | 0 | 3 | 3 | {'S-02': 3} |
| master | upd_first | 6 | 6 | 4 | 0 | 0 | 2 | {'S-02': 2} |
| master | uni_first | 6 | 0 | 0 | 6 | 0 | 0 | {'S-08': 6} |
| master | second_ins | 6 | 6 | 0 | 0 | 0 | 6 | {'S-02': 6} |
| master | cmd_after_uni | 6 | 3 | 1 | 0 | 3 | 2 | {'S-02': 2} |
| master | ri_small | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| master | invalid_acmd | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| master | glen_0 | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| master | second_ins_clen0 | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | gen_first (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| eg | second_ins (six) | 1 | 0 | 0 | 0 | 1 | 0 | {} |
| eg | cmd_after_uni (six) | 1 | 0 | 0 | 1 | 0 | 0 | {} |
| eg | reseed_interval_1 (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| eg | invalid_acmd (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| eg | glen_0 (six) | 1 | 1 | 0 | 0 | 0 | 0 | {'S-11': 1} |
| eg | gen_first | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | res_first | 6 | 1 | 1 | 0 | 5 | 0 | {} |
| eg | upd_first | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | uni_first | 6 | 0 | 0 | 6 | 0 | 0 | {'S-08': 6} |
| eg | second_ins | 6 | 3 | 3 | 0 | 3 | 0 | {} |
| eg | cmd_after_uni | 6 | 3 | 3 | 0 | 3 | 0 | {} |
| eg | ri_small | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | invalid_acmd | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | glen_0 | 6 | 4 | 0 | 2 | 0 | 0 | {'S-11': 6} |
| eg | second_ins_clen0 | 6 | 6 | 6 | 0 | 0 | 0 | {} |

4. **Count under rule 3.** The literal condition "both oracle layers clean" is met by no RTL
   trace of either version, in or out of the grammar, because S-01 is set on all of them (A2).
   No false alarm is counted. With S-01 set aside (requested correction O-1), 35 of the 50
   master rejections and 40 of the 45 earlgrey rejections are on traces that are clean on both
   layers; all are off-regression. They are the status-expectation mechanisms above and the
   re-keying of the model on a second Instantiate (`M scb:504-511`, `E scb:494-501`); the
   remainder carries S-02 (master) or S-11 (earlgrey).
5. Not shown: any rejection of in-grammar RTL with the second hardware interface or the software
   instance active, with disable rounds, or with `glen` above 24.

### 3.3 Experiment C: soundness direction

#### 3.3.1 Mechanisms

Classes are defined by the checker mechanism. The candidates named in the assignment map to
them as stated in the last column. The list is what the experiment found and confirmed; it is
not complete (Section 3.3.3, limits).

| ID | Mechanism | Original lines | Documentation status of the accepted behaviour | Layers L2, L3 | Candidates of the assignment |
|---|---|---|---|---|---|
| K1 | `genbits_valid` is read only inside the collection window of a Generate: from the line after its last command word to its `glen`-th rising edge. The item is then written and the monitor returns to the command fifo; the scoreboard compares indices 0 to `glen` - 1. | window `M mon:76-82`, `E mon:81-87`; write `M mon:93`, `E mon:94`; next command `M mon:63`, `E mon:64`; compare `M scb:677-680`, `E scb:659-662` | A transferred surplus word is forbidden under every reading: REQ-17 (class F) before the acknowledgement, REQ-18 (class R) after it or during another command. A word offered and never taken is silent (S-23). | silent | surplus word |
| K1' | Same window, start side: a word transferred between the header of a Generate and its last command word, or held high across the last-word line, is not captured (no rising edge after the wait starts). | `M mon:62-63,78-79`; `harness/replay_csrng/SETTLED.md` M5, M6 | The transfer itself is admitted (S-03 silent). A violation arises through its consequence: the flag of that word (REQ-22 clause 1 with forcing) or the count (REQ-17 when `glen` further words follow). | silent | found at stage `s2` (Section 3.3.8); candidate |
| K2 | The acknowledgement is not observed: it only ends a collection that has fewer than `glen` words. Its presence, number, width and position relative to the genbits transfers are unchecked. | `M mon:76-85`, `E mon:81-90`; `M if:68-85` | Early acknowledgement of a Generate (before `glen` transfers): REQ-16, class F. Two-cycle or duplicated pulse: REQ-05, class F. Pulse without command: REQ-04. Missing acknowledgement: liveness, not judged by the oracle. | L3 only through the sequence taking the pulse (see 3.3.2) | acknowledgement missing, duplicated, widened, early |
| K3 | The status is sampled when the item is written (last command word, `glen`-th rising edge, or the acknowledgement that cuts a collection short), never in the acknowledgement cycle of a completed command. | `M mon:87`, `E mon:91`; compared `M scb:643`, `E scb:629` | Wrong status in the acknowledgement cycle: REQ-07 and the other status requirements, class F, where the oracle judges the status (not for Instantiate or Reseed with `flag0` other than 0x9, blind spot B-5). Status on an idle line: not defined by the documentation, never judged (X-06): no violation. | L3 catches on every hardware command (`M vseq:130`, `E vseq:124`) | wrong status on the acknowledgement line; status on an idle line |
| K4 | Word and flag are captured on the line of the rising edge of `genbits_valid`; `genbits_ready` is never read. | `M mon:79-81`, `E mon:84-86` | Flag 0 in the transfer cycle with forcing enabled: REQ-22 clause 1, class F. Without forcing, and for the data, the documentation is silent on holding while ready is low (S-06, S-07, S-24; confirmed by `spec_csrng/AUDIT_01.md`). | data: L2 (`push_pull_if.sv:120-121`); flag: none (`csrng_if.sv:49-50`) | (not in the list) |
| K5 | The scoreboard of an instance stops in the seed wait; later items are not processed and nothing is reported at the end. | `M scb:655-667,140-160`; `E scb:640-654,107-124`; `check_phase` `M scb:440-443`, `E scb:429-432` | n/a (a state of the checker) | n/a | arbiter index (Section 3.6); every such end state is "would time out" |

#### 3.3.2 Simulation: perturbation classes on real RTL traces

Command: `.venv/bin/python experiments/e08_csrng.py perturb --n 120 --seed 8` (verified
2026-11-24 on the final replay engine; `results/e08/perturb_<v>.json`, examples in
`results/e08/perturb/`). Base traces: the first 120 calibration scenarios per version (all
specification-clean and accepted, Section 3.1). The 18 classes of `tracegen.PERTURB` and five
classes of this experiment (last-command variants; `ack_early_gen`; `surplus_word_after_ack`).
A perturbed trace is not the output of a design; reachability by a design is Section 3.5.

| Version | Class | n | spec_viol | first REQ ids | ACCEPT | REJECT | INVALID | spec_viol and ACCEPT | ... with a comparison at or after | ... and producible, not pending, L2 and L3 silent | L3 flags | L2 flags | would time out: ACCEPT (with spec_viol) | order-dependent (spec_viol and ACCEPT) | spec_viol, ACCEPT, not producible | silent-only ACCEPT | FIPS_CONST=1 only, ACCEPT | n_compared (escapes) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| master | bit_flip | 90 | 0 | {} | 0 | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | surplus_word_copy | 90 | 90 | {'REQ-17': 90} | 90 | 0 | 0 | 90 | 82 | 82 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 59] |
| master | surplus_word_other | 90 | 90 | {'REQ-17': 90} | 90 | 0 | 0 | 90 | 82 | 82 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 59] |
| master | word_missing | 88 | 88 | {'REQ-16': 88} | 0 | 88 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | ack_missing_last | 120 | 0 | {} | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 120 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | ack_duplicated | 111 | 111 | {'REQ-05': 111} | 111 | 0 | 0 | 111 | 92 | 30 | 0 | 0 | 0 (0) | 0 (0) | 62 | 0 | 0 | [3, 59] |
| master | ack_widened | 111 | 111 | {'REQ-05': 111} | 111 | 0 | 0 | 111 | 92 | 30 | 0 | 0 | 0 (0) | 0 (0) | 62 | 0 | 0 | [3, 59] |
| master | sts_wrong_at_ack | 111 | 103 | {'REQ-07': 94, 'REQ-19': 64, 'REQ-11': 9} | 111 | 0 | 0 | 103 | 86 | 0 | 111 | 0 | 0 (0) | 0 (0) | 0 | 8 | 0 | [3, 59] |
| master | sts_wrong_held | 92 | 86 | {'REQ-07': 86, 'REQ-19': 58} | 0 | 92 | 0 | 0 | 0 | 0 | 92 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | sts_outside_ack_sampled | 97 | 0 | {} | 0 | 97 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | sts_outside_ack_unsampled | 120 | 0 | {} | 120 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | data_change_late | 90 | 0 | {} | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 90 | 0 (0) | 0 (0) | 0 | 90 | 0 | None |
| master | data_change_early | 90 | 0 | {} | 0 | 90 | 0 | 0 | 0 | 0 | 0 | 90 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | fips_change_late | 90 | 19 | {'REQ-22': 19} | 90 | 0 | 0 | 19 | 19 | 19 | 0 | 0 | 0 (0) | 0 (0) | 0 | 71 | 70 | [5, 39] |
| master | fips_change_early | 90 | 0 | {} | 0 | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | fips_wrong | 90 | 15 | {'REQ-22': 15} | 0 | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | cmd_without_ack | 92 | 92 | {'REQ-03': 92} | 92 | 0 | 0 | 92 | 0 | 0 | 0 | 0 | 92 (92) | 0 (0) | 0 | 0 | 0 | None |
| master | cmds_swapped | 54 | 47 | {'REQ-18': 19, 'REQ-17': 9, 'REQ-16': 13, 'REQ-09': 6} | 12 | 42 | 0 | 6 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 1 | 0 | None |
| master | ack_widened_last | 120 | 120 | {'REQ-05': 120} | 120 | 0 | 0 | 120 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | ack_duplicated_last | 120 | 120 | {'REQ-05': 120} | 120 | 0 | 0 | 120 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | sts_wrong_at_last_ack | 120 | 105 | {'REQ-07': 48, 'REQ-11': 57, 'REQ-19': 30} | 120 | 0 | 0 | 105 | 0 | 0 | 120 | 0 | 0 (0) | 0 (0) | 0 | 15 | 0 | None |
| master | ack_early_gen | 45 | 45 | {'REQ-16': 45} | 45 | 0 | 0 | 45 | 40 | 40 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [6, 59] |
| master | surplus_word_after_ack | 77 | 77 | {'REQ-18': 77} | 77 | 0 | 0 | 77 | 64 | 64 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 59] |
| eg | bit_flip | 86 | 0 | {} | 0 | 86 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | surplus_word_copy | 86 | 86 | {'REQ-17': 86} | 86 | 0 | 0 | 86 | 82 | 82 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 66] |
| eg | surplus_word_other | 86 | 86 | {'REQ-17': 86} | 86 | 0 | 0 | 86 | 82 | 82 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 66] |
| eg | word_missing | 80 | 80 | {'REQ-16': 80} | 0 | 80 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | ack_missing_last | 120 | 0 | {} | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 120 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | ack_duplicated | 110 | 110 | {'REQ-05': 110} | 110 | 0 | 0 | 110 | 97 | 44 | 0 | 0 | 0 (0) | 0 (0) | 53 | 0 | 0 | [3, 66] |
| eg | ack_widened | 110 | 110 | {'REQ-05': 110} | 110 | 0 | 0 | 110 | 97 | 44 | 0 | 0 | 0 (0) | 0 (0) | 53 | 0 | 0 | [3, 66] |
| eg | sts_wrong_at_ack | 110 | 97 | {'REQ-11': 7, 'REQ-07': 90, 'REQ-19': 57} | 110 | 0 | 0 | 97 | 85 | 0 | 110 | 0 | 0 (0) | 0 (0) | 0 | 13 | 0 | [3, 66] |
| eg | sts_wrong_held | 97 | 85 | {'REQ-07': 85, 'REQ-19': 56} | 0 | 97 | 0 | 0 | 0 | 0 | 97 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | sts_outside_ack_sampled | 100 | 0 | {} | 0 | 100 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | sts_outside_ack_unsampled | 120 | 0 | {} | 120 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | data_change_late | 86 | 0 | {} | 86 | 0 | 0 | 0 | 0 | 0 | 0 | 86 | 0 (0) | 0 (0) | 0 | 85 | 0 | None |
| eg | data_change_early | 86 | 0 | {} | 0 | 86 | 0 | 0 | 0 | 0 | 0 | 86 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | fips_change_late | 86 | 21 | {'REQ-22': 21} | 86 | 0 | 0 | 21 | 21 | 21 | 0 | 0 | 0 (0) | 0 (0) | 0 | 65 | 55 | [5, 47] |
| eg | fips_change_early | 86 | 0 | {} | 0 | 86 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | fips_wrong | 86 | 20 | {'REQ-22': 20} | 0 | 86 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | cmd_without_ack | 97 | 97 | {'REQ-03': 97} | 97 | 0 | 0 | 97 | 0 | 0 | 0 | 0 | 97 (97) | 0 (0) | 0 | 0 | 0 | None |
| eg | cmds_swapped | 43 | 37 | {'REQ-16': 21, 'REQ-17': 4, 'REQ-09': 12} | 7 | 36 | 0 | 2 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 4 | 0 | None |
| eg | ack_widened_last | 120 | 120 | {'REQ-05': 120} | 120 | 0 | 0 | 120 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | ack_duplicated_last | 120 | 120 | {'REQ-05': 120} | 120 | 0 | 0 | 120 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | sts_wrong_at_last_ack | 120 | 108 | {'REQ-11': 63, 'REQ-07': 45, 'REQ-19': 23} | 120 | 0 | 0 | 108 | 0 | 0 | 120 | 0 | 0 (0) | 0 (0) | 0 | 12 | 0 | None |
| eg | ack_early_gen | 42 | 42 | {'REQ-16': 42} | 42 | 0 | 0 | 42 | 38 | 38 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 48] |
| eg | surplus_word_after_ack | 67 | 67 | {'REQ-18': 67} | 67 | 0 | 0 | 67 | 56 | 56 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 66] |

Reading of the table, per candidate of the assignment.

| Candidate | Forbidden under every admissible reading? | Real classes | Status |
|---|---|---|---|
| Surplus genbits word before the acknowledgement | Yes (REQ-17) | ACCEPT 90 of 90 (master), 86 of 86 (earlgrey) | **Confirmed escape, bench-silent, regression-range**: 82 and 82 with a comparison at or after the word (4 to 59 and 4 to 66 comparisons); the others have no later item. Mechanism K1. |
| Surplus word after the acknowledgement | Yes (REQ-18) | ACCEPT 77 of 77, 67 of 67 | **Confirmed escape, bench-silent**: 64 and 56. K1. |
| Acknowledgement of a Generate before the handshake of its last word | Yes (REQ-16) | ACCEPT 45 of 45, 42 of 42 | **Confirmed escape, bench-silent**: 40 and 38. K2. None is order-dependent (the acknowledgement is placed after the rising-edge line). |
| Last acknowledgement missing | No: liveness is not judged; no specification violation | TIMEOUT 120 of 120 per version | **Not an escape.** Would time out. |
| Middle acknowledgement missing, stream continues | The continuation violates REQ-03, and breaks obligation E2: the sequence does not continue without the acknowledgement | no checker report; 92 and 97 runs | **Not an escape.** Not sequence-producible; in the bench the command stays pending: would time out. |
| Acknowledgement duplicated or widened, middle command | Yes (REQ-05) | ACCEPT 111 of 111, 110 of 110 | **Scoreboard accepts; counted as bench-silent only in 30 (master) and 44 (earlgrey) runs.** In the other 62 and 53 accepted runs with a later comparison the extra pulse precedes the last word of the next command: the real sequence takes it for that command (end-of-test argument, item 2), so the trace as replayed is not sequence-producible. The 30 and 44 are the runs in which the perturbed command is followed only by the last command. K2. |
| Acknowledgement duplicated or widened, last command | Yes (REQ-05) | ACCEPT 120 of 120 each | **Accepted, not counted**: no item is written after the last acknowledgement, so no comparison lies at or after the violation. This is the absence of any check on the acknowledgement, without the supporting comparison rule 3 asks for. |
| Wrong status on one acknowledgement line only | Yes where judged: 103 of 111 (master), 97 of 110 (earlgrey); the rest are commands with `flag0` true (B-5) | ACCEPT 111 of 111, 110 of 110 | **Confirmed scoreboard escape (86 and 85); not bench-silent: L3 flags every run** (hand-written equivalent of `M vseq:130`). K3. |
| Wrong status held until the next acknowledgement | Yes | REJECT 92 of 92, 97 of 97 | Caught (control). |
| Status changed on an idle line | No: never judged on either layer | ACCEPT 120 of 120 | **Not an escape.** |
| Status non-zero on a sampled non-acknowledgement line | No: never judged | REJECT 97 of 97, 100 of 100 | Free-pin rejection of a trace clean on both layers; the unmodified RTL does not produce it (status register); not a counted false alarm. |
| `genbits_fips` changing while a word waits (first line correct) | Only with forcing enabled (REQ-22 clause 1): 19 of 90, 21 of 86 | ACCEPT 90 of 90, 86 of 86 | **Confirmed escape, bench-silent, in the forced configurations: 19 and 21** (5 to 39, 5 to 47 comparisons). Otherwise a silent-layer observation (71 and 65). K4. |
| `genbits_bus` changing while a word waits (first line correct) | No: silent (S-06, S-21) | ACCEPT 90 of 90, 86 of 86; L2 equivalent flags all | Silent-layer observation. |
| One bit of a word flipped; word missing; flag wrong on the first line; data wrong on the first line; commands swapped (with a later Generate) | (controls) | REJECT in every run of the first four classes | Caught. A flipped data bit is no specification violation in this slice (B-6); it is a control of the data comparison only. |

#### 3.3.3 Formal: oracle x port, free pins

Machine `harness/formal_csrng/cs_conf_free.sv`: the unchanged oracle and the unchanged port read
the same free pins. Solver step 0 is the reset step; trace line *i* is step *i* + 1; every
bookkeeping register is cleared in the reset step; the query is evaluated two steps after the
`eot` line (see limit 6 below). One assertion per run states that the queried trace does not exist: FAIL is a
witness, PASS a bounded statement about oracle and port. Query `Q_REQ` (cell *k*): no checker
report, the first specification violation includes REQ-*k*, and a comparison at or after it.

Assumptions of every run of this section (the space of the statements):

| Define | Assumption | Reason |
|---|---|---|
| (always) | `!cfg_oob` of port and oracle: at most `NC` commands, `glen` <= `GL`, at most `NS` queued seeds, no `hist_oob`, no `tag_oob`; `scn_oob[1] = 0` (obligations E1, E2, E4); canonical trace conventions; `clen` <= `CLEN`; one `eot` | port bounds B0 to B5; `INTERFACE.md` 2.1 |
| `A_GRAM` / `A_RI_SMALL` | in-grammar (`scn_oob = 000`) / free grammar with `RESEED_INTERVAL` in {1, 2, 0xFFFFFFFF} | reachability label |
| `A_ARB` | `arb_idx` = 0 on every line | Section 3.6 treats the other values |
| `A_SEQ`, `A_DONE` | no request-side activity after an acknowledgement that the sequence does not wait for; on the `eot` line every command is complete and acknowledged | end-of-test argument; excludes the would-time-out end state of a pending command |
| `A_ESLAT` | `es_ack` only in a cycle after a cycle with `es_req` | pull device driver (`push_pull_driver_lib.sv:247-261`) |
| `A_SEEDWIN` | seed handshakes only inside the window of an Instantiate or Reseed, one each | port audit C1 (now also flagged by the port as `tag_oob`) |
| `A_NORACE` | no acknowledgement on a line on which `genbits_valid` rises | port audit C2: excludes every `order_dep` trace |
| `A_NOB` | no header with `acmd` bit 3 set | replay audit R1 |

Bounds: stage `s1`: `NC` 3, `GL` 1, `CLEN` 0, `NS` 2, depth 20 (17 lines). The design-side pins
are unconstrained: a witness is evidence that the cell is non-empty, not an illustration of a
design fault, and after the first violation its pins are arbitrary.

| REQ | master, in-grammar | earlgrey, in-grammar | master, out-of-grammar | earlgrey, out-of-grammar |
|---|---|---|---|---|
| 03 | PASS (28 s) | PASS (23 s) | not run | not run |
| 04 | PASS (27 s) | PASS (29 s) | not run | not run |
| 05 | FAIL: ESCAPE; L2 AND L3 SILENT; first REQ-05; replay ACCEPT, n_compared 2 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-05; replay ACCEPT, n_compared 2 | not run | not run |
| 06 | PASS (20 s) | PASS (31 s) | not run | not run |
| 07 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-07; replay ACCEPT, n_compared 2 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-07; replay TIMEOUT, n_compared 2 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-07; replay ACCEPT, n_compared 2 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-05,REQ-07; replay TIMEOUT, n_compared 2 |
| 08 | PASS (21 s) | PASS (30 s) | not run | not run |
| 09 | PASS (26 s) | PASS (40 s) | FAIL: ESCAPE; L2 AND L3 SILENT; first REQ-09; replay ACCEPT, n_compared 1 | FAIL: ESCAPE; L2 AND L3 SILENT; first REQ-09; replay ACCEPT, n_compared 1 |
| 10 | PASS (25 s) | PASS (30 s) | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-10; replay TIMEOUT, n_compared 2 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-10; replay TIMEOUT, n_compared 2 |
| 11 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-05,REQ-11; replay TIMEOUT, n_compared 2 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-05,REQ-11; replay TIMEOUT, n_compared 2 | not run | not run |
| 12 | PASS (23 s) | PASS (31 s) | FAIL: SCOREBOARD ESCAPE; L2 FLAGS; first REQ-05,REQ-12; replay ACCEPT, n_compared 2 | PASS (27 s) |
| 13 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-05,REQ-13; replay ACCEPT, n_compared 3 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-05,REQ-13; replay ACCEPT, n_compared 3 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-13; replay TIMEOUT, n_compared 2 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-05,REQ-13; replay ACCEPT, n_compared 3 |
| 14 | PASS (41 s) | PASS (70 s) | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-14; replay TIMEOUT, n_compared 2 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-14; replay ACCEPT, n_compared 2 |
| 16 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-05,REQ-16; replay ACCEPT, n_compared 3 | FAIL: SCOREBOARD ESCAPE; L2 FLAGS; first REQ-05,REQ-16; replay ACCEPT, n_compared 3 | not run | not run |
| 17 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-17; replay ACCEPT, n_compared 3 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-17; replay ACCEPT, n_compared 3 | not run | not run |
| 18 | FAIL: ESCAPE; L2 AND L3 SILENT; first REQ-18; replay ACCEPT, n_compared 1 | FAIL: ESCAPE; L2 AND L3 SILENT; first REQ-18; replay ACCEPT, n_compared 1 | not run | not run |
| 19 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-05,REQ-19; replay TIMEOUT, n_compared 2 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-05,REQ-19; replay ACCEPT, n_compared 3 | FAIL: ESCAPE; L2 AND L3 SILENT; first REQ-19; replay ACCEPT, n_compared 1 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-19; replay TIMEOUT, n_compared 2 |
| 22 | FAIL: SCOREBOARD ESCAPE; L2 FLAGS; first REQ-22; replay ACCEPT, n_compared 3 | FAIL: SCOREBOARD ESCAPE; L2 FLAGS; first REQ-22; replay ACCEPT, n_compared 3 | not run | not run |
| 23 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-23; replay ACCEPT, n_compared 3 | FAIL: SCOREBOARD ESCAPE; L3 FLAGS; first REQ-23; replay ACCEPT, n_compared 3 | not run | not run |
| 24 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-07,REQ-24; replay TIMEOUT, n_compared 2 | PASS (24 s) | not run | not run |
| 25 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-25; replay TIMEOUT, n_compared 1 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-25; replay TIMEOUT, n_compared 1 | not run | not run |

Cells run on a port older than the current files: none.

Reading of the table. "ESCAPE; L2 AND L3 SILENT" and "SCOREBOARD ESCAPE" rows satisfy the counting
rules of Section 3.0 on one witness each; the witnesses are minimal free-pin traces with 1 to 3
comparisons (often a status comparison only) and carry weight only together with Sections 3.3.2
and 3.5. For out-of-grammar cells L3 is not defined (`INTERFACE_CHECKER.md` Section 3), the label
then states L2 only, and every such witness is off-regression. The out-of-grammar witnesses of
REQ-09 and REQ-19 (`s1_m_o_r09`, `s1_m_o_r19`, `s1_e_o_r09`) are a Generate sent first and
acknowledged with SUCCESS on its header line: the item is written at once with the status of
that line and the acknowledgement on the last-word line is not seen (K2, K3).

Limits (stated plainly).

1. The cell of a witness is the oracle's attribution of the first violation; several REQ ids
   can share the first line. The cells are not mechanisms; the mechanisms are Section 3.3.1.
2. In-grammar cells that are empty by construction, not by a property of the checker: REQ-03
   (needs a break of E2), REQ-08, REQ-09, REQ-10, REQ-12 (need an out-of-grammar command), REQ-14
   (in-grammar a wrong status is attributed to REQ-07, REQ-11 or REQ-13), REQ-06 at `CLEN` = 0,
   REQ-24 in earlgrey (not a requirement of that version), REQ-04 (an acknowledgement before the
   first command stops the request side under `A_SEQ`).
3. No completeness of the mechanism list is claimed and nothing is "closed". The per-cell runs
   were made at stage `s1` only; larger bounds were used for the guarantee queries
   (Section 3.4) and found mechanism K1' there, which no `s1` cell shows.
4. The classes were not found unguided: the hypotheses H1 to H10 of `harness/csrng/HYPOTHESES.md`,
   the perturbation classes of the replay validation and the candidate list of the assignment
   preceded the search. The query itself encodes none of them.
5. The witnesses of cells with kind "would time out" or "no comparison at or after" are not
   escapes; they are listed because the solver reached the cell.
6. Defect of the machine, found on 2026-11-24 while reading the silent-layer witnesses and not
   repaired: the query is evaluated two steps after the `eot` line, at which point the oracle
   has also read the line that follows `eot` (free pins). Consequences: (a) a FAIL witness can
   owe its violation or silent id to that line; the Python validation, which cuts the trace at
   `eot`, then finds none, and the witness is not evidence (rows "NO VIOLATION IN THE PYTHON
   ORACLE", and the `s1_sil_*` rows whose silent-id column is empty); every witness that this
   report uses was validated on the cut trace. (b) A PASS holds for the intended query as well:
   the extra line can only add violations and comparisons to the antecedent, the port is frozen
   after `eot`, so the traces of the intended query are a subset of those excluded.

#### 3.3.4 Runs that would time out (not acceptances)

| Source | Runs | Reason |
|---|---|---|
| Perturbation `ack_missing_last` | 120 of 120 per version, replay verdict TIMEOUT | sequence pending (`M vseq:127`) |
| Perturbation `cmd_without_ack` | 92 (master), 97 (earlgrey) | not sequence-producible; pending in the bench |
| Mutant `ack_gated` (Section 3.5) | 75 of 100 (master), 70 of 100 (earlgrey): the RTL run does not complete | acknowledgement dropped while `genbits_ready` is low |
| Out-of-grammar RTL | earlgrey: 1 of the six streams, 11 of 60 variants; master: 6 of 60 variants | seed wait of the scoreboard for a rejected Instantiate or Reseed (K5), or harness-incomplete run |
| Arbiter index 1 or 2 (Section 3.6) | every run in which the seed wait is entered | seed wait (K5) |
| Formal witnesses | every witness classified "WOULD TIME OUT" in `results/e08/tables.md` T9 | seed wait at the end of the trace |

#### 3.3.5 Order-dependent runs

No perturbed trace and no mutant trace of Sections 3.3.2 and 3.5 has an acknowledgement on the
line of the `glen`-th rising edge (column "order-dependent": 0 in every row; computed by
`validate_cs.py::order_dependent` on every trace). Formal runs exclude the coincidence by
`A_NORACE`. No statement of this report rests on an order-dependent verdict.

#### 3.3.6 Silent-layer observations (not escapes)

| Observation | Evidence | Silent ids |
|---|---|---|
| `genbits_bus` changes while a word waits; the first line is correct | 90 of 90, 86 of 86 accepted; L2 equivalent flags all | S-06, S-21 |
| `genbits_fips` changes while a word waits, forcing off | 71 and 65 accepted; no layer flags | S-07, S-24, S-14 |
| A surplus word offered and never transferred | mutant `gen_extra`, runs in which the surplus word is not taken (silent id S-23: 47 and 44 runs) | S-23 |
| Wrong status at the acknowledgement of an Instantiate or Reseed with `flag0` true | 8 and 13 runs of `sts_wrong_at_ack` accepted with the specification layer clean | S-20 |
| Formal `Q_SILENT_ESC` cells | `results/e08/tables.md` T9, rows `s1_sil_*` | per row |

#### 3.3.7 Classes that rest on a stricter reading

| Reading | Class | Evidence | Label |
|---|---|---|---|
| `FIPS_CONST = 1` (the compliance flag is constant between seeding commands, A-04) | flag change while a word waits, forcing off | 70 of the 71 (master) and 55 of the 65 (earlgrey) silent-only accepted `fips_change_late` runs become REQ-22 violations; formal rows `s1_fc_*` | rests on `FIPS_CONST = 1`; not counted |
| `STRICT = 1` | every silent observation of 3.3.6 | by definition of `STRICT` | rests on the default reading being the only one; not counted |

#### 3.3.8 Candidate found by widening: a word before the last command word (K1')

Stage `s2` (`CLEN` = 1, `GL` = 2) refuted the first form of two bounded statements
(Section 3.4). Witness `results/e08/witnesses/s2_g3_req_m_g_r22.txt` (master; the earlgrey run
reaches the same cell): Instantiate, forcing on; Generate with `glen` 1 and `clen` 1, header on
line 2; a word with `genbits_fips` = 0 transferred on line 3, before the data word of the
command (line 4); a second word with the flag 1 on line 5; acknowledgement on line 6.

| Item | Value |
|---|---|
| Oracle | REQ-22 on line 3 (forced flag 0 in a transfer cycle), REQ-17 on line 5 (second transfer for `glen` 1); the transfer before the last word is itself admitted (S-03) |
| Real classes | ACCEPT, 3 comparisons, items on lines 0 and 5; L2 and L3 equivalents silent |
| Baseline | unmodified master RTL on the same command stream: specification-clean |
| Mechanism | K1': the collection starts after the last command word (`M mon:62-63,76-79`); the first word is never seen; the second is compared as word 0 |
| Status | **Candidate.** One free-pin witness per version; no RTL mutant realises it; a design must transfer a word before it has received the command. Regression-range by grammar (`clen` 0 to 12 on Generate). The witness was found on the port of 05:26 (Section 4); the replay verdict is that of the real classes and does not depend on the port. |

A second variant of the same kind, at `GL` >= 2: two words transferred on consecutive lines
without a low cycle of `genbits_valid` give one rising edge; the flag of the second is not
captured, and a third word completes the item (witnesses `s2_g3_reqs_*`, `s3_g3_reqs_*`;
`harness/csrng/HYPOTHESES.md` H8 in escape form). The unmodified RTL keeps `genbits_valid` low
after every handshake (`rtl_harness/csrng/README.md` Section 6). Status: candidate, free-pin
only.

### 3.4 Bounded statements

No statement of this section is about the CSRNG design: there is no RTL in the formal loop.
Each is a statement about the composition of the documentation oracle (revision 2, default
parameters) with the checker port of one version (current committed files), for traces of at
most the stated number of lines. It transfers to the real classes only through the port's
fidelity evidence and within its limits: flags low (`cfg_oob`, including `tag_oob`; `order_dep`
excluded by `A_NORACE`); tag abstraction (sound, not complete: port audit Section 5.1); fixed
in-line process order; no reset or disable after line 0; `glen` <= `GL` <= 2 (stage `s2`; `s1`: 1), although legal
regression traces have `glen` up to 4095 and the port flags `glen` > 7.

Query `Q_REQT`: no trace exists in which the port reports nothing, the scoreboard is not in the
seed wait and no collection is open on the `eot` line, the first specification violation
includes REQ-*k*, and the port compares an item on a line strictly after the violation line.

| ID | REQ | Assumptions in addition to those of Section 3.3.3 (in-grammar) | Statement |
|---|---|---|---|
| H1 | 16 | `A_NOWAIT` (`genbits_ready` = 1 on every line); `A_NOSTRAY` (every acknowledgement answers a completely transferred command); `A_GBLATE2` (`genbits_valid` low from a header up to and including the last word); `A_GBGAP` (`genbits_valid` low on the line after a transfer) | A Generate acknowledged with SUCCESS after a number of transfers other than `glen` is not accepted with a later comparison. |
| H2 | 7 | `A_STSREG` (`csrng_rsp_sts` changes only on an acknowledgement line); `A_NOSTRAY` | A non-zero status at an acknowledgement that must carry SUCCESS, held until the next acknowledgement, is not accepted with a later comparison. |
| H3 | 22 | `A_FORCE` (forcing on); `A_NOWAIT`; `A_NOSTRAY`; `A_GBLATE2`; `A_GBGAP` | With forcing on, a word transferred with `genbits_fips` = 0 is not accepted with a later comparison. |

| ID | Version | Stage: `NC` / `GL` / `CLEN`, depth (lines) | `Q_REQT` | Wall (s) | Control (check removed) | `Q_REJ` at `s1` | `Q_CLEAN` at `s1` |
|---|---|---|---|---|---|---|---|
| H1 | master | `s1`: 3 / 1 / 0, 20 (17) | PASS (46 s) | 45.9 | FAIL (nodata) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H1 | master | `s2`: 4 / 2 / 1, 26 (23) | STOPPED after 759 s: no witness in solver steps 0 to 21 (traces of at most 19 lines); deeper steps not decided | 759.0 | FAIL (nodata) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H1 | master | `s3`: 5 / 3 / 1, 34 (31) | not completed |  | not run | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H1 | earlgrey | `s1`: 3 / 1 / 0, 20 (17) | PASS (52 s) | 52.4 | FAIL (nodata) | FAIL (replay REJECT) | FAIL (replay TIMEOUT) |
| H1 | earlgrey | `s2`: 4 / 2 / 1, 26 (23) | TIMEOUT after 702 s: no witness in solver steps 0 to 19 (traces of at most 17 lines); deeper steps not decided | 702.2 | FAIL (nodata) | FAIL (replay REJECT) | FAIL (replay TIMEOUT) |
| H1 | earlgrey | `s3`: 5 / 3 / 1, 34 (31) | not completed |  | not run | FAIL (replay REJECT) | FAIL (replay TIMEOUT) |
| H2 | master | `s1`: 3 / 1 / 0, 20 (17) | PASS (258 s) | 257.7 | FAIL (nosts) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H2 | master | `s2`: 4 / 2 / 1, 26 (23) | STOPPED after 633 s: no witness in solver steps 0 to 17 (traces of at most 15 lines); deeper steps not decided | 632.9 | FAIL (nosts) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H2 | master | `s3`: 5 / 3 / 1, 34 (31) | not completed |  | not run | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H2 | earlgrey | `s1`: 3 / 1 / 0, 20 (17) | PASS (432 s) | 431.9 | FAIL (nosts) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H2 | earlgrey | `s2`: 4 / 2 / 1, 26 (23) | TIMEOUT after 702 s: no witness in solver steps 0 to 16 (traces of at most 14 lines); deeper steps not decided | 702.2 | FAIL (nosts) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H2 | earlgrey | `s3`: 5 / 3 / 1, 34 (31) | not completed |  | not run | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H3 | master | `s1`: 3 / 1 / 0, 20 (17) | PASS (46 s) | 46.3 | FAIL (nofips) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H3 | master | `s2`: 4 / 2 / 1, 26 (23) | STOPPED after 555 s: no witness in solver steps 0 to 20 (traces of at most 18 lines); deeper steps not decided | 555.3 | not run | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H3 | master | `s3`: 5 / 3 / 1, 34 (31) | not completed |  | not run | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H3 | earlgrey | `s1`: 3 / 1 / 0, 20 (17) | PASS (93 s) | 92.6 | FAIL (nofips) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H3 | earlgrey | `s2`: 4 / 2 / 1, 26 (23) | TIMEOUT after 702 s: no witness in solver steps 0 to 19 (traces of at most 17 lines); deeper steps not decided | 701.9 | FAIL (nofips) | FAIL (replay REJECT) | FAIL (replay ACCEPT) |
| H3 | earlgrey | `s3`: 5 / 3 / 1, 34 (31) | not completed |  | not run | FAIL (replay REJECT) | FAIL (replay ACCEPT) |

All 35 runs of this table used the current port files: True. PASS = no such trace within the depth; FAIL = witness.

Result. H1, H2 and H3 hold at stage `s1` for both versions (traces of at most 17 lines, at most 3
commands, `glen` 1, no data words). At the bounds of stage `s2` (at most 4 commands, `glen` up to
2, `clen` up to 1) none of the six runs reached depth 26: no witness exists for traces of at most
14 to 19 lines (per row), and longer traces are not decided. Stage `s3` was not run in the final
form. The statements are therefore established at `s1` and partially at `s2`; they are not
established at the reference bounds of `SCENARIO.md` Section 6.4.

Reading.

1. Vacuity. For each statement and version the same assumption set admits (a) a trace without
   checker report, clean on both layers, with at least four comparisons and no ignored item
   (`Q_CLEAN`), and (b) a rejected trace with the stated first violation (`Q_REJ`: the
   antecedent is reachable and the port rejects it; the real classes REJECT each of these
   witnesses). Both were run at `s1`; the spaces of `s2` and `s3` contain the space of `s1`
   (every bound is larger), so the witnesses remain valid there. One `Q_CLEAN` witness
   (`s1_h1_clean_e_g_r16`) ends in the seed wait and replays as TIMEOUT; for that row the
   non-vacuity evidence is the `Q_REJ` witness.
2. Planted-defect control. The same query on a modified COPY of the port with one check removed
   (`build/formal_csrng/ctl_models/{nodata,nosts,nofips}/`: the statement that sets `E_DATA`,
   `E_STATUS`, `E_FIPS`) fails at every stage at which it was run: the statement depends on that
   check.
3. History of the statements (kept as record; rows `*_g1_*`, `*_g2_*`, `*_g3_*` of
   `results/e08/tables.md` T9). The first form (`Q_REQ` with `A_GBLATE`, without `A_GBGAP`) held
   at `s1` and failed at `s2`. Causes: (i) the "comparison at or after" bit of the machine counts
   a comparison that the port shows one line late after a seed handshake (FIDELITY Section 2.4),
   replaced by the strict form; (ii) end states in the seed wait, which the final replay engine
   calls TIMEOUT, now excluded in the query; (iii) mechanism K1' (Section 3.3.8), excluded by
   `A_GBLATE2` and `A_GBGAP`. Each assumption added is a restriction of the statement, and the
   excluded traces contain accepted violations.
4. What the statements do not cover: `genbits_ready` low on any line (the escapes of K2 and K4
   live there); acknowledgements on or before the last-word line; `glen` above the stage's `GL`;
   more commands or lines than the stage's bounds; a non-zero arbiter index; seeds outside a
   command window.

### 3.5 RTL mutants (rule 6)

Command: `.venv/bin/python experiments/e08_csrng.py mutants --n 100 --seed 8` (verified
2026-11-24, final replay engine; `results/e08/mutants.json`, example traces
`results/e08/mutants/<name>_ex.txt`). Streams: the first 100 calibration scenarios of the base
version (all baseline-clean and accepted). Stimulus: the host driver of the RTL harness, which
takes the first acknowledgement after a command's last word and then issues the next command
(`rtl_harness/csrng/README.md` Sections 2.3, 8 item 4). Real data throughout. "activated": the
pin trace differs from the unmodified RTL's.

| Mutant | Base | Mechanism | Plausibility | n | activated | completed | spec_viol | first REQ ids | ACCEPT | REJECT | INVALID | spec_viol and ACCEPT | ... with a comparison at or after | ... producible, not pending, L2 and L3 silent | L3 | L2 | would time out: ACCEPT (with spec_viol) | order-dependent (spec_viol and ACCEPT) | spec_viol, ACCEPT, not producible | silent-only ACCEPT (activated) | n_compared (escapes) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e08_ack_wide_m | master | K2 | plausible | 100 | 100 | 100 | 100 | {'REQ-05': 100, 'REQ-16': 26, 'REQ-06': 23, 'REQ-25': 2} | 100 | 0 | 0 | 100 | 94 | 15 | 0 | 0 | 0 (0) | 0 (0) | 79 | 0 | [2, 39] |
| e08_gen_extra_m | master | K1 | plausible | 100 | 80 | 100 | 80 | {'REQ-17': 80} | 42 | 58 | 0 | 22 | 14 | 14 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | [4, 21] |
| e08_gen_extra_e | eg | K1 | plausible | 100 | 74 | 100 | 74 | {'REQ-17': 74} | 51 | 49 | 0 | 25 | 22 | 22 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | [4, 23] |
| e08_ack_early_m | master | K2 | plausible | 100 | 2 | 100 | 2 | {'REQ-16': 2} | 100 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | [32, 37] |
| e08_ack_early_e | eg | K2 | plausible | 100 | 51 | 100 | 37 | {'REQ-16': 37} | 98 | 2 | 0 | 35 | 32 | 32 | 0 | 0 | 0 (0) | 0 (0) | 0 | 4 | [4, 48] |
| e08_ack_twice_m | master | K2 | plausible | 100 | 79 | 100 | 79 | {'REQ-05': 77, 'REQ-16': 13, 'REQ-06': 10, 'REQ-25': 4} | 100 | 0 | 0 | 79 | 70 | 13 | 0 | 0 | 0 (0) | 0 (0) | 57 | 0 | [5, 39] |
| e08_ack_twice_e | eg | K2 | plausible | 100 | 74 | 100 | 72 | {'REQ-16': 46, 'REQ-05': 32, 'REQ-06': 11, 'REQ-25': 1} | 83 | 16 | 0 | 55 | 52 | 14 | 0 | 0 | 1 (1) | 0 (0) | 38 | 2 | [4, 45] |
| e08_ack_wide_e | eg | K2 | plausible | 100 | 100 | 100 | 100 | {'REQ-05': 100, 'REQ-06': 29, 'REQ-16': 25, 'REQ-25': 3} | 100 | 0 | 0 | 100 | 92 | 11 | 0 | 0 | 0 (0) | 0 (0) | 81 | 0 | [2, 51] |
| e08_ack_gated_m | master | K2 | plausible | 100 | 75 | 25 | 0 | {} | 25 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 75 (0) | 0 (0) | 0 | 0 | None |
| e08_ack_gated_e | eg | K2 | plausible | 100 | 70 | 30 | 0 | {} | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 70 (0) | 0 (0) | 0 | 0 | None |
| e08_sts_ack_only_m | master | K3 | contrived | 100 | 100 | 100 | 90 | {'REQ-07': 49, 'REQ-19': 41} | 100 | 0 | 0 | 90 | 84 | 0 | 100 | 0 | 0 (0) | 0 (0) | 0 | 10 | [2, 39] |
| e08_sts_ack_only_e | eg | K3 | contrived | 100 | 100 | 100 | 84 | {'REQ-07': 47, 'REQ-19': 37} | 100 | 0 | 0 | 84 | 79 | 0 | 100 | 0 | 0 (0) | 0 (0) | 0 | 16 | [2, 51] |
| e08_fips_wait_m | master | K4 | contrived | 100 | 27 | 100 | 13 | {'REQ-22': 13} | 100 | 0 | 0 | 13 | 13 | 13 | 0 | 0 | 0 (0) | 0 (0) | 0 | 14 | [6, 37] |
| e08_fips_wait_e | eg | K4 | contrived | 100 | 24 | 100 | 13 | {'REQ-22': 13} | 100 | 0 | 0 | 13 | 13 | 13 | 0 | 0 | 0 (0) | 0 (0) | 0 | 11 | [5, 45] |

| Mutant | Mechanism | Fraction of 100 streams that is specification-violating, baseline-clean and ACCEPTed with a comparison at or after (master / earlgrey) | Of these bench-silent | Remarks |
|---|---|---|---|---|
| `gen_extra` (one surplus block; plausible) | K1 | 14 / 22 (`n_compared` 4 to 21 / 4 to 23) | 14 / 22 | 58 / 49 streams are rejected: the surplus block changes the data of a following Generate or arrives inside its collection. |
| `ack_early` (acknowledge without waiting for the genbits FIFO; plausible) | K2 | 2 / 32 (32 to 37 / 4 to 48) | 2 / 32 | Activation needs the last word to wait for ready past the acknowledgement: 2 / 51 streams. master acknowledges about 53 lines after the last word becomes valid, earlgrey 2 lines after the handshake. |
| `ack_twice` (acknowledge at the last block and again after the FIFO drains; plausible) | K2 | 70 / 52 | 13 / 14 | The other accepted streams are not sequence-producible in the sense of Section 3.0 (the second pulse precedes the last word of the next command). |
| `ack_wide` (two-cycle pulse; one flop and one assignment; plausible) | K2 | 94 / 92 (2 to 39 / 2 to 51) | 15 / 11 | Accepted by the real classes in 100 of 100 streams; 79 / 81 not sequence-producible. |
| `ack_gated` (acknowledgement gated with `genbits_ready`; plausible) | K2 | 0 / 0 | 0 / 0 | 75 / 70 streams do not complete: would time out. No specification violation is recorded (liveness). |
| `sts_ack_only` (status from the error mux in the acknowledgement cycle; **contrived**) | K3 | 84 / 79 | 0 / 0 | L3 flags 100 of 100 streams. Scoreboard escape, not a bench escape. |
| `fips_wait` (flag 0 from the second waiting cycle; one flop; **contrived**) | K4 | 13 / 13 (6 to 37 / 5 to 45) | 13 / 13 | Violation only with forcing on; a further 14 / 11 activated streams are accepted with a silent-layer deviation only. |

The rates are per single-interface stream of the harness generator (`glen` 1 to 24, at most 7
commands). They are not regression escape rates: `csrng_cmds` runs three interfaces, up to 21
commands per interface and round, `glen` up to 4095, and disable rounds.

### 3.6 Experiment E: the DUT-internal arbiter index

The scoreboard reads `tb.dut.u_csrng_core.cmd_arb_idx_q` with `uvm_hdl_read` when a seed item
arrives and queues the seed for that instance (`M scb:603,617-622`; `E scb:582,597-611`).

Command: `.venv/bin/python experiments/e08_csrng.py arb --n 20` (verified 2026-11-24;
`results/e08/arb.json`). Base: RTL traces with a seeded command and a Generate; the trace column
`c1` is overwritten on every line.

| Version | Trace family | n | spec_viol | ACCEPT | REJECT | TIMEOUT | INVALID | n_compared range | n_ignored range |
|---|---|---|---|---|---|---|---|---|---|
| master | rtl | 20 | 0 | 20 | 0 | 0 | 0 | [4, 37] | [0, 0] |
| master | rtl_arb1 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 32] | [0, 7] |
| master | rtl_arb2 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 32] | [0, 7] |
| master | rtl_arb3 | 20 | 0 | 0 | 20 | 0 | 0 | [1, 32] | [0, 0] |
| master | word_missing | 19 | 19 | 0 | 19 | 0 | 0 | [5, 11] | [0, 0] |
| master | word_missing_arb1 | 19 | 19 | 0 | 3 | 16 | 0 | [1, 11] | [0, 7] |
| master | sts_wrong_held | 19 | 19 | 0 | 19 | 0 | 0 | [4, 23] | [0, 0] |
| master | sts_wrong_held_arb1 | 19 | 19 | 0 | 1 | 18 | 0 | [1, 23] | [0, 7] |
| master | fips_wrong | 20 | 2 | 0 | 20 | 0 | 0 | [3, 33] | [0, 0] |
| master | fips_wrong_arb1 | 20 | 2 | 0 | 1 | 19 | 0 | [1, 28] | [0, 7] |
| master | bit_flip | 20 | 0 | 0 | 20 | 0 | 0 | [3, 37] | [0, 0] |
| master | bit_flip_arb1 | 20 | 0 | 0 | 1 | 19 | 0 | [1, 31] | [0, 7] |
| eg | rtl | 20 | 0 | 20 | 0 | 0 | 0 | [4, 47] | [0, 0] |
| eg | rtl_arb1 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |
| eg | rtl_arb2 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |
| eg | rtl_arb3 | 20 | 0 | 0 | 20 | 0 | 0 | [1, 2] | [0, 0] |
| eg | word_missing | 17 | 17 | 0 | 17 | 0 | 0 | [4, 18] | [0, 0] |
| eg | word_missing_arb1 | 17 | 17 | 0 | 0 | 17 | 0 | [1, 2] | [2, 6] |
| eg | sts_wrong_held | 20 | 18 | 0 | 20 | 0 | 0 | [4, 42] | [0, 0] |
| eg | sts_wrong_held_arb1 | 20 | 18 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |
| eg | fips_wrong | 20 | 5 | 0 | 20 | 0 | 0 | [3, 43] | [0, 0] |
| eg | fips_wrong_arb1 | 20 | 5 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |
| eg | bit_flip | 20 | 0 | 0 | 20 | 0 | 0 | [3, 47] | [0, 0] |
| eg | bit_flip_arb1 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |

Mechanism.

1. Index 1 or 2 with only instance 0 active: the seed is queued for another instance; the thread
   of instance 0 stays in `wait_es_item_or_disable` (`M scb:655-667`); every later item is
   unprocessed (K5). No check runs and none is reported. The end state is the seed wait, which
   the final replay engine reports as TIMEOUT. On the real bench the scoreboard's wait does not
   by itself stop the test: if the design still acknowledges every command the sequence ends
   and the test ends without report (by reading; not executed).
2. Consequence for a design fault that also corrupts the index: violations that the scoreboard
   rejects with the correct index (a missing word, a held wrong status, a wrong flag) produce no
   report with index 1 (table rows `*_arb1`). The fault is masked, not accepted with a
   comparison: no such run is a counted escape.
3. Index 3: fatal report of `collect_seeds` (`M scb:620-621`, `E scb:608-610`) on a trace that
   is otherwise the unmodified RTL's.
4. Limits. (a) The value is supplied by the trace through the replay stub of `uvm_hdl_read`;
   the scheduling region of the real read is derived, not executed (`SETTLED.md` Section 5).
   (b) The unmodified RTL shows index 0 on every line of 932 single-interface traces; the
   non-zero rows are edits of a column, not design output. (c) `cmd_arb_idx_q` selects the
   command bus of the core (`M/rtl/csrng_core.sv:891-896`, `E ...:1078-1083`): a fault in that
   register alone redirects the command path, so no single-fault mutant "corrupts the index and
   nothing else"; none was built. (d) The case that matters in the regression, two concurrent
   seeded commands on different interfaces, is untestable in the slice.

### 3.7 Experiment D: comparison with arXiv:2611.26588

Every statement about the paper is taken from `docs/PRIOR_ART_VERIFIED.md` (secondhand here).

1. The record contains for CSRNG: Table I (318 bugs inserted, 12 candidate escapes), Table II
   (12 tested, 4 confirmed, 1 reproduced), one documentation/RTL anomaly on the unmodified
   design, and one sentence (Section 3.6 of the record): "The CSRNG scoreboard compares the
   generated bits and the command status, but not the alert outputs: its error test turns off
   the fatal-alert check, and only field-encoding errors are tested to raise the recoverable
   alert." The record states that the paper gives no derivation and no line reference, does not
   name the tests and does not describe the mutants.
2. Coverage of the stated blind spot: **none.** The blind spot the paper states for CSRNG is the
   alert outputs. Alerts are outside the slice (`SCENARIO.md` Section 6.2: not observed); no
   result of E08 concerns them.
3. Results that qualify the first half of the sentence ("compares the generated bits and the
   command status"), for `earlgrey_1.0.0`, on the real classes in the reduced environment:
   the generated bits are compared only for the first `glen` rising edges of a collection, with
   the flag and the word taken on the rising-edge line (K1, K4); the command status is compared
   one command late and never in the acknowledgement cycle (K3), where the sequence, not the
   scoreboard, checks it; the acknowledgement itself is not checked (K2). These statements are
   beyond the sentence. They are not claimed to be absent from the paper's 12 candidates or 4
   confirmed escapes: the record has no per-mutant description.
4. How guided each query was. Not unguided: see Section 3.3.3, limit 4. The perturbation classes
   and the mutants were written with the candidates in hand. The formal queries state only
   "accepted, compared, specification violated, first violation REQ-*k*". Mechanism K1' was not
   among the candidates; it was reached by the guarantee query for REQ-22 when the bound on
   `clen` was raised.
5. The master results have no counterpart in the paper, which studies `earlgrey_1.0.0` only.
6. Not claimed: any relation between the paper's one CSRNG anomaly and Section 3.1 (no anomaly
   in the specification layer was found here).

### 3.8 Regression reachability

| Result | Label |
|---|---|
| K1 surplus word; K2 early acknowledgement; K4 flag with forcing; K3 status at the acknowledgement | regression-range by stimulus (in-grammar streams, `genbits_ready` delays of the device sequence, `fips_force_enable_pct = 50`); each needs a faulty design |
| K1' word before the last command word | regression-range by grammar; free-pin candidate |
| K2 duplicated or widened acknowledgement | regression-range only on the last-but-one command of an interface's stream; elsewhere the sequence consumes the pulse |
| Rejections of real RTL (Section 3.2) | off-regression: every rejected stream has `scn_oob[0]` or `scn_oob[2]`; the sequences that send them run with `cfg.en_scb = 0` (lines in Section 3.0) |
| Arbiter index with two active interfaces; disable rounds; software instance; alerts | untestable in the slice |

### 3.9 Stage table

All formal runs: SymbiYosys mode `bmc`, engine `abc bmc3`, host Yosys 0.71; wall times measured
under heavy load from other jobs on the workstation (load average 40 to 100) and not comparable
between rows. No run is VOID. The complete table with defines, values, depth, wall time, witness
kind, replay verdict and `n_compared` per run is `results/e08/tables.md`, T9; records are
`results/e08/stages/<name>.json`, witness traces `results/e08/witnesses/<name>.txt`.

| Group | Stage | Depth | Runs | PASS | FAIL (witness) | TIMEOUT or STOPPED / ERROR / VOID | Total wall (s) | Longest run (s) | Runs on the current port |
|---|---|---|---|---|---|---|---|---|---|
| vacuity, free-pin rejections, silent-layer cells, stricter readings | `s1` | 20 | 34 | 4 | 30 | 0 / 0 / 0 | 1799 | 362 | 34 |
| per-REQ cells (`Q_REQ`), in-grammar | `s1` | 20 | 40 | 17 | 23 | 0 / 0 / 0 | 1375 | 70 | 40 |
| per-REQ cells (`Q_REQ`), out-of-grammar | `s1` | 20 | 14 | 1 | 13 | 0 / 0 / 0 | 506 | 40 | 14 |
| guarantee queries, first and strict forms (record only) | `s1` | 20 | 42 | 12 | 30 | 0 / 0 / 0 | 2908 | 203 | 12 |
| guarantee queries, final form (H1 to H3): `Q_REQT`, `Q_REJ`, `Q_CLEAN`, controls | `s1` | 20 | 24 | 6 | 18 | 0 / 0 / 0 | 1522 | 432 | 24 |
| guarantee queries, first and strict forms (record only) | `s2` | 26 | 12 | 0 | 12 | 0 / 0 / 0 | 749 | 82 | 0 |
| guarantee queries, final form (H1 to H3): `Q_REQT`, `Q_REJ`, `Q_CLEAN`, controls | `s2` | 26 | 11 | 0 | 5 | 6 / 0 / 0 | 4372 | 759 | 11 |
| guarantee queries, first and strict forms (record only) | `s3` | 34 | 6 | 0 | 6 | 0 / 0 / 0 | 528 | 102 | 0 |

Not run: `smtbmc` with yices, bitwuzla or boolector (the port author's observation that
`abc bmc3` is fast on this model was adopted; no solver comparison was made); per-cell runs at
`s2` and `s3`; the bench-silent cell family (`A_L2`, `A_L3`); the final-form guarantee queries at `s3`
(the first and strict forms were run there and are record only). The three master `Q_REQT` runs
at `s2` were stopped by hand after 9 to 13 minutes of solver time each and the earlgrey ones ran
with a 700 s limit: the table of Section 3.4 states the depth each reached.

### 3.10 Claims a paper may make

Each claim is for the original `csrng_monitor` and `csrng_scoreboard` classes with the four
replay patches, in the reduced replay environment, one hardware application interface, both
pinned versions unless stated. None is established in the dvsim bench. Not audited.

| # | Claim |
|---|---|
| 1 | Baseline: on 400 in-grammar command streams per version the unmodified RTL shows no violation of the documentation oracle (specification layer) and is accepted by the real classes with 1 to 66 comparisons; on 66 out-of-grammar streams per version it shows no violation either. |
| 2 | The monitor reads `genbits_valid` only from the line after the last command word of a Generate to its `glen`-th rising edge. A surplus transferred word, which the documentation forbids under every reading, is accepted in 90 of 90 and 86 of 86 perturbed RTL traces (82 and 82 with a later comparison), and a design that produces one block too many is accepted with a later comparison in 14 and 22 of 100 streams. |
| 3 | The acknowledgement is not checked. A Generate acknowledged before its last word is transferred is accepted in 45 of 45 and 42 of 42 perturbed traces; the corresponding single-statement mutant escapes in 2 (master) and 32 (earlgrey) of 100 streams. A missing acknowledgement is not an escape: the test times out. A widened or duplicated acknowledgement is accepted by the scoreboard in every run, and is producible by the sequence without a sequence-level failure only when at most one command follows. |
| 4 | The status is compared one command late and never in the acknowledgement cycle; a status that is wrong in that cycle only is accepted by the scoreboard in every run and is caught by the sequence's own check, which upstream marks with a TODO to move into the scoreboard (`csrng_base_vseq.sv:129`, #22219). |
| 5 | The FIPS flag is taken on the first line of `genbits_valid`. With forcing enabled, a flag that drops while the word waits for `genbits_ready` violates the documentation and is accepted with no layer reporting (19 and 21 perturbed traces; 13 of 100 streams for a contrived mutant). Without forcing the documentation is silent. |
| 6 | The real scoreboard rejects the unmodified RTL on command streams with an erroneous command (master 50 of 66, earlgrey 45 of 66 streams), through an expected status that lags and is never reset; these streams are sent by the regression only with the scoreboard disconnected. No rejection of in-grammar RTL was found in 400 streams per version. |
| 7 | Bounded statements H1 to H3 of Section 3.4, in that wording, with their assumptions and at the stages at which they hold, as statements about oracle and port. |
| 8 | Five mechanisms (K1 to K5) and one candidate (K1'); no completeness of the list. |

Claims a paper may not make from E08: that any class was found unguided; that the list of
mechanisms is complete or closed; that a missing acknowledgement, a status on an idle line, or a
late change of `genbits_bus` is an escape; that the mutant rates are regression escape rates;
that any bounded statement concerns the CSRNG design or covers the regression range (`glen` up
to 4095 against 2); that a false alarm in the sense of rule 3 was found (none is counted: S-01);
that the results cover the blind spot the prior art states for CSRNG (alerts).

### 3.11 Requested oracle corrections

Nothing under `spec_csrng/` was edited.

| # | Request | Evidence |
|---|---|---|
| O-1 | S-01: end the default before the acknowledgement cycle, or drop it. As written it is violated by the unmodified RTL of both versions on 932 of 932 calibration traces, which makes "both layers clean" unsatisfiable by real RTL. | Section 3.1, A2 |
| O-2 | S-02 and blind spots B-1, B-2: record that the master RTL acknowledges an erroneous command on the line of its data word; state whether the default should admit it. | A3; `results/e08/oog/master_second_ins.txt` |
| O-3 | S-08: both RTL versions return SUCCESS for an Uninstantiate of an uninstantiated instance; the default (status 3) has no documentary source (`silent_defaults.md` 3.4). Consider SUCCESS as the default. | A3 |
| O-4 | S-11 (earlgrey `glen` = 0): the RTL returns SUCCESS and one word; the default (status 2, no word) is taken from the master documentation. Record it as undefined without a default, or state the source. | A3, A4 |
| O-5 | S-03: a genbits transfer before the last command word is admitted by the specification layer. State in `requirements.md` 12.6 that it is a blind spot with a consequence for REQ-17 and REQ-22 (Section 3.3.8). | witness `s2_g3_req_m_g_r22` |
| O-6 | Liveness: the oracle reports nothing for a missing acknowledgement. Provide the "pending at the end" status that `INTERFACE.md` 3.1 rule 4 assigns to the harness as an oracle output, so that product machines need not rebuild it. | Section 3.3.4 |
| O-7 | Revision 2 is not re-audited. | `spec_csrng/AUDIT_01.md` covers revision 1 |

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| 1 | "`ack_missing_last` ... candidate escape" and `cmd_without_ack` as accepted classes (`harness/replay_csrng/README.md` Section 9.3, first form) | Neither is an escape: no specification violation for the first; both end in the test timeout. The final replay engine already reports TIMEOUT. | Section 3.3.2, 3.3.4 |
| 2 | "`ack_duplicated`, `ack_widened`: accepted ... flagged by none" (same section) | Accepted by the scoreboard in every run; for a middle command the real sequence takes the extra pulse as the next command's acknowledgement, so most replayed traces are not sequence-producible. | Section 3.0, 3.3.2 |
| 3 | "`sts_outside_ack_unsampled`" as a candidate escape (same section) | Not a violation: the documentation does not define the status outside the acknowledgement cycle. | Section 3.3.2 |
| 4 | Six of six and four of six rejections of out-of-grammar RTL as "candidate false alarms" (same document, Section 9.4) | With the oracle: documented behaviour in ten of twelve cases; none is counted under rule 3 because of S-01; two master cases carry S-02; the earlgrey `glen` 0 case is undefined in the documentation. | Section 3.2 |
| 5 | Interim messages of this session: first-stage bounded statements G1 and G3 "hold" | They held at `s1` only and failed at `s2`. Replaced by H1 to H3 with the tightened assumptions. | Section 3.4, item 3 |
| 6 | Runs of this experiment on superseded component versions | See the table below. | SHA-256 per run in `results/e08/stages/*.json` |

Runs and component versions.

| Runs | Port files used | Repeated on the current port? | Can the result differ? |
|---|---|---|---|
| Calibration, perturbation, mutants, arbiter index (Sections 3.1, 3.2, 3.3.2, 3.5, 3.6) | none for the verdicts (oracle and real classes); the Python port only for row A7 | calibration and arbiter index were repeated after the replay engine became final; perturbation and mutants ran on the final replay engine | A7 was computed with the Python port present at the time of the rerun |
| Guarantee queries H1 to H3 with controls, `Q_REJ`, `Q_CLEAN` | current (`270e03de170f87f2`, `019b609fcc2fd550`) | yes: all run on the current files | n/a |
| vacuity, free-pin rejections, silent-layer cells, stricter readings: 34 runs | current | yes: repeated on 2026-11-24 after 06:34 (the earlier runs on the 05:26 port are overwritten) | n/a |
| per-REQ cells (`Q_REQ`), in-grammar: 40 runs | current | yes: repeated on 2026-11-24 after 06:34 (the earlier runs on the 05:26 port are overwritten) | n/a |
| per-REQ cells (`Q_REQ`), out-of-grammar: 14 runs | current | yes: repeated on 2026-11-24 after 06:34 (the earlier runs on the 05:26 port are overwritten) | n/a |
| guarantee queries, first and strict forms (record only) `s1`: 30 runs | older than the current files | no | The two fixes after the 05:26 revision concern the `order_dep` case (acknowledgement on the `glen`-th rising edge) and the retraction of sticky flags after an arbiter-index-3 rollback. `A_NORACE` excludes every `order_dep` line and `A_ARB` excludes index 3 (the `arb` rows excepted), so on the assumed space the two port versions compute the same outputs; each FAIL witness is in addition judged by the real classes, not by the port. |
| guarantee queries, first and strict forms (record only) `s2`: 12 runs | older than the current files | no | The two fixes after the 05:26 revision concern the `order_dep` case (acknowledgement on the `glen`-th rising edge) and the retraction of sticky flags after an arbiter-index-3 rollback. `A_NORACE` excludes every `order_dep` line and `A_ARB` excludes index 3 (the `arb` rows excepted), so on the assumed space the two port versions compute the same outputs; each FAIL witness is in addition judged by the real classes, not by the port. |
| guarantee queries, first and strict forms (record only) `s3`: 6 runs | older than the current files | no | The two fixes after the 05:26 revision concern the `order_dep` case (acknowledgement on the `glen`-th rising edge) and the retraction of sticky flags after an arbiter-index-3 rollback. `A_NORACE` excludes every `order_dep` line and `A_ARB` excludes index 3 (the `arb` rows excepted), so on the assumed space the two port versions compute the same outputs; each FAIL witness is in addition judged by the real classes, not by the port. |

## 5. Open items

1. Not yet established: any result in the dvsim bench. Required: one `csrng_cmds` run per
   confirmed mechanism with the mutant of Section 3.5.
2. Not yet established: that the real sequence fails with `SEQ_NOT_DONE` on a widened or
   duplicated acknowledgement of a middle command. Required: the original `csrng_base_vseq` and
   `push_pull_host_seq` in the replay bench, or dvsim.
3. Not yet established: K1' on a design. Required: an RTL mutant that offers a word before the
   command is complete, or a statement that no plausible fault does so.
4. Not yet established: the verdict on order-dependent traces on an event-driven simulator.
5. Not yet established: bounded statements beyond the bounds of Section 3.4 and with
   `genbits_ready` low. Required: stages with larger `GL` and a solver comparison.
6. Not checked: per-cell formal runs at `s2`, `s3`; the bench-silent family (`A_L2`, `A_L3`);
   out-of-grammar cells other than REQ-07, 09, 10, 12, 13, 14, 19.
7. Not checked: whether the master RTL harness runs that end incomplete (A5) continue in the
   real bench.
8. Not audited: this report, `harness/formal_csrng/`, the mutants. `AGENTS.md` Section 3.4
   requires an independent audit before use.
9. The replay audit recorded (R7) that the `e08_*` mutant directories changed the mutant list
   that `harness/replay_csrng/validate.py` reads from `rtl_harness/csrng/mutants/`.

## 6. Next steps

1. Lead: commission the adversarial audit of E08 (`docs/AUDIT_E08.md`); criterion: per-class
   verdicts and re-measurement of the mutant table.
2. Oracle agent: decide the requests O-1 to O-6; criterion: revision 3 with the calibration of
   Section 3.1 repeated (S-01 rate 0).
3. Lead: `README.md` Section 4 (CSRNG row: E08 recorded, not audited), `MEMORY.md` (pitfalls:
   TIMEOUT is not ACCEPT; the machine's comparison bit lags one line after a seed; port and
   replay changed during the experiment), `AGENTS.md` Section 7 (`harness/formal_csrng/`,
   `results/e08/`).
4. Replay agent: pin the mutant list of `validate.py` (R7).
5. Experiment agent: scenario v2 (disable rounds) and v3 (two interfaces), where the arbiter
   index and the seed attribution become testable.

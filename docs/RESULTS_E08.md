# Session report: E08, control conformance of the OpenTitan CSRNG UVM checker with the documentation

Date: 2026-11-24; revision 2: 2026-11-24. Author: agent (experiment E08). Commit range: uncommitted.

Revision 2, after the adversarial audit `docs/AUDIT_E08.md` (8 verdicts confirmed, 9 confirmed with
qualification, 4 refuted). Every required correction of its Section 9.1 is applied; Section 4
lists them. The first revision is superseded. No experiment was rerun for this revision: the
stored data were re-tabulated (`experiments/e08_csrng.py relabel`, `report`), and the audit's own
measurements are cited as such (secondhand here).

Status: **every statement about what the checker accepts or rejects is for the original
`csrng_monitor`, `push_pull_monitor` and `csrng_scoreboard` classes with the four patches of
`harness/replay_csrng/README.md` Section 3, in the reduced environment of `harness/replay_csrng/`
(one hardware application interface active, no reset or disable after line 0, Verilator 5.050,
2-state). The only layers executed are these monitor and scoreboard classes. No original
sequence class, no interface assertion and no end-of-test check of the regression was executed:
"bench" properties are not established for any class. Nothing is established in the dvsim bench.
There is no CSRNG RTL in any formal machine: no formal statement about the real design is made.**
Evidence labels follow `AGENTS.md` Section 3.1.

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

**Layers and what was executed.**

| Layer | Content | In this experiment |
|---|---|---|
| L1 | `csrng_monitor`, `push_pull_monitor`, `csrng_scoreboard` (original classes, four patches) with the original AES reference model | **executed** in the replay |
| L2 | interface assertions of `push_pull_if` (`push_pull_if.sv:120-125,157-166`) | not evaluated under Verilator; a Python equivalent (`replay.py::layer_l2`) is computed from the trace |
| L3 | self-check of the sequence, `DV_CHECK(... csrng_rsp_sts == exp_sts)` (`M vseq:130`, `E vseq:124`) | not executed; a Python equivalent (`replay.py:442-454`, `validate_cs.py::seq_model`) is computed from the trace; the equivalence is by reading |
| sequence | `csrng_cmds_vseq`, `csrng_base_vseq`, `push_pull_host_seq` | not executed; `validate_cs.py::seq_model` is a model of `M cmds:127-139` and `M vseq:116-131` that stops at `M cmds:197` |
| end of test | `M cmds:196-213` (`E cmds:200-217`): `wait (cmds_sent == cmds_gen)`, `disable fork`, `cfg.check_internal_state(.app(i), .compare(1))` (with `check_int_state_pct = 100`, `M dv/tests/csrng_base_test.sv:44`, `E :35`; compares the DUT's `V`, key and reseed counter with the model, `M cfg:357-372`), a final Uninstantiate if none was sent | **not executed, not modelled** |

**Counting rules (binding for every table).**

| Term | Condition |
|---|---|
| accepted violation (scoreboard layer) | (i) the oracle's specification layer is violated with the default parameters; (ii) the unmodified RTL on the same command stream is specification-clean; (iii) the real classes return ACCEPT (not TIMEOUT, not INVALID), an item written on a line at or after the first violation line is among the items the real scoreboard compared, and the run is not order-dependent. Condition (ii) is not tested per run by the driver (`e08_csrng.py::add_replay`): it holds because the streams are the first 100 or 120 calibration streams, all specification-clean and accepted (Section 3.1); the audit tested it per run on its 60 fresh streams. |
| no report by the layers modelled | an accepted violation for which, in addition, the Python sequence model finds the trace producible and the Python L2 and L3 equivalents are silent. This is an output of models that stop at `M cmds:197`. It is not "bench-silent": the end-of-test path is not evaluated. The label "bench-silent" of revision 1 is withdrawn everywhere. |
| would time out | no checker report, and the real test cannot end: a command without the acknowledgement the sequence waits for, or the scoreboard in the seed wait (replay verdict TIMEOUT). Never an acceptance. The test timeout is 200 ms (`third_party/opentitan/hw/dv/sv/dv_lib/dv_base_test.sv:15,117-118`; earlgrey `:15,68-69`; no CSRNG test overrides it) and precedes the two 1 s timers of the scoreboard (`M scb:142-159`; `E scb:79-82,98-101,109-123`). |
| order-dependent | an acknowledgement on the line of the `glen`-th rising edge of `genbits_valid` of the Generate being collected (`checker_models/csrng/AUDIT_01.md` Section 6.2): reported separately, never counted |
| silent-layer observation | specification layer clean, a silent default deviates, real classes ACCEPT: not an accepted violation |
| false alarm (counted) | the trace is output of the unmodified RTL, the run is complete, the specification layer is clean, no silent id other than S-01 is set, and the real classes REJECT. S-01 is not a cleanliness condition (Section 3.1, A2): it is one of two readings that `spec_csrng/ambiguities.md` A-01 leaves open, and both RTL versions take the other. |

`M mon`, `E mon`, `M scb`, `E scb`, `M if` denote `csrng_agent/csrng_monitor.sv`,
`dv/env/csrng_scoreboard.sv`, `csrng_agent/csrng_if.sv` under
`artifacts/opentitan_csrng/{master,earlgrey_1.0.0}/`; `M vseq`, `E vseq` denote
`dv/env/seq_lib/csrng_base_vseq.sv`; `M cmds`, `E cmds` denote `.../csrng_cmds_vseq.sv`; `M cfg`
denotes `dv/env/csrng_env_cfg.sv`.

**What the sequence does with a trace: read, not executed.**

1. `csrng_cmds_vseq` pops the next item and calls `send_cmd_req` in the time step in which the
   previous call returns (`M cmds:127-139`, `E cmds:123-136`). `send_cmd_req` forks the command
   words and waits for the next sampled `csrng_rsp_ack`, then checks `csrng_rsp_sts == exp_sts`
   (`M vseq:116-131`, `E vseq:110-125`).
2. `seq_model` calls a trace *producible* if for every command with a successor the first
   acknowledgement after the one taken for its predecessor lies after its last word. If the
   taken acknowledgement precedes the completion of a command with a successor, the sequence
   starts `m_edn_push_seq[app]` again while it runs (`SEQ_NOT_DONE`,
   `third_party/uvm/verilator-uvm/src/seq/uvm_sequence_base.svh:309-312`). Hypothesis; not
   executed.
3. The model stops there. The audit's reading of `M cmds:196-213` (secondhand, by reading): when
   the last command's `send_cmd_req` returns on a pulse that is not its own, `cmds_sent ==
   cmds_gen` holds while that command is in flight, `disable fork` (`M cmds:200`) ends its push
   sequence, the internal state is read while the command may still execute, and a stream
   without Uninstantiate calls `send_cmd_req` again on the killed push sequence. For every
   stream the end-of-test state compare runs. None of this is executed here.
4. Consequence: for no mechanism of this report is the behaviour of the full bench
   established. Each mechanism states the layers executed (L1) and the checks only read or
   modelled.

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
| A2 | Silent layer, in-grammar: S-01 on 400 of 400 traces of each version and no other id. Out-of-grammar: S-01 on 57 of 66 master traces and 66 of 66 earlgrey traces; the 9 master traces without it are incomplete harness runs with S-02. S-01 ("`req_ready` = 0 after the last word up to and including the acknowledgement cycle") is reading (a) of `spec_csrng/ambiguities.md` A-01; reading (b), no command taken while `req_ready` may be high, is contradicted by nothing, and both RTL versions follow it: master raises `csrng_req_ready` on the acknowledgement line (`rtl_harness/csrng/examples/master_ins_gen1_gen2_uni.txt`, line 65), earlgrey keeps it high (`rtl_harness/csrng/README.md` Section 6). S-01 is therefore not used as a cleanliness condition. Requested oracle correction O-1. |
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
| Generate first | Yes: status 3 (REQ-09), no word (REQ-19). Specification layer clean; no silent id other than S-01. | The Generate item is written at the acknowledgement and carries its own status 3 (`M mon:84-87`, `E mon:89-91`); the expected status is still 0 because the model has not processed the item (`M scb:643` before `:676`; `E scb:629` before `:658`). | Both versions: yes. |
| Second Instantiate | Yes: status 3 (REQ-10). master in addition S-02 (acknowledgement on the data-word line). | master: the item is written on that line and carries 3 against expected 0 (`M scb:643`). earlgrey: the item carries 0; the scoreboard then waits for a seed that a conformant design never requests for a rejected Instantiate (`E scb:640-654`, `:107-124`): TIMEOUT, later items unprocessed. | master: not counted (the documentation is silent on the position of the acknowledgement, S-02; the harness run is incomplete). earlgrey: not a rejection. |
| Command after Uninstantiate | Yes: status 3 (REQ-09). master S-02. | master as above. earlgrey: accepted with 4 comparisons; the status lag of the monitor and the lag of the expectation cancel. | master: not counted (S-02, incomplete run). earlgrey: none. |
| `RESEED_INTERVAL` = 1 | Yes: status 4 on the second Generate (inside the three readings of REQ-13), no word. | As "Generate first": item written at the error acknowledgement (`M scb:643`, `E scb:629`). | Both: yes. |
| Invalid `acmd` 7 | Yes: status 1 (REQ-08). | The expected status is set to 1 when the item is processed and is never returned to SUCCESS (`M scb:700-703`, reset only at `:134`; `E scb:702`, `:96`); the last item carries 0 against expected 1. | Both: yes. |
| Generate `glen` 0 | master: yes, status 2 (REQ-12). earlgrey: undefined (S-11). | master: stale expectation 2 (`M scb:563-568`). earlgrey: the model steps without generating (`E scb:546-576`), the RTL generates one block; the next Generate fails the data comparison (`E scb:660`). | master: yes. earlgrey: not judged; the stream breaks a documented precondition of the requester. |

3. **Variants.** 44 of 60 (master) and 41 of 60 (earlgrey) are rejected. The 4 master
   `gen_first` rows with verdict ACCEPT are vacuous: `n_compared` = 0, incomplete harness runs.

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

4. **False alarms of the scoreboard on real RTL (S-01 set aside).** Re-derived from
   `results/e08/calib_<v>.json` (`e08_csrng.py::fa_table`); the audit obtained the same numbers
   and 28 (master) and 30 (earlgrey) of 46 fresh streams (`docs/AUDIT_E08.md` Section 3.3,
   secondhand).

| Version | Out-of-grammar streams | S-01 set | REJECT | complete, specification-clean, no silent id other than S-01: counted false alarms | failing check of these | REJECT not counted |
|---|---|---|---|---|---|---|
| master | 66 | 57 | 50 | 35 | 33 at `scb:643`, 2 at `scb:678` | 15 with S-02; incomplete run |
| eg | 66 | 66 | 45 | 40 | 36 at `scb:629`, 4 at `scb:660` | 5 with S-11 |

Counted false alarms by stream kind: master: cmd_after_uni 1, gen_first 2, gen_first (base) 1, glen_0 6, glen_0 (base) 1, invalid_acmd 6, invalid_acmd (base) 1, reseed_interval_1 (base) 1, ri_small 6, second_ins_clen0 6, upd_first 4; eg: cmd_after_uni 3, gen_first 6, gen_first (base) 1, invalid_acmd 6, invalid_acmd (base) 1, res_first 1, reseed_interval_1 (base) 1, ri_small 6, second_ins 3, second_ins_clen0 6, upd_first 6.

   Statement: the scoreboard class rejects documented behaviour of the unmodified RTL on command
   streams with an erroneous command, in 35 (master) and 40 (earlgrey) of 66 streams, in the
   reduced replay environment; these streams are unreachable by the regression, which sends them
   only with the scoreboard disconnected (`cfg.en_scb = 0` at `dv/tests/csrng_intr_test.sv:13`
   and `dv/tests/csrng_alert_test.sv:13`, both versions; `csrng_err` runs on `csrng_intr_test`,
   `csrng_sim_cfg.hjson:92-95`; connection only `if (cfg.en_scb)`, `M/dv/env/csrng_env.sv:70`,
   `E :76`). It is a false-alarm class of the scoreboard code, not of the bench as used. Among
   the six base streams: 4 (master: Generate first, `RESEED_INTERVAL` 1, invalid `acmd`,
   `glen` 0) and 3 (earlgrey: the first three).
   Mechanism (read): the expected status is set when the erroneous item is processed and is
   restored only at reset or disable (`M scb:134`; set at `M scb:505-506, 563-570, 700-703`;
   `E scb:96`, `:459,495,548,702`); a Generate item written at an error acknowledgement carries
   its own status against an expectation that still holds the previous one (`M scb:643` before
   `:676`; `E scb:629` before `:658`); a second Instantiate re-keys the model (`M scb:504-511`,
   `E scb:494-501`) although the register description says the invalid command "is ignored"
   (the 2 master and 4 earlgrey data-comparison rejections).
   Not counted: the 15 master rejections with S-02 (acknowledgement before the data word: no
   sentence addresses the position; incomplete runs); the 5 earlgrey rejections after a Generate
   with `glen` = 0, which breaks a documented precondition of the requester ("The `glen` field
   needs to be a minimum value of one", ToO-E 248): neither a rejection nor an acceptance is
   judged there.
5. Not shown: any rejection of in-grammar RTL with the second hardware interface or the software
   instance active, with disable rounds, or with `glen` above 24.

### 3.3 Experiment C: soundness direction

#### 3.3.1 Mechanisms, with the status given by the audit

Classes are defined by the checker mechanism. The list is what the experiment found; it is not
complete (Section 3.3.3, limits). "Executed" is always L1 in the replay; every other layer is
read or modelled (Section 3.0).

| ID | Mechanism | Original lines | Documentation | Executed | Read or modelled only | Audit status |
|---|---|---|---|---|---|---|
| K2a | **Early Generate acknowledgement.** A Generate acknowledged while its last word is offered and not yet taken is accepted: the acknowledgement only ends a collection with fewer than `glen` rising edges, and `genbits_ready` is never read. | `M mon:76-85`, `E mon:81-90` | Forbidden. Hardware interface: the NOTE of ToO "Handshaking signals"/"Waveforms" ("the requestor has to first consume all entropy generated from the current command", ToO-M 403-404, ToO-E 370-371) with the single-pulse sentence, the `glen` sentence and the transfer definition. The register sentence "the acknowledgement goes high after all of the requested entropy is consumed" (`SW_CMD_STS.CMD_ACK`) describes the software register. Oracle: REQ-16. | L1: perturbed RTL traces and RTL mutant `ack_early` (Section 3.5) | L2 and L3 equivalents silent; sequence model: producible. The fault changes neither the DRBG state nor the data, so by reading neither a later Generate nor the end-of-test state compare sees it. | **CONFIRMED.** The strongest surviving mechanism. |
| K4 | **Flag 0 on a transmitted word with forcing on.** Word and flag are captured on the line of the rising edge of `genbits_valid`; a flag that is 1 there and 0 in the transfer cycle is accepted. | `M mon:79-81`, `E mon:84-86`; flag not part of the asserted bus, `M if:49-50` | Forbidden only in forced configurations (`CTRL.FIPS_FORCE_ENABLE` true and the `FIPS_FORCE` bit set): the transmitted word must carry flag 1 (REQ-22 clause 1; the identification of the instance's compliance flag with `genbits_fips` is the oracle's). Without forcing no sentence requires the flag to be held while valid waits: silent (S-07, S-24). | L1: perturbed traces (forced: 19 of 90 master, 21 of 86 earlgrey) and mutant `fips_wait` (contrived) | L2 does not cover the flag by construction (`M if:49-50`, read); L3 not concerned | **CONFIRMED WITH QUALIFICATION**: forced configurations only; realising mutant contrived. |
| K1 | **Surplus word.** `genbits_valid` is read only inside the collection window of a Generate, from the line after its last command word to its `glen`-th rising edge; the scoreboard compares indices 0 to `glen` - 1. A transferred word beyond `glen` is accepted when it lies (a) after the `glen`-th rising edge and before the acknowledgement, (b) after the acknowledgement, or (c) before the last command word of the Generate (pin-level variant, Section 3.3.8). | window `M mon:76-82`, `E mon:81-87`; arming after `clen` + 1 words `M mon:62-74`; next command `M mon:63`, `E mon:64`; compare `M scb:677-680`, `E scb:659-662` | Forbidden: `glen` "defines how many 128-bit words are to be returned" (ToO-M 248, ToO-E 247). Oracle: REQ-17 (a), REQ-18 (b), REQ-17 or REQ-22 (c). The early position of (c) alone is not forbidden (S-03). | L1: perturbed traces (pin-level edits) for (a), (b); free-pin witnesses and the audit's real-data construction for (c); mutant `gen_extra` | L2, L3 equivalents silent. **For a design that generates one block too many the trigger is a stream with exactly one Generate** (Section 3.5): the surplus block advances the DRBG state, every stream with a second Generate is rejected at the data comparison, and the later comparisons of the accepted streams are status comparisons. The end-of-test state compare (`M cmds:203-206`), which may report the diverged state, is not evaluated. | pin-level (a), (b): **CONFIRMED**; design-level: **CONFIRMED WITH QUALIFICATION**; (c): **CONFIRMED WITH QUALIFICATION, as a candidate**; no RTL produces it. |
| K3 | **Status compared one item late.** The status is sampled when the item is written (last command word, `glen`-th rising edge, or an acknowledgement that cuts a collection short), never in the acknowledgement cycle of a completed command; a status wrong in that cycle only passes the scoreboard. | `M mon:87`, `E mon:91`; `M scb:643`, `E scb:629` | Wrong status in the acknowledgement cycle: forbidden where judged (REQ-07 and the other status requirements). Status on an idle line: not defined, never judged: no violation. | L1: perturbed traces and mutant `sts_ack_only` (contrived) | The regression's sequence checks the status in the acknowledgement cycle on every hardware command (`M vseq:130`, `E vseq:124`; upstream TODO #22219 at `M vseq:129` to move it into the scoreboard). The replay evaluates only a Python equivalent of that check, which flags every run. | **Scoreboard-layer gap, caught by a sequence-level check (read, not executed).** Not an escape of the bench; in no escape count. |
| K2b | **Acknowledgement width and number unchecked.** A widened or duplicated pulse is accepted by the scoreboard in every run. | as K2a; `M if:68-85` | Forbidden: "a single cycle pulse" (REQ-05). | L1: perturbed traces and mutants `ack_wide` (contrived), `ack_twice` | What the regression's sequence does with such a pulse is not established (Section 3.0, items 2 and 3). The revision-1 counts of "producible" runs are withdrawn as a result. | scoreboard acceptance **CONFIRMED**; producibility **REFUTED as an established statement**. |
| K5 | The scoreboard of an instance stops in the seed wait; later items are not processed; nothing is reported at the end. | `M scb:655-667,140-160`; `E scb:640-654,107-124`; `check_phase` `M scb:440-443`, `E scb:429-432` | n/a (state of the checker) | L1 with a trace-supplied arbiter index (Section 3.6) | end state: replay verdict TIMEOUT | **CONFIRMED WITH QUALIFICATION** (trace-column edit, not design output). |

Not escapes: a missing acknowledgement (no specification violation; the test times out); a
status change on an idle line (not judged); a late change of `genbits_bus` (silent layer).

#### 3.3.2 Simulation: perturbation classes on real RTL traces

Command: `.venv/bin/python experiments/e08_csrng.py perturb --n 120 --seed 8` (verified
2026-11-24 on the final replay engine; `results/e08/perturb_<v>.json`, examples in
`results/e08/perturb/`). Base traces: the first 120 calibration scenarios per version (all
specification-clean and accepted, Section 3.1). The 18 classes of `tracegen.PERTURB` and five
classes of this experiment (last-command variants; `ack_early_gen`; `surplus_word_after_ack`).
A perturbed trace is not the output of a design; reachability by a design is Section 3.5.

| Version | Class | n | spec_viol | first REQ ids | ACCEPT | REJECT | INVALID | spec_viol and ACCEPT | ... with a comparison at or after | ... and no report by the Python sequence model and L2/L3 equivalents | Python L3 equivalent flags | Python L2 equivalent flags | would time out: ACCEPT (with spec_viol) | order-dependent (spec_viol and ACCEPT) | spec_viol, ACCEPT, not producible by the Python sequence model | silent-only ACCEPT | FIPS_CONST=1 only, ACCEPT | n_compared (escapes) |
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

Reading of the table, per candidate of the assignment. "later comparison" = an item written at or
after the violation line was compared. The audit's fresh measurement (60 streams per version,
seed 2611; `docs/AUDIT_E08.md` Section 2) is quoted in the last column (secondhand).

| Candidate | Forbidden under every admissible reading? | Real classes (L1, executed) | Status | Audit, fresh: n, ACCEPT, with later comparison (master / earlgrey) |
|---|---|---|---|---|
| Acknowledgement of a Generate before the handshake of its last word | Yes (REQ-16) | ACCEPT 45 of 45, 42 of 42; later comparison in 40 and 38 (6 to 59, 4 to 48 comparisons) | **Accepted violation, confirmed (K2a).** Python L2/L3 equivalents silent; none order-dependent. | 23, 23, 20 / 23, 23, 22 |
| `genbits_fips` 0 in the transfer cycle after a correct first line | Only with forcing: 19 of 90, 21 of 86 | ACCEPT 90 of 90, 86 of 86; all 19 and 21 with a later comparison | **Accepted violation in forced configurations (K4).** The other 71 and 65 are silent-layer observations. | 48, 48, 8 of 8 forced / 40, 40, 9 of 9 forced |
| Surplus genbits word before the acknowledgement | Yes (REQ-17) | ACCEPT 90 of 90, 86 of 86; later comparison in 82 and 82 | **Accepted violation at pin level (K1a).** Pin-level edit: the data of later Generates is unchanged, unlike a design that generates a surplus block (Section 3.5). | 48, 48, 43 / 40, 40, 37 |
| Surplus word after the acknowledgement | Yes (REQ-18; also the count) | ACCEPT 77 of 77, 67 of 67; later comparison in 64 and 56 | **Accepted violation at pin level (K1b).** | 42, 42, 37 / 37, 37, 30 |
| Wrong status on one acknowledgement line only | Yes where judged: 103 of 111, 97 of 110 | ACCEPT 111 of 111, 110 of 110; later comparison in 86 and 85 | **Scoreboard-layer gap (K3), caught by a sequence-level check that was read, not executed**; the Python equivalent flags every run. Not counted as an escape. | 56, 56, 47 / 51, 51, 42 |
| Acknowledgement duplicated or widened, middle command | Yes (REQ-05) | ACCEPT 111 of 111, 110 of 110; later comparison in 92 and 97 | **Scoreboard acceptance (K2b).** Producibility in the real bench not established; no count is given. | 56, 56, 51 / 51, 51, 45 |
| Acknowledgement duplicated or widened, last command | Yes (REQ-05) | ACCEPT 120 of 120 each; no later item | Scoreboard acceptance without a later comparison. | not measured |
| Last acknowledgement missing | No: liveness is not judged | TIMEOUT 120 of 120 per version | **Not an escape.** Would time out. | |
| Middle acknowledgement missing, stream continues | The continuation violates REQ-03 and breaks obligation E2 | no checker report; 92 and 97 runs | **Not an escape.** The sequence does not continue without the acknowledgement; would time out. | |
| Wrong status held until the next acknowledgement | Yes | REJECT 92 of 92, 97 of 97 | Caught (control). | 51 of 51 / 45 of 45 REJECT |
| Status changed on an idle line | No: never judged | ACCEPT 120 of 120 | **Not an escape.** | |
| Status non-zero on a sampled non-acknowledgement line | No: never judged | REJECT 97 of 97, 100 of 100 | Free-pin rejection; the unmodified RTL does not produce it; not a counted false alarm. | |
| `genbits_bus` changing while a word waits (first line correct) | No: silent (S-06, S-21) | ACCEPT 90 of 90, 86 of 86; Python L2 equivalent flags all | Silent-layer observation. | |
| Bit flipped; word missing; flag or data wrong on the first line; commands swapped | (controls) | REJECT in every run of the first four classes | Caught. A flipped data bit is no specification violation in this slice (B-6). | `word_missing` 44 of 44 / 39 of 39 REJECT |

The column "no report by the Python sequence model and L2/L3 equivalents" of the table is the
revision-1 column "bench-silent" under its correct name; it is not a result about the bench.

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
| `A_SEEDWIN` | seed handshakes only inside the window of an Instantiate or Reseed, one each | port audit C1 (also flagged by the committed port as `tag_oob`) |
| `A_NORACE` | no acknowledgement on a line on which `genbits_valid` rises | port audit C2: excludes every `order_dep` trace |
| `A_NOB` | no header with `acmd` bit 3 set | replay audit R1 |

Bounds: stage `s1`: `NC` 3, `GL` 1, `CLEN` 0, `NS` 2, depth 20 (17 lines). The design-side pins
are unconstrained: a witness is evidence that the cell is non-empty, not an illustration of a
design fault, and after the first violation its pins are arbitrary.

| REQ | master, in-grammar | earlgrey, in-grammar | master, out-of-grammar | earlgrey, out-of-grammar |
|---|---|---|---|---|
| 03 | PASS (28 s) | PASS (23 s) | not run | not run |
| 04 | PASS (27 s) | PASS (29 s) | not run | not run |
| 05 | FAIL: ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent; first REQ-05; replay ACCEPT, n_compared 2 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-05; replay ACCEPT, n_compared 2 | not run | not run |
| 06 | PASS (20 s) | PASS (31 s) | not run | not run |
| 07 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-07; replay ACCEPT, n_compared 2 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-07; replay TIMEOUT, n_compared 2 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-07; replay ACCEPT, n_compared 2 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-05,REQ-07; replay TIMEOUT, n_compared 2 |
| 08 | PASS (21 s) | PASS (30 s) | not run | not run |
| 09 | PASS (26 s) | PASS (40 s) | FAIL: ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent; first REQ-09; replay ACCEPT, n_compared 1 | FAIL: ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent; first REQ-09; replay ACCEPT, n_compared 1 |
| 10 | PASS (25 s) | PASS (30 s) | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-10; replay TIMEOUT, n_compared 2 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-10; replay TIMEOUT, n_compared 2 |
| 11 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-05,REQ-11; replay TIMEOUT, n_compared 2 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-05,REQ-11; replay TIMEOUT, n_compared 2 | not run | not run |
| 12 | PASS (23 s) | PASS (31 s) | FAIL: ACCEPTED WITH VIOLATION; Python L2 equivalent flags; first REQ-05,REQ-12; replay ACCEPT, n_compared 2 | PASS (27 s) |
| 13 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-05,REQ-13; replay ACCEPT, n_compared 3 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-05,REQ-13; replay ACCEPT, n_compared 3 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-13; replay TIMEOUT, n_compared 2 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-05,REQ-13; replay ACCEPT, n_compared 3 |
| 14 | PASS (41 s) | PASS (70 s) | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-14; replay TIMEOUT, n_compared 2 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-14; replay ACCEPT, n_compared 2 |
| 16 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-05,REQ-16; replay ACCEPT, n_compared 3 | FAIL: ACCEPTED WITH VIOLATION; Python L2 equivalent flags; first REQ-05,REQ-16; replay ACCEPT, n_compared 3 | not run | not run |
| 17 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-17; replay ACCEPT, n_compared 3 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-17; replay ACCEPT, n_compared 3 | not run | not run |
| 18 | FAIL: ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent; first REQ-18; replay ACCEPT, n_compared 1 | FAIL: ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent; first REQ-18; replay ACCEPT, n_compared 1 | not run | not run |
| 19 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-05,REQ-19; replay TIMEOUT, n_compared 2 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-05,REQ-19; replay ACCEPT, n_compared 3 | FAIL: ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent; first REQ-19; replay ACCEPT, n_compared 1 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-19; replay TIMEOUT, n_compared 2 |
| 22 | FAIL: ACCEPTED WITH VIOLATION; Python L2 equivalent flags; first REQ-22; replay ACCEPT, n_compared 3 | FAIL: ACCEPTED WITH VIOLATION; Python L2 equivalent flags; first REQ-22; replay ACCEPT, n_compared 3 | not run | not run |
| 23 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-23; replay ACCEPT, n_compared 3 | FAIL: ACCEPTED WITH VIOLATION; Python L3 equivalent flags; first REQ-23; replay ACCEPT, n_compared 3 | not run | not run |
| 24 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-07,REQ-24; replay TIMEOUT, n_compared 2 | PASS (24 s) | not run | not run |
| 25 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-25; replay TIMEOUT, n_compared 1 | FAIL: WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait); first REQ-25; replay TIMEOUT, n_compared 1 | not run | not run |

Cells run on a port other than the committed files: none.

Reading of the table. "ACCEPTED WITH VIOLATION" rows satisfy the counting rule "accepted violation"
of Section 3.0 on one witness each, with the stated verdict of the Python L2/L3 equivalents; the witnesses are minimal free-pin traces with 1 to 3
comparisons (often a status comparison only) and carry weight only together with Sections 3.3.2
and 3.5. For out-of-grammar cells the L3 equivalent is not defined (`INTERFACE_CHECKER.md` Section 3), the
label then states L2 only, and every such witness is off-regression. The out-of-grammar witnesses of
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
   (Section 3.4) and found variant (c) of K1 there, which no `s1` cell shows.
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
| Mutant `ack_gated` (Section 3.5) | 75 of 100 (master), 70 of 100 (earlgrey): the RTL run does not complete; replay verdict TIMEOUT | acknowledgement dropped while `genbits_ready` is low |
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

#### 3.3.8 Pin-level variant of K1: a surplus word at the start of the window

This is mechanism K1 with the surplus word before the last command word; it is not a further
mechanism (`docs/AUDIT_E08.md` Section 6). Stage `s2` (`CLEN` = 1, `GL` = 2) reached it while
refuting the first form of two bounded statements (Section 3.4).

| Item | Value |
|---|---|
| Witness | `results/e08/witnesses/s2_g3_req_m_g_r22.txt` (master; the earlgrey run reaches the same cell): Instantiate, forcing on; Generate `glen` 1, `clen` 1, header on line 2; a word with `genbits_fips` = 0 transferred on line 3, before the data word of the command (line 4); a second word with flag 1 on line 5; acknowledgement on line 6 |
| Oracle | REQ-22 on line 3 (forced flag 0 in a transfer cycle), REQ-17 on line 5 (second transfer for `glen` 1). The position before the last word is itself admitted (S-03) |
| Real classes (L1, executed) | ACCEPT, 3 comparisons, items on lines 0 and 5; replayed again by the audit with the same result |
| Why (read) | `collect_valid_trans` reads `clen` + 1 command words before it arms the edge wait (`M mon:62-74,76-79`; `E mon:63-64,81-86`); the pulse of line 3 has ended; the rising edge of line 5 is taken as word 0 |
| Real-data construction (audit X6, secondhand) | 8 fresh RTL traces per version, a copy of the first word inserted with flag 0 on the line after the header of a Generate with `clen` >= 1: ACCEPT 8 of 8 / 8 of 8 with 14 to 29 / 10 to 38 comparisons including the data words of the affected Generate; REQ-17 on all 16, REQ-22 at the inserted line on 5 / 6 |
| Can a design produce it? | No evidence: 0 of the calibration traces and 0 of the mutant traces contain a transfer before the last command word; a design would have to transfer a word before it has received the command. No mutant realises it |
| Status | **Candidate, pin-level only.** The witness was found on the superseded port (records up to 05:19); the replay verdict is that of the real classes and does not depend on the port |

Second pin-level variant, at `GL` >= 2: two words transferred on consecutive lines without a low
cycle of `genbits_valid` give one rising edge; a third word completes the item (witnesses
`s2_g3_reqs_*`, `s3_g3_reqs_*`). The unmodified RTL keeps `genbits_valid` low after every
handshake (`rtl_harness/csrng/README.md` Section 6). Status: candidate, free-pin only.

### 3.4 Bounded statements

**Scope, stated once.** Each statement is about the composition of the documentation oracle
(revision 2, default parameters, not independently audited) with the committed checker port of
one version. No CSRNG RTL is in the loop: none is a statement about the design. Space:
in-grammar, arbiter index 0, traces of at most 17 lines, at most 3 commands, `glen` = 1, no
command data word, at most 2 queued seeds, and the assumptions of Section 3.3.3. A statement
transfers to the real classes only through the port's audited fidelity and its flags (`cfg_oob`
including `tag_oob` low; `order_dep` excluded by `A_NORACE`; tag abstraction sound, not complete;
fixed in-line process order; no reset or disable after line 0; legal regression traces have
`glen` up to 4095).

Query `Q_REQT`: no trace exists in which the port reports nothing, the port is neither in the
seed wait nor in an open collection on the last line, the first specification violation
includes REQ-*k*, and the port compares an item on a line strictly after the violation line.

| ID | Sentence (in the wording `docs/AUDIT_E08.md` Section 5.5 justifies) |
|---|---|
| H1 | With `genbits_ready` high on every line, `genbits_valid` low on every command-word line and on the line after each transfer, and every acknowledgement answering a completely transferred command: no such trace exists in which a Generate is acknowledged with SUCCESS without its word having been transferred (first violation REQ-16). |
| H2 | With `csrng_rsp_sts` changing only on acknowledgement lines and every acknowledgement answering a completely transferred command: no such trace exists whose first violation is a non-zero status at an acknowledgement that must carry SUCCESS (REQ-07). |
| H3 | With forcing on and the assumptions of H1: no such trace exists whose first violation is a transferred word with `genbits_fips` = 0 (REQ-22). |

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

The 24 query runs of this table used the committed port files: True; the 11 control runs use modified copies of them by design. PASS = no such trace within the depth; FAIL = witness.

**What each assumption removes.**

| Assumption | Statement | Excludes by construction |
|---|---|---|
| `A_NOWAIT` (`genbits_ready` = 1 on every line) | H1, H3 | K2a (early acknowledgement of a waiting word) and K4: with ready high the rising-edge line is the transfer line, so the monitor's capture point and the documentation's transfer coincide |
| `A_NOSTRAY` | H1, H2, H3 | K2b (widened, duplicated and idle acknowledgements) and every acknowledgement on or before the last-word line |
| `A_GBLATE2` | H1, H3 | K1 variant (c) |
| `A_GBGAP` | H1, H3 | consecutive transfers that form one rising edge |
| `A_STSREG` | H2 | K3: the status is held, so the late sample equals the acknowledgement-cycle value |
| `A_ARB`, `A_SEEDWIN`, `A_NORACE` | all | K5, the port defect C1, every order-dependent trace |

**What the statements are worth.**

1. Each statement holds exactly on the part of the space from which the escape mechanism of its
   own requirement has been removed. At the same bounds without the statement-specific
   assumptions the same cells fail with witnesses that the real classes accept
   (`s1_{m,e}_g_r16`, `_r07`, `_r22`).
2. Each restates a control class that the simulation already shows rejected in every run: H1 is
   `word_missing` (88 of 88, 80 of 80 REJECT), H2 is `sts_wrong_held` (92 of 92, 97 of 97),
   H3 is `fips_wrong` in forced configurations (90 of 90, 86 of 86 REJECT overall). The
   statements are correct and say little.
3. Nothing is established at `glen` 2, with a command data word, with `genbits_ready` low, or
   for more than 3 commands. The six `Q_REQT` runs at stage `s2` did not complete (three stopped
   by hand, three ended by a 700 s limit); a stopped solver gives no statement, and the depths
   they reached are not statements about stage `s2`. Stage `s3` was not run in the final form.
   No bounded statement exists for a Generate of more than one word.
4. Vacuity and controls. For each statement and version the assumption set admits a rejected
   trace with the stated first violation (`Q_REJ`; the real classes REJECT each witness) and a
   trace without report, clean on both layers, with at least four comparisons (`Q_CLEAN`; one
   witness, `s1_h1_clean_e_g_r16`, ends in the seed wait and replays as TIMEOUT). The same query
   on a modified copy of the port with one check removed
   (`build/formal_csrng/ctl_models/{nodata,nosts,nofips}/`) fails. The control witnesses were
   not replayed by this experiment; the audit replayed them: rejected by the real classes in 20
   of 20 valid replays (secondhand).
5. Reproduction by the audit (secondhand): H1 and H3 for both versions; H2 for master only
   (425 s); H2 for earlgrey rests on the stored run of this experiment (432 s).
6. History (record only; rows `*_g1_*`, `*_g2_*`, `*_g3_*` of `results/e08/tables.md` T9, on
   the superseded port): the first form held at `s1` and failed at `s2`, through the one-line lag
   of the machine's comparison bit after a seed handshake, end states in the seed wait, and
   variant (c) of K1. Each assumption added since is a restriction, and the excluded traces
   contain accepted violations.

### 3.5 RTL mutants (rule 6)

Command: `.venv/bin/python experiments/e08_csrng.py mutants --n 100 --seed 8` (verified
2026-11-24, final replay engine; `results/e08/mutants.json`, example traces
`results/e08/mutants/<name>_ex.txt`). Streams: the first 100 calibration scenarios of the base
version (all baseline-clean and accepted; the driver does not test the baseline per run).
Stimulus: the host driver of the RTL harness. Real data throughout. Executed layer: L1. The
audit re-simulated the stored examples (identical pin by pin) and re-measured twelve mutants on
60 fresh streams per version (`docs/AUDIT_E08.md` Section 4; secondhand): every stored rate lies
within the sampling range of the fresh one. `ack_gated` was measured here on 100 streams per
version and was not re-measured by the audit.

| Mutant | Mechanism | Label | This experiment, 100 streams (seed 8): activated | specification-violating | ACCEPT / REJECT / no report, test cannot end | accepted with violation and a later compared item | Audit, 60 streams (seed 2611): activated | specification-violating | ACCEPT / REJECT | accepted with violation and a later compared item |
|---|---|---|---|---|---|---|---|---|---|---|
| `e08_ack_wide_m` | K2 | contrived | 100 | 100 | 100 / 0 / 0 | 94 ([2, 39]) | 60 | 60 | 60 / 0 | 56 |
| `e08_gen_extra_m` | K1 | plausible | 80 | 80 | 42 / 58 / 0 | 14 ([4, 21]) | 48 | 48 | 26 / 34 | 9 |
| `e08_gen_extra_e` | K1 | plausible | 74 | 74 | 51 / 49 / 0 | 22 ([4, 23]) | 40 | 40 | 32 / 28 | 9 |
| `e08_ack_early_m` | K2 | plausible | 2 | 2 | 100 / 0 / 0 | 2 ([32, 37]) | 1 | 1 | 60 / 0 | 1 |
| `e08_ack_early_e` | K2 | plausible | 51 | 37 | 98 / 2 / 0 | 32 ([4, 48]) | 28 | 23 | 59 / 1 | 21 |
| `e08_ack_twice_m` | K2 | plausible | 79 | 79 | 100 / 0 / 0 | 70 ([5, 39]) | 47 | 47 | 60 / 0 | 42 |
| `e08_ack_twice_e` | K2 | plausible | 74 | 72 | 83 / 16 / 1 | 52 ([4, 45]) | 40 | 40 | 53 / 7 | 30 |
| `e08_ack_wide_e` | K2 | contrived | 100 | 100 | 100 / 0 / 0 | 92 ([2, 51]) | 60 | 60 | 60 / 0 | 51 |
| `e08_ack_gated_m` | K2 | plausible | 75 | 0 | 25 / 0 / 75 | 0 (None) | not re-measured | | | |
| `e08_ack_gated_e` | K2 | plausible | 70 | 0 | 30 / 0 / 70 | 0 (None) | not re-measured | | | |
| `e08_sts_ack_only_m` | K3 | contrived | 100 | 90 | 100 / 0 / 0 | 84 ([2, 39]) | 60 | 54 | 60 / 0 | 52 |
| `e08_sts_ack_only_e` | K3 | contrived | 100 | 84 | 100 / 0 / 0 | 79 ([2, 51]) | 60 | 49 | 60 / 0 | 44 |
| `e08_fips_wait_m` | K4 | contrived | 27 | 13 | 100 / 0 / 0 | 13 ([6, 37]) | 15 | 7 | 60 / 0 | 7 |
| `e08_fips_wait_e` | K4 | contrived | 24 | 13 | 100 / 0 / 0 | 13 ([5, 45]) | 15 | 8 | 60 / 0 | 8 |

"accepted with violation and a later compared item": specification-violating, baseline-clean,
real classes ACCEPT, an item at or after the violation compared (range of `n_compared` in
brackets). The revision-1 column "bench-silent" is withdrawn.

| Mutant | Reading |
|---|---|
| `ack_early` (plausible; one condition) | K2a. 2 (master) and 32 (earlgrey) of 100 streams; audit 1 and 21 of 60. Activation needs the last word to wait for ready past the acknowledgement: master acknowledges about 53 lines after the last word becomes valid, earlgrey 2 lines after the handshake. The fault changes neither state nor data. |
| `fips_wait` (contrived; one flop, one assignment) | K4. 13 and 13 of 100; audit 7 and 8 of 60. Violation only with forcing on; a further 14 and 11 activated streams are accepted with a silent-layer deviation only. |
| `gen_extra` (plausible; one operand) | K1, with the trigger below. |
| `sts_ack_only` (contrived) | K3. Accepted by the scoreboard in 100 of 100 streams (84 and 79 with a judged violation and a later compared item); the Python equivalent of the sequence check flags 100 of 100. Scoreboard-layer gap; in no escape count. |
| `ack_wide` (**contrived**: one flop and one assignment, the footprint of `fips_wait`; labelled plausible in revision 1), `ack_twice` (one added assignment; borderline) | K2b. Accepted by the scoreboard: 100 and 100 of 100 (`ack_wide`), 100 and 83 of 100 (`ack_twice`). What the real sequence does is not established; the revision-1 subsets 15 / 11 and 13 / 14 are withdrawn. |
| `ack_gated` (plausible; one conjunct) | No acceptance: 75 and 70 of 100 streams do not complete and replay as TIMEOUT; the other 25 and 30 are identical to the unmodified RTL. No specification violation is recorded (liveness). |

**`gen_extra` by number of Generates in the stream** (`e08_csrng.py::gen_extra_table`).

| Mutant | Generates in the stream | Streams | ACCEPT | REJECT | Specification-violating, ACCEPT, later compared item | Of these: stream does not end with Uninstantiate |
|---|---|---|---|---|---|---|
| `e08_gen_extra_m` | 0 (not activated) | 20 | 20 | 0 | 0 | 0 |
| `e08_gen_extra_m` | 1 | 22 | 22 | 0 | 14 | 1 |
| `e08_gen_extra_m` | 2 or more | 58 | 0 | 58 | 0 | 0 |
| `e08_gen_extra_e` | 0 (not activated) | 26 | 26 | 0 | 0 | 0 |
| `e08_gen_extra_e` | 1 | 25 | 25 | 0 | 22 | 6 |
| `e08_gen_extra_e` | 2 or more | 49 | 0 | 49 | 0 | 0 |

1. The partition is exact in both versions: rejected in every stream with two or more Generates
   (the surplus block advances the DRBG state and the next Generate fails the data comparison),
   accepted in every stream with exactly one. The audit found the same on fresh streams (34 of
   34 / 28 of 28 rejected; 14 / 12 accepted).
2. The "later compared item" of every accepted stream is a Reseed, Update or Uninstantiate
   item: a status comparison, never a data comparison.
3. The rates 14 and 22 of 100 are therefore the share of single-Generate streams with a later
   command in the harness generator (0 to 6 commands), not a property of the checker;
   `csrng_cmds` draws up to 20 commands per interface.
4. Not evaluated: the regression's end-of-test compare of the internal state (`M cmds:203-206`,
   `E cmds:207-209`), which may report the diverged state. 1 of the 14 (master) and 6 of the 22
   (earlgrey) accepted streams do not end with Uninstantiate and leave a diverged state for it.

The rates of this section are per single-interface stream of the harness generator (`glen` 1 to
24, at most 7 commands). They are not regression escape rates.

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
   unprocessed (K5). No check runs and none is reported. The replay verdict for this end state
   is TIMEOUT. What the real bench does from it (the scoreboard's 1 s timer against the 200 ms
   test timeout; the sequence ending first if the design still acknowledges every command) is
   one end state described two ways and is not executed; the report makes no statement about it.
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
   scoreboard, checks it; the acknowledgement itself is not checked (K2a, K2b). These statements are
   beyond the sentence. They are not claimed to be absent from the paper's 12 candidates or 4
   confirmed escapes: the record has no per-mutant description.
4. How guided each query was. Not unguided: see Section 3.3.3, limit 4. The perturbation classes
   and the mutants were written with the candidates in hand. The formal queries state only
   "accepted, compared, specification violated, first violation REQ-*k*". Variant (c) of K1 was not
   among the candidates; it was reached by the guarantee query for REQ-22 when the bound on
   `clen` was raised.
5. The master results have no counterpart in the paper, which studies `earlgrey_1.0.0` only.
6. Not claimed: any relation between the paper's one CSRNG anomaly and Section 3.1 (no anomaly
   in the specification layer was found here).

### 3.8 Regression reachability

| Result | Label |
|---|---|
| K2a early Generate acknowledgement; K4 flag with forcing | regression-range stimulus (in-grammar streams; `genbits_ready` delays up to 70, `M dv/tests/csrng_cmds_test.sv:39`; `fips_force_enable_pct = 50`); each needs a faulty design |
| K1 surplus word, design level | regression-range stimulus, but accepted only when the stream has a single Generate; end-of-test state compare not evaluated |
| K1 variant (c) | regression-range by grammar; pin-level candidate; no design produces it |
| K3 status at the acknowledgement | regression-range stimulus; covered in the regression by the sequence check (read) |
| K2b widened or duplicated acknowledgement | not established |
| False alarms of Section 3.2 | off-regression: every stream has `scn_oob[0]` or `scn_oob[2]`; sent only with `cfg.en_scb = 0` |
| Arbiter index with two active interfaces; disable rounds; software instance; alerts | untestable in the slice |

### 3.9 Stage table

All formal runs: SymbiYosys mode `bmc`, engine `abc bmc3`, host Yosys 0.71; wall times measured
under heavy load from other jobs on the workstation (load average 40 to 100) and not comparable
between rows. No run is VOID (the audit enumerated the 53 bits the AIGER back end treats as free: they are the machine's top-level inputs). The complete table with defines, values, depth, wall time, witness
kind, replay verdict and `n_compared` per run is `results/e08/tables.md`, T9; records are
`results/e08/stages/<name>.json`, witness traces `results/e08/witnesses/<name>.txt`.

| Group | Stage | Depth | Runs | PASS | FAIL (witness) | TIMEOUT or STOPPED / ERROR / VOID | Total wall (s) | Longest run (s) | Runs on the committed port (controls: copies of it) |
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
`s2` and `s3`; the cell family with the Python L2/L3 equivalents assumed silent (`A_L2`, `A_L3`); the final-form guarantee queries at `s3`
(the first and strict forms were run there and are record only). The three master `Q_REQT` runs
at `s2` were stopped by hand after 9 to 13 minutes of solver time each and the earlgrey ones ran
with a 700 s limit: they give no statement (Section 3.4).

### 3.10 Claims a paper may make

From `docs/AUDIT_E08.md` Section 8. All claims: original `csrng_monitor`, `push_pull_monitor`,
`csrng_scoreboard` with the four replay patches, reduced replay environment, one hardware
application interface, both pinned versions; nothing established in dvsim. "Fresh" numbers are
the audit's (secondhand); the numbers of this experiment are in the sections cited.

| # | Claim | Basis |
|---|---|---|
| 1 | The documentation-only oracle reports no specification violation on the unmodified RTL: 932 stored and 212 fresh runs. | 3.1 |
| 2 | The monitor counts rising edges of `genbits_valid` inside a window and never reads `genbits_ready`. A transferred word beyond `glen`, before or after the acknowledgement or before the last command word, is accepted in every perturbed trace (fresh: 48 of 48 and 40 of 40; 42 of 42 and 37 of 37; 16 of 16), with a later comparison in 81% to 93% of them. | 3.3.1 K1, 3.3.2, 3.3.8 |
| 3 | A design that generates one block too many is rejected in every stream with a second Generate and accepted in every stream with a single Generate (about 15% of the harness streams have a later item); the later comparisons are then status comparisons. Whether the regression's end-of-test state check reports it is not established. | 3.5 |
| 4 | A Generate acknowledged while its last word still waits for `genbits_ready`, which the documentation excludes, is accepted (fresh: 20 of 23 and 22 of 23 perturbed traces with a later comparison; single-condition RTL mutant: 2% of streams on master, 35% on earlgrey). No other layer examined by reading reports it. | 3.3.1 K2a, 3.5 |
| 5 | With FIPS forcing enabled, a word transmitted with the flag 0 after waiting is accepted (fresh: 8 of 8 and 9 of 9 forced traces; contrived mutant 12% and 13%). Without forcing the documentation is silent. | 3.3.1 K4, 3.5 |
| 6 | The scoreboard compares the status one item late and not in the acknowledgement cycle; a status wrong in that cycle only passes the scoreboard and is caught by a check in the stimulus sequence, which upstream marks for relocation. This is a layering observation, not an escape of the bench. | 3.3.1 K3 |
| 7 | No component checks the width or the number of acknowledgement pulses; the scoreboard accepts a widened or duplicated pulse in every run. What the regression's sequence does with such a pulse is not established. | 3.3.1 K2b |
| 8 | The scoreboard code rejects documented behaviour of the unmodified RTL on streams with an erroneous command (35 and 40 of 66 per version), through an expected status that is never restored; the regression sends such streams only with the scoreboard disconnected. | 3.2 |
| 9 | The three bounded sentences of Section 3.4, with their bounds, as statements about oracle and port. | 3.4 |
| 10 | A wrong arbiter index of 1 or 2 leaves the scoreboard in its seed wait with later items unprocessed; 3 is fatal. Trace-column edit; not design output. | 3.6 |
| 11 | The blind spot the prior art states for CSRNG (alerts) is outside the slice. | 3.7 |

Not supported, and not to be claimed from E08: "bench-silent" as an established property of any
class; "no false alarm"; a count of widened or duplicated acknowledgements that are
"sequence-producible"; variant (c) of K1 as a separate mechanism; any bounded statement for
`glen` > 1, with a data word or with `genbits_ready` low; "S-01 on every RTL trace"; the label
"plausible" for `ack_wide`; that any class was found unguided; that the list of mechanisms is
complete or closed; that a missing acknowledgement, a status on an idle line or a late change of
`genbits_bus` is an escape; that the mutant rates are regression escape rates; that any bounded
statement concerns the CSRNG design.

### 3.11 Requested oracle corrections

Nothing under `spec_csrng/` was edited. O-1 to O-6 are the requests S1 to S6 of
`docs/AUDIT_E08.md` Section 9.2; O-7 to O-9 are further requests of this experiment.

| # | Request | Evidence |
|---|---|---|
| O-1 | S-01 takes the reading the RTL does not. Remove it from the silent layer or move it to the unjudged set of `silent_defaults.md` 3.3: reading (b) of A-01 is uncontradicted and is the behaviour of both designs on 800 of 800 in-grammar traces. Repeat the calibration; criterion: no silent id on in-grammar RTL. | Section 3.1, A2 |
| O-2 | S-02: record that the master RTL acknowledges an erroneous command before or on the line of its data word; decide whether the default stays. Until then the 15 master rejections with S-02 remain unclassified. | A3; `results/e08/oog/master_second_ins.txt` |
| O-3 | REQ-16: cite the NOTE of ToO (the requestor first consumes all entropy of the current command) as the sentence for the hardware interface and mark the `SW_CMD_STS.CMD_ACK` sentence as the software register's description. | Section 3.3.1, K2a |
| O-4 | REQ-22 clause 1: state the identification of the instance's compliance flag with `genbits_fips`, and that the judged cycle is the transfer cycle. | Section 3.3.1, K4 |
| O-5 | S-11 (earlgrey `glen` = 0): record it as a broken precondition of the requester with no default; the RTL returns SUCCESS and one word. | A3, A4 |
| O-6 | Commission the independent audit of revision 2 before any E08 statement is used. | `spec_csrng/AUDIT_01.md` covers revision 1 |
| O-7 | S-08: both RTL versions return SUCCESS for an Uninstantiate of an uninstantiated instance; the default (status 3) has no documentary source (`silent_defaults.md` 3.4). | A3 |
| O-8 | S-03: state in `requirements.md` 12.6 that a genbits transfer before the last command word is a blind spot with a consequence for REQ-17 and REQ-22. | Section 3.3.8 |
| O-9 | Liveness: provide a "pending at the end" status as an oracle output, so that product machines need not rebuild it. | Section 3.3.4 |

## 4. Corrections to earlier claims

Corrections of revision 2 to revision 1 of this report (`docs/AUDIT_E08.md` Section 9.1).

| # | Revision 1 | Correction | Audit |
|---|---|---|---|
| 1 | "No false alarm is counted"; S-01 as a cleanliness condition | 35 (master) and 40 (earlgrey) off-regression false alarms of the scoreboard on unmodified RTL, S-01 set aside, in the reduced environment (Section 3.2 item 4) | R1 |
| 2 | "S-01 is set on all of them" | 57 of 66 master out-of-grammar traces; 66 of 66 earlgrey; 400 of 400 in-grammar | R2 |
| 3 | Label "bench-silent"; end-of-test argument ending at `cmds:197` | Withdrawn everywhere. Layers executed and layers read or modelled are stated (Section 3.0); the end-of-test path `cmds:196-213` is named as not evaluated | R3 |
| 4 | `gen_extra`: 14 / 22 "bench-silent" escapes | Trigger: exactly one Generate in the stream; later comparison is a status comparison; end-of-test state compare not evaluated; 1 of 14 and 6 of 22 leave a diverged state without Uninstantiate (Section 3.5) | R4 |
| 5 | Widened or duplicated acknowledgement: 30 / 44 perturbed traces and 13 to 15 / 11 to 14 mutant streams "bench-silent" | Counts withdrawn; scoreboard acceptance only; producibility not established | R5 |
| 6 | K3 "L3 flags"; "scoreboard escape" | The flag is a Python equivalent, not the executed sequence; K3 is a scoreboard-layer gap caught by a sequence-level check (read, not executed) | R6 |
| 7 | K4 "flag dropped while waiting" | Named by the violated requirement: flag 0 on a transmitted word with forcing on; share of forced configurations stated | R7 |
| 8 | K2 documentation column cites the register sentence | The register sentence describes the software register; the hardware interface rests on the NOTE with the pulse, `glen` and transfer sentences | R8 |
| 9 | K1' as a separate candidate mechanism | Reported under K1 as pin-level variant (c), with the audit's real-data construction | R9 |
| 10 | H1 to H3 "partially established at `s2`" with partial depths | Stated at `s1` only; table of what each assumption removes; each coincides with a control class; `s2` gives no statement | R10 |
| 11 | `ack_wide` labelled plausible | Contrived (`make_mutants.py`, `DESCRIPTION.txt`, `mutants.json`); baseline condition not tested per run, stated | R11 |
| 12 | "the port of 05:26" for the superseded port | The committed port has the modification time 05:26:48; the superseded port's records end at 05:19 | R12 |
| 13 | Section 3.6: "the test ends without report" beside the verdict TIMEOUT | One end state; no statement about the bench | R13 |
| 14 | 4 master `gen_first` variants listed as ACCEPT | Marked vacuous (`n_compared` 0, incomplete runs) | R14 |
| 15 | `cmd_mutants` rewrote the shared mutant directory on every call | It writes only when a mutant directory is missing | audit 4.4 |

Corrections to claims of other documents.

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| 1 | "`ack_missing_last` ... candidate escape" and `cmd_without_ack` as accepted classes (`harness/replay_csrng/README.md` Section 9.3, first form) | Neither is an escape: no specification violation for the first; both end in the test timeout. The final replay engine reports TIMEOUT. | Section 3.3.2, 3.3.4 |
| 2 | "`sts_outside_ack_unsampled`" as a candidate escape (same section) | Not a violation: the documentation does not define the status outside the acknowledgement cycle. | Section 3.3.2 |
| 3 | Six of six and four of six rejections of out-of-grammar RTL as "candidate false alarms" (same document, Section 9.4) | Judged with the oracle: 4 (master) and 3 (earlgrey) of the six are false alarms with respect to the documentation, off-regression; the others are not counted (S-02; TIMEOUT; ACCEPT; earlgrey `glen` 0). | Section 3.2 |
| 4 | Interim messages of this session: first-stage bounded statements "hold" | They held at `s1` only and failed at `s2`. Replaced by H1 to H3. | Section 3.4 |

One point of the audit is not adopted as worded: the coordinator's summary asks to "measure
`ack_gated` or remove it". It was measured in revision 1 on 100 streams per version
(`results/e08/mutants.json`: 75 and 70 runs incomplete with replay verdict TIMEOUT, 25 and 30
identical to the unmodified RTL); the audit states only that it did not re-measure it
(`docs/AUDIT_E08.md` Section 1 item 6). The row is kept with that qualification.

Runs and component versions.

| Runs | Port files used | Repeated on the committed port? | Can the result differ? |
|---|---|---|---|
| Calibration, perturbation, mutants, arbiter index (Sections 3.1, 3.2, 3.3.2, 3.5, 3.6) | none for the verdicts (oracle and real classes); the Python port only for row A7 | calibration and arbiter index were repeated after the replay engine became final; perturbation and mutants ran on the final replay engine | A7 was computed with the Python port present at the time of the rerun |
| Guarantee queries H1 to H3 with controls, `Q_REJ`, `Q_CLEAN` | committed (`270e03de170f87f2`, `019b609fcc2fd550`; modification time 05:26:48) | yes: all run on the committed files | n/a |
| vacuity, free-pin rejections, silent-layer cells, stricter readings: 34 runs | committed | yes: repeated on 2026-11-24 after 06:34 (the earlier records on the superseded port are overwritten) | n/a |
| per-REQ cells (`Q_REQ`), in-grammar: 40 runs | committed | yes: repeated on 2026-11-24 after 06:34 (the earlier records on the superseded port are overwritten) | n/a |
| per-REQ cells (`Q_REQ`), out-of-grammar: 14 runs | committed | yes: repeated on 2026-11-24 after 06:34 (the earlier records on the superseded port are overwritten) | n/a |
| guarantee queries, first and strict forms (record only) `s1`: 30 runs | superseded port (`5c50dc8d...`, `a25698b3...`; records end at 05:19) | no | The two fixes that followed concern the `order_dep` case (acknowledgement on the `glen`-th rising edge) and the retraction of sticky flags after an arbiter-index-3 rollback. `A_NORACE` excludes every `order_dep` line and `A_ARB` excludes index 3 (the `arb` rows excepted), so on the assumed space the two port versions compute the same outputs; each FAIL witness is in addition judged by the real classes, not by the port. |
| guarantee queries, first and strict forms (record only) `s2`: 12 runs | superseded port (`5c50dc8d...`, `a25698b3...`; records end at 05:19) | no | The two fixes that followed concern the `order_dep` case (acknowledgement on the `glen`-th rising edge) and the retraction of sticky flags after an arbiter-index-3 rollback. `A_NORACE` excludes every `order_dep` line and `A_ARB` excludes index 3 (the `arb` rows excepted), so on the assumed space the two port versions compute the same outputs; each FAIL witness is in addition judged by the real classes, not by the port. |
| guarantee queries, first and strict forms (record only) `s3`: 6 runs | superseded port (`5c50dc8d...`, `a25698b3...`; records end at 05:19) | no | The two fixes that followed concern the `order_dep` case (acknowledgement on the `glen`-th rising edge) and the retraction of sticky flags after an arbiter-index-3 rollback. `A_NORACE` excludes every `order_dep` line and `A_ARB` excludes index 3 (the `arb` rows excepted), so on the assumed space the two port versions compute the same outputs; each FAIL witness is in addition judged by the real classes, not by the port. |

## 5. Open items

1. Not yet established: any result in the dvsim bench. Required: one `csrng_cmds` run per
   mechanism with the mutant of Section 3.5.
2. Not yet established: what the regression's sequence and end-of-test path (`M cmds:196-213`)
   do on a trace of K1 (design level), K2a, K2b and K4. Required: the original
   `csrng_cmds_vseq`, `csrng_base_vseq` and `push_pull_host_seq` with the internal-state compare
   in the replay bench, or dvsim.
3. Not yet established: variant (c) of K1 on a design.
4. Not yet established: the verdict on order-dependent traces on an event-driven simulator.
5. Not yet established: any bounded statement at `glen` > 1, with a data word, or with
   `genbits_ready` low. Required: a faster formulation or solver; no solver comparison was made.
6. Not checked: per-cell formal runs at `s2`, `s3`; out-of-grammar cells other than REQ-07, 09,
   10, 12, 13, 14, 19; the port's behaviour after `eot` beyond its stated freeze (limit 6 of
   Section 3.3.3).
7. Not checked: whether the master RTL harness runs that end incomplete (A5) continue in the
   real bench; the 15 master rejections with S-02 remain unclassified.
8. Not re-measured by the audit: mutant `ack_gated`; H2 for earlgrey.
9. Oracle revision 2 is not independently audited.

## 6. Next steps

1. Lead: decide whether the original sequence classes and the internal-state compare are added
   to the replay bench (open item 2); criterion: K2a and K4 replayed with the sequence executed.
2. Oracle agent: decide the requests O-1 to O-9; criterion: revision 3 with the calibration of
   Section 3.1 repeated and no silent id on in-grammar RTL; independent audit of the revision.
3. Lead: `README.md` Section 4 (CSRNG row: E08 recorded, audited in `docs/AUDIT_E08.md`,
   revision 2 applied), `MEMORY.md` (pitfalls: TIMEOUT is not ACCEPT; a silent default that the
   reference design never meets cannot be a cleanliness condition; "bench" labels need the
   sequence executed; the machine's comparison bit lags one line after a seed), `AGENTS.md`
   Section 7 (`harness/formal_csrng/`, `results/e08/`).
4. Experiment agent: scenario v2 (disable rounds) and v3 (two interfaces), where the arbiter
   index and the seed attribution become testable.

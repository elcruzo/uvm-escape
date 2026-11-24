# EXTRACTION_STUDY: deriving the checker model from the UVM source

Date: 2026-11-24. Status: design study with a working spike; examined by `docs/AUDIT_EXTRACTION.md`; the corrections that the audit requires are applied in place and listed in Section 9 (`AGENTS.md`
Section 3.4, rule 1: an independent examination is outstanding). Scope of the spike: OpenTitan
PATTGEN, `master` (d19cc6e4), channel 0, with one differential run on `earlgrey_1.0.0`. Evidence labels follow `AGENTS.md` Section 3.1; a
statement followed by a command or a `file:line` is *verified*, statements about external work
are *secondhand*, and every statement marked HYPOTHESIS names the test that decides it. Commands
are run from the repository root. Nothing under `spec*/` was read. No file outside
`tools/extract/`, `docs/EXTRACTION_STUDY.md`, `results/extraction/` and `build/extract_*` was
written.

## Contents

1. Question and method
2. Construct inventory of the four checkers
3. The design space, routes A to E
4. Related tools and literature
5. Spike results
6. Recommendation
7. Open questions
8. Lowering to a transition system: design of stage 1
9. Corrections after the independent audit
10. Corrections after the audit of stage 1 (`docs/AUDIT_E10.md`)

## 1. Question and method

### 1.1 Question

Each checker (monitor and scoreboard) is today ported by hand into synthesizable SystemVerilog
and Python and then validated by differential replay against the real classes. The question of
this study: can the model be *derived* from the SystemVerilog/UVM source, and by which route.

### 1.2 The cost and the faults of the four hand ports

Sources: `checker_models/FIDELITY.md` and `AUDIT_01.md` (PWM), and the same two files under
`checker_models/pattgen/`, `checker_models/spi_host/`, `checker_models/csrng/`. The PATTGEN files
were read directly; the other six were read by a delegated agent on 2026-11-24, which returned
the `file:line` references below (secondhand within this session; test: open the cited lines).

| IP | Original checker (lines, Section 2) | Port | Faults found after the author's own checks | Reference |
|---|---|---|---|---|
| PWM | 834 | SV and Python; 9 documented abstractions | D1: start-up state. The port assumed the scoreboard's reset branch had run; it does not run when `csr_update` skips the write. Decided by reading, not by execution. | `checker_models/AUDIT_01.md`:58-87 |
| PATTGEN | 478 | 389 (SV, master), 397 (SV, earlgrey), 464 (Python) lines (`wc -l`) | D1: a `pcl` edge on trace line 0 was not seen (22 of 320 random traces per version). D2: no input for a register read returning 0. G1: default event placement differed from the binding plan. | `checker_models/pattgen/AUDIT_01.md`:138-183 |
| SPI Host | 1260 | SV and Python; 13 abstractions, 5 bounds | F1, F2, P3: stimulus outside the scenario answered without a flag. dev-1, dev-4: process order within one time step. dev-3: wrong time slot of a delay phase for `clkdiv` = 1. P4: counters ran on after a `uvm_error` although the bench stops. | `checker_models/spi_host/AUDIT_01.md`:165-211; `FIDELITY.md`:552-554, 621-623 |
| CSRNG | 1034 | SV and Python; 14 abstractions, 5 bounds | C1: a seed before the command header (state the tag abstraction could not express). C2, C5 and two later deviations: process order within one time step. C3: no timeout modelled. One unflagged out-of-scenario index. | `checker_models/csrng/AUDIT_01.md`:21-25, 185-196, 248-261, 283-294 |

Neither the lines of the PWM, SPI Host and CSRNG ports nor an effort figure is stated in the six
files. The effort figure "days per IP" is the lead's statement in the task of this study.

Fault classes used in the rest of this document:

| Class | Content | Occurrences above |
|---|---|---|
| F-a | Start-up state that depends on base-class behaviour (reset branches that never run; `csr_update` skipping a write) | PWM D1 |
| F-b | Same-time-step races and process order | SPI Host dev-1, dev-4, P5; CSRNG C2/C5 and two deviations |
| F-c | An event on the first trace line | PATTGEN D1 |
| F-d | Real-time `#` delays and timeouts converted to cycles | SPI Host dev-3, P6; CSRNG C3 |
| F-e | State that the abstraction cannot express | CSRNG C1, C4 |
| F-f | Out-of-scenario stimulus answered without a flag | SPI Host F1, F2, P3; CSRNG `arb_idx`; PATTGEN D2 |

No audit recorded a plain transcription error of checker logic. Every recorded fault lies at the
boundary between the checker and what surrounds it: the base classes, the scheduler, the time
base, the sequence, the scenario. Section 6 uses this observation.

### 1.3 Method

1. The constructs of the four checkers were counted in the source text (Section 2;
   `tools/extract/inventory.py`).
2. Five routes were assessed against these counts (Section 3).
3. A brief search for existing tools was made (Section 4). The full novelty search is the work
   of another agent; `AGENTS.md` Section 3.1 rule 7 (no novelty claim) is unaffected by this
   document.
4. A spike on PATTGEN replaced opinion by measurement for routes A, C and D, and by inspection
   for route B (Section 5). Ground truth in every measurement is the replay of the real classes
   (`harness/replay_pattgen/`).

## 2. Construct inventory of the four checkers

Command (verified, 2026-11-24): `python3 tools/extract/inventory.py`; raw output
`results/extraction/inventory.json`. Files per IP (`master`): PWM `pwm_monitor/pwm_monitor.sv`,
`dv/env/pwm_scoreboard.sv`; PATTGEN `pattgen_agent/pattgen_monitor.sv`,
`dv/env/pattgen_scoreboard.sv`; SPI Host `spi_agent/spi_monitor.sv`,
`dv/env/spi_host_scoreboard.sv`; CSRNG `csrng_agent/csrng_monitor.sv`,
`push_pull_agent/push_pull_monitor.sv`, `dv/env/csrng_scoreboard.sv`, all under
`artifacts/opentitan_<ip>/master/`.

Counts are occurrences in the source text after removal of comments. They are not executions and
not elaborated instances (a `fork` inside a loop over two channels counts once). The example is
the first occurrence. Constructs inside base classes (`dv_base_monitor`, `dv_base_scoreboard`,
`cip_base_scoreboard`) and inside expanded macros are not counted here; Section 5.2 gives the
elaborated numbers for PATTGEN.

| Construct | PWM | PATTGEN | SPI Host | CSRNG |
|---|---|---|---|---|
| Source lines, comments removed | 834 | 478 | 1260 | 1034 |
| `forever` loop | 4 (`pwm_monitor.sv:121`) | 6 (`pattgen_monitor.sv:46`) | 11 (`spi_monitor.sv:42`) | 13 (`csrng_monitor.sv:46`) |
| `@(posedge/negedge signal)` | 0 | 8 (`pattgen_monitor.sv:80`) | 6 (`spi_host_scoreboard.sv:95`) | 5 (`csrng_monitor.sv:33`) |
| `@(clocking block)` | 2 (`pwm_monitor.sv:133`) | 0 | 0 | 12 (`csrng_monitor.sv:114`) |
| `@(expr)`, change of a value | 0 | 2 (`pattgen_monitor.sv:115`) | 3 (`spi_monitor.sv:420`) | 0 |
| `#` delay statement | 0 | 1, constant (`pattgen_monitor.sv:164`) | 4, computed, in ps (`spi_host_scoreboard.sv:121`) | 0 |
| `$time` / `time` variable | 0 | 0 | 3 (`spi_host_scoreboard.sv:134`) | 0 |
| `fork` | 1 (`pwm_scoreboard.sv:105`) | 10 (`pattgen_monitor.sv:32`) | 9 (`spi_monitor.sv:68`) | 6 (`csrng_monitor.sv:34`) |
| `join_none` | 1 | 4 (`pattgen_monitor.sv:37`) | 1 (`spi_host_scoreboard.sv:368`) | 4 (`csrng_monitor.sv:42`) |
| `join_any` | 0 | 3 (`pattgen_monitor.sv:83`) | 3 (`spi_monitor.sv:98`) | 2 (`csrng_monitor.sv:85`) |
| `join` | 0 | 3 (`pattgen_monitor.sv:86`) | 5 (`spi_monitor.sv:101`) | 0 |
| `disable fork` | 0 | 3 (`pattgen_monitor.sv:84`) | 3 (`spi_monitor.sv:99`) | 1 (`csrng_scoreboard.sv:156`) |
| `wait fork` | 0 | 1 (`pattgen_scoreboard.sv:70`) | 0 | 0 |
| `DV_SPINWAIT*` (expands to fork, timeout, disable) | 0 | 0 | 2 (`spi_monitor.sv:374`) | 7 (`csrng_monitor.sv:59`) |
| `wait(cond)` | 1 (`pwm_monitor.sv:124`) | 8 (`pattgen_monitor.sv:26`) | 17 (`spi_monitor.sv:49`) | 14 (`csrng_monitor.sv:47`) |
| TLM analysis FIFO declaration | 1 (`pwm_scoreboard.sv:14`) | 1 (`pattgen_scoreboard.sv:11`) | 1 (`spi_host_scoreboard.sv:16`) | 3 (`csrng_monitor.sv:20`) |
| FIFO `get` / `peek` / `try_get` / `used` | 1 (`pwm_scoreboard.sv:343`) | 1 (`pattgen_scoreboard.sv:254`) | 1 (`spi_host_scoreboard.sv:201`) | 3 (`csrng_monitor.sv:63`) |
| Analysis port `write` | 1 (`pwm_monitor.sv:113`) | 1 (`pattgen_monitor.sv:72`) | 11 (`spi_monitor.sv:62`) | 7 (`csrng_monitor.sv:93`) |
| Named event / mailbox / semaphore | 0 | 0 | 2, named event (`spi_host_scoreboard.sv:68`) | 0 |
| Queue declaration `[$]` | 0 | 1 (`pattgen_scoreboard.sv:15`) | 7 (`spi_monitor.sv:21`) | 3 (`csrng_scoreboard.sv:19`) |
| Associative array declaration | 0 | 0 | 0 | 0 |
| Queue / array method call | 0 | 12 (`pattgen_monitor.sv:63`) | 37 (`spi_monitor.sv:111`) | 24 (`csrng_monitor.sv:70`) |
| Virtual interface access (`*vif.`) | 15 (`pwm_monitor.sv:122`) | 16 (`pattgen_monitor.sv:26`) | 48 (`spi_monitor.sv:50`) | 71 (`csrng_monitor.sv:33`) |
| `uvm_config_db` | 4 (`pwm_monitor.sv:57`) | 0 | 0 | 2 (`csrng_scoreboard.sv:74`) |
| RAL mirror read | 12 (`pwm_scoreboard.sv:145`) | 21 (`pattgen_scoreboard.sv:118`) | 57 (`spi_host_scoreboard.sv:610`) | 16 (`csrng_scoreboard.sv:195`) |
| RAL `predict` | 2 (`pwm_scoreboard.sv:147`) | 2 (`pattgen_scoreboard.sv:111`) | 2 (`spi_host_scoreboard.sv:594`) | 5 (`csrng_scoreboard.sv:184`) |
| Backdoor read, `uvm_hdl_read` | 0 | 0 | 5 (`spi_host_scoreboard.sv:404`) | 5 (`csrng_scoreboard.sv:151`) |
| DPI call | 0 | 0 | 0 | 1, AES (`csrng_scoreboard.sv:452`) |
| `` `uvm_error `` | 0 | 1 (`pattgen_scoreboard.sv:259`) | 1 (`spi_host_scoreboard.sv:123`) | 0 |
| `` `uvm_fatal `` | 6 (`pwm_monitor.sv:58`) | 3 (`pattgen_scoreboard.sv:105`) | 14 (`spi_monitor.sv:94`) | 4 (`csrng_scoreboard.sv:75`) |
| `` `DV_CHECK* `` | 1 (`pwm_scoreboard.sv:265`) | 3 (`pattgen_monitor.sv:125`) | 12 (`spi_monitor.sv:177`) | 10 (`csrng_scoreboard.sv:198`) |
| `` `DV_EOT_PRINT* `` (end-of-test queue check) | 1 (`pwm_scoreboard.sv:118`) | 2 (`pattgen_scoreboard.sv:76`) | 3 (`spi_host_scoreboard.sv:824`) | 0 |
| `uvm_object::compare()` | 2 (`pwm_scoreboard.sv:358`) | 1 (`pattgen_scoreboard.sv:258`) | 0 | 0 |
| Dynamic allocation (`type_id::create`, `new`) | 4 (`pwm_monitor.sv:91`) | 5 (`pattgen_monitor.sv:21`) | 19 (`spi_monitor.sv:35`) | 21 (`csrng_monitor.sv:28`) |
| `$cast` / `` `downcast `` | 0 | 0 | 5 (`spi_monitor.sv:254`) | 0 |
| Randomisation inside the checker | 0 | 0 | 0 | 0 |
| Coverage `sample` | 7 | 3 | 16 | 5 |
| `process::` handle, `disable <label>` | 0 | 0 | 0 | 0 (corrected 2026-11-24, Section 9, C8: the earlier count of 1 at `csrng_scoreboard.sv:661` was a message string containing "disable during") |

Bounds of the dynamic containers, as chosen by the hand ports (the checker sources state no
bound):

| IP | Container | Bound in the hand port | Source |
|---|---|---|---|
| PATTGEN | published items not yet compared; expected items | 4; 15 | `checker_models/pattgen/pattgen_checker_model.py`:40-41 |
| PATTGEN | bits per item | (len+1)(reps+1), up to 64 x 1024; compared as a stream, not stored | `checker_models/pattgen/FIDELITY.md` Section 5, A1 |
| PWM | item FIFO | 0 entries held (compare in the step of arrival) | `checker_models/FIDELITY.md`:49-55 (secondhand) |
| SPI Host | queued segments; RX bytes; samples per item | 2; 8; 40 | `checker_models/spi_host/FIDELITY.md`:310-316 (secondhand) |
| CSRNG | commands; generate length; queued seeds | 6; 4; 3 | `checker_models/csrng/FIDELITY.md`:559-566 (secondhand) |

Observations that Section 3 uses:

1. The four checkers use one small set of process constructs: `forever`, event controls, `wait`,
   `fork` with the three join kinds, `disable fork`. No checker uses recursion, a mailbox, a
   semaphore or randomisation.
2. Three constructs occur only in the two larger checkers and have no counterpart in PATTGEN:
   computed real-time delays with `$time` arithmetic (SPI Host), backdoor reads of design state
   (SPI Host, CSRNG) and a DPI reference model (CSRNG).
3. Every checker reads the register model (12 to 57 mirror reads). The register model is
   generated code with a fixed shape.

## 3. The design space, routes A to E

Criteria per route: the guarantee the model carries and how a paper would state it; effort per
new IP; fault classes of Section 1.2 eliminated and left; scalability limit; main technical
risk. "Measured" refers to Section 5.

### 3.1 Route A: source-to-source compilation

**Front ends.**

| Front end | Classes | Status here |
|---|---|---|
| Verilator 5.050 `--json-only` | Yes. The dump is the elaborated tree: parameters specialised, macros expanded, default arguments filled in, widths made explicit (`EXTEND`, `SEL`). | Measured: 17.6 s for the PATTGEN replay build; 82 MB tree, 12 MB metadata; the two checker classes use 66 node types (Section 5.2). The replay engines of all four IPs already compile with Verilator, so this dump exists for all four. The documentation states that the format will change between versions (Section 4, item 12). |
| slang / pyslang | Parses classes; `--ast-json` exists | Not tried. Whether class bodies are elaborated in the dump is undecided (Section 4, item 14). |
| CIRCT Moore | Operations for classes, `fork`, `wait_event`, coroutine calls, queues are documented | Not tried; not installed. Completeness for UVM code unknown (Section 4, item 11). |
| sv2v | No (synthesizable subset) | Not applicable (Section 4, item 13). |
| Yosys `read_verilog`, yosys-slang | No | Not applicable. |

One restriction is inherited from Verilator: it rejects `pattgen_monitor.sv:132` (write to an
`output` argument after a timing control), and the replay engine applies a three-line patch
(`harness/replay_pattgen/README.md` Section 3). A derivation through Verilator's AST is a
derivation from the patched source.

**Lowering, construct by construct.** Target: a transition system with one step per core-clock
cycle. "Micro-step" means one run of one process between two suspensions; one clock cycle
contains several.

| Construct (Section 2) | Lowering | Annotation the user supplies | Not lowerable |
|---|---|---|---|
| Task with timing controls, `forever` | One process; its suspension points become the values of a program counter; the code between two suspension points becomes one transition. PATTGEN: 33 suspension points in the 66 translated functions (measured). | None. | Recursion with timing (absent in all four). |
| `@(posedge/negedge pin)` | Guard `prev != cur` in the direction; `prev` is a state bit per waiting process. | The pin value before the first trace line (fault class F-c becomes a parameter). | None. |
| `@(clocking block)` | One wake-up per cycle at the sampling point; inputs with `#1step` skew read the previous cycle's value. | None if the clocking block is in the AST. | Not exercised by the spike (PATTGEN has none). |
| `@(variable)` on a class member | Change detection between micro-steps. | Whether a change and change-back within one micro-step must be seen (Section 5.2, rule K2). | None observed. |
| `wait(cond)` | Program counter holds until `cond`. | None. | None. |
| `#` constant delay | Sub-cycle phase; needs a time base. | Clock period and the phase at which the environment acts (in the spike: 10 ns, +1 ns). | None. |
| `#` computed delay, `$time` differences (SPI Host) | A time base finer than the clock; delays become counts of ticks. | Tick size; an assumption that all delays are multiples of it. | Delays that are not commensurable with any fixed tick. |
| `fork` / `join` / `join_any` / `join_none` | Static process tree: one slot per textual branch per loop iteration. | A bound for each `fork` executed inside an unbounded loop (PATTGEN: `pattgen_scoreboard.sv:183`, one process per `INTR_STATE` write, alive for one cycle). | A fork whose number of live instances has no bound. |
| `disable fork`, `wait fork` | Reset, respectively test, the program counters of a subtree. | None. | None. |
| TLM FIFO, queue of handles | Bounded array with head and tail; overflow raises a flag. | Depth (Section 2, second table). | Unbounded occupancy. |
| Queue of data (PATTGEN `data_q`, up to 65,536 bits) | Bounded bit vector with a length. | Bound from the scenario (`len`, `reps`). | The streamed comparison of the hand port (A1) is a proof-carrying abstraction; it is not derivable by lowering. |
| `uvm_object::compare()` | Equality of the fields registered by `` `uvm_field_* ``; the field list is read from the macro expansion (measured). | None. | `do_compare` overrides are translated as code. |
| Dynamic allocation | Object pool sized by the queues that hold the handles. | Follows from the queue depths. | Unbounded live objects. |
| Virtual interface read | Free input of the model (a trace column). | Which signals are pins. | None. |
| `uvm_config_db`, factory, build and connect phases | Executed once, concretely, before the model starts (partial evaluation). | The configuration values of the test. | None. |
| RAL mirror read, `predict` | One mirror register per field with the update rule of its access type; the block structure is taken from the regtool-generated package (measured: 22 functions translated). | None. | None. |
| Backdoor read, `uvm_hdl_read` | Additional free input, tied to the design signal in `conf_rtl` or to a trace column. | The binding of each path to a signal. | Derivation from the checker source alone. |
| DPI call (CSRNG AES) | Uninterpreted function or a tag abstraction. | The abstraction and its soundness argument. | Yes: the function body. |
| `` `uvm_error ``, `` `DV_CHECK ``, `` `uvm_fatal `` | `chk_err` output; a fatal is an absorbing state. | Whether the bench stops at the first error (SPI Host P4). | None. |
| Inputs written by the sequence (`cfg.channel_done`, `cfg.length`), TL-UL access times | Free inputs with scenario assumptions. This is the environment binding. | Yes, per IP (Section 5.2.4: 318 hand-written lines specific to PATTGEN, beside 523 hand-written lines of scheduler model and library stubs) (corrected 2026-11-24, Section 9, C2). | Derivation from the checker classes; the sequence is other source. |

**Guarantee.** The statements of the checker classes are the image of the unmodified source
under a translator. The model additionally consists of a hand-written scheduler model, hand-written
library stubs and a hand-written environment binding (line counts: Section 5.2.4). The trusted
base does not shrink to "the binding and the annotations": it is the kernel, the stubs, the
binding and the replay testbench that the binding transcribes (corrected 2026-11-24, Section 9, C3; the earlier text
said that the per-IP trusted base shrinks to the binding and the annotations). Statement for a
paper: Section 9.3. This is a tested translation, not a verified one.

**Effort per new IP.** Not established. The earlier figure "one day or less" had no supporting
evidence and is withdrawn (corrected 2026-11-24, Section 9, C4); measured costs: Section 6.3.

**Fault classes.**

| Class | Effect of route A |
|---|---|
| F-a | Relocated, not removed (corrected 2026-11-24, Section 9, C3; earlier: "Eliminated for base classes inside the translation boundary"). The code of the base classes inside the boundary is translated and executed (`dv_base_scoreboard::monitor_reset`, `pattgen_scoreboard::reset`), but its inputs (clock, reset, pin values at time 0, `en_monitor`, the monitor's `cfg` handle) are set by the hand-written binding. |
| F-b | Not eliminated; it lies in the hand-written kernel and binding. The comparison of two wake-up orders permutes wake-ups, not slice boundaries, and did not detect the binding fault of Section 9.1 (corrected 2026-11-24, Section 9, C1, C3). Two faults of this class occurred in the binding (Section 5.2.6, row 3; Section 9.1). |
| F-c | Relocated: the pin values before line 0 are a hand-written line of the binding (corrected 2026-11-24, Section 9, C3). |
| F-d | Delays are kept as delays against the stated time base (measured: the `#1` period check of `mon_pcl`, which the hand port does not model, agreed on all runs). The time base and the order of coinciding `#1` resumptions are hand-written in the binding (corrected 2026-11-24, Section 9, C3). |
| F-e | Left. DPI bodies and unbounded data need an abstraction that a person designs. |
| F-f | Not reduced in the executable model: it carried no scenario flag when the audit examined it (corrected 2026-11-24, Section 9, C5; earlier: "Reduced"). A flag was added (Section 9.1, item 5); the lowered model raises a flag at every bound (Section 8). |

**Scalability limit.** The UVM library boundary: PATTGEN needs stubs for 57 distinct library
call targets (measured). SPI Host and CSRNG add clocking blocks, named events, `DV_SPINWAIT`
time-outs and backdoor paths.

**Main technical risk.** The step from the executable model to a single-clock synthesizable
transition system: the micro-steps of one cycle must be unrolled combinationally with a bound,
and program counters plus bounded queues may make bounded model checking slow. Not measured;
it is the go/no-go test of Section 6.3.

### 3.2 Route B: compile and abstract (model-check the Verilated C++)

**Measured on the replay build** (`build/extract_cov/master/`, the coverage-instrumented copy):
3,045 generated `.cpp` files, 434,515 lines of C++ including headers; 671 `co_await`
expressions in 106 files; the monitor and scoreboard classes account for 3,336 lines. The
binary executes the real UVM library (phasing, factory, report server with string formatting,
associative arrays keyed by strings) before the first checker statement runs.

| Criterion | Assessment |
|---|---|
| Guarantee | The strongest available: the object analysed is the code that runs. |
| Feasibility | Not established. No bounded model checker or symbolic executor is installed, and none can be installed without a global install (`which cbmc esbmc klee`: not found). Nothing was run. Structural obstacles, by inspection: C++20 coroutines throughout the process code; a dynamic scheduler in the Verilated runtime (`verilated_timing.h`, 502 lines); heap allocation of every UVM object; string-keyed containers. Support of C++20 coroutines in CBMC or ESBMC: unknown (Section 4, item 10). |
| Co-simulation oracle inside an SMT loop | The replay is a function from a concrete trace to a verdict. It cannot constrain a solver; it can only test a candidate. That is the present flow (SBY proposes, replay decides). |
| Effort per new IP | None for porting, if the route worked. |
| Fault classes | All eliminated except F-b (the analysed scheduler is Verilator's) and the stubs of the replay bench. |
| Main risk | A dead end after substantial effort. |

Status: assessed by inspection only. This document does not claim that route B is impossible;
it records that no evidence of feasibility exists here.

### 3.3 Route C: learning the model as a black box

Measured in Section 5.3 on the smallest possible scenario (2-bit pattern, one configuration,
9-letter alphabet).

| Criterion | Assessment |
|---|---|
| Guarantee | Only that of the equivalence test. Measured: two models learned from the hand port with about 7 x 10^5 queries each are inequivalent, both pass 200,000 random conformance words without a disagreement, and both are wrong on a 16-letter word. |
| What the user supplies | The input alphabet; a bound that makes the language regular (measured: without "at most one enable write" the expectation queue is unbounded); one automaton per configuration value. Data (pattern bits, lengths) needs register automata; the available theories are equalities on scalars (Section 4, item 18). |
| Effort per new IP | Alphabet and oracle wrapper: about a day. Machine time: hours per scenario at replay speed, and it grows with the alphabet times the square of the state count. |
| Fault classes | None is introduced by a reader, but none is excluded either: a missed state is an unflagged error of the same kind as F-f. |
| Scalability limit | No correct model was obtained with random-walk equivalence testing at up to 7.8 x 10^5 queries on the smallest scenario (Section 5.3). An equivalence test with a completeness bound (W-method) was not tried (corrected 2026-11-24, Section 9, C7; earlier: "Reached at the first scenario"). |
| Main risk | A wrong model that passes every test applied to it. |

### 3.4 Route D: written port with mechanical validation (today's process)

| Criterion | Assessment |
|---|---|
| Guarantee | Agreement with the real classes on the traces run. Statement for a paper: the counts of the differential test, plus the coverage of the original source by those traces. |
| What makes it reliable | 1. The differential test against the real classes (exists: `xcheck/replay_diff.py`). 2. Coverage of the *original* statements by the validation traces, so that "never exercised" is a list and not a suspicion (measured, Section 5.4). 3. Mutation of the port to measure the differential's power (not done). 4. One flag per scenario assumption, checked by `flag_check`-style runs (exists for SPI Host). |
| Effort per new IP | Days (the lead's figure). Not reduced by the instruments above; they reduce the audit effort. |
| Fault classes | All six occur (Section 1.2). The instruments detect them late: PATTGEN D1 passed the author's 10,000-trace cross-check and was found by the audit. |
| Scalability limit | Reading effort grows with the checker and with its base classes. |
| Main risk | A misreading shared by the port and by its validation traces. |

### 3.5 Route E: hybrids

| Hybrid | Content | Assessment |
|---|---|---|
| E1 | Route A for the checker classes and base classes; hand-written environment binding; route D's differential test and coverage as the acceptance test of the derived model. | The spike is this hybrid (Section 5.2). Recommended (Section 6). |
| E2 | Derived executable model as a fast reference for a written synthesizable port. | Available now: the derived model reproduces the replay at about 45 runs per second in one process and needs no simulator binary. It removes the shared-misreading risk of route D without solving the lowering. |
| E3 | Mechanical datapath (compare logic, expected-item construction), learned scheduling. | Not recommended: Section 5.3 shows that the control behaviour is what learning fails to converge on. |
| E4 | Derived model as the hypothesis, learning or conformance testing only to detect where a bounded lowering departs from it. | Reasonable as a test instrument for stage 1 of Section 6.3; gives no guarantee of its own. |

## 4. Related tools and literature

Read by a delegated agent on 2026-11-24 (9 searches, 16 page fetches). Every statement below is
*secondhand* in the sense of `AGENTS.md` Section 3.1: it is a paraphrase of what that agent
reported having read in the primary source, with the reading depth stated; no text is quoted.
None of these entries is in `docs/LANDSCAPE.md`; entering them with a verification status is an
open item for the lead. Items seen only as search-result snippets are listed separately and
carry no statement of content.

| # | Source | Read | Relevance to feasibility |
|---|---|---|---|
| 1 | van der Schoot, Saha, Garg, Suresh (Mentor Graphics), "Off To The Races With Your Accelerated SystemVerilog Testbench", DVCon; https://dvcon-proceedings.org/wp-content/uploads/off-to-the-races-with-your-accelerated-systemverilog-testbench-a-methodology-for-hardware-assisted-acceleration-of-systemverilog-testbenches.pdf | Pages 1 to 3 | Testbench acceleration splits the bench by hand into a synthesizable pin-level layer (BFMs) and an untimed class layer that stays in software; scoreboards are not synthesized. Industrial practice for "synthesizable UVM" is a manual rewrite of the pin layer, not a compilation of checker classes. |
| 3 | Lööw, "The Simulation Semantics of Synthesisable Verilog", OOPSLA 2025; https://arxiv.org/abs/2502.19348 | Abstract page | The simulation semantics of the standard resists formalisation even for the synthesizable subset. A scheduler model for route A is an engineering model validated by testing, not an instance of an accepted formal semantics. |
| 4 | Schuiki, Kurth, Grosser, Benini, "LLHD: A Multi-level Intermediate Representation for Hardware Description Languages", arXiv 2020; https://arxiv.org/abs/2004.03494 | Abstract page | An IR with a behavioural level (processes, time) and lowering passes to a structural level: the same shape as the lowering of route A, for a subset without classes. |
| 6 | Ikram (Marvell), Eslinger (Siemens), "Demystifying Formal Testbenches: Tips, Tricks, and Recommendations", DVCon; https://dvcon-proceedings.org/wp-content/uploads/1097-Demystifying-Formal-Testbenches-Tips-Tricks-and-Recommendations.pdf | Pages 1 and 2 of 11 | The formal testbench is written from the test plan beside the simulation testbench; the pages read describe no reuse of simulation checker code. |
| 8 | Yang, Che, Zheng, Hu, Zhang, "Forbench: Symbolic Simulation Helps Make Your Testbench More Formal", arXiv:2608.01045; https://arxiv.org/abs/2608.01045 | Abstract page | Word-level symbolic simulation of RTL with constraints and checks written through a Python interface. The abstract mentions neither UVM nor the extraction of a model from an existing checker. Full text unread; relevant to the novelty search. |
| 11 | CIRCT, Moore dialect documentation; https://circt.llvm.org/docs/Dialects/Moore | First 100,000 of about 257,000 characters | Documents operations for class declarations, methods, properties, `new`, virtual tables, `fork`, `wait_fork`, `wait_delay`, `wait_event`, coroutine calls and a queue type. It is the closest existing IR to what route A needs. Whether real UVM code imports was not checked. |
| 12 | Verilator documentation, `--json-only`; https://verilator.org/guide/latest/exe_verilator.html | First 100,000 characters | The option emits the elaborated tree for downstream tools; the documentation warns that the format will change. |
| 13 | sv2v README; https://github.com/zachjs/sv2v | Whole README | Targets synthesizable SystemVerilog; classes appear only as an exception for some parameterized uses. Not usable for class-based testbenches. |
| 14 | slang command-line reference; https://sv-lang.com/command-line-ref.html | Whole page | `--ast-json` dumps the compiled tree with scope filters. The page does not say whether class bodies are elaborated. |
| 15 | yosys-slang README; https://github.com/povik/yosys-slang | Whole README | A synthesizable subset; no mention of classes. |
| 17 | AALpy README; https://github.com/DES-Lab/AALpy | Whole README | Learns DFA, Mealy and Moore machines and further model classes with L*, KV, L#; the equivalence oracles are test-based. No hardware or testbench application is mentioned. Used in Section 5.3 (version 2.0.0). |
| 18 | RALib README; https://github.com/LearnLib/ralib | Whole README | Register-automata learning; the theory shown is equality on integers. Scoreboards that compare computed data are outside it. |

Seen in search-result snippets only (no statement of content is made): Meredith, Katelman,
Meseguer, Rosu, "A Formal Executable Semantics of Verilog"; Zambaldi, Ecker, Kruse, Mueller,
"The Formal Simulation Semantics of SystemVerilog" (FDL 2004); K-CIRCT (arXiv:2404.18756); a
DATE 2023 paper from Bremen that runs KLEE on a Verilator-generated processor model; Coppelia;
HW-CBMC; DVCon papers on SCE-MI acceleration and on scoreboard architecture; Vaandrager, "Model
Learning" (CACM).

Not found: support status of C++20 coroutines in CBMC or ESBMC (one query); any application of
active automata learning to RTL or to testbench components (two queries); any tool that derives
a formal model of a UVM monitor or scoreboard from its source (all six topics). The last
statement is the result of a brief search and is not a novelty claim.

Failed fetches: the Bremen DATE 2023 PDF (host not resolved), the Meredith et al. report (HTTP
403), the ESBMC C++ support page (empty), the Springer page of the AALpy article (login).

## 5. Spike results

All runs: 2026-11-24, reference workstation under load from other jobs (load average 12 to 30),
at most two heavy processes. Scratch: `build/extract_ast/`, `build/extract_cov/`,
`build/extract_venv/` (not versioned; the syntax-tree dumps, the generated C++ and the per-run
coverage files were removed at the end of the session and are recreated by the commands below). Code: `tools/extract/`. Stored outputs:
`results/extraction/`.

### 5.1 Parts chosen and reasons

| Part | Done | Reason |
|---|---|---|
| (i) AST route | Yes, to an executable derived model validated against the real classes | It decides routes A and E, on which the recommendation rests. |
| (iii) Coverage route | Yes | Cheap once the replay build exists; it turns the fidelity argument of route D into a list of original statements. |
| (ii) Learning route | Yes, bounded | Its cost and its guarantee were opinions; one small scenario settles both. |
| By-product | Explicit states of the derived model by fingerprinting (Section 5.6) | It gives an exhaustive bounded comparison, which neither random traces nor learning provide. |
| (iv) Direct route | Inspection of the generated C++ only | No tool is installed and none may be installed globally; the measurement that was possible is the size and structure of the input such a tool would receive (Section 3.2). |

### 5.2 AST route: a mechanically derived executable model

#### 5.2.1 Pipeline

| Step | Command | Output |
|---|---|---|
| 1. Dump the elaborated tree of the replay build | `.venv/bin/python tools/extract/dump_ast.py master` | `build/extract_ast/master.tree.json` (82 MB), `master.tree.meta.json` (12 MB); 17.6 s |
| 2. Translate | `.venv/bin/python tools/extract/sv2py.py master` | `build/extract_ast/gen_master.py` (2,147 lines, generated); statistics in `results/extraction/translate_master.json` |
| 3. Run a trace | `.venv/bin/python tools/extract/derived_pattgen.py <trace> --version master` | JSON with the keys the differential test compares |
| 4. Differential test and coverage | `.venv/bin/python tools/extract/diff_derived.py [--seed S] [--n-cfg N] [--cov] [--tag T]` | `results/extraction/diff_master_<tag>.json` |

The source list, include path, defines and the monitor patch of step 1 are those of
`harness/replay_pattgen/replay.py` (`version_sources`, `patched_monitor`, imported); the tree
is therefore the tree of the classes that the replay binary executes.

#### 5.2.2 What the translator does

1. Entry points are named (`ROOTS` in `sv2py.py`: 16 methods, among them `run_phase`,
   `build_phase`, `check_phase`, `process_tl_access` and the register block's `build`). Every
   function reachable from them is translated unless its owner matches the boundary pattern
   (`BOUNDARY`: the UVM library, `dv_base_reg`, the `cfg` base classes, `dv_utils_pkg`).
2. A task becomes a Python generator. An event control, a `wait`, a `#` delay, a `fork` and a
   `wait fork` become `yield`s of a command object to the kernel. A fork branch becomes a nested
   generator that closes over the task's frame; variables declared in a fork scope get a frame
   per execution of the fork. `output` and `ref` arguments are passed as accessor pairs.
3. Widths are taken from the tree: Verilator has already made every truncation and extension
   explicit, so the translator masks arithmetic to the width of the node's type and does nothing
   else.
4. A call across the boundary is emitted as a call to a hand-written stub with the formal
   argument names of the original as keywords.
5. `<type>::type_id::create` becomes the construction of the declared class of the assignment
   target (factory overrides are not modelled; none is used).
6. The field list of `uvm_object::compare()` is read from the expansion of the
   `` `uvm_field_* `` macros (the member variables referenced by `__m_uvm_execute_field_op`).

#### 5.2.3 Kernel rules (`tools/extract/rt.py`, Part 2)

| Rule | Content |
|---|---|
| K1 | A process runs until it suspends. No preemption. |
| K2 | After every such run all suspended processes are examined in a fixed order (`fifo`: creation order; `lifo`: reverse). An event control fires if its expression changed in the required direction since the last examination; `wait(c)` fires if `c` holds. A value that changes and changes back within one run is not seen. IEEE 1800 would deliver that event; no construct exercised in the spike depends on it. |
| K3 | `join_none`: the children start when the parent suspends or ends. `join`, `join_any`: the parent suspends and the children run in textual order. |
| K4 | `disable fork` kills every descendant of the calling process. |
| K5 | `#` delays use a time wheel in picoseconds; the environment binding advances time. |

The order of K2 is one admissible order of the standard. It is not claimed to be the order of
Verilator or of any other simulator. Running a trace under both orders detects a dependence of
the result on that order.

#### 5.2.4 What was derived mechanically and what was written by hand

Mechanically derived (verified: `results/extraction/translate_master.json`; 0 functions
untranslated):

| Source | Functions | Statements | Suspension points |
|---|---|---|---|
| Checker classes: `pattgen_monitor`, `pattgen_scoreboard`, `pattgen_item`, `pattgen_agent_cfg`, `pattgen_channel_cfg` | 24 | 445 | 29 |
| `dv_base_scoreboard` (`run_phase`, `monitor_reset`, `reset`, `build_phase`), `dv_base_monitor` | 8 | 40 | 3 |
| `cip_base_scoreboard` (the stub of the replay engine: `tl_write`, `tl_read`, `process_tl_a_item`, `process_tl_d_item`, `do_read_check`), `tl_seq_item` | 9 | 52 | 0 |
| Register block: `pattgen_reg_block::build` and the ten register classes (regtool output) | 22 | 149 | 0 |
| `clk_rst_if::wait_clks`, `dv_base_reg_pkg::get_field_val`, coverage sampler stub | 3 | 10 | 1 |
| Member declarations and initialisers | - | 88 | - |
| **Total** | **66** | **784** | **33** |

Further mechanical facts: 11 `fork` statements, 24 loops, 42 factory `create` calls, 58 distinct
node types in the translated code; state inventory of the checker (member variables with their
widths, task locals that live across a suspension) in the `state` list of the same file. The
state that has no bound in the source is exactly three containers: `exp_item_q[2]`
(`pattgen_scoreboard.sv:15`), the two TLM FIFOs (`:11`) and `pattgen_item::data_q`
(`pattgen_item.sv:6`).

Written by hand, once for all IPs:

| File | Lines | Content |
|---|---|---|
| `tools/extract/sv2py.py`, `astlib.py` | 822 + 85 | The translator. |
| `tools/extract/rt.py`, Part 1 and Part 2 | 108 + 228 | Value helpers; the kernel (rules K1 to K5). |
| `tools/extract/rt.py`, Part 3 | 295 | Stubs of the UVM library behind the boundary: 57 distinct call targets (25 register model, 11 component and object, 9 reporting, 6 TLM, 6 other). Among them: report functions, analysis port, TLM FIFO, `uvm_reg` mirror with `predict` by access type, `uvm_object::compare` over the derived field list. |

Written by hand for PATTGEN:

| Item | Size | Content |
|---|---|---|
| `tools/extract/derived_pattgen.py` | 232 lines when the audit counted; with the 77 lines it imports from `harness/replay_pattgen/replay.py` (`CODE`, `ORDER`, `WRAP_LINES`, `plan`) and the 9 entry-point lines of `sv2py.py`: **318 hand-written lines specific to PATTGEN** (corrected 2026-11-24, Section 9, C2) | The environment binding: object construction and connection (what `replay_env` and `replay_test` do), clock, reset, the two pin flops, the fourteen sequence-side actions of `replay_tb.sv`. The action schedule is `replay.plan` of the replay engine, imported. |
| `ROOTS`, `BOUNDARY` | 16 entries; one pattern | Entry points and translation boundary. |
| Annotations | 4 | Pin values before line 0 (0); clock period and action phase (10 ns, +1 ns); order of two `#1` resumptions that fall on the same time (Section 5.2.6); `get_predicted_mask` = 0. |

Not evaluated by the translator and reported by it: 2 statements that set up Verilator's
constraint solver for `rand` members; 12 member initialisers of library base classes that call
functions (`uvm_reg`, `uvm_transaction`); 701 data members of library base classes receive their
type's default value only.

No statement of the monitor, the scoreboard or their base classes was written or edited by hand.

#### 5.2.5 Agreement with the real classes

Commands (verified, 2026-11-24):

```
.venv/bin/python tools/extract/diff_derived.py --cov --tag fidelity_set
.venv/bin/python tools/extract/diff_derived.py --seed 4711001 --n-cfg 200 --cov --tag fresh_4711001
```

The first command repeats the job loop of `checker_models/pattgen/xcheck/replay_diff.py` with
its seed and reproduces the 570 runs of `checker_models/pattgen/FIDELITY.md` Section 10.2 (136
RTL traces, each unchanged and with three perturbations, 70 % with a non-default plan, plus the
26 `chk_prediv` runs). The second uses another seed: the 26 fixed configurations and 200 new
random ones, with new perturbations and plans (fresh traces). A third run repeats the first for
earlgrey: `.venv/bin/python tools/extract/dump_ast.py eg`, `tools/extract/sv2py.py eg`,
`tools/extract/diff_derived.py --version eg --tag fidelity_set`.
Compared with the replay, per run: verdict, number of monitor items, `n_compared`, `n_ignored`,
line stamp of the first checker report, and every item (line, length, bits).

| Trace set | Runs | Replay ACCEPT / REJECT | Derived model, verdict agrees | Derived model, all quantities agree (`fifo`) | Same, `lifo` | Hand port, all quantities agree |
|---|---|---|---|---|---|---|
| `FIDELITY.md` 10.2 set (seed 20261123) | 570 | 358 / 212 | 570 | 570 | 570 | 547 |
| Fresh set (seed 4711001) | 930 | 608 / 322 | 930 | 930 | 930 | 907 |
| Earlgrey, `FIDELITY.md` 10.2 set (seed 20261123) | 570 | 363 / 207 | 570 | 570 | 570 | 547 |

1. The derived model agrees with the real classes in every compared quantity on all 1,500
   master runs and on all 570 earlgrey runs. Raw results:
   `results/extraction/diff_master_fidelity_set.json`, `diff_master_fresh_4711001.json`,
   `diff_eg_fidelity_set.json`. After the earlgrey additions of Section 5.2.6 the master run
   was repeated: 570 of 570.
2. The 23 runs per set on which the hand port differs are the rejections of the class
   `pcl_stretch+chk_prediv`: the period check of `mon_pcl` (`pattgen_monitor.sv:150-168`, a
   `forever` with `@(posedge clk)` beside a `forever` with a `#1` delay) is outside the hand port
   by decision (`FIDELITY.md` Section 3.1). The derived model contains it because it contains
   every statement; it agrees on all 52 master and 26 earlgrey `chk_prediv` runs.
3. No run depends on the kernel's wake-up order (`fifo` against `lifo`: 0 of 2,070 differ).
4. Speed: 44 to 46 runs per second in one Python process (13.0 s for 570 runs, 20.0 s for 930),
   against 13 to 15 runs per second for the replay with two workers (37.2 s, 72.7 s).
   **Corrected 2026-11-24 (Section 9.1, C1):** items 1 and 3 hold for this stimulus only. On the
   examiner's 900 fresh runs the model as delivered agreed on 875; the cause was the binding.
5. Scope of the statement: it is a statement about the monitor and scoreboard classes under the
   replay bench (`harness/replay_pattgen/README.md` Section 2), with the action lines as inputs.
   It inherits every limit of that bench: one channel, one pattern per trace, no reset after
   line 0, no error injection, Verilator's resolution of the monitor's `pda` sampling race.

#### 5.2.6 Faults met while the spike was built

| # | Fault | How it showed | Class |
|---|---|---|---|
| 1 | Nine translator and stub gaps: node types `EQWILD`, `CASTDYNAMIC`, `CEXPR`; `super.new`; factory `create` passing three arguments to a one-argument constructor; data members of library base classes without a value; associative-array traversal; queue `clear`; a keyword clash in the stub dispatcher | Each as an exception at translation or at the first run. None produced a wrong verdict. | Tool defect, loud. Not every gap is loud: the `Tolerant` stubs ignore any undefined method silently (18 distinct calls in one PATTGEN run; audit Section 2.3, item 9) (corrected 2026-11-24, Section 9, C6) |
| 2 | The monitor's `cfg` handle was not set | Exception at the first run. In the real bench `dv_base_agent::build_phase` sets it; the binding does it by hand. | Binding |
| 3 | First-report line stamp one line early in the 23 `chk_prediv` rejections of the first smoke run (146 runs, 123 in full agreement, all verdicts equal) | Differential test. `mon_pcl` resumes from `#1` at the same time at which the testbench resumes from its own `#1`; the replay runs the testbench first. The binding now performs the actions of a line before it releases checker delays of that time. | F-b, in the binding |
| 4 | Order of generated classes differed between runs (iteration over a set) | Byte comparison of two translator outputs. Corrected; the output is now deterministic. | Tool defect |
| 5 | Earlgrey did not pass without edits: the first run translated 48 functions, left 11 untranslated and failed on all 570 runs with an exception | Two forms absent from the master tree (`TOSTRINGN`; Verilator's `__Vrandmode` set-up of `rand` members) and three library items the earlgrey scoreboard uses and the master one does not (`dv_base_reg_block::csr_addrs`, `inside` on a queue, `uvm_tlm_fifo::is_empty`). After these five additions: 64 functions, 849 statements, 0 untranslated, 570 of 570. | Tool and stub gaps, loud |

Observation: the one silent disagreement was of class F-b and lay in the hand-written binding.
No disagreement was traced to a translated statement. A second silent fault of class F-b in the binding was found by the audit (Section 9.1). A second version of the same checker
needed five additions to the shared tool; a new IP will need more (Section 3.1, scalability).

#### 5.2.7 Not done, and limits

1. **The derived model is an executable model, not a transition system.** No synthesizable
   SystemVerilog was generated, Yosys and SymbiYosys were not run on anything derived, and the
   formal flow of the project cannot use the spike's output as it stands. Section 6.3 makes this
   the first stage and its go/no-go test.
2. Earlgrey passes only after the additions of Section 5.2.6, row 5; test T4 of Section 6.3
   (no edit for a second version) therefore fails as of this date.
3. The translated code of `error_injected`, of a reset after line 0 and of channel 1 was never
   executed, because the replay engine has no action for them (Section 5.4 lists the original
   statements concerned). On these paths the derived model has the same evidence as the hand
   port: none.
4. Rule K2 misses an event whose value returns within one process run. 2-state values only.
5. The tree is that of the patched monitor (`harness/replay_pattgen/README.md` Section 3).
6. The stubs of Part 3 of `rt.py` are a second, small hand port: of the UVM library instead of
   the checker. Their faults would be shared by every IP; they are exercised by every IP's
   differential test.

### 5.3 Learning route: an automaton learned through the replay

#### 5.3.1 Set-up

| Item | Value |
|---|---|
| Learner | AALpy 2.0.0, L* and KV, Moore machines; installed with pip into the private environment `build/extract_venv/` |
| Script | `build/extract_venv/bin/python tools/extract/learn_pattgen.py --oracle replay\|hand\|derived --alg lstar\|kv ...` |
| Scenario | master, channel 0, PREDIV = 0, REPS = 0, LEN = 1 (a 2-bit pattern), DATA = 1, POLARITY = 0, inactive levels 0, all configuration actions before line 0 |
| Alphabet (9 letters, one letter = one trace line) | `00`, `01`, `10`, `11`: the pins (`pcl`, `pda`) take these values; `EN`: `CTRL` write with enable 1; `DONE`: `INTR_STATE` read returning done and `channel_done = 2'b01`; `DIS`: `CTRL` write with enable 0; `CD0`: `channel_done = 2'b00`; `RD0`: `INTR_STATE` read returning 0. The pins are held on the five event letters. |
| Output of a word | `A` or `R`: the verdict if the test ends after the last line |
| Bound | A word with a second `EN` has output `X`. Without it every `EN ... DONE` adds an expected item, the expectation queue is unbounded and the language is not regular. The learner cannot discover this; the user supplies it. |
| Membership oracle | one replay of the real classes per word (`harness/replay_pattgen/replay.py`, `prepare` and `simulate`); for sizing, the hand port (`pattgen_checker_model.py`) |
| Equivalence oracle | per round: for every hypothesis state its access word followed by *k* random continuations of at most *w* letters, plus *n* random scenario words of at most *l* letters |

Measured cost of one membership query: replay 99 ms (8,265 runs in 818 s, one worker, machine
under load); hand port about 0.13 ms; derived model about 7 ms.

#### 5.3.2 Sizing with the hand port as oracle

| Run | Algorithm | Equivalence test per round (*k*, *w*, *n*, *l*) | Oracle runs | of which equivalence test | Rounds | States | Learner terminated |
|---|---|---|---|---|---|---|---|
| `learned_hand_default_kv` | KV | 6, 8, 300, 24 | 22,374 | 17,988 | 44 | 75 | yes |
| `learned_hand_default_lstar` | L* | 6, 8, 300, 24 | 35,962 | 12,420 | 25 | 113 | yes |
| `learned_hand_presize_lstar` | L* | 20, 8, 2,000, 24 | 113,571 | 81,737 | 33 | 125 | yes |
| `learned_hand_ref_s2` (seed 2) | L* | 100, 12, 20,000, 40 | 688,113 | 652,529 | 32 | 136 | yes |
| `learned_hand_ref_s1` (seed 1) | L* | 100, 12, 20,000, 40 | 778,683 | 741,711 | 36 | 137 | yes |

Files: `results/extraction/<run>.json`. Commands: `--oracle hand --alg <alg> --per-state k
--walk w --n-random n --max-len l --seed s`.

1. Every run terminated regularly: its equivalence test found no further counterexample.
2. The size of the model follows the equivalence budget: 75, 113, 125, 136, 137 states.
3. **All five models are wrong.** Shortest words found on which a model differs from the hand
   port, from the derived model and from the real classes (all three give REJECT, the model
   gives ACCEPT; replay verified for each word):

   | Model | Word | Length |
   |---|---|---|
   | 75 and 113 states | `EN DONE CD0 11 00 10` | 6 |
   | 125 states | `10 00 10 00 EN DIS DONE 10 00 10 DONE` | 11 |
   | 136 and 137 states | `11 00 10 00 DONE 10 00 10 00 DONE 10 00 10 RD0 EN DONE` | 16 |

   The first word is an enable, a done read and a `channel_done = 0` before any pin activity:
   the expected item is generated, the monitor collects two bits and never publishes, and the
   end-of-test check reports the uncompared expectation. A model that accepts it accepts a
   pattern that was never compared. The third word ends in the report of
   `pattgen_scoreboard.sv:77`.
4. Random conformance testing does not detect the errors of the two largest models:
   `compare_models.py test` with 200,000 fresh random words against the hand port gives
   200,000 of 200,000 for each; the 137-state model agrees with the real classes on 2,000 of
   2,000 fresh words (`conf_learned_hand_ref_s1_vs_replay_s12.json`). The 16-letter word was
   found by the exhaustive bounded comparison of Section 5.6, not by testing.
5. The two largest models are not equivalent to each other (`compare_models.py diff`: they
   differ on another 16-letter word); the result depends on the seed.

#### 5.3.3 Learning from the real classes

Command: `build/extract_venv/bin/python tools/extract/learn_pattgen.py --oracle replay --alg kv
--jobs 1 --budget 8000 --tag kv_budget8000`.

| Quantity | Value |
|---|---|
| Oracle runs (replays of the real classes) | 8,265, of which 5,910 in equivalence tests |
| Time | 818 s |
| Equivalence rounds | 22; the learner had not terminated when the budget was reached |
| States of the last hypothesis | 46 |
| Agreement with the real classes on 1,500 fresh words (1,232 replays; `compare_models.py test ... --seed 11`) | 1,481 (98.7 %); the 19 disagreements go in both directions |
| Shortest known wrong word | `EN DONE CD0 11 00 10`: model ACCEPT, real classes REJECT |

Projection from Section 5.3.2 at the measured 99 ms per replay: KV to its own termination needs
about 37 minutes and yields a 75-state model that is wrong on a 6-letter word; the largest
budget tried needs about 21 hours and yields a model that is wrong on a 16-letter word.

#### 5.3.4 Reading

1. This is the smallest scenario the checker has: one configuration, a 2-bit pattern, one
   enable. Each extension multiplies the cost: one automaton per value of LEN and DATA, a letter
   for the agent-cfg update, a second pattern, the second channel.
2. The statement a paper could make about a learned model is "agrees with the real classes on
   *n* random words". Item 4 of Section 5.3.2 shows that this statement holds for models that
   are wrong.
3. Route C is not a source of checker models for formal use. Automata learning has one use
   left in this project: as a test generator against a model obtained otherwise (hybrid E4).

### 5.4 Coverage route: which original statements the differential test executes

#### 5.4.1 Method

| Step | Command | Result |
|---|---|---|
| Private instrumented copy of the replay build | `.venv/bin/python tools/extract/build_cov.py master` | `build/extract_cov/master/replay_tb`; `verilator --coverage-line`, coverage switched off for `third_party/` and for the stubs of the replay engine; 484 s for the first build, about 14 minutes for the second under higher load |
| One coverage file per run | option `--cov` of `diff_derived.py` (Section 5.2.5) | `build/extract_cov/master/dat_<tag>/` |
| Merge and annotate | `.venv/bin/python tools/extract/cov_report.py fidelity_set` and `... fresh_4711001` | `results/extraction/coverage_master_<tag>.json` |

Two properties of the instrument were found and are binding for the reading of its numbers:

1. A `coverage_off` rule for an including file silences the included file. The first build
   switched coverage off for `harness/replay_pattgen/` as a whole and produced no point in
   `pattgen_scoreboard.sv`, which is included from the replica package
   `harness/replay_pattgen/master/pattgen_env_pkg.sv`. The second build keeps that file on.
2. Verilator increments the counter of a block after the block's last statement (generated C++
   of `pattgen_monitor::reset_thread`: the increment follows the last assignment of the loop
   body). A count of 0 means "never ran to its end". A block that suspended in a timing control
   and never resumed has count 0 although its first statements executed, and a block that
   contains a `forever` never counts. Line coverage of process code therefore under-reports,
   and each zero needs the reading given in the table below.

#### 5.4.2 Numbers

| File | Points | Completed, 570-run set | Completed, 930-run fresh set |
|---|---|---|---|
| `pattgen_monitor.sv` | 127 (97 statement, 25 report or check macro, 5 UVM utility macro) | 91 | 91 |
| `pattgen_scoreboard.sv` | 215 (162 statement, 49 report or check macro, 4 UVM utility macro) | 135 | 135 |
| `pattgen_channel_cfg.sv` | 35 (26 statement) | 27 (26 of 26 statements) | 27 |
| `pattgen_item.sv`, `pattgen_agent_cfg.sv` | 79; 136 (all but one from `` `uvm_field_* `` and `` `uvm_object_utils ``) | 29; 2 | 29; 2 |

The fresh set, with 63 % more runs and other configurations, completes exactly the same points.
The set of statements reached is a property of the scenario classes of `replay_diff.py`, not of
the number of traces.

#### 5.4.3 Original statements that no run executed

Line numbers: `pattgen_scoreboard.sv` as in the artifact; `pattgen_monitor.sv` as in the
artifact (the tool reports lines of the patched copy; converted here). "Reading" resolves
property 2 above.

| Original lines | Statement | Reading | Consequence for a port validated by this differential |
|---|---|---|---|
| `M`:70, else arm | item not published because `reset_asserted` or `cfg.error_injected` | Never taken | The drop path of the monitor is unvalidated. |
| `M`:93-99 | body of `reset_thread` after `@(negedge rst_ni)` | Entered, never resumed: no reset after line 0 | Reset handling unvalidated. |
| `M`:105-108 | body of `error_channel_process` after `@(posedge cfg.error_injected)` | Entered, never resumed | `error_injected` logic unvalidated (as `checker_models/pattgen/AUDIT_01.md` Section 3, last row, states by reading). |
| `M`:113-119 | `monitor_ready_to_end` | Never called | End-of-test watchdog absent from the evidence. |
| `M`:125 | `DV_CHECK_LT_FATAL` failing arm | Never taken | None (channel index is constant). |
| `S`:77 | `DV_EOT_PRINT_TLM_FIFO_CONTENTS`: report of an item left in `item_fifo` at the end of test (3 of 4 points) | Never taken in 1,500 runs | The second end-of-test check of the scoreboard has no execution evidence; the corresponding loop of the hand port (`pattgen_checker_model.py`:386-387) and its FIFO depth logic are unvalidated. |
| `S`:81-89 | `report_phase` | Never called | None for a verdict. |
| `S`:104-105, 189-190, 225-226 | `uvm_fatal` for an unknown CSR address or name | Never taken | Out of the trace format. |
| `S`:136-144 | writes to `PREDIV_CH1`, `DATA_CH1_*` | Never taken | Channel 1 unvalidated. |
| `S`:167-177 | `INTR_TEST` write (`intr_exp`) | Never taken | None for a verdict (`intr_exp` is not compared). |
| `S`:214-217 | coverage sampling | Never taken (`en_cov` = 0) | None. |
| `S`:220-224, 230-233 | read of any CSR other than `INTR_STATE`, and the check `DV_CHECK_EQ(csr.get_mirrored_value(), item.d_data)` (5 of 5 points) | Never taken | The scoreboard's register read check is outside the evidence. |
| `S`:245 | `disable fork` of `compare_trans` (reset during the run) | Block entered, never completed | Reset handling unvalidated; this is the statement behind hypothesis H17 of the PATTGEN fidelity notes. |
| `M`:41-45, 90-92; `S`:62-64, 70, 238-244, 249-251 | task prologues before a `forever` or before `wait fork` | Artefact of property 2: the statements executed, the block never ends | None. |

Result for route D: the differential test of the PATTGEN port, at 570 or at 930 runs, leaves
five groups of original checker statements without any execution: monitor drop path, reset
handling in both classes, error injection, the FIFO end-of-test report, and the register read
check. The audit records reset handling and error injection as not executable in the replay
(`checker_models/pattgen/AUDIT_01.md` Section 7, Q10 and Q12); the FIFO end-of-test report and
the read check are additions of this measurement. Section 5.6, item 4, gives a 16-line trace
that reaches the FIFO end-of-test report.

Stated limit (corrected 2026-11-24, Section 9, C9; audit Section 5.2): reset handling, error injection, the monitor's drop
path, channel 1 and the scoreboard's register read check have no execution evidence in any
PATTGEN validation, neither for the hand port nor for the derived models. Every validation set
of the project for PATTGEN is a set of traces of the replay engine, which has no action that
reaches these statements. A statement that a model "reproduces the checker" excludes them, and
a formal search with either model cannot find an escape or a false alarm through them. The
examiner's set reached the FIFO end-of-test report (`pattgen_scoreboard.sv:77`), which the
study's sets did not.

### 5.5 Direct route: inspection of the generated C++

Nothing was executed (Section 3.2). Measured input of a prospective tool
(`build/extract_cov/master/`): 3,045 `.cpp` files; 434,515 lines including generated headers;
671 `co_await` in 106 files; 3,336 lines for the two checker classes. Tools on the machine:
`which cbmc esbmc klee` finds none. Status: no evidence for or against; the route was not
tested.

### 5.6 By-product: explicit states of the derived model

The derived model has no explicit state vector. `tools/extract/enumerate_pattgen.py` obtains
one by fingerprinting: after the last line of a word it serialises every live process
(scheduler state, source location of the suspension, remembered event values, call stack with
resume offsets and local variables) and the object graph reachable from them, and explores the
alphabet of Section 5.3 breadth-first by re-executing the access word of each state. Bounds: a
second `EN` is the sink X; more than two uncompared items in `item_fifo[0]` is the sink O; a
reported error is the absorbing state E. The soundness of the fingerprint (equal fingerprints
have equal futures) is an assumption of the script; the wake-up order of the kernel is left out
of the fingerprint on the strength of item 3 of Section 5.2.5.

Command: `build/extract_venv/bin/python tools/extract/enumerate_pattgen.py --fifo-bound 2
--max-states 9000`; output `results/extraction/enumerated_len1_data1_fifo2.json`.

| Quantity | Value |
|---|---|
| Raw states when the limit was reached | 9,004 (6,826 expanded) |
| Runs of the derived model | 56,738 in 391 s |
| Depth to which the machine is complete | 16: it decides every word of at most 16 letters |
| Converged | **No.** A run limited to 15,000 states was stopped at 9,258 with a quarter of them unexpanded. |

1. The raw state count is not the size of a minimal machine. The serialised state contains
   variables that no later statement reads (handles of items already compared, register mirrors,
   the last sampled bit), and the count is the product of their values. An explicit-state use
   of a lowered model needs a liveness reduction first; a symbolic use does not. This is input
   to stage 1 of Section 6.3.
2. Exhaustive bounded comparison with the learned models
   (`compare_models.py bounded <enumerated> <learned>`): each of the six learned models of
   Section 5.3 differs from the derived model on a word of at most 16 letters; the words are
   those of Sections 5.3.2 and 5.3.3, and on each of them the real classes agree with the
   derived model.
3. Transition-cover test (`tools/extract/cover_test.py`): the 56,737 words "access word of an
   enumerated state, then one letter" (longest: 17 letters). The hand port agrees with the
   derived model on 56,737 of 56,737 (`cover_enumerated_len1_data1_fifo2_vs_hand.json`). The
   real classes agree on 2,000 of 2,000 words sampled from them (592 ACCEPT, 1,408 REJECT;
   133 s of replay; `cover_enumerated_len1_data1_fifo2_vs_replay.json`). Unlike random words,
   these words reach every enumerated state.
4. The 16-letter word of Section 5.3.2 is a trace that executes `pattgen_scoreboard.sv:77`,
   the end-of-test report that none of the 1,500 runs of Section 5.2.5 reaches (Section 5.4.3):
   three items are published, one is compared, one is held, one is left in the FIFO. Replay:
   REJECT with `item_fifo[i] item uncompared` at `pattgen_scoreboard.sv:77`; the hand port and
   the derived model give REJECT as well.

## 6. Recommendation

### 6.1 The route to build first

Route E1: derive the checker classes and their base classes from the elaborated syntax tree
(route A), keep the environment binding hand-written and explicit, and accept a derived model
only through the instruments of route D (differential test against the real classes, coverage
of the original statements).

Reasons, each from evidence of this document:

1. Every fault recorded by the four audits lies at the checker's boundary (Section 1.2), not in
   the transcription of its statements. Derivation removes the statements from the trusted base
   and turns the boundary into named items: entry points, translation boundary, kernel rules,
   binding, annotations.
2. The spike translated 784 statements in 66 functions (master; 849 in 64 for earlgrey); "none
   by hand" applies to these statements only (hand-written: 523 lines of kernel and stubs, 318 lines specific to PATTGEN). Agreement: Section 9.1 (corrected 2026-11-24, Section 9, C1, C2); it covers
   a check that the hand port omits (Section 5.2.5) and a
   transition cover of a bounded scenario (Section 5.6).
3. Learning with random-walk equivalence testing returned only wrong models on the smallest scenario and gives no sign of its own failure (corrected 2026-11-24, Section 9, C7)
   (Section 5.3).
4. Model checking of the Verilated C++ has no feasibility evidence (Sections 3.2, 5.5).

### 6.2 The guarantee

A derived model carries three statements, to be published with it:

| # | Statement | Kind |
|---|---|---|
| G1 | Construction: each statement of the model's checker part is the translation of one statement of the elaborated original source; the entry points, the translation boundary, the library stubs and the annotations are listed. | By construction of the tool; tool defects are possible and are shared by all IPs. |
| G2 | Validation: model and real classes agree on *m* replayed traces in verdict, item count, compare count and items; the original statements completed by these traces are listed, and so are the statements never executed. | Testing. |
| G3 | Assumptions: the scheduler rules (K1 to K5 or their successors), the time base, the scenario assumptions of the binding, each bound with its overflow flag, 2-state values. | Stated assumptions. |

What the guarantee is not: a proof of semantic equivalence; a statement about any simulator
other than the one behind the replay; a replacement of rule L3 (`AGENTS.md` Section 3.5), which
continues to apply to every formal witness.

Against today's process, G2 is of the same kind and G1 is new.

### 6.3 Staged plan

No effort figure is given (corrected 2026-11-24, Section 9, C4; the earlier table carried "4 to 6", "5 to 8", "4 to 6 each" and "1 or less" agent-days without evidence). Measured: the spike of Section 5 took one session of about 1.3 hours of wall-clock time; the corrections of Section 9 about 0.3 hours; stage 1 up to test T2 on both versions about 1.2 hours and test T3 one further hour (`docs/RESULTS_E10.md`). No effort of any
hand port is recorded in the repository, so no ratio to the hand ports can be stated.

| Stage | Content | Effort | Exit test |
|---|---|---|---|
| 0 | Spike of this document: translator to an executable model, kernel, PATTGEN binding, differential test, coverage. | Done (one session). | Section 5.2.5. |
| 1 | **Lowering for PATTGEN.** From the same tree: an explicit process-slot form (one program counter per textual fork branch, static process tree), bounded containers with overflow flags, a step function per clock cycle with a bounded number of micro-steps; emitted as Python (state as a plain record) and as synthesizable 2-state SystemVerilog with the port list of `harness/pattgen/INTERFACE.md` plus the checker-side inputs. Master and earlgrey. | Measured: `docs/RESULTS_E10.md` | **Go/no-go, below.** |
| 2 | SPI Host: computed `#` delays and `$time` (time base finer than the clock), named event, backdoor read as bound input, `DV_SPINWAIT`. | Not estimated | Full agreement on the in-scenario traces of `checker_models/spi_host/xcheck/replay_diff.py`; the traces whose verdict changes with the kernel order are a superset of the traces the hand port flags with `race_id`. |
| 3 | CSRNG (clocking blocks; the AES DPI call behind an annotated tag abstraction) and PWM (clocking block; clock ratio). | Not estimated | The corresponding `replay_diff` sets. |
| 4 | A fifth IP without a hand port. | Not estimated | Measured effort; differential and coverage record. |

Available at once and independent of stage 1 (hybrid E2): the derived PATTGEN model as a second,
independently obtained reference in the differential test of the hand ports.

**Go/no-go test after stage 1.** All of T1 to T5 must hold.

| # | Test | Pass criterion |
|---|---|---|
| T1 | `yosys -p "read_verilog -sv -formal <derived>.sv; prep -top <top>; check -assert"` | 0 problems, no latch, no undriven wire (rule L2). |
| T2 | The derived SystemVerilog, simulated, against the replay of the real classes on at least 1,500 FRESH runs per version: the stimulus classes of the audit (perturbations, `chk_prediv`, first-line events, per-event action lines, several actions per line, random pins, out-of-scenario traces) (corrected 2026-11-24, Section 9, C10; earlier: the 1,500 runs on which the binding was developed) | Every run on which the model raises no flag agrees in verdict, item count, compare count, drop count, first-error line and items; every run outside what the model covers carries a flag; the unflagged share is reported. |
| T3 | SymbiYosys BMC, depth 40, of the miter "derived model against `checker_models/pattgen/pattgen_checker_master.sv`" under `!cfg_oob && !scn_oob` and with the derived model's flags low | Terminates within one hour; every counterexample is replayed on the real classes and attributed to the hand port, the lowering or the binding (corrected 2026-11-24, Section 9, C10). T3 measures tractability; because the hand port has no `chk_prediv` input and its scenario constraints exclude coinciding actions, it adds no fidelity evidence beyond the hand port's own. |
| T4 | Earlgrey | Same translator, kernel and stubs without an edit; only the tree is dumped again. Status of the spike: failed once (five additions, Section 5.2.6); to be repeated on the lowered form. |
| T5 | ALL hand-written lines of the model: binding, scheduler (kernel and schedule), library stubs (corrected 2026-11-24, Section 9, C10; earlier: "hand-written input specific to PATTGEN, 300 lines or fewer", a limit that was already exceeded at 318) | Reported by part; budget and justification in `docs/RESULTS_E10.md`. |

No-go consequences: if T3 does not terminate after the bounds have been tightened to those of
the hand port, or if T1/T2 require more than two kernel rules beyond K1 to K5 for PATTGEN, the
lowering is stopped; the derived executable model is kept as reference (E2) and hand ports
remain the formal models.

### 6.4 What should not be attempted

1. Learning (route C) as a source of models for formal use. Evidence: Section 5.3.
2. Model checking or symbolic execution of the Verilated C++ (route B) beyond a one-day probe
   that first shows a tool accepting one Verilated coroutine; no such evidence exists today.
3. Translation of the UVM library itself (phasing, factory, report server, register-model
   internals). The boundary costs 295 lines of stubs for 57 call targets.
4. Automatic derivation of data abstractions (the DPI model of CSRNG, the streamed comparison of
   the PATTGEN hand port) and of the environment binding from the sequences. Both stay manual
   and annotated.
5. Any wording that presents the derivation as a verified translation or as independent of the
   simulator's scheduling.
6. Retiring a hand port before its IP has passed the exit test of its stage.

Independent of the route, from Section 5.4: each port's validation record should carry the
coverage of the original statements, and the PATTGEN differential should gain traces that reach
the FIFO end-of-test report (`pattgen_scoreboard.sv:77`; one such trace: Section 5.6, item 4); the register read check (`:230-232`)
needs a read action that the replay engine does not have.

Not updated by this work (outside its directories): `README.md` Section 4, `MEMORY.md`,
`docs/LANDSCAPE.md`.

## 7. Open questions

| # | Question | Test that decides it |
|---|---|---|
| 1 | Is the lowered transition system tractable for BMC at the depths in use? | T3 of Section 6.3. |
| 2 | Does running both kernel orders detect the races that the SPI Host and CSRNG ports flag by analysis (`race_id`, `order_dep`)? | Stage 2 exit test; before that, a kernel that enumerates more than two orders on the 522 race-flagged SPI Host traces. |
| 3 | Does any of the four checkers depend on an event that rule K2 misses (change and change-back within one process run)? | Instrument the kernel to report a watched expression that changes twice within one run; run the four differential sets. |
| 4 | Is the scheduler model faithful to the simulators on which the benches are developed? | Not decidable here: no such simulator is available. Unchanged with respect to the hand ports. |
| 5 | Stability of the Verilator JSON tree across versions; does slang (`--ast-json`, pyslang) expose elaborated class bodies and accept `pattgen_monitor.sv` without the patch? | Install pyslang into a private environment under `build/` and dump `pattgen_monitor`. Not done in this study. |
| 6 | Values X and Z (the `rst_n` X-to-0 transition of the real bench at time 0). | Not exercised by the replay; a 4-state kernel would be needed first. |
| 7 | How much of the binding can be checked against the sequence source (`pattgen_base_vseq.sv`) by the same translator, for instance the admissible action orders? | Translate `pattgen_base_vseq::body` with the TL-UL agent behind the boundary; compare with `replay.order_warnings`. |
| 8 | Which coverage criterion accepts a derived or a written model? | Proposal: every statement-category point completed or waived with a written reason; to be decided by the lead. |
| 9 | Effort per stage and per new IP. | Stages 1 to 4. |
| 10 | Are the stubs of the UVM library (Part 3 of `rt.py`) right beyond what PATTGEN exercises (`predict` for the access types other than RW and W1C, `compare` with nested objects)? | Unit comparison of each stub against the real library through a small Verilator bench. |
| 11 | Independent examination of this study and of `tools/extract/` (`AGENTS.md` Section 3.5, L6). | Outstanding. |
| 12 | The entries of Section 4 are not in `docs/LANDSCAPE.md`. | The lead's decision. |

## 8. Lowering to a transition system: design of stage 1 (2026-11-24)

Added after the audit. This section records the design that was fixed before the back end was
coded; the outcome of the tests is in `docs/RESULTS_E10.md`. Code: `tools/extract/sym.py`
(symbolic values), `lower.py` (extraction), `emit.py` (SystemVerilog), `sv/pgd_port.sv` (adapter).

### 8.1 Principle

The second back end does not translate the syntax tree a second time. It executes the
generated coroutines of the first back end (`gen_<version>.py`, unchanged) on symbolic state,
one process slice at a time, and prints what each slice does as a guarded update. The source of
every transition is therefore the same translated statement that the executable model runs.

| Step | Content |
|---|---|
| 1. Reset state | The executable model is run concretely through the reset sequence of the binding (`Bench.startup`: four clock edges under reset, release, three idle cycles). The set of live processes, their suspension points and every variable value at that moment are the reset values of the transition system. Start-up behaviour of the base classes is thereby evaluated, not modelled. |
| 2. Slice extraction | For each reachable pair (process slot, program counter) every state variable is replaced by a symbol and the coroutine is resumed until it suspends again. A branch on a symbolic value forks the exploration: the slice is re-executed with a forced decision prefix until all paths are enumerated. A path yields a path condition, new values of state variables, effects (report, item, spawn, kill) and the next program counter with its wake-up condition. |
| 3. Environment steps | The steps of the binding are extracted in the same way from the binding's own Python code: clock rising, pin update, each of the fourteen sequence-side actions, clock falling, end-of-test check. |
| 4. Emission | Each (slot, pc) becomes one `case` arm of a micro-step module; each environment step becomes a module; a hand-written top module fixes the order of the phases of one clock cycle. |

### 8.2 Processes become state machines

| Question | Decision |
|---|---|
| Identity of a process | A *slot*: the root name, or the parent slot, the source location of the `fork` and the branch index (`rt.py`, `Proc.slot`). The slot tree is static because no checker task is recursive. PATTGEN master: 35 slots; earlgrey: 32. |
| Program counter | One per slot. A value is a suspension point: the stack of resume offsets of the slot's coroutine frames (tasks called by the process are thereby inlined by execution), together with the shape of its frames (which handles are null; values of locals that are never assigned after initialisation, such as `channel`). Codes 0 (not alive) and 1 (ended) are reserved. PATTGEN master: 75 program-counter values in total, at most 8 per slot. |
| Bound on live instances | One instance per slot. The two loops that fork per channel at time 0 give two slots each (suffix `#1`). A `fork` executed again while its previous instance is alive (possible for `pattgen_scoreboard.sv:183`, one process per `INTR_STATE` write) raises the flag `flag_slot`. |
| `join`, `join_any`, `wait fork` | Wake-up condition on the program counters of the child slots (all not alive or ended; any ended). |
| `disable fork` | The program counters of all descendant slots are set to 0. |
| Event controls, `wait` | The wake-up expression is evaluated symbolically from the suspended coroutine's own closure; for an event control the previously seen value is a state variable per slot (rule K2). |
| `#` delay | Only `#1` (1 ns) is supported; any other delay stops the generation. A delayed slot carries the time point of the cycle at which it is due (Section 8.3). |

### 8.3 The within-cycle schedule (hand-written: `emit.py`, `TOP_TEMPLATE`, 133 lines)

One clock cycle is one trace line. The phases reproduce `replay_tb.sv`:

| Phase | Content | Micro-steps provided (largest count of slices observed on 1,640 traces; not a maximum, see the note below the table) |
|---|---|---|
| A | Rising clock edge: delays due at the edge are released; processes waiting for the clock run. | 4 (2) |
| B | The two pin flops take the values of the line (NBA region); woken processes run. | 18 (14) |
| C | 1 ns later: all actions of the line in the statement order of the sequence, as one slice (the correction of Section 9.1); then the processes they woke. | 20 (15) |
| D | `#1` delays issued in A or B are released, after the actions (the testbench resumes first). | 4 (1) |
| X | End of test, if `eot`: `check_phase`. | - |
| E, F | Delays issued in C or D; falling clock edge. | 2 (0), 2 (0) |

Correction (2026-11-24, `docs/AUDIT_E10.md` Section 5.2): the figures in parentheses were called
"measured maximum". The audit observed 16 slices in phase B (and 14 to 15 in phase C) on its own
runs; the margin of phase B is 2. No upper bound on the number of slices per phase is established:
the counts are observations, and the only protection is `flag_sched`. "133 lines" in the heading is
the length of the template in `emit.py:26-158`; the tool reports 132.

Where the standard fixes the order, the schedule follows it: statements of one process are
sequential; children of `join_none` start after the parent suspends; pin updates follow the
processes of the active region; a delay expires in time order. Where the standard leaves the
order open (several processes ready at once), the micro-step module runs the first ready slot in
a fixed priority order: slot creation order. This is a choice. The same module with the reverse
priority (`REV = 1`) is a second admissible order; instantiating both and comparing the outputs
gives the flag `order_dep`, the counterpart of `race_id` and `order_dep` of the hand ports. The
flag detects a dependence on these two orders only.

One micro-step = examine all suspended slots (wake-up conditions; update of the remembered event
values), select, run one slice. A phase that still runs a slice in its last micro-step raises
`flag_sched`. The micro-step module is instantiated 50 times per clock cycle; the model is
combinational within a cycle and has one register stage.

### 8.4 Data

| Item | Decision |
|---|---|
| State variables | Every SystemVerilog variable reachable from the bench objects or from the frames of live coroutines, by its path (`scb.channel_cfg[0].len`, `<slot>|get_pattgen_bit.bit_v`). Members of library classes behind the boundary are not state; a translated statement that assigned one would go unnoticed (none does in PATTGEN, by reading). |
| Widths | From the declared type of the variable in the syntax tree. The translated code already masks every operation to the width Verilator computed; the lowering adds no width of its own. |
| Constants and dead variables | A variable that no transition writes is replaced by its reset value; a variable that no guard, wake-up condition, effect or live update reads is removed. PATTGEN master: 39 live data variables, 40 constant, 43 dead; 621 state bits including program counters and observers. |
| Range invariants | For variables of the bench objects the lowering iterates an upper bound of every written value to a fixed point (needed for loops whose bound is state: `for (l = 0; l <= channel_cfg.len; l++)`). The bound is an invariant by construction of the iteration; it is not checked by a solver. |
| Queues of bits (`data_q`) | Length and a bit vector of the annotated capacity (16). |
| Queues of objects (`exp_item_q`, the TLM FIFO) | Annotated capacity (2; 3) and element class; the length is case-split when a slice first touches the queue; items have value semantics (copied on `push_back` and `write`). The element type is an annotation because the JSON tree does not carry it. |
| Object handles | Static objects (bench, register model) are resolved at step 1 of Section 8.1 by concrete execution of the build phase. Item handles held in task locals are part of the shape of the program counter (null or not) and their fields are state variables under the holder's path. An alias between two holders that is written through one and read through the other is not detected (none in PATTGEN, by reading). |
| Inputs with assumed bounds | `len` <= 3 and `reps` <= 3 (16 bits per item at most). Outside them `flag_unmod` is raised. |
| Strings | Register names and report texts are evaluated concretely during extraction; a report becomes one of four effects by `derived_pattgen.classify_report` (error, compare, drop, harness error). |

### 8.5 Flags

| Flag | Raised when | Meaning |
|---|---|---|
| `flag_unmod` | A program counter or path was not derived (the path ended in an exception during extraction, or no path condition holds); `len` or `reps` exceed the bounds; the adapter sees `err_inj` | The result is void. |
| `flag_ovf` | A queue or bit vector would exceed its capacity | Void. |
| `flag_sched` | A phase needed more micro-steps than provided | Void. |
| `flag_slot` | A second live instance of a slot was requested | Void. |
| `order_dep` (testbench) | The two priority orders give different outputs | The result depends on an order the standard leaves open. |

### 8.6 What is hand-written in the lowered model

| Part | Lines | Content |
|---|---|---|
| Binding (PATTGEN) | 507 | `derived_pattgen.py` (332: construction, reset sequence, pins, the fourteen actions, report classification, scenario flag, and the driver of the executable model); the imported plan and order tables of `replay.py` (77); entry points (9); container and input annotations of `lower.py` (11); adapter to the hand port's port list `sv/pgd_port.sv` (78). |
| Scheduler | 372 | The kernel of the executable model (`rt.py` Part 2, 239) and the within-cycle schedule of the lowered model (`emit.py`, `TOP_TEMPLATE`, 133). |
| Library stubs | 299 | `rt.py` Part 3. Correction (2026-11-24): the stubs contain checker decisions: the item comparison, the analysis FIFO and the register mirror (Section 10.1). |
| Testbench of T2 (correction of 2026-11-24: omitted from this table at first) | 168 | `svsim.py`: two instances and the `order_dep` flag, the `repeated` and `multi_item` flags, the end-of-test cycle. With it the hand-written model parts are 1,346 lines, above the budget of 1,250. |
| Generic tools (no PATTGEN identifier) | 2,585 | `sv2py.py` (813), `astlib.py` (85), `rt.py` Part 1 (128), `sym.py` (331), `lower.py` (738), `emit.py` (490). The examine-and-select logic of the micro-step module is printed by `emit.py`. |
| Generated | 13,655 (master) | `build/extract_sv/pg_derived_master.sv` without the template. |

## 9. Corrections after the independent audit (2026-11-24)

Source: `docs/AUDIT_EXTRACTION.md` (same date). Each correction is applied in place where the
statement stood, marked "(corrected 2026-11-24, Section 9, C*n*)", and recorded here with the
earlier wording. Nothing was removed without a record.

### 9.1 C1: the agreement claim, and the fault in the binding

1. Earlier claim (Section 5.2.5, item 1; final report R2): the derived model agrees with the
   real classes on 1,500 of 1,500 master runs and 570 of 570 earlgrey runs.
2. Audit result (audit Sections 3.2, 4.1): the counts are confirmed for that stimulus. As a
   general statement about the model the claim is **refuted**: on 450 fresh runs per version of
   the examiner the model agreed in all quantities on 438 (master) and 437 (earlgrey). All 25
   disagreements have one cause, and in 21 of them the model accepts a trace that the real
   classes reject.
3. Cause: `tools/extract/derived_pattgen.py` ran each sequence-side action as a process of its
   own and settled the kernel after it. `replay_tb.sv:300-305` runs all actions of a line in one
   loop of one process, so no checker process runs between them. With `channel_done = 1` and
   `channel_done = 0` on one line the model's monitor observed the 1 and published an item that
   the real monitor never publishes. Class F-b, silent, in the hand-written binding; not
   detectable by the study's stimulus (no trace placed the two assignments on one line) and not
   by the comparison of two wake-up orders.
4. Correction: `Bench.line_actions` runs the actions of a line as one process slice.
   `SPLIT_ACTIONS = True` restores the faulty behaviour for measurement only.
5. An out-of-scenario flag was added to the executable model (`scenario_flags`, key `oos` of the
   result): `order` (the plan departs from the statement order of the sequence,
   `replay.order_warnings`), `coincident` (more than one register access or `channel_done`
   assignment on a line besides the pair done read and `channel_done = 1`), `repeated`. A
   flagged run is one that the regression's sequences cannot produce; agreement with the replay
   on such a run says nothing about the real bench.
6. Measurement after the correction. Command, per version:
   `.venv/bin/python tools/extract/diff_models.py --version <v> --seed <s> --orig 20261123:110
   --orig 4711001:200 --tag partA` (seeds 5150001 master, 5150002 earlgrey; stimulus classes A
   to F of the audit from `tools/extract/stimulus.py`, with the author's seeds, plus the two
   original sets of Section 5.2.5). Output: `results/extraction/dm_<v>_partA.json`.

   | Version | Runs (450 fresh of the audit's classes + 570 + 930 original) | Faulty binding: all quantities agree | Of the disagreements: model accepts, real classes reject | Corrected binding, order `fifo` | Corrected, `lifo` | Runs carrying a scenario flag |
   |---|---|---|---|---|---|---|
   | master | 1,950 | 1,940 | 10 of 10 (class "done read and `channel_done = 0` on one line") | 1,950 | 1,950 | 869 |
   | earlgrey | 1,950 | 1,940 | 10 of 10 (same class) | 1,950 | 1,950 | 844 |

   On the original 1,500 runs per version both bindings agree on every run: that stimulus could
   not separate them.
7. Restated claim R2 (agreement): with the corrected binding the executable model agrees with
   the real classes, in verdict, item count, compare count, drop count, first-error line and
   every item, on 3,900 runs (1,950 per version) that include 900 fresh runs of the audit's
   classes; with the binding as first delivered it agreed on 3,880 of them and, on the audit's
   own 900 runs, on 875. The statement is a statement about this stimulus. The classes of
   Section 5.4 (reset after line 0, error injection, channel 1, register reads) are in no
   stimulus.

### 9.2 C2: line counts and what remains hand-written

Earlier wording: "232-line binding"; "none written by hand". Corrected numbers (audit Section
2.2, at the state the audit examined):

| Quantity | Lines |
|---|---|
| Hand-written, specific to PATTGEN | **318**: the binding `derived_pattgen.py` (232), the plan and order tables it imports from `harness/replay_pattgen/replay.py` (77), the entry points in `sv2py.py` (9) |
| Hand-written semantic models | **523**: scheduler kernel (228), UVM library stubs (295) |
| Hand-written translator and helpers (no PATTGEN identifier) | 1,006: `sv2py.py`, `astlib.py`, value helpers |
| Translated, none by hand | 784 statements in 66 functions (master); 849 in 64 (earlgrey) |

"None by hand" applies to the translated statements only. Hand-written, and therefore in the
trusted base, per audit Section 2.4: the start-up state (clock, reset and pin values at time 0,
`en_monitor`, the monitor's `cfg` handle, the reset and idle cycles); the scheduling within a
time step (kernel rules K1 to K5, the order clock waiters, pin flops, actions, `#1`
resumptions); the pin values before the first line; the resolution of the `pcl`/`pda` race (both
flops updated before any process runs); all fourteen sequence-side actions and the lines on
which they run; the call of `check_phase` at the end of test; the verdict and the counters
(derived from report texts); the time base. The translated `tl_write` and `tl_read` are those of
the replay engine's stub of `cip_base_scoreboard`, itself hand-written. Line counts after the
lowering of Section 8: Section 8.6.

### 9.3 C3 to C8

| # | Earlier statement | Correction | Basis |
|---|---|---|---|
| C3 | Section 3.1: fault classes F-a, F-c "eliminated" or "explicit"; the per-IP trusted base "shrinks to the binding and the annotations". | The classes are relocated into the kernel, the stubs and the binding, all hand-written. Both silent faults found so far lie there. | Audit Sections 2.1, 2.4, 7.2 |
| C4 | Section 6.3: stage efforts "4 to 6", "5 to 8" agent-days, "1 or less" per new IP; Section 3.1 "one day or less". | Withdrawn: no evidence. Replaced in Section 6.3 by measured wall-clock times of this work; no effort of a hand port is recorded anywhere in the repository, so no ratio can be stated. | Audit Section 7.2, item 3 |
| C5 | Section 3.1: F-f "Reduced". | The executable model had no flag. Flag added (Section 9.1, item 5); the lowered model has four flags (Section 8.5). | Audit Section 4.2 |
| C6 | Section 5.2.6: tool and stub gaps are loud. | Not for the `Tolerant` stubs, which ignore undefined methods silently (18 distinct calls per PATTGEN run), nor for the cases 2 to 8, 10, 11, 14 of audit Section 2.3. | Audit Section 2.3 |
| C7 | Sections 3.3, 5.3.4, 6.1: learning "does not converge"; scalability limit "reached at the first scenario". | What was shown: no correct model was obtained with L* or KV and random-walk equivalence testing at up to 7.8 x 10^5 queries. An equivalence test with a completeness bound was not tried. The rejection of route C stands on the other ground given: the guarantee is that of the equivalence test, and data needs one automaton per configuration. | Audit Section 6.1 |
| C8 | Section 2: one `process::` or `disable <label>` in CSRNG (`csrng_scoreboard.sv:661`). | False positive of the regular expression (a message string). Count 0. Section 2 remains a text count; it understates five constructs outside the kernel's rules (computed delays, `$time`, named events, 4-state comparisons, clocking-block sampling). | Audit Sections 8, 9 |
| C9 | Section 5.4.3 and final report R5: five groups of statements never executed by the differential. | Extended as a stated limit: reset handling, error injection, the monitor's drop path, channel 1 and the scoreboard's register read check have no execution evidence in ANY PATTGEN validation, for the hand port and for the derived models alike, because the replay engine has no action that reaches them. A statement that either model "reproduces the checker" excludes them. | Audit Section 5.2 |
| C10 | Section 6.3: tests T2, T3, T5. | T2 uses fresh stimulus with the audit's classes and out-of-scenario traces, with a flag for anything unmodelled; T3 requires every counterexample replayed; T5 counts all hand-written lines (binding, scheduler, stubs). Amended in place. | Audit Section 7.3 |

### 9.4 Outcome of stage 1 (`docs/RESULTS_E10.md`)

| Test | Outcome |
|---|---|
| T1 | Pass, both versions: Yosys 0.71 reports 0 problems and no latch. |
| T2 | Pass, both versions: on 1,800 fresh runs each, every unflagged run (1,565 master, 1,546 earlgrey) agrees with the real classes in all compared quantities; the other runs carry a flag. |
| T3 | **Fail.** The miter against the hand port completed solver steps 0 to 3 in one hour (yices), which is three trace lines because step 0 is the reset cycle (corrected on 2026-11-24; the row read "4 of 40 steps"). No counterexample up to that depth. The adapter of the miter is not validated against the real classes. |
| T4 | Pass: earlgrey with the unchanged generator. |
| T5 | 1,178 hand-written lines (binding 507, scheduler 372, stubs 299) against a budget of 1,250 (the hand ports of both versions): within the budget, without a saving for PATTGEN alone. Correction (2026-11-24): the count excludes the testbench `svsim.py` (168 lines); with it the total is 1,346, above the budget. |

Consequence for Section 6. The no-go rule of Section 6.3 applies: the lowering as designed in
Section 8 (the scheduler unrolled inside the transition relation) is stopped; the generated model
is not usable in the project's bounded model checking flow. Hybrid E2 stands with a stronger
instrument than before: the generated SystemVerilog model, simulated, is a reference for the hand
ports within its bounds and flags. (Correction, 2026-11-24: the bounds exclude the first audit's
classes B1 and B2, which are flagged in every run; the model does not cover them.) The change of design that T3 calls for (evaluation of the
scheduler at generation time, one guarded update per phase) is described in
`docs/RESULTS_E10.md` Section 3.5 and is not started.

## 10. Corrections after the audit of stage 1 (2026-11-24, `docs/AUDIT_E10.md`)

The corrections are made in place where the earlier text stands (Sections 8.3, 8.6, 9.4) and are
recorded in full in `docs/RESULTS_E10.md` Sections 9 to 12.

### 10.1 What "derived" covers

| Statement of this study | Correction |
|---|---|
| 784 translated statements, "none by hand" (Sections 5.2, 6, 9.2) | 445 are statements of the five checker classes; 149 of the generated register model; 44 of base classes; 58 translate hand-written stubs of the replay engine; 88 are member initialisers. The count is 834 for the same source with one more include directory. |
| The trusted base is kernel, stubs, binding and annotations (Section 9.3, C3) | It contains checker decisions: the comparison operator of two items, the analysis FIFO, the register mirror, the classification of reports into verdicts, the order within a clock cycle, and the sequence-side actions (`docs/RESULTS_E10.md` Section 10.2, with file and line). |
| Not stated | At commit `d2166a6` a change of the item's field-automation flags (`UVM_NOCOMPARE`) left the generated model byte-identical and wrong on 218 of 986 runs, without any signal; a rewrite through the register field interface failed loudly (audit Section 3.3). |

### 10.2 State after revision 2

| Item | State | Label |
|---|---|---|
| Field list of the item comparison | Read from the `UVM_COMPARE` arm of the syntax tree, flags included; unsupported forms stop the generation. | verified on 450 runs of one modified item class (`results/extraction/t6_M6.json`) |
| Boundary call without a stub | Stops the generation. | verified on one control (`t6.py gen X1`) |
| Regeneration test T6 (added to the tests of Section 6.3) | Five of six modifications followed by both models; the sixth (M3) by the executable model only. | verified; incomplete |
| Scheduler evaluated at generation time (`lower_phase.py`) | Implemented for master: 50,871 cells and 470 state bits against 128,163 and 621. T3 on it and a formal search with it: not run. | verified (size); not established (tractability) |
| Recommendation of Section 6 | Unchanged: no formal use of a generated model is established; hybrid E2 (the generated model as a simulated reference within its flags) stands, without the classes B1 and B2. | - |

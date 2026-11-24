# CSRNG conformance interface (v1: one hardware application interface, enabled throughout)

Date: 2026-11-24. Target: OpenTitan CSRNG, one hardware application interface port. Two pinned
versions under `artifacts/opentitan_csrng/` (`master`, `earlgrey_1.0.0`). All formal models are
single-clock, synthesizable SystemVerilog (Yosys-compatible, 2-state, `default_nettype none`)
and share the port list of Section 3.

This file contains nothing derived from the RTL or the DV code beyond signal and register names
that appear in the documentation. It may be read by the author of the documentation-only oracle.
Checker-side inputs, timing and the scenario rationale are in `INTERFACE_CHECKER.md`,
`SCENARIO.md`, `HYPOTHESES.md` and `EFFORT.md`, which the oracle author must not read.

## 1. Access list of the oracle author

`AGENTS.md` Section 3.3 applies with `csrng` in place of `pwm`.

| The oracle author MAY read | Content |
|---|---|
| `artifacts/opentitan_csrng/<version>/README.md` | IP overview, compliance statement |
| `artifacts/opentitan_csrng/<version>/doc/theory_of_operation.md` | Functional specification |
| `artifacts/opentitan_csrng/<version>/doc/programmers_guide.md` | Functional specification |
| `artifacts/opentitan_csrng/<version>/doc/registers.md` | Register specification |
| `artifacts/opentitan_csrng/<version>/doc/interfaces.md` | Interface specification |
| `artifacts/opentitan_csrng/<version>/data/csrng.hjson` | Register description |
| `harness/csrng/INTERFACE.md` (this file) | Ports, scenario, trace format |
| `docs/GLOSSARY.md`, `docs/REPORT_TEMPLATE.md`, `AGENTS.md` | Process |
| NIST SP 800-90A Rev. 1 (public standard, referenced by the documentation) | Only to interpret terms the documentation uses; no part of the oracle computes the DRBG function |

| The oracle author MAY NOT read | Reason |
|---|---|
| `artifacts/opentitan_csrng/<version>/rtl/`, `dv/`, `csrng_agent/`, `push_pull_agent/` | Design, checker, testbench |
| `artifacts/opentitan_csrng/<version>/data/csrng_testplan.hjson`, `csrng_sec_cm_testplan.hjson`, `doc/checklist.md` | Describe what the testbench checks |
| `harness/csrng/SCENARIO.md`, `INTERFACE_CHECKER.md`, `HYPOTHESES.md`, `EFFORT.md` | Describe RTL and checker behaviour |
| `checker_models/csrng/`, `rtl_harness/csrng/`, `harness/replay_csrng/`, `harness/formal_csrng/`, `build/`, `third_party/` | Checker port, RTL harness, replay, upstream sources |
| `tools/csrng_trace.py` beyond its module docstring | Contains a data labeller validated against the RTL |
| Everything `AGENTS.md` Section 3.3 forbids to the PWM oracle author | Same reasons |

Every exposure to a forbidden source is recorded in `spec_csrng/INDEPENDENCE_LOG.md`.

## 2. Scenario

1. Reset (`rst_n` low for at least one cycle). Before trace line 0 the static configuration of
   Section 3 has been written and CSRNG is enabled. The configuration is constant for the rest
   of the trace. Every register not listed in Section 3 holds its reset value; in particular no
   instance is halted, no Generate command is aborted, no internal state is written, and no
   error or interrupt test register is written.
2. One hardware application interface port is observed, together with the entropy source
   hardware interface. Every other application interface port, including the software port, is
   idle for the whole trace: no command is ever presented on it.
3. No reset and no disable occur after line 0.
4. The trace has finite length. The last line is the end of the observation, not the end of
   operation: a command may be in progress on the last line.
5. Data values are abstract. The trace carries the command header fields, the seed FIPS bit and
   one tag per generated word (Section 5). It does not carry additional-data values, seed
   values, or generated-bit values in any column a formal model reads.

### 2.1 Obligations of the environment

The harness guarantees the following about the signals driven *into* CSRNG. The oracle may
assume them. A trace that breaks one is outside the scenario; the harness flags it, and the
oracle's verdict on such a trace is not used.

| ID | Obligation |
|---|---|
| E1 | Once `csrng_req_valid` is asserted it stays asserted, with `csrng_req_bus` unchanged, until a cycle in which `csrng_req_ready` is also asserted. |
| E2 | After the last word of a command has been transferred, `csrng_req_valid` is low until the cycle after the `csrng_rsp_ack` pulse of that command. |
| E3 | The words following a command header are exactly the `clen` additional-data words of that command. |
| E4 | `es_ack` is asserted only in a cycle in which `es_req` is asserted, and for one cycle. |

The environment makes no promise about which commands are sent or in which order. The oracle
judges every command stream, including streams for which the documentation prescribes an error
status. The harness separately marks command streams that the regression does not send; that
marking is not the oracle's concern.

## 3. Ports

```
input  logic        clk,
input  logic        rst_n,
// static configuration (constant after reset; written before line 0)
input  logic        enable,          // CTRL.ENABLE holds kMultiBitBool4True      (v1: constant 1)
input  logic        fips_force_en,   // CTRL.FIPS_FORCE_ENABLE holds kMultiBitBool4True
input  logic        fips_force,      // the FIPS_FORCE bit of the observed instance
input  logic [31:0] reseed_interval, // RESEED_INTERVAL
// application interface: requester to CSRNG
input  logic        req_valid,       // csrng_req_valid
input  logic [31:0] req_bus,         // csrng_req_bus (header: acmd [3:0], clen [7:4], flag0 [11:8], glen [23:12])
input  logic        gb_ready,        // genbits_ready
// application interface: CSRNG to requester (design outputs under judgement)
input  logic        req_ready,       // csrng_req_ready
input  logic        rsp_ack,         // csrng_rsp_ack
input  logic [2:0]  rsp_sts,         // csrng_rsp_sts
input  logic        gb_valid,        // genbits_valid
input  logic        gb_fips,         // genbits_fips
input  logic [2:0]  gb_tag,          // abstraction of genbits_bus, Section 5
// entropy source hardware interface
input  logic        es_req,          // design output under judgement
input  logic        es_ack,          // environment
input  logic        es_fips          // environment; meaningful when es_ack = 1
```

The life-cycle input `lc_hw_debug_en_i` selects a seed diversification constant. It affects
data values only and is therefore not a port of the formal models; the trace records it as a
configuration key for the data tools.

### 3.1 Oracle outputs

Two verdict layers, as in the PWM oracle revision 2 and the PATTGEN oracle.

| Output | Meaning |
|---|---|
| `spec_viol` | Sticky. Some design output on the trace so far violates the documentation under every admissible reading. |
| `req_viol[N-1:0]` | Sticky, one bit per numbered requirement of `spec_csrng/requirements.md`. |
| `silent_viol` | Sticky. The trace deviates from a default the oracle adopted where the documentation is silent or ambiguous. |
| `silent_id[M-1:0]` | Sticky, one bit per entry of `spec_csrng/silent_defaults.md`. |
| `cfg_oob` | The static configuration is outside the set the oracle models. In v1: `enable = 0`. While `cfg_oob` is set no verdict is raised. |
| `exp_sts[2:0]`, `exp_sts_valid` | The status the documentation prescribes for the acknowledgement of the command in progress, when determined. |
| `exp_fips`, `exp_fips_valid` | The `genbits_fips` value the documentation prescribes for words of the request in progress, when determined. |

Rules for the two layers:

1. A trace is a specification violation only if it violates the documentation under every
   admissible reading. Each ambiguity is recorded in `spec_csrng/ambiguities.md` with the
   readings considered.
2. Behaviour the documentation does not define belongs to the silent layer or to no layer. The
   value of an output in a cycle in which the documentation does not define it (for example a
   bus outside its valid qualifier) is never a `spec_viol`.
3. The oracle does not use a design output as a time reference for a requirement on another
   design output unless the documentation ties the two together.
4. Latency is not specified by the documentation. The oracle does not bound the number of
   cycles between a request and its response. Liveness ("a response eventually arrives") is not
   a safety property and is not judged; the harness reports pending commands at the end of the
   trace separately.
5. The oracle is written once with a version switch (`ORACLE_MASTER` / `ORACLE_EG`). Where the
   two documentation versions differ, the requirement is versioned and the difference is
   recorded.

### 3.2 Property families in scope

The oracle author derives the requirements. This list fixes the scope only; it does not state
what the documentation requires.

| Family | Question the oracle answers |
|---|---|
| F1 Command acceptance | When may `csrng_req_ready` be asserted; what delimits a command. |
| F2 Acknowledgement | How many `csrng_rsp_ack` pulses, of what width, for which command; may one occur with no command outstanding. |
| F3 Status | Which `csrng_rsp_sts` value in the acknowledgement cycle, for each command, in each state of the instance (instantiated or not, reseed count, header field values). |
| F4 Generate length | How many `genbits` words are transferred for a Generate command with a given `glen`, and where they lie relative to the request and its acknowledgement. |
| F5 Genbits handshake | What `genbits_valid`, `gb_tag` and `genbits_fips` may do while `genbits_ready` is low; when a word counts as transferred. |
| F6 Word order | Which block of the request's output stream each transferred word is (Section 5). |
| F7 FIPS flag | The value of `genbits_fips` as a function of the seed FIPS bit, `flag0`, `CTRL.FIPS_FORCE_ENABLE` and `FIPS_FORCE`, and the command at which it changes. |
| F8 Entropy requests | For which commands `es_req` is asserted, for how long, and how many seeds a command consumes. |

Out of scope in v1: disable and re-enable, the software port and every register read, interrupts,
alerts, halting, aborting, internal-state access, more than one active port.

## 4. Sampling convention (binding)

Trace line *i* holds the signal values during clock cycle *i*, after the rising edge that starts
cycle *i*. A synchronous model reads line *i* at the rising edge that ends cycle *i*. Line 0 is
the first line of the trace; CSRNG is enabled and idle on it. There is one clock.

Two events on the same line are simultaneous. Example: "`csrng_rsp_ack` and `csrng_rsp_sts` in
the same cycle" means on the same line.

## 5. The tag abstraction of `genbits_bus`

1. `gb_tag` is defined on every line with `genbits_valid = 1`; it is 0 on every other line.
2. The *request in progress* on a line is the most recent Generate command whose header has been
   transferred on or before that line. Its *output stream* is the sequence of 128-bit blocks
   `B0, B1, ...` that the DRBG defined by the documentation (NIST SP 800-90A CTR_DRBG, AES-256,
   no derivation function) returns for that request, given the working state that results from
   the commands and seeds transferred on the observed interfaces before it.
3. `gb_tag = k` for `k` in 0..6 states that the word on `genbits_bus` equals `Bk`.
   `gb_tag = 7` states that it equals none of `B0..B6`, or that no request is in progress, or
   that the documentation defines no output stream for the request.
4. The oracle may state requirements of the form "the `j`-th transferred word of a request has
   tag `j`" and "the tag is stable while ...". It never computes a block.
5. Requests with `glen > 7` are outside the tag range; the harness bounds `glen` in formal runs.
   The oracle treats tags of words with index above 6 as unconstrained.

The tools that compute tags from real data, and real data from tags, belong to the harness
(`tools/csrng_trace.py`). The oracle author relies on the definition above only.

## 6. Canonical trace format

Reader and writer: `tools/csrng_trace.py` (to be written by the infrastructure builder; this
section is binding for it).

1. Header: `key=value` lines, then a line `---`.

   | Key | Value | Read by formal models |
   |---|---|---|
   | `version` | `master` or `eg` | selects the model variant |
   | `enable` | 0 or 1 | yes |
   | `fips_force_en` | 0 or 1 | yes |
   | `fips_force` | 0 or 1 | yes |
   | `reseed_interval` | decimal or `0x` hex, 32 bits | yes |
   | `lc_hw_debug_en` | 0 or 1 (life-cycle debug enable on) | no (data tools only) |
   | `inst` | index of the observed hardware port (v1: 0) | no |

   Unknown keys are an error. A missing key takes the default of `tools/csrng_trace.py:
   CFG_DEFAULT` (`enable=1`, `fips_force_en=0`, `fips_force=0`, `reseed_interval=0xffffffff`,
   `lc_hw_debug_en=0`, `inst=0`).

2. Body: one line per clock cycle, fields separated by single spaces.

   ```
   <req_valid> <req_ready> <req_bus> <rsp_ack> <rsp_sts> <gb_valid> <gb_ready> <gb_fips> <gb_tag> <es_req> <es_ack> <es_fips> [<c1> <c2>] [| <gb_bus> <es_bits>]
   ```

   | Field | Format | Convention when its qualifier is 0 |
   |---|---|---|
   | `req_bus` | 8 hex digits | writer emits `00000000` when `req_valid = 0` |
   | `rsp_sts` | one digit 0..7 | the pin value in every cycle, acknowledged or not |
   | `gb_fips` | 0 or 1 | the pin value in every cycle |
   | `gb_tag` | one digit 0..7 | 0 when `gb_valid = 0` |
   | `es_fips` | 0 or 1 | writer emits 0 when `es_ack = 0` |
   | `c1`, `c2` | checker-side columns; defined in `INTERFACE_CHECKER.md`; the oracle ignores them | |
   | `gb_bus` | 32 hex digits or `-` | concrete data; present after `|`; ignored by formal models |
   | `es_bits` | 96 hex digits or `-` | concrete seed; present after `|`; ignored by formal models |

   A pin that carries an unknown value in simulation is written as 0. The writer counts such
   substitutions per column and stores the counts in a trailing comment line `# x_subst=...`.

3. Lines starting with `#` are comments.

## 7. Documentation relevant to the slice

Line numbers are those of the vendored files. The oracle author reads the whole of each listed
file; this table is a map, not a restriction.

| Topic | `master` | `earlgrey_1.0.0` |
|---|---|---|
| Overview, standard referenced, no derivation function | `README.md` | `README.md` |
| Working state: counter, active bit, compliance bit | `doc/theory_of_operation.md` "Working State Values" (`:54-102`) | same section (`:53-101`) |
| Application interface, command format | "Application Interface", "General Command Format" (`:112-140`) | (`:111-140`) |
| Header fields `acmd`, `clen`, `flag0`, `glen` | "Command Header" (`:141-197`) | (`:141-196`) |
| Commands, seed selection by `flag0` and `clen` | "Command Description" (`:198-285`) | (`:197-283`) |
| Acknowledgement and status | "Command Response" (`:286-296`) | (`:284-294`) |
| `genbits` bus and FIPS flag | "Generated Bits (`genbits`) Interface" (`:328-341`) | (`:295-308`) |
| Valid/ready rules | "Handshaking signals" (`:342-355`) | (`:309-322`) |
| Waveforms: Instantiate, Reseed, Generate, Update, Uninstantiate, entropy source interface | "Waveforms" (`:356-453`) | (`:323-418`) |
| Features outside v1, to know what is excluded | "Halting Instances", "Saving and Restoring the Internal State", "Aborting Generate Commands" (`:297-327`) | not present |
| Enable order, deterministic and non-deterministic mode | `doc/programmers_guide.md` (`:5-31`) | `doc/programmers_guide.md`, same sections |
| Registers `CTRL`, `RESEED_INTERVAL`, `RESEED_COUNTER`, `SW_CMD_STS.CMD_STS` (status encodings), `FIPS_FORCE`, `HW_EXC_STS` | `doc/registers.md`, `data/csrng.hjson` | same files |
| Signals and types | `doc/interfaces.md` | `doc/interfaces.md` |

## 8. Rules carried over from the PWM and PATTGEN work

1. Behaviour on which the documentation is silent is never reported as a violation
   (`AGENTS.md` L5).
2. The scenario states what it excludes. A requirement that needs an excluded behaviour
   (Section 3.2, last paragraph) is recorded in `requirements.md` and marked "not judged in v1".
3. No result is claimed until the oracle has been calibrated against the unmodified RTL of the
   version concerned and the trace has been replayed on the real, unmodified UVM classes
   (`AGENTS.md` L3, L4). For this target the calibration is by simulation.
4. A change to this file invalidates the oracle, the checker ports, the trace tool and the
   replay engine. It is changed only with the lead's agreement.

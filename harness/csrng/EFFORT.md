# CSRNG scenario v1: effort estimate and recommendation

Date: 2026-11-24. Access: checker side; not to be read by the oracle author. All figures are
estimates in agent working days. They are scaled from the PATTGEN target (replay engine with
one three-line patch, 476 checker lines) and corrected by what the phase 1 probes cost
(`INTERFACE_CHECKER.md` Section 7). No figure is a measurement of this target.

## 1. Estimate per builder

| Builder | Deliverables | Days | Confidence |
|---|---|---|---|
| A. Oracle (documentation only) | `spec_csrng/`: `requirements.md`, `ambiguities.md`, `silent_defaults.md`, `csrng_spec_oracle.sv`, Python twin, `INDEPENDENCE_LOG.md`; two documentation versions | 2 to 3 | high |
| B. Checker port | `checker_models/csrng/`: SystemVerilog port of monitor and scoreboard control for one hardware instance, both versions; Python twin; `sva_err`, `seq_err`, `scn_oob` modules; `FIDELITY.md` | 3 to 5 | medium |
| C. Infrastructure | `tools/csrng_trace.py` with the data labeller; `rtl_harness/csrng/` for both versions; `harness/replay_csrng/` for both versions; validation records | 7 to 10 | low to medium |
| Lead | Product machine `harness/formal_csrng/`, witness concretisation, mutants, audits | 2 to 3 | medium |
| Total | | 14 to 21 | |

`docs/TARGET_SURVEY.md` Section 6 gave 10 to 15 days for the control-conformance class. The
difference is builder C: the survey did not size the RTL harness, the data labeller, or the
Verilator defects found in phase 1.

## 2. Hardest parts

### 2.1 Builder A

1. Separating requirement from illustration. Most timing content of the documentation is in
   waveforms; each waveform feature (a low cycle between words, the position of the
   acknowledgement) needs a decision: requirement, silent default, or nothing.
2. `csrng_req_ready` during a command. The text says the interface "does not accept further
   commands"; whether that constrains the design's ready or the requester is an ambiguity.
3. The FIPS flag after a deterministic Instantiate and a seeded Reseed (`HYPOTHESES.md` C1).
   A literal reading is expected to disagree with the RTL; the entry must be an ambiguity with
   both readings, not a requirement.
4. The two versions differ in the documented statuses (`INVALID_GEN_CMD`, `GEN_ABORTED`,
   halting). The `earlgrey_1.0.0` text on the entropy interface is one waveform.
5. Refraining from liveness properties and from any latency bound.

### 2.2 Builder B

1. The monitor's `fork ... join_any` (item written at the handshake or at the `glen`-th rising
   edge, status sampled then). The port is wrong if it waits for the acknowledgement.
2. Rising-edge detection on the sampled value, including the corner cases Q3 and Q4.
3. The blocking seed wait and the unbounded item fifo behind it; a bounded fifo needs a stated
   bound and an overflow flag.
4. `hist_ok`: the one piece of the port that is not a transcription of checker code. Its rules
   are in `INTERFACE_CHECKER.md` Section 4 and are validated only by replay with concrete data.
5. Version differences (`INTERFACE_CHECKER.md` Section 2, second table); the error-status
   branches matter only for `scn_oob[0]` traces and still have to be exact.
6. The port cannot be validated before builder C delivers a replay engine. The Python twin is
   written first and compared in bulk.

### 2.3 Builder C

1. **RTL harness: not attempted in phase 1.** CSRNG instantiates the AES cipher core, `prim`
   FIFOs, counters, sparse FSM flops, `tlul` and life-cycle types. `hw/ip/aes/rtl`,
   `hw/ip/lc_ctrl/rtl`, `hw/ip/entropy_src/rtl` are outside the sparse checkout and are fetched
   per commit, twice. The harness needs a TL-UL driver for the start-up writes, a requester, a
   genbits sink with programmable ready, an entropy responder, and a tap on
   `u_csrng_core.cmd_arb_idx_q`. Estimate 3 to 4 days of the 7 to 10. If one version does not
   simulate under Verilator 5.050, that version has no calibration and no escape or false alarm
   is reported for it (`AGENTS.md` L4).
2. **Replay engine patches.** Four patches are needed for `master`
   (`INTERFACE_CHECKER.md` Section 8.2), two of them inside `csrng_scoreboard.sv`. Each needs an
   exact-diff check in the build, as in `harness/replay_pattgen/`. `earlgrey_1.0.0` was not
   compiled; its patch set is unknown.
3. **Runtime stability.** The unpatched monitor crashes the Verilator runtime in most runs and
   passes in some (`INTERFACE_CHECKER.md` Section 7, probe B0). A run that passes on an engine
   with a memory-safety defect is not evidence. The engine must show zero crashes over its whole
   validation set, and every verdict must be reproduced twice.
4. **Silently dead monitor.** In four probe builds the command-bus monitor saw no clocking
   event and reported nothing (`INTERFACE_CHECKER.md` Section 7.2). A dead monitor makes every
   trace look like an escape. The liveness self-check of that section is mandatory, and its
   cause should be found before results are published.
5. **Sampling.** Q2 of `INTERFACE_CHECKER.md` Section 6 (clocking-block sampling of pins that
   change at the clock edge) decides on which edge the replay bench drives pins. PATTGEN needed
   a dedicated record (`harness/replay_pattgen/SAMPLING.md`); the same is required here.
6. **Data labeller.** A third CTR_DRBG. Byte and word order of seed, additional data and
   generated words must match the RTL and the scoreboard. One instance agreed with the
   scoreboard on one block in phase 1; additional data, Reseed, Update and both life-cycle
   constants are untested.
7. **Build time.** 150 to 280 s per build, about 3400 generated C++ files, one binary of about
   46 MB per version. With two heavy processes allowed on the shared machine, a patch iteration
   costs 5 minutes.
8. **Layer L2.** Whether Verilator evaluates the `push_pull_if` assertions is not established;
   a hand-written equivalent may be needed and must be labelled.

### 2.4 Lead

1. The product machine has no RTL. Every witness is a free-pin trace. RTL reachability is
   argued per class by a mutant or by an unmodified-RTL trace; PWM and PATTGEN had `conf_rtl`
   and `pg_conf_rtl` for this, CSRNG does not.
2. The free input `arb_idx` produces a blinding witness for every later violation
   (`HYPOTHESES.md` H9). Runs need the assumption switch `A_ARB`.
3. Mutants for H1, H2, H3, H6, H10 are small edits of `csrng_cmd_stage.sv` and
   `csrng_core.sv`; they depend on the RTL harness.

## 3. What phase 1 established about feasibility

| Question | Answer | Evidence |
|---|---|---|
| Does the real AES reference model link and run under Verilator 5.050? | Yes, both versions | probe A |
| Does the real monitor run? | Yes for `master`, with two patches outside the monitor file (type spelling in `push_pull_agent`, one task in `csrng_if.sv`) | probes B, B0, D |
| Does the real scoreboard elaborate and run with the real model? | Yes for `master`, with two three-line patches inside `csrng_scoreboard.sv`. One scripted stream: the correct word is accepted, a one-bit error is rejected by the real data comparison, 5 of 5 runs each | probe C |
| Is the replay runtime trustworthy as built? | Not yet. Two defects were met: a deterministic crash in nested `disable fork` (patched away) and a monitor that silently received no clocking events until the bench referenced its clocking block statically (cause unknown) | probes B0, D, B, C, F |
| Does `earlgrey_1.0.0` run? | Not established | none |
| Does the RTL simulate? | Not established | none |
| Is the formal problem small? | Yes: counters of at most 12 bits, tags of 3 bits, no datapath; depth 40 at the reference bounds. Not run. | `SCENARIO.md` Section 6.4 |

## 4. Recommendation

**Proceed with the three builders now, on scenario v1 as specified, with a replay-first
schedule and two gates.** The slice is not reduced: it is already one interface, no reset, no
disable, no TL traffic. A replay-only study is not recommended as the plan, and it is the
fallback if gate G2 fails.

Reasons:

1. The oracle and the checker port are cheap (5 to 8 days together) and independent of the
   risky component.
2. Seven of the ten hypotheses (H1, H2, H3, H5, H6, H7, H8) are decided by a replay of one
   hand-written trace each. They need the trace tool and the replay engine, not the product
   machine. They are scheduled first.
3. The formal search then answers what replay cannot: whether further classes exist inside the
   bounds, in both directions, and with which `scn_oob` flags.

Gates:

| Gate | Condition | When | If it fails |
|---|---|---|---|
| G1 | Replay engine for `master`: a legal stream of at least three commands, with seeds, additional data and a Generate of `glen >= 2`, is accepted with the correct data and rejected with one flipped bit; the monitor liveness self-check passes; zero crashes in 100 runs. Phase 1 reached this for one stream without additional data and `glen = 1` | Builder C, first 2 days | Stop the target; report the Verilator defects |
| G2 | RTL harness: at least one version produces a canonical trace of a legal stream, the labeller assigns tag = index to every word, and the trace replays with `chk_err = 0` | Builder C, day 5 | Without an RTL simulation there is no calibration and no mutant. The target is reduced to a replay-only study of checker behaviour on hand-written traces, reported as mechanism findings, with no escape and no false-alarm claim (`AGENTS.md` L4) |
| G3 | `earlgrey_1.0.0` replay engine passes G1 | Builder C, day 7 | Results are reported for `master` only; the prior-art comparison at `earlgrey_1.0.0` is not made |

Order of work:

1. Builder C: `tools/csrng_trace.py` (format only) and the `master` replay engine to gate G1.
2. Builders A and B in parallel from day 1.
3. Builder C: RTL harness for `master` (gate G2), then `earlgrey_1.0.0` (gate G3), then the
   labeller validation.
4. Lead: replay experiments for H1 to H8 on hand-written traces; product machine; mutants.
5. Independent audit of each deliverable before use (`AGENTS.md` Section 3.4).

## 5. Limits of what v1 can claim

1. No statement about the software instance, about disable, reset, alerts or two concurrent
   instances.
2. No statement about data correctness beyond "word `i` equals block `i`".
3. No formal statement about the RTL. Every escape is "accepted by the checker on a trace that
   violates the documentation, produced by mutant M of the RTL", or "free-pin only".
4. Error-status behaviour (H4) is outside the regression and is reported as such.
5. The classes under test are compiled with the patches of `INTERFACE_CHECKER.md` Section 8.2.

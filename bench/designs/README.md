# ScoreboardBench: designs beyond OpenTitan

Date: 2026-12-20. Status: feasibility assessments by three subagents and one target admitted by
the benchmark author. **No independent audit of any assessment** (`AGENTS.md`, L6): nothing in
the subdirectories is a source for a claim until audited. The scripts were run in a work
directory outside the repository (`$WORK`); `$REPO` is the repository root.

## 1. State per design

| Design | Upstream, pin, licence | State | Record |
|---|---|---|---|
| simpleadder (UVM tutorial) | `sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072`; Sigasi fork `b198979`; no licence file (fetched, not redistributed) | **Admitted**: two F1 instances (a third withdrawn after `bench/AUDIT_06_simpleadder.md`), grader `bench/graders/ip_simpleadder.py`, validation `bench/validation/simpleadder/` (5 references pass, 7 controls fail on the intended row) | `docs/RESULTS_E11.md`; `bench/validation/simpleadder/README.md` |
| Crossbar (`yuravg/uvm_tb_cross_bar`) | `c2a7f001`, MIT; the specification is a one-page PDF of a third party that the MIT grant may not cover | Assessed. Builds unmodified; 7 escapes and 3 false alarms replayed on the original monitor and scoreboard classes (verdict: the `PASSED` line, since every message is `uvm_info`); a deadlock of the reference RTL on legal stimulus | `crossbar/REPORT.md` |
| SyoSil scoreboard library (`uvm_syoscb` 1.0.3.0) | Mirror `yuravg/uvm_syoscb@c84b69f`, Apache-2.0; the vendor tarball refused automated download | Assessed. One library patch needed for Verilator (associative-array iteration; semantics preserved by the standard). Escapes, false alarms and crashes on the MD5 hash queues: last 8 packed bits never compared; duplicate items desynchronise the ordering index; `max_queue_size` set before build is reset | `syoscb/REPORT.md` |
| CVDP (NVIDIA) | Dataset `nvidia/cvdp-benchmark-dataset@5b807d9` (v1.1.0), CC BY 4.0 for non-code and Apache-2.0 for code, two families without a licence; harness `NVlabs/cvdp_benchmark@b78edfa` | Assessed. No UVM checker in 872 problems; the cocotb checkers run were escaped, and one reference design violates its own specification. Proposed use: designs, specifications and buggy variants of category cid013 with UVM checkers written for them; CVDP scores as a capability calibration | `cvdp/REPORT.md` |

## 2. Conditions before admission

1. Crossbar: verdict from the `PASSED` line; race-free drivers by factory override; stimulus
   filtered against the reference deadlock; a paraphrased specification shipped instead of the PDF.
2. SyoSil: the Verilator patch carried in the replay build; answer keys regenerated for the final
   item type; the multi-scoreboard wrapper is untested.
3. CVDP: a UVM checker per chosen design, written and audited before any instance is built.
4. Every assessment: an independent audit (L6).

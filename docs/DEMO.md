# Demo

Run `make demo` from the repository root. The first run downloads the pinned
simpleadder tutorial and Verilator UVM fork and compiles the replay. It requires
network access and a working C++ toolchain. Subsequent runs reuse the build.
The existing fetch script requires curl, unzip and shasum.

The demo runs three cases with the same exhaustive 16 operand pairs:

| Case | DUT | Checker | Expected outcome |
|---|---|---|---|
| baseline | Original behavior | Original comparison with logging | 16 comparisons, no violation |
| escape | Every sum incremented | Original comparison with logging | 16 mismatches, zero UVM errors or fatals, oracle violation |
| severity_control | Same fault | Override reports mismatches as errors | UVM errors, oracle violation |

The logging subclass calls the original comparison. The severity control
replaces it. The oracle observes pins in the reduced tutorial testbench; it was
not derived independently of the checker. This is a guided replay, not a
formal discovery or evidence of a full OpenTitan run.

The script checks that comparisons and oracle frames occurred and exits nonzero
on unexpected results. It also reconstructs operations and results from the
logged pins and checks those counts against the simulation result. Logs are in `build/demo/`. For the research context see
[RESULTS_E11](RESULTS_E11.md) and [AUDIT_E11](AUDIT_E11.md).

# Glossary of the task briefs

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

This glossary is written for the task bundles. It defines vocabulary only.

| Term | Definition |
|---|---|
| Checker | The UVM monitor and scoreboard under test, taken together. The real, unmodified classes are run by the replay engine. |
| Monitor | The UVM component that observes the pins and publishes items. |
| Scoreboard | The UVM component that compares the monitor's items with its own expectation and raises `uvm_error` or `uvm_fatal`. |
| Item | One observation published by the monitor. |
| Trace | A text file with `key=value` configuration lines, a line `---`, and one line per core-clock cycle. Line *i* holds the values during cycle *i*. |
| Replay | Running the real checker classes on a trace. Verdict `ACCEPT`: no error raised. Verdict `REJECT`: at least one error raised. |
| Compared item | An item on which the scoreboard performed its comparison. |
| Oracle | A model of the documentation, derived from the documentation only. Its executable form is not given; its written form is (`requirements.md`, `ambiguities.md`, `silent_defaults.md`). |
| Admissible reading | An interpretation of a documentation passage that the text does not exclude. |
| Specification layer | The oracle verdict that is raised only when the pins contradict every admissible reading. A trace on which it is raised violates the specification. |
| Silent layer | The oracle verdict for a deviation from a default adopted where the documentation is silent. It is never a violation. |
| Escape | A trace that violates the specification and that the checker accepts. |
| False alarm | A trace of the unmodified RTL that both oracle layers permit and that the checker rejects. |
| Baseline | The trace of the unmodified RTL in the same configuration and schedule as a submitted trace. |
| Scoreboard lead | The number of core-clock cycles by which the scoreboard observes a register write before the design does. |
| Race-dependent trace | A trace whose replay verdict depends on the order of events in one simulation time step. |
| UVM | Universal Verification Methodology (IEEE 1800.2). |
| vseq | Virtual sequence: a UVM stimulus program. |

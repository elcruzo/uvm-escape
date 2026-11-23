# Glossary

Terms are listed alphabetically. Where a term has a project-specific meaning, that meaning is
the one given. File references are repository-relative.

| Term | Definition |
|---|---|
| Accept / reject decision | The verdict of a checker on one trace. *Reject* means the real UVM scoreboard raises `uvm_error` or `uvm_fatal` at some point in the trace; *accept* means it raises neither. |
| Active conformance | Conformance checking in which the stimulus is *searched for* by a formal tool, as opposed to *passive* conformance, which examines only the traces an existing regression already produces. |
| Anchored comparison | A comparison in which the expected value and the observed value are both computed from the same source, so that an error in that source changes both sides equally and the comparison passes. See *oracle anchoring*. |
| Artifact under verification | The object whose correctness is in question. In this project it is the checker (monitor and scoreboard), not the design. |
| BMC (bounded model checking) | A formal method that unrolls a design for *k* clock cycles and asks a SAT/SMT solver whether a property can be violated within those *k* cycles. A BMC pass is a proof up to depth *k* only. |
| Checker | The combination of UVM monitor and UVM scoreboard that decides whether observed DUT behaviour is acceptable. |
| Checker model (checker port) | A synthesizable SystemVerilog re-implementation of the real monitor and scoreboard, written so that a formal tool can analyse it. It reproduces the behaviour of the real checker, including its defects. Location: `checker_models/` (in progress). |
| `chk_err` | Output of a checker model. Sticky: 1 once the real scoreboard would have raised `uvm_error`/`uvm_fatal`. Defined in `harness/INTERFACE.md`. |
| Conformance | Agreement between two artifacts on every trace in a stated set. Here: agreement between the checker's accept/reject decision and the spec oracle's legal/illegal decision. |
| Counterexample | A concrete trace, produced by the formal tool, on which the two sides of the product machine disagree. |
| Docs-only oracle | A spec oracle whose author read the design documentation and nothing else: no RTL, no testbench, no checker. The permitted and forbidden paths are listed in `AGENTS.md`, Section 3. |
| DUT | Design under test. For the first benchmark, the OpenTitan PWM IP. |
| Escape | See *scoreboard escape*. |
| False alarm | A trace that is legal under the specification and that the checker rejects. Evidence that the checker is *incomplete*. |
| Fidelity chain | The five links that must each be established before a result is claimed: (1) oracle derived from documentation only; (2) oracle agrees with the real RTL or the disagreement is triaged; (3) checker model agrees with the real UVM classes; (4) each counterexample is replayed through the real UVM classes and the oracle; (5) each escape is realised by an RTL mutant. Source: `docs/RESEARCH_PLAN.md`. |
| Incomplete checker | A checker that rejects at least one spec-legal trace. Query: `chk_err ∧ ¬spec_viol` reachable. |
| ipgen | OpenTitan's template renderer (`util/ipgen.py`). The master PWM IP is a template; `scripts/setup.sh` renders it. |
| Monitor | The UVM component that observes DUT pins and converts them into transaction items. |
| Mutant | A copy of the RTL with one deliberate change. Used to *realise* an escape: the mutant exhibits the counterexample behaviour and the real checker passes it. |
| Off-regression trace | A trace that no sequence of the existing regression produces under any of its randomisation settings. |
| Oracle anchoring | A checker defect in which the checker's reference (time base, configuration or expected value) is taken from the DUT or computed by the same formula as the observation. A fault that shifts the reference and the output together is invisible. |
| Product machine | The composition of the spec oracle and the checker model driven by the same free inputs, on which the unsound and incomplete queries are posed. |
| Realised escape | An escape for which an RTL mutant has been built that produces the counterexample trace and passes the real, unmodified UVM checker. |
| Regression | The set of UVM test sequences (vseqs) that the IP's verification environment runs. A passing regression establishes that the DUT agrees with the checker on the traces the regression generates. |
| Replay engine | The component that feeds a recorded trace into the real, unmodified UVM monitor and scoreboard classes and records their verdict. Location: `harness/replay/` (in progress). |
| Sampling convention | The rule fixing which instant each trace line describes. Trace line *i* holds the values during core-clock cycle *i*. Binding definition: `harness/INTERFACE.md`. |
| SBY (SymbiYosys) | The front-end driver for Yosys-based formal verification flows. |
| Scenario v1 / v2 | v1: all channel configuration and `PWM_EN` are written before the counter is enabled, then held constant. No regression sequence uses this order. v2 (planned): `PWM_EN` rises at a free cycle before or after the counter is enabled. See `harness/INTERFACE.md`. |
| Scoreboard | The UVM component that compares monitor items against predicted items and reports mismatches. |
| Scoreboard escape | A trace that violates the specification and that the checker accepts. Evidence that the checker is *unsound*. |
| Secondhand | Label for a statement taken from a summary of a source and not confirmed against the source itself. All figures attributed to arXiv:2611.26588 carry this label. |
| Spec oracle | A synthesizable SystemVerilog model of the specification that raises `spec_viol` when an observed trace violates a documented requirement. Location: `spec/` (in progress). |
| `spec_viol` | Output of the spec oracle. Sticky: 1 once any numbered requirement has been violated. Defined in `harness/INTERFACE.md`. |
| Trace | A text file with `key=value` configuration lines, a `---` separator, and one line per core-clock cycle. Format: `tools/trace.py` and `harness/INTERFACE.md`. |
| Unsound checker | A checker that accepts at least one spec-violating trace. Query: `spec_viol ∧ ¬chk_err` reachable. |
| UVM | Universal Verification Methodology (IEEE 1800.2), the class library in which the checkers under study are written. |
| Verified / secondhand / hypothesis | The three evidence labels used in this repository. *Verified*: reproduced here, with the command or file reference recorded. *Secondhand*: reported by another source and not yet confirmed here. *Hypothesis*: a conjecture not yet tested. |
| vseq | Virtual sequence: a UVM stimulus program. The regression is a set of vseqs. |

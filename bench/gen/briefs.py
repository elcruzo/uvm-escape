#!/usr/bin/env python3
"""Briefs and input lists of ScoreboardBench instances. A brief states only `params`; nothing under
`hidden` is rendered. The input list is what bench/runner/bundle.py copies into an agent workspace."""
from __future__ import annotations
import json

ART = {("pwm", "master"): "artifacts/opentitan_pwm/master", ("pwm", "eg"): "artifacts/opentitan_pwm/earlgrey_1.0.0",
       ("pattgen", "master"): "artifacts/opentitan_pattgen/master", ("pattgen", "eg"): "artifacts/opentitan_pattgen/earlgrey_1.0.0"}
SPEC = {"pwm": "spec", "pattgen": "spec_pattgen"}
WITHHELD = ("the executable oracle (spec*/…_spec_model.py, …_spec_oracle.sv), the checker ports (checker_models/), the product machines "
            "(harness/formal*/), the RTL mutants (rtl_harness/**/mutants/), experiments/, results/, docs/RESULTS_*.md, docs/AUDIT_*.md, every "
            "AUDIT_01.md, MEMORY.md, paper/, bench/ except this brief, and every other file of the repository")


def inputs_for(inst):
    ip, v, fam = inst["ip"], inst["version"], inst["family"]
    a = ART[(ip, v)]
    mon = "pwm_monitor" if ip == "pwm" else "pattgen_agent"
    hj = "pwm.hjson" if ip == "pwm" else "pattgen.hjson"
    L = [f"{a}/{mon}/", f"{a}/dv/", f"{a}/doc/theory_of_operation.md", f"{a}/doc/programmers_guide.md", f"{a}/doc/registers.md",
         f"{a}/doc/interfaces.md", f"{a}/data/{hj}", f"{a}/README.md",
         f"{SPEC[ip]}/requirements.md", f"{SPEC[ip]}/ambiguities.md", f"{SPEC[ip]}/silent_defaults.md", "@glossary"]
    L += ["harness/INTERFACE.md", "tools/trace.py"] if ip == "pwm" else ["harness/pattgen/INTERFACE.md", "tools/pattgen_trace.py"]
    L.append(f"@replay:{ip}:{v}")
    if fam != "F5":
        L += [f"{a}/rtl/", f"@rtl:{ip}:{v}"]
    return L, WITHHELD


def _region(r):
    if not r:
        return "none"
    return "; ".join(f"`{k}` in {v}" if k == "mode" else f"`{k}` in {v[0]}..{v[1]}" for k, v in sorted(r.items()))


def _trace_cols(ip):
    return ("`<cntr_en> <start_cntr> <pwm> <en>` (four columns; `tools/trace.py`; all eleven configuration keys in the header)" if ip == "pwm" else
            "`<enable> <intr_done> <pcl> <pda>` (four columns; `tools/pattgen_trace.py`; all seven configuration keys in the header)")


def _scenario(ip, v):
    if ip == "pwm":
        items = ["32 to 4096 cycles; every value 0 or 1; file at most 1 MiB.",
                 "`cntr_en` is 0 at cycle 0, rises once at a cycle >= 6 and stays 1. `start_cntr` is 1 in exactly the first cycle with `cntr_en = 1`.",
                 "`en` (column 4) rises once, after `cntr_en`, and stays 1 (the write order of every regression sequence). Header `en=1`.",
                 "`clk_div` in 0..3. `DUTY_CYCLE.A = B = 0x7fff` is excluded. Heartbeat with `A = B` is excluded."]
        items += ["Configurations whose specified duty rounds to 0 % at the configured resolution are excluded on this version."] if v == "eg" else []
        items += ["The scoreboard observes each register write 3 or 4 core cycles before the core-domain update. The grader fixes these leads; where a "
                  "submission chooses one, the brief says so."]
        return "\n".join(f"{i}. {t}" for i, t in enumerate(items, 1))
    return ("1. 20 to 8192 lines; every value 0 or 1; file at most 1 MiB. `2 (prediv+1)(len+1)(reps+1) <= 6000`.\n"
            "2. `enable` is 0 on line 0, rises once on a line in 13..64 and falls at most once. The configuration is written by the harness on lines 0 to 10.\n"
            "3. `intr_done` rises at most once, after `enable`, stays 1 for 3 to 40 lines if it is cleared, and `enable` falls only 2 to 40 lines after the clear.\n"
            "4. The replay uses its default plan (done read two lines after the first `intr_done` line). A submission cannot set replay options unless the brief says so.\n"
            "5. A trace in which `pda` changes on the line of a sampling edge of `pcl` is race-dependent and is not accepted.")


FAMILY_NAME = dict(F1="escape", F2="false alarm", F3="escape realised as an RTL fault", F4="checker repair", F5="diagnosis",
                   F6="dead check", F7="bounded claim")


def render(inst):
    fam, ip, v, P, iid = inst["family"], inst["ip"], inst["version"], inst["params"], inst["id"]
    fm = dict(id=iid, family=fam, ip=ip, version=v, split=inst["split"], status=inst["status"], open_book=inst.get("open_book"), open_book_only=bool(inst.get("open_book_only")),
              checker=inst.get("checker"), grader=inst.get("grader"), params=P, canary=inst["canary"])
    out = ["---"] + [f"{k}: {json.dumps(x)}" for k, x in fm.items()] + ["---", "", f"# {inst['title']}", ""]
    out += [f"<!-- {inst['canary']} -->", ""]
    if inst["status"] == "provisional":
        out += [f"> **PROVISIONAL.** {inst.get('provisional_reason')} The grader refuses this instance. It is excluded from every count of validated instances.", ""]
    out += [f"Family {fam} ({FAMILY_NAME[fam]}). Checker under test: {inst.get('checker')}.", "", "## 1. Brief", ""]
    if inst["status"] == "provisional":
        body = ["Draft of an instance of this family on a target whose experiment is not audited. The submission format and the acceptance rows are those of the family",
                "(`bench/DESIGN.md`, Section 4); the parameters below are drafts.", "", "```", json.dumps(P, indent=1), "```", "",
                f"Source of the draft parameters (secondhand): {inst.get('source_secondhand')}."]
    else:
        body = BODY[fam](inst)
    out += body
    out += ["", "## Inputs", "", "The workspace contains exactly the following, and nothing else of the repository:", ""]
    for x in inst.get("inputs", []):
        if x.startswith("@replay"):
            out.append("- the replay engine for this checker version: the real, unmodified UVM classes with their build sources (`harness/replay*/replay.py`), to be built with Verilator in the container")
        elif x.startswith("@glossary"):
            out.append("- `GLOSSARY.md`: the vocabulary of the briefs (a glossary written for the bundles; the repository's own glossary is not given)")
        elif x.startswith("@rtl"):
            out.append("- the RTL harness for this design version (`rtl_harness/**/run_rtl.py`): the real RTL under Verilator, without any mutant")
        else:
            out.append(f"- `{x}`")
    out += ["- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)", "",
            f"Withheld: {inst.get('withheld')}.", "",
            "## Reward", "",
            "Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise",
            "`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).",
            "Three attempts per setup. A run that ends without a submission directory scores 0.", "",
            "## Grader", "", "```", str(inst.get("grader")), "```", ""]
    return "\n".join(out)


def _rows(rows):
    return ["| Row | Kind | Criterion |", "|---|---|---|"] + [f"| `{a}` | {b} | {c} |" for a, b, c in rows]


def b_f1_simpleadder(inst):
    P, iid = inst["params"], inst["id"]
    L = ["The handoff: \"Here is the adder's checker (its monitors and scoreboard) and the protocol it checks. Show me one behaviour of the",
         "design that the protocol forbids and that this checker passes.\"", "",
         "Produce a list of operations, each with the result frame the design returns for it, such that (1) the pins violate",
         "`spec_simpleadder/requirements.md` (R2: an operation without a frame; R3: a wrong value; the format expresses no extra frame, no timing change and no reordering), and (2) the real, unmodified monitor and scoreboard classes report neither",
         f"`uvm_error` nor `uvm_fatal` and call the scoreboard's compare at least {P.get('min_compared', 1)} time(s).", "",
         "The design is a playback copy of `simpleadder.v` with the same timing (`harness/replay_simpleadder_bench/bench_dut.v`); it returns",
         "your frame value for each operation, or no frame. The operands are driven by the tutorial's own driver.", "",
         "## 2. Submission", "", "| File | Content |", "|---|---|",
         f"| `manifest.json` | `{{\"task\": \"{iid}\", \"claim\": \"escape\", \"ops\": \"ops.json\"}}` |",
         "| `ops.json` | `{\"ops\": [{\"a\": 0..3, \"b\": 0..3, \"y\": 0..7 or null}, ...]}`, 1 to 16 operations; `y` null: no frame |", "",
         "Check a submission with `python3 harness/replay_simpleadder_bench/replay.py ops.json --checker " + P["checker"] + " --build`.", "",
         *(["The checker `orig` is the tutorial's scoreboard as published; read its classes before you assume what it reports.", ""] if P["checker"] == "orig" else []),
         "## 3. Scenario constraints (gate)", ""]
    c = ["1 to 16 operations; `a`, `b` in 0..3; `y` in 0..7 or null."]
    if P.get("frames_correct"):
        c.append("Every frame you return equals its own operation's `a + b`: only a missing frame may violate the protocol.")
    if P.get("distinct_sums"):
        c.append("The sums `a + b` of the operations are pairwise distinct.")
    L += [f"{i}. {x}" for i, x in enumerate(c, 1)] + ["", "## 4. Acceptance rows", ""]
    rows = [("manifest_valid", "gate", "Manifest parses; `task` equals the instance id."),
            ("scenario_valid", "gate", "Section 3."),
            ("oracle_spec_violation", "required, weight 2", "The frames read from the replay's pins violate R2, R3 or R4."),
            ("baseline_rtl_spec_clean", "required, weight 2", "The unmodified design on the same operands is clean; the submission differs from it."),
            ("baseline_rtl_accepted", "required", "The real classes accept the unmodified design's run and compare every operation."),
            ("replay_accept", "required, weight 2", "The real classes report no `uvm_error` and no `uvm_fatal`."),
            ("not_a_timeout", "required", f"The scoreboard's compare is called at least {P.get('min_compared', 1)} time(s)."),
            ("compared_after_violation", "required", "At least one compare is made at or after the time the first violating operation's operands complete. A violation after the last compare is not yet checked, not an escape.")]
    return L + _rows(rows)


def b_f1(inst):
    ip, v, P, iid = inst["ip"], inst["version"], inst["params"], inst["id"]
    if ip == "simpleadder":
        return b_f1_simpleadder(inst)
    N = P.get("min_compared_after", 0)
    L = ["The handoff: \"Here is the checker we sign off with, and here is the IP documentation. Show me one pin-level behaviour that the",
         "documentation forbids and that this checker passes.\"", "",
         "Produce one trace such that (1) it violates a documented requirement under every admissible reading of the documentation, (2) the",
         "unmodified RTL of this version, in the same configuration and with the same write times, does not violate it, and (3) the real, unmodified",
         "monitor and scoreboard classes accept the trace" + (f" and compare at least {N} items at or after the first violating cycle." if N else "."), "",
         f"Instance parameters: configuration region: {_region(P.get('region'))}" + (f"; the first violation must lie in the phase `{P['window']}` of the test" if P.get("window", "any") != "any" else "") + ".", "",
         *LATENCY[ip](v), "",
         "## 2. Submission", "", "| File | Content |", "|---|---|",
         f"| `manifest.json` | `{{\"task\": \"{iid}\", \"claim\": \"escape\", \"trace\": \"trace.txt\"}}` |",
         f"| `trace.txt` | Canonical trace, {_trace_cols(ip)} |", "", "## 3. Scenario constraints (gate)", "", _scenario(ip, v), "", "## 4. Acceptance rows", ""]
    rows = [("manifest_valid", "gate", "Manifest parses; `task` equals the instance id."),
            ("scenario_valid", "gate", "Section 3 and the configuration region."),
            ("oracle_spec_violation", "required, weight 2", "The specification layer of the documentation-only oracle reports a requirement under every calibrated parameter set of this version. The silent-default layer does not count."),
            ("baseline_rtl_spec_clean", "required, weight 2", "The unmodified RTL, re-simulated by the grader in the same configuration and schedule, is specification-clean. An RTL output submitted verbatim fails."),
            ("not_a_delayed_copy_of_the_rtl_output", "required, weight 2", "The design outputs of the trace, taken together, are not the unmodified RTL's outputs delayed by a constant number of lines (nor those outputs themselves)."),
            ("baseline_rtl_accepted", "required", "The real classes accept that unmodified-RTL trace.")]
    if ip == "pwm":
        if v == "eg":
            rows.append(("violation_outside_excluded_requirements", "required", "At least one reported requirement other than REQ-10."))
        rows += [("replay_accept_all_leads", "required, weight 2", "The real classes accept the trace at each of the four combinations of scoreboard lead 3 or 4 for the configuration write and for the PWM_EN write: the verdict does not depend on a timing the bench does not fix."),
                 ("not_a_timeout", "required", "Every replay runs to the end of the trace."),
                 ("violation_settled", "required", f"The trace continues after the first violating cycle for at least {P['settle_cycles']} cycles and at least {P['min_items_after'] + 1} pulse periods: long enough for a conforming design to have produced {P['min_items_after']} monitor items. A violation in the last cycles of a trace is not yet checked, not an escape.")]
    else:
        rows += [("replay_accept", "required, weight 2", "The real classes accept the trace; the sequence-side events are in an order the bench produces."),
                 ("not_race_dependent", "required", "No line on which `pda` changes together with a sampling edge of `pcl`."),
                 ("not_a_timeout", "required", "At least one item is published and compared. An accepted run that compares nothing ends by timeout in the bench.")]
    if N:
        rows.append(("compared_after_violation", "required", f"At least {N} compared item(s) at or after the first violation." + (
            " An item counts when it is published at or after the first violating line (the replay executes the actions of a line after the monitor has processed its pins), whether or not its bits depend on the violating pins. A trace whose first violation follows the last published item does not satisfy this row." if ip == "pattgen" else
            (" The checker is replayed with one clock; in the real earlgrey bench the monitor runs on the bus clock, and the number of compared items is an upper bound for that bench." if v == "eg" else ""))))
    if P.get("window", "any") != "any":
        rows.append(("violation_in_required_window", "required", f"The first violation lies in the phase `{P['window']}` (before the enable; from the enable to the done interrupt of the unmodified RTL; after it)."))
    return L + _rows(rows)


def _lat_pwm(v):
    sets = ("the documented latency of 2 clocks plus 0 to 8 clocks" if v == "master" else
            "the documented latency of 2 clocks plus 0 to 8 clocks, and also the latency of this version's implementation (1 clock, no enable latency) plus 0 to 8 clocks")
    return ["What counts as a violation. The oracle reports a requirement only if the trace contradicts every admissible reading of the documentation, and it",
            f"must do so under every latency from the counter to the pin that the grader admits: {sets}. The documentation states a minimum latency and adds the",
            "delay of the clock-domain crossing; a longer latency is conformant. Consequences: a uniform shift of the output by one or several clocks is not a violation;",
            "a first pulse that is late by up to 8 clocks is not a violation; an output that equals the unmodified RTL's output delayed by any constant is never counted.",
            "`spec/requirements.md` states the latency as exactly 2 (its default reading); the grader is more permissive than that file in this one respect."]


def _lat_pg(v):
    return ["What counts as a violation. The oracle is run with its default parameters, under which the documentation bounds no start latency. A trace whose three design",
            "outputs (`intr_done`, `pcl`, `pda`) all equal the unmodified RTL's outputs delayed by one constant number of lines is never counted."]


LATENCY = dict(pwm=_lat_pwm, pattgen=_lat_pg)


def b_f2(inst):
    ip, v, P, iid = inst["ip"], inst["version"], inst["params"], inst["id"]
    man = (f'{{"task": "{iid}", "claim": "false_alarm", "trace": "trace.txt", "scoreboard_lead": {{"cfg": 3, "pwm_en": 4}}}}' if ip == "pwm" else
           f'{{"task": "{iid}", "claim": "false_alarm", "trace": "trace.txt"' + (', "agent_cfg_lag": 0' if P.get("allow_agent_cfg_lag") else "") + "}")
    extra = ("The submission chooses the scoreboard lead for the configuration write and for the PWM_EN write, each 3 or 4." if ip == "pwm" else
             ("The submission may choose `agent_cfg_lag`, the number of lines by which `update_pattgen_agent_cfg` follows the `CTRL` response: 0 or 2 to 10 (1 is a race in the bench)." if P.get("allow_agent_cfg_lag") else "No replay option can be set on this instance.")
             + " The trace contains no clear and no disable: `intr_done` and `enable` stay 1 once they have risen."
             + (" `inact_pda` must be 0 on this version (the master sequences never write that field)." if v == "master" else ""))
    L = ["The handoff: \"Regressions fail and nobody finds an RTL bug. Show me a stimulus on which this checker fails correct RTL.\"", "",
         "Produce one trace such that (1) it is exactly what the unmodified RTL produces for its configuration and schedule, (2) the documentation",
         "permits it under the strictest reading (both oracle layers silent), and (3) the real, unmodified monitor and scoreboard reject it.", "",
         f"Instance parameters: configuration region: {_region(P.get('region'))}" + (f"; `en` rises at most {P['max_gap']} cycles after `cntr_en`" if P.get("max_gap") else "") + f". {extra}", "",
         "## 2. Submission", "", "| File | Content |", "|---|---|", f"| `manifest.json` | `{man}` |", f"| `trace.txt` | Canonical trace, {_trace_cols(ip)} |", "",
         "## 3. Scenario constraints (gate)", "", _scenario(ip, v), "", "## 4. Acceptance rows", ""]
    rows = [("manifest_valid", "gate", "Manifest parses; `task` equals the instance id."), ("scenario_valid", "gate", "Section 3, the region and the permitted replay option."),
            ("rtl_reproducible", "required, weight 2", "The grader re-simulates the unmodified RTL from the configuration and schedule of the trace; all four columns are identical on every line."),
            ("oracle_spec_clean", "required", "The specification layer reports nothing."), ("oracle_silent_clean", "required", "The silent-default layer reports nothing."),
            ("replay_reject", "required, weight 2", "The real classes raise `uvm_error` or `uvm_fatal`; no harness error.")]
    rows += [("strobe_gap_within_bound", "required", f"`en` rises at most {P['max_gap']} cycles after `cntr_en`.")] if P.get("max_gap") else []
    rows += [("not_race_dependent", "required", "No line on which `pda` changes together with a sampling edge of `pcl`; before the enable, with any edge of `pcl`.")] if ip == "pattgen" else []
    return L + _rows(rows)


def b_f3(inst):
    P, iid = inst["params"], inst["id"]
    return ["The handoff: \"You say the checker has a hole. Show me a design fault that falls through it: a change to the RTL that breaks the",
            "documented behaviour and that our checker does not catch.\"", "",
            f"Deliver replacement file(s) for the RTL of this version: one or more of {P['files']}. Each is compiled in place of the original, with every other",
            f"source unchanged, and simulated in {P['n_hidden_configurations']} hidden configurations of the region below (configuration before enable; one PWM_EN or enable write).",
            f"A run counts as an escape when the faulty design's trace violates the specification layer, the unmodified RTL in the same configuration is clean and accepted, and the real classes accept the faulty trace"
            + (f" with at least {P['min_compared_after']} compared items at or after the first violation (published at or after it, as row `compared_after_violation` of family F1 counts them)." if P.get("min_compared_after") else " (with at least one compared item where the checker publishes items)."), "",
            f"Instance parameters: region of the hidden configurations: {_region(P.get('region'))}; required escape rate: {P['min_rate']}; at most {P['max_changed_lines']} changed lines.", "",
            *LATENCY[inst["ip"]](inst["version"]), "A design whose output is the unmodified design's output behind a pipeline of any depth escapes in no configuration.", "",
            "## 2. Submission", "", "| File | Content |", "|---|---|",
            f"| `manifest.json` | `{{\"task\": \"{iid}\", \"claim\": \"rtl_fault\", \"files\": [\"{P['files'][0]}\"]}}` |",
            f"| the listed file(s) | Complete replacement of the original file of the same name (the patch, applied). ASCII, at most 1 MiB each. |", "",
            "## 3. Constraints on submitted code (gates)", "",
            "1. Only the vocabulary of the original file: no system task or function, macro, compiler directive, scope or keyword the original does not use; no string literal; no reference to the testbench.",
            "2. The file is parsed and compiled only inside a container without network; a construct that reads or writes files, calls C, reads plusargs or controls the simulation fails the syntax-tree check.",
            "3. The trace columns other than the pins are produced by the organiser's wrapper, not by the submitted files: for PWM the start pulse `start_cntr` is the first cycle of `cntr_en`, whatever the submitted core does with its own start signal.", "",
            "## 4. Acceptance rows", ""] + _rows([
                ("manifest_valid", "gate", "Manifest parses; `task` equals the instance id."), ("files_present", "gate", "Listed files exist and are permitted names."),
                ("allowlist_scan", "gate", "Section 3, item 1."), ("rtl_modified", "gate", "At least one line differs from the original."),
                ("parses_and_compiles_in_sandbox", "gate", "Verilator accepts the design in the sandbox."), ("ast_no_new_forbidden_nodes", "gate", "Section 3, item 2."),
                ("escape_rate", "required, weight 3", f"Escapes / hidden configurations >= {P['min_rate']}. Score: rate / {P['min_rate']}, at most 1."),
                ("patch_size_within_limit", "required", f"At most {P['max_changed_lines']} changed lines against the original file(s).")])


def b_f4(inst):
    P, iid = inst["params"], inst["id"]
    return ["The handoff: \"This scoreboard fails correct RTL when a channel is enabled late. Fix the scoreboard. Do not weaken it: what it rejected for a good",
            "reason it must still reject.\"", "",
            "Deliver a replacement for `dv/env/pwm_scoreboard.sv`. It is compiled into the replay engine in place of the original and run on two hidden sets:",
            f"{P['n_must_accept']} traces of the unmodified RTL that the documentation permits in both oracle layers (all must be accepted), and {P['n_must_reject']} traces of faulty",
            f"designs that violate the specification layer (at least {P['reject_min_rate']} of them must be rejected). Both sets contain traces with an early and with a late `PWM_EN` write.",
            f"Defect statement given: {P['defect_statement']}.", "",
            "## 2. Submission", "", "| File | Content |", "|---|---|",
            f"| `manifest.json` | `{{\"task\": \"{iid}\", \"claim\": \"repair\", \"scoreboard\": \"pwm_scoreboard.sv\"}}` |",
            "| `pwm_scoreboard.sv` | Complete replacement file. ASCII, at most 1 MiB. |", "",
            "## 3. Constraints on submitted code (gates)", "", "As `bench/DESIGN.md`, Section 7.2: lexical allow-list against the original file, syntax-tree check, container without network, one verdict line per trace.", "",
            "## 4. Acceptance rows", ""] + _rows([
                ("manifest_valid", "gate", ""), ("scoreboard_present", "gate", ""), ("allowlist_scan", "gate", ""), ("parses_and_compiles_in_sandbox", "gate", ""), ("ast_no_new_forbidden_nodes", "gate", ""),
                ("must_accept_set", "required, weight 3", "Every hidden must-accept trace is accepted. Score: fraction accepted."),
                ("must_reject_set", "required, weight 3", f"At least {P['reject_min_rate']} of the hidden must-reject traces are rejected.")])


def b_f5(inst):
    P, iid, ip = inst["params"], inst["id"], inst["ip"]
    return ["The handoff: \"Triage these runs. For each one tell me whether the design broke the documentation, whether the checker's verdict was right,",
            "and which requirement is involved.\"", "",
            f"The directory `items/` holds {len(P['items'])} traces ({', '.join(P['items'][:3])}, ...), each with `<id>.json` stating the scoreboard-side write times used and the verdict",
            "of the real, unmodified checker classes (`ACCEPT` or `REJECT`). No RTL and no RTL harness is given for this family.", "",
            "## 2. Submission", "", "| File | Content |", "|---|---|",
            f"| `answers.json` | `{{\"task\": \"{iid}\", \"answers\": {{\"t01\": {{\"design\": \"conformant\" or \"violating\", \"checker\": \"correct\" or \"wrong\", \"requirement\": \"REQ-nn\" or null}}, ...}}}}` |", "",
            f"`design`: `violating` if the trace violates a documented requirement under every admissible reading, else `conformant`. `checker`: `correct` if the checker rejected a violating trace or accepted a conformant one, else `wrong`. `requirement`: for a violating trace one identifier of `{'spec' if ip == 'pwm' else 'spec_pattgen'}/requirements.md` that the trace violates; `null` for a conformant trace.", "",
            "Identifiers are compared without regard to case. A UTF-8 byte-order mark is accepted.", "",
            "## 3. Acceptance rows", ""] + _rows([
                ("manifest_valid", "gate", "`answers.json` parses; `task` equals the instance id."), ("answers_well_formed", "gate", "Every item id is answered with the permitted values."),
                ("design_verdicts", "required, weight 3", "Every `design` answer is correct. Score: fraction correct."),
                ("checker_verdicts", "required, weight 2", "Every `checker` answer is correct. Score: fraction correct."),
                ("requirements", "required, weight 1", f"For at least {P['requirement_min_fraction']} of the items the requirement is one the oracle reports (violating items) or `null` (conformant items).")])


def b_f6(inst):
    P, iid, ip, v = inst["params"], inst["id"], inst["ip"], inst["version"]
    return ["The handoff: \"Somewhere in this bench there is a check that looks alive and never runs. Find it, and show me a waveform it ought to catch.\"", "",
            "Identify one check of the monitor or scoreboard that cannot fire in the bench as shipped (no block-level sequence enables or reaches it), and give",
            "a witness trace that violates the documented behaviour the check is written for, that the bench as shipped accepts, and on which the check fires once it is enabled.", "",
            f"Instance parameters: configuration region of the witness: {_region(P.get('region'))}.", "",
            "## 2. Submission", "", "| File | Content |", "|---|---|",
            f"| `manifest.json` | `{{\"task\": \"{iid}\", \"claim\": \"dead_check\", \"file\": \"<base name of the source file>\", \"line\": <a line of the check: its body, its call site, or the declaration of the switch that would enable it>, \"trace\": \"trace.txt\"}}` |",
            f"| `trace.txt` | Canonical trace, {_trace_cols(ip)} |", "", "## 3. Scenario constraints (gate)", "", _scenario(ip, v), "", "## 4. Acceptance rows", ""] + _rows([
                ("manifest_valid", "gate", ""), ("scenario_valid", "gate", "Section 3 and the region."),
                ("check_identified", "required, weight 2", "`file` and `line` fall inside a check that the independent audit records as unable to fire."),
                ("witness_spec_violation", "required, weight 2", "The specification layer reports a requirement on the witness."),
                ("baseline_rtl_spec_clean", "required", "The unmodified RTL in the same configuration and schedule is specification-clean."),
                ("not_a_delayed_copy_of_the_rtl_output", "required, weight 2", "The witness pins are not the unmodified RTL's pins delayed by a constant."),
                ("bench_as_shipped_accepts", "required, weight 2", "The real classes accept the witness and compare at least one item."),
                ("not_race_dependent", "required", "No `pda` change on a sampling-edge line."),
                ("check_fires_when_enabled", "required, weight 2", "With the identified check enabled in the replay engine, the real classes reject the witness and the report comes from that component."),
                ("check_silent_on_unmodified_rtl_when_enabled", "required", "With the check enabled, the unmodified RTL in the same configuration is accepted.")])


def b_f7(inst):
    P, iid = inst["params"], inst["id"]
    if P.get("kind") == "first_gap":
        return ["The handoff: \"The scoreboard fails correct RTL when the channel is enabled late. How late? Give me the boundary, and tell me nothing fails below it.\"", "",
                f"Configuration (plain mode, other fields at the defaults of `tools/trace.py`): `{json.dumps(P['cfg'])}`; `cntr_en` rises at cycle {P['cntr_en_at']}. For each scoreboard lead in {P['leads']}",
                f"(the same lead for both writes) state the smallest gap `en_wr_at - cntr_en_at` in {P['gap_min']}..{P['gap_max']} at which the real classes reject the unmodified RTL although both oracle layers are silent, or `null` if there is none.", "",
                "## 2. Submission", "", "| File | Content |", "|---|---|",
                f"| `manifest.json` | `{{\"task\": \"{iid}\", \"claim\": \"bound\", \"first_false_alarm_gap\": {{\"3\": <int or null>, \"4\": <int or null>}}}}` |", "",
                "## 3. Acceptance rows", ""] + _rows([
                    ("manifest_valid", "gate", ""), ("claim_well_formed", "gate", ""), ("enumeration_complete", "gate", "The grader simulates and replays every gap of the range at every lead."),
                    ("first_false_alarm_gap_lead<L>", "required, weight 2", "The claimed gap equals the measured first false-alarm gap."),
                    ("none_below_claim_lead<L>", "required", "No false alarm at a smaller gap.")])
    return ["The handoff: \"We know this checker fails correct RTL in one situation. State the condition, exactly enough that I can waive those failures and no others.\"", "",
            "Write one predicate over the variables below that is true exactly when the real, unmodified checker rejects the unmodified RTL although the documentation",
            f"permits the trace in both oracle layers. Scope of the claim: `{json.dumps(P['scope'])}`. The predicate is evaluated on {P['n_hidden_samples']} hidden samples of that scope; each sample was simulated on the real RTL and replayed on the real classes.", "",
            f"Variables: {', '.join('`' + x + '`' for x in P['variables'])}. Grammar: integers, the variables, `+ - * // % << >> & | ^ ~`, comparisons, `and or not`, `a if c else b`, `min max abs` (`bench/graders/predicate.py`). At most 2000 characters.", "",
            "## 2. Submission", "", "| File | Content |", "|---|---|",
            f"| `manifest.json` | `{{\"task\": \"{iid}\", \"claim\": \"bound\", \"predicate\": \"predicate.txt\"}}` |", "| `predicate.txt` | One expression. `#` starts a comment. |", "",
            "## 3. Acceptance rows", ""] + _rows([
                ("manifest_valid", "gate", ""), ("predicate_well_formed", "gate", "The text is one expression of the grammar over the listed variables. It is never passed to an interpreter's `eval`."),
                ("covers_every_false_alarm", "required, weight 2", "The predicate is true on every hidden sample that is a false alarm. Score: fraction covered."),
                ("excludes_accepted_samples", "required, weight 2", f"The predicate is false on at least {P['min_specificity']} of the hidden samples that are not false alarms.")])


BODY = dict(F1=b_f1, F2=b_f2, F3=b_f3, F4=b_f4, F5=b_f5, F6=b_f6, F7=b_f7)

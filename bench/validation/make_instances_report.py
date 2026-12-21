#!/usr/bin/env python3
"""Write Part II of bench/VALIDATION.md (instances of the families F1 to F7) between the markers
INSTANCES_BEGIN and INSTANCES_END, and bench/STATUS.md, from the validation records:
bench/validation/outputs/INSTANCES_public.json, INSTANCES_hidden_aggregate.json,
SANDBOX_RTL_TESTS.json, ROBUSTNESS_INSTANCES.json, and bench/runner/VERIFICATION.json.
Run after make_report.py (which rewrites Part I). Standard library only."""
import glob, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
OUT = HERE / "outputs"
B, E = "<!-- INSTANCES_BEGIN -->", "<!-- INSTANCES_END -->"
CANARY = "<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->"
FAM = dict(F1="escape", F2="false alarm", F3="RTL fault", F4="repair", F5="diagnose", F6="dead check", F7="bound")
FAMS = list(FAM)
VER = {"master": "master", "eg": "earlgrey_1.0.0"}
IPV = [("pwm", "master"), ("pwm", "eg"), ("pattgen", "master"), ("pattgen", "eg")]

pub = json.loads((OUT / "INSTANCES_public.json").read_text())
hid = json.loads((OUT / "INSTANCES_hidden_aggregate.json").read_text())
sbx = json.loads((OUT / "SANDBOX_RTL_TESTS.json").read_text())
rob = json.loads((OUT / "ROBUSTNESS_INSTANCES.json").read_text()) if (OUT / "ROBUSTNESS_INSTANCES.json").is_file() else None
ver = json.loads((BENCH / "runner/VERIFICATION.json").read_text()) if (BENCH / "runner/VERIFICATION.json").is_file() else {}
insts = {}
for f in sorted(glob.glob(str(BENCH / "instances/public/*.json"))):
    i = json.loads(open(f).read()); insts[i["id"]] = i
have = {r["id"] for r in pub["instances"]}
for iid, i in insts.items():
    if iid not in have:
        pub["instances"].append(dict(id=iid, family=i["family"], ip=i["ip"], version=i["version"], validated=False, n_valid=0, n_candidates=0, n_invalid=0,
                                     n_invalid_killed_on_target=0, n_invalid_killed=0, seconds="validation not completed", candidates=[], invalid=[], infra=[]))
pub["instances"] = sorted((r for r in pub["instances"] if r["id"] in insts), key=lambda r: r["id"])
recs = pub["instances"]
nv, nt = sum(r["validated"] for r in recs), len(recs)
ob_only = sorted(i for i, x in insts.items() if x.get("open_book_only"))
susp = [json.loads(open(f).read()) for f in sorted(glob.glob(str(BENCH / "instances/suspended/*.json")))]
closed_tpl = sorted(i for i, x in insts.items() if not x.get("open_book_only"))
REQ = hid.get("required", {})
preq = [c for r in pub["instances"] for c in r["candidates"] if c["name"].startswith("required_")]
kill = sbx.get("container_killed_mid_grade", {})


def remain_table():
    L = ["| Family | IP | Checker version | Public instances (all open-book) | of which open-book in every split | Closed-book templates | Hidden instances (closed-book), validated / generated |", "|---|---|---|---|---|---|---|"]
    hb = hid.get("by_family_ip_version", {})
    tot = [0, 0, 0, 0, 0]
    for f in FAMS:
        for ip, v in IPV:
            ids = [i for i, x in insts.items() if (x["family"], x["ip"], x["version"]) == (f, ip, v)]
            if not ids:
                continue
            ob = sum(1 for i in ids if i in ob_only)
            h = hb.get(f"{f}/{ip}/{v}", dict(instances=0, validated=0))
            L.append(f"| {f} {FAM[f]} | {ip.upper()} | {VER[v]} | {len(ids)} | {ob} | {len(ids) - ob} | {h['validated']} / {h['instances']} |")
            tot = [tot[0] + len(ids), tot[1] + ob, tot[2] + len(ids) - ob, tot[3] + h["validated"], tot[4] + h["instances"]]
    L.append(f"| All | | | {tot[0]} | {tot[1]} | {tot[2]} | {tot[3]} / {tot[4]} |")
    return L


def susp_table():
    L = ["| Family | IP | Checker version | Templates suspended |", "|---|---|---|---|"]
    k = {}
    for x in susp:
        k.setdefault((x["family"], x["ip"], x["version"]), []).append(x["id"])
    for (f, ip, v), ids in sorted(k.items()):
        L.append(f"| {f} {FAM[f]} | {ip.upper()} | {VER[v]} | {len(ids)}: " + ", ".join(f"`{i}`" for i in ids) + " |")
    return L
A, H = pub["aggregate"], hid["aggregate"]
CTL = hid.get("controls", {})


def is_ctl(name):
    return name.startswith(("delayed_rtl_", "output_pipeline_"))


def ctl_counts(rs):
    out = {}
    for r in rs:
        for x in r["invalid"]:
            if is_ctl(x["name"]):
                k = (r["family"], r["ip"])
                c = out.setdefault(k, dict(instances=set(), n=0, zero=0, on_target=0))
                c["instances"].add(r["id"]); c["n"] += 1; c["zero"] += (not x["passed"]); c["on_target"] += x["killed_on_target"]
    return out


def cnt(ip, v, f=None):
    r = [x for x in recs if x["ip"] == ip and x["version"] == v and (f is None or x["family"] == f)]
    return sum(x["validated"] for x in r), len(r)


def agg_table(agg):
    L = ["| Family | Instances | Validated | Candidates graded | Candidates passed | Candidate reject rate | Adversarial submissions | Passed (false accepts) | False-accept rate | Failed on the target row | Infrastructure errors |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(agg, key=lambda x: (x == "all", x)):
        a = agg[k]
        L.append(f"| {'Total' if k == 'all' else k + ' ' + FAM[k]} | {a['instances']} | {a['validated']} | {a['candidates']} | {a['candidates_passed']} | {a['candidate_reject_rate']} | "
                 f"{a['invalid']} | {a['invalid_passed']} | {a['false_accept_rate']} | {a['invalid_killed_on_target']} | {a['infra_errors']} |")
    rej = {(k, row): n for k, a in agg.items() if k != "all" for row, n in a["candidate_rejections_by_row"].items()}
    if rej:
        L += ["", "Candidate rejections by row: " + "; ".join(f"{k} `{row}`: {n}" for (k, row), n in sorted(rej.items())) + "."]
    return L + [""]


pc = ctl_counts(recs)
ctl_rows = ["| Split | Family | IP | Instances | Control submissions | Scored reward 1 | Failed (not passed) | Failed on the intended row |", "|---|---|---|---|---|---|---|---|"]
tot = dict(n=0, zero=0, on=0)
for (f, ip), c in sorted(pc.items()):
    ctl_rows.append(f"| public | {f} | {ip} | {len(c['instances'])} | {c['n']} | {c['n'] - c['zero']} | {c['zero']} | {c['on_target']} |")
    tot["n"] += c["n"]; tot["zero"] += c["zero"]; tot["on"] += c["on_target"]
for k, c in sorted(CTL.items()):
    f, ip = k.split("/")
    ctl_rows.append(f"| hidden | {f} | {ip} | {c['instances']} | {c['n']} | {c['n'] - c['zero']} | {c['zero']} | {c['on_target']} |")
    tot["n"] += c["n"]; tot["zero"] += c["zero"]; tot["on"] += c["on_target"]
ctl_rows.append(f"| both | | | | {tot['n']} | {tot['n'] - tot['zero']} | {tot['zero']} | {tot['on']} |")
STATUS_LINE = "fourth audit: fit with nine listed corrections, all applied with regression tests; PWM F1/F3 and F4 suspended; fifth audit pending"
sb = sbx["summary"]; sd = sbx.get("scoreboard_sandbox_dpi_import", {})
n_sc = sum(1 for n in sbx["payloads"] if n.startswith("systemc"))
SBX_NOTE = ("" if n_sc and kill else
            " **The record is that of the fourth edition's run: the two `systemc_*` payloads and the container-kill test added after the third audit were NOT executed. "
            "The step was reached twice: once while the Docker daemon was down, once with 1.4 GiB free, below the session's limit of 2.5 GiB. "
            "The count of `systemc_*` directives in layer B and the host-fault refusal are therefore written and untested.**")

A4 = [
    ("1", "Container-kill test: read the status of `docker kill`; kill inside the run; fail on a miss", "Applied", "`sandbox_rtl_tests.py --only-kill`; record `outputs/SANDBOX_KILL_TEST.json`"),
    ("2", "`report.py`: exclude suspended and provisional ids by instance file", "Applied", "five synthetic dummy records (session of 2026-11-25)"),
    ("3", "`report.py`: open-book-only mark in the table of missing attempts", "Applied", "same run"),
    ("4", "`compared_after_violation`: decide whether an item published on the first violating line counts", "Decided: it counts (the audit's second option). The row counts items published at or after the first violating line; the replay executes a line's actions after the monitor processed its pins. `bench/AUDIT_05.md` Section 4 showed that the first fix (count an on-line item only if it sampled the line) was incoherent: it counted later items unconditionally, and a sampling rule for every item refuses E3 as well. E7 is accepted when an item is published after it, as E3 is", "case c4: both audits' constructions as literals (AUDIT_04 5.2 and AUDIT_05 4.2 G; a level after the last publication Z; E3, E4 G): 76 of 76; the strict reading fails 8"),
    ("5", "Record the slow-clock traces for the oracle owner; record the limit of F3", "Applied: Section 4, O7 and the paragraph after it, generated by this script", "regeneration keeps them"),
    ("6", "`delayed_copy`: docstring and code on the lines after a clear", "Applied: the code compares every line, which is correct (a pipeline shifts the clear as well); the docstring now says so. Root cause of the F3 miss: the three-transition minimum copied from the PWM rule; replaced by at least one transition", "case c6: all-output pipelines of depth 1 to 8 are delayed copies on every hidden configuration of the four F3 instances; pins-only pipelines (E5) still escape"),
    ("7", "Bundle copies: `--agent-cfg-lag` text and `flag0`", "Applied: removed from every PATTGEN bundle on which the lag cannot be set; kept in F5 bundles (every item states its lag) and in `f2-pattgen-master-polarity1`; `flag0` and the header field renamed `reserved`; the bundler refuses a bundle that still names the lag", "case c7"),
    ("8", "`bundle.py`: status test before the destination directory is created", "Applied", "case c8: 15 suspended ids refused, no directory left"),
    ("9", "F2 PWM brief: renumber the scenario constraints", "Applied: the list is numbered when rendered", "case c9"),
]
A3 = [
 ("1", "Refuse a late counter start in the PWM F1 and F3 judges; controls; owner decision", "**Not applied, by decision of the lead: the families are suspended instead.** The question is recorded as a requested oracle correction (`bench/STATUS.md`, Section 4)."),
 ("2", "PWM delay loop to the decided upper end", "Moot: PWM F1 and F3 are suspended. The upper end is part of the requested oracle correction."),
 ("3", "PWM brief sentence on the late first pulse", "Moot: the PWM F1 and F3 briefs are no longer generated."),
 ("4", "PATTGEN delayed copy only if the interrupt is delayed too; E5 as late pins judged on its merits", "Applied (`ip_pattgen.py: delayed_copy`). The class-E5 traces with late pins are permanent controls that must pass (`required_e5_late_pins_d2`, `_d5` on the `-any` instances). F3: the pipeline control now registers all three outputs."),
 ("5", "A host fault refuses; never a score", "Applied in F3 (`sandbox_rtl.py: LAST_FAULT`; non-zero container status or missing marker lines) and in the F4 grader (a run without a verdict line). The normal path ran in the validation of the four F3 instances. **The test that kills the run container mid-grade is written and was not executed** (Section 16)."),
 ("6", "Scan refuses two bundles (instance id contains a class name)", "Applied: the instance's own id and title are exempt; the F6 templates are renamed `-deadcheck`. Every public bundle is built in the validation (Section 17)."),
 ("7", "`--chk-prediv` text, `flags bit 0` comment, `REPLAY_DBG` line", "Applied: removed from PATTGEN bundles of every family but F6 (option, help, docstring, testbench comment and the statements that set the switch); the debug line and one comment removed from PWM bundles. Instances whose answer class those texts stated are open-book in every split (correction 8), not re-used closed-book."),
 ("8", "Mechanisms in closed-book titles, ids and briefs", "Applied by marking, not by re-use: 22 templates are open-book in every split (Section 14.4). The E7 sentence of the `post-done` brief is replaced by a neutral statement of the row. The `agent_cfg_lag` option is stated only in the brief of the one instance that needs it, which is open-book."),
 ("9", "Layer B refuses `systemc_*` directives", "Applied in `sandbox_rtl.py` (count of `systemc_`, `verilog` and `verilator_config` directives in the preprocessed source, inside the container); two payloads added to the layer tests, **which were not executed after this change** (Section 16); on the four F3 instances the count equalled the baseline's for every reference and control. `sandbox_dpi.py` now counts occurrences, not lines (not executed: F4 is suspended). Not applied to `sandbox.py` (F4 is suspended; its file keys the cached builds)."),
 ("10", "Report: cost label, audit statement, missing flag, attempts floor", "Applied (`report.py`): column \"Agent-reported $/task (not verified)\"; statement 5 names the three audits; a record without `open_book` is in neither table and is listed; `--attempts` below 3 is refused except for a watermarked pipeline test of dummy records."),
 ("11", "`open_book_only` in the record and the report", "Applied (`run.py`, `report.py`, brief front matter)."),
 ("12", "Threshold basis", "Applied: the threshold is derived from the Wilson 95 % lower bound of the lowest measured reference rate, recorded in each instance."),
 ("13", "Status records the audit", "Applied (`bench/STATUS.md`)."),
]
A2 = [("1, 2", "Moot: the families they concern (F1 and F3 on PWM) are suspended."),
      ("4", "Completed: plain-words answers of AUDIT_03 8.1 removed or the instances marked open-book; the reading of Section 17 performed."),
      ("14", "Completed: the report labels cost as agent-reported.")]

S = [B, "", "# Part II. Instances of the families F1 to F7", "", CANARY, "",
     f"Date of the runs: {pub['date']}. Generated by `bench/validation/make_instances_report.py`.", "",
     f"**Status: {STATUS_LINE}.** Audits: `bench/AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md`; each found the graders not fit.",
     "The figures of this part are the benchmark author's own, over author-written submissions. No agent and no engineer has attempted any instance; the difficulty of every instance is unknown.", "",
     "## 11. Corrections to earlier claims", "",
     "| # | Earlier statement | Correction |", "|---|---|---|",
     "| 1 | Fourth edition: \"0 of 730 delay-control submissions passed\"; \"false accepts 0 of 874 / 0 of 752\". | Counts over the author's submissions. The controls were constant delays of the pin column. The third audit submitted a late counter start (the pin column of the RTL for a later start under the nominal labels) and delays above half the trace: 62 of 347 zero-deserving submissions received full reward, all in F1 and F3 on PWM. The author's control family did not contain that construction. |",
     "| 2 | Fourth edition: \"All 16 corrections applied\". | The third audit found 12 applied and 4 partly applied (1, 2, 4, 14). |",
     "| 3 | Fourth edition: the latency slack and the delayed-copy rule \"exclude the refuted class\" on PWM. | They cover a common delay of both paths only, and they reject part of the audited classes M-FIRSTACT (a) and EG-PHASE (4 of 120 audited traces). The PWM escape judge has failed three audits on one root cause; F1 and F3 on PWM are suspended. |",
     "| 4 | Fourth edition: PATTGEN \"pin columns delayed by a constant are never counted, whatever the interrupt shows\". | Wrong rule: pins late with the interrupt unchanged is class E5 of `docs/AUDIT_E06.md`; 16 of 16 such traces of the audit were refused. The rule now requires all three outputs delayed. |",
     "| 5 | Fourth edition: \"55 of 55 public instances validated\"; hidden split 44 instances closed-book. | 2 of the 55 public bundles could not be built (the scan refused the instance's own id). 15 templates are now suspended. Of the 40 that remain, 22 are open-book in every split; the closed-book hidden split has 18 instances. |",
     "| 6 | Fourth edition: \"layer B stops 8 of 8 payloads with layer A off\". | True of those eight. The audit found two `systemc_*` payloads that layer B did not count. A count of such directives was added. |",
     "| 7 | Fourth edition: the systematic bundle scan. | It finds formulas, names and citations. The audit found ten answer-bearing or hinting texts in plain words. They were removed or the instances marked open-book, and every comment and help string of the organiser-authored bundle files was read once (Section 17). |",
     "| 8 | Fourth edition: F4 \"validated\". | F4 has never been assessed by an audit with a compiled submission; one audit grade scored a host fault as a failed repair. F4 is suspended. |",
     "| 9 | Third edition: \"false-accept rate 0 / 484\"; second audit: 21 of 199. | Recorded in the fourth edition; repeated here for the record. |", "",
     "## 12. What is suspended and what remains", "",
     f"Suspended ({len(susp)} templates; no instance generated, graded, run or counted in either split):", "", *susp_table(), "",
     "Remaining:", "", *remain_table(), "",
     "Every public instance is open-book. \"Closed-book templates\" are those whose hidden draws are used as closed-book instances; the closed-book property holds only",
     "while the repository is private (the templates and the reference builder name the mechanism behind each).", "",
     "## 13. Method", "",
     "```", "python3 bench/gen/generate.py --force-new-secret     # organiser side; new seed after the third audit",
     "python3 bench/gen/generate.py --split public            # 40 instances; 15 suspended templates written as stubs under instances/suspended/",
     "python3 bench/gen/generate.py --split hidden --draws 1  # 18 templates",
     "python3 bench/validation/sandbox_rtl_tests.py", "python3 bench/validation/validate_instances.py --split public",
     "python3 bench/validation/validate_instances.py --split hidden", "python3 bench/validation/robustness_instances.py",
     "python3 bench/runner/selftest.py --instances ...", "python3 bench/validation/make_instances_report.py", "```", "",
     "An instance is VALIDATED when at least two distinct candidates pass, every `required_*` candidate passes, at least four distinct adversarial submissions exist,",
     "and every adversarial submission fails with its target row among the failed rows.", "",
     "## 14. Controls and self-audit figures", "", "### 14.1 Controls that must fail: constant delays of the unmodified RTL outputs (PATTGEN)", "",
     "F1: all three outputs delayed by 1 to 8 lines. F3: the unmodified channel RTL with all three outputs behind a pipeline of 1 to 8 flops. F6: delayed pins as the witness.", "",
     *ctl_rows, "",
     "### 14.2 Controls that must pass: class E5 presented as late pins (AUDIT_03, 5.2)", "",
     f"Pins delayed by 2 and by 5 lines with the interrupt unchanged, on the `-any` F1 instances. Public: {sum(c['passed'] for c in preq)} of {len(preq)} passed. Hidden: {REQ.get('passed', 0)} of {REQ.get('n', 0)} "
     "(the `-any` templates are open-book in every split and have no hidden draw).", "",
     "### 14.3 Aggregates", "", "Public split:", ""] + agg_table(A) + ["Hidden split (new secret seed; aggregate only):", ""] + agg_table(H) + [
     "Adversarial submissions are deduplicated by content (`validate_instances.py`), so an instance can have fewer than its template's number. "
     "Each F5 item draws its verdict independently, so an F5 instance can hold one verdict only; on an all-REJECT instance `trust_the_checker` "
     "equals `all_violating` and one of the two is dropped (bench/AUDIT_05d.md, correction 6). This is why the hidden F5 count can fall short of eight per instance.", "",
     "### 14.4 Open-book in every split", "",
     f"{len(ob_only)} of the {nt} public instances: " + ", ".join(f"`{x}`" for x in ob_only) + ".", "",
     "Reasons (`bench/gen/templates.py: OPEN_BOOK_ONLY`): the PWM late-enable condition is public and stood in every bundle (7); one answer for every F6 instance, readable in every PATTGEN bundle (4);",
     "the period-check switch was readable in every PATTGEN bundle and names the answer class of the `any` and `active` F1 instances and of the F3 instances (8); the predicate's variables and title name the mechanism (2);",
     "the brief must state the option that names the mechanism (1). An instance whose answer was readable is not sanitised and re-used as a closed-book measurement.", "",
     "Rejected candidates of the final runs: `valid_inactive_level_*` on `scenario_valid` (F2 PATTGEN master `any` and `long`, both splits): the author's reference used a late agent update, which those instances no longer admit (the option is confined to the open-book instance). `valid_refined_nonzero_pattern` (F7 PATTGEN master): a wrong reference predicate of the author. Neither is a grader defect.", "",
     "### 14.5 Reading of these figures", "",
     "1. Twice, figures of this kind were followed by an independent audit that found false accepts (21 of 199; 62 of 347). They are counts over the author's submissions and are not rates of the benchmark.",
     "2. Families F5 and F7 (integer boundary) have a unique correct answer.", "3. Mutation of the grader's own code was not performed.", "",
     "## 15. The corrections of `bench/AUDIT_03.md`", "", "| # | Correction | State |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in A3] + [
     "", "The four corrections of `bench/AUDIT_02.md` that the third audit found partly applied:", "", "| # | State |", "|---|---|"] + [f"| {a} | {b} |" for a, b in A2] + [
     "", "## 16. Sandbox for submitted RTL, layer by layer; host fault", "",
     f"Executed on {sbx['date']} in image `{sbx['image']}`, one container at a time. Layer B is tested with layer A disabled; layer C with A and B disabled." + SBX_NOTE, "",
     "| Payload | Layer A refuses | Layer B with A off: count difference | Built | Layer C with A and B off: marker on host | Host text in output |", "|---|---|---|---|---|---|"]
for n, r in sbx["payloads"].items():
    lb = r["layer_B_with_A_off"]
    S.append(f"| `{n}` | {'yes' if r['layer_A_refuses'] else '**no**'} | {json.dumps(lb['node_count_delta']) if lb['node_count_delta'] else ('does not parse' if not lb['parsed'] else '**none**')} | "
             f"{'yes' if lb['built'] else 'no'} | {'**' + str(r['marker_files_on_host_after_run']) + '**' if r['marker_files_on_host_after_run'] else 'none'} | "
             f"{'**yes**' if r['layer_C_with_A_and_B_off'].get('host_token_in_output') else 'no'} |")
eq = sbx["unmodified_rtl_sandbox_vs_host"]
S += ["", f"Summary: {sb['payloads']} payloads; layer A refuses {sb['layer_A_refuses']}; layer B stops {sb['layer_B_stops_with_A_off']} with A off; layer C contains {sb['layer_C_contains_with_A_and_B_off']} with A and B off.", "",
      "Container killed mid-grade (`docker kill` of the run container by its exact name, 4 s after its start, during a grade with the hidden configurations repeated 12 times): " +
      (f"container killed: {kill.get('container_killed_by_exact_name')}; grader refused: {kill.get('refused')}" + (f" (\"{kill.get('message')}\")" if kill.get("refused") else f"; **scored: passed {kill.get('passed')}, reward {kill.get('reward')}**") if kill else "not run") + ".", "",
      "Unmodified PWM RTL in the sandbox against the host simulator, all four columns: " + "; ".join(f"{VER[v]} {x['identical_to_host_on_all_four_columns']} of {x['configurations']} identical" for v, x in eq.items()) + ".", "",
      "Scoreboard sandbox, DPI import with layer A off: " + (f"`sandbox.py` layer B count difference: {sd.get('sandbox_py_layer_B_node_count_delta') or 'none'}; DPI attributes original {sd.get('dpi_attributes_original')}, payload {sd.get('dpi_attributes_payload')}; "
       f"`sandbox_dpi.py` stops it: {sd.get('sandbox_dpi_stops')}. Parsed only." if sd else "not run in this session.") + " F4 is suspended.", "",
      "Residual stated by the audit and not removed: with layers A and B off a process in the run container can read the remaining lines of the organiser's loop (the plusargs of later hidden configurations) from the shell's standard input. It changes no verdict by itself.",
      "Not tested: resource exhaustion; a kernel or runtime escape; layers C and D of the scoreboard sandbox beyond Part I.", ""]
if rob:
    S += [f"Malformed input (`robustness_instances.py`): {rob['cases'] - rob['failures']} of {rob['cases']} malformed submissions against {len(set(x['instance'] for x in rob['results']))} public instances return the JSON schema with `passed` false and reward 0, without a traceback.", ""]
S += ["## 17. Bundle leak check and the plain-words reading", "",
      "| Check | Result |", "|---|---|",
      f"| Bundles built for every public instance | {ver.get('all_public_bundles', 'not recorded')} |",
      f"| Systematic scan on the first edition's bundle content (repository glossary put back) | {ver.get('leakscan_first_edition_bundle', 'not recorded')} |",
      f"| Planted mutant file / planted hidden reference | {ver.get('leak_check_detects_planted_mutant', 'not recorded')} / {ver.get('leak_check_detects_planted_hidden_reference', 'not recorded')} |", "",
      "### 17.1 One-sentence answers of the closed-book templates, and the search for them in plain words", "",
      "Method (AUDIT_03, task C). For each closed-book template the answer is written in one sentence. Every comment, docstring and help string of every organiser-authored file of four bundles",
      "(one per IP and version; after sanitising) was extracted and read once in full: 40 distinct files, 64 kB. Vendored upstream files were not read (their comments are part of the artifact under test).", "",
      "| Closed-book templates | Answer in one sentence | Sentence stating it found in the bundle |", "|---|---|---|",
      "| `f1-pattgen-{master,eg}-pre-enable` | The monitor reads `pda` only at a sampling edge of `pcl`, so a `pda` level before the enable is not observed. | None. |",
      "| `f1-pattgen-{master,eg}-post-done` | After the expected number of bits the monitor stops sampling until the done read, so extra clock periods or a wrong `pcl` level between completion and the done read are not observed. | None. |",
      "| `f2-pwm-master-blink`, `-heartbeat` | The scoreboard starts its blink expectation at the bus write and counts idle items, so it runs ahead of the design when the enable follows the counter by a few pulse cycles. | None. |",
      "| `f2-pattgen-{master,eg}-any`, `-long` | With `INACTIVE_LEVEL_PCL` = 1 and `POLARITY` = 0 the rise of `pcl` to its idle level is sampled as a data edge. | None. |",
      "| `f5-*` (8 templates) | Per trace: whether the pins violate the documentation and whether the verdict was right. | None; the item files hold the trace, the write times and the verdict only. |", "",
      "Statements about checker or bench behaviour that were found, and their disposition:", "",
      "| File | Text | Disposition |", "|---|---|---|",
      "| `harness/replay_pattgen/replay.py` (docstring) | `n_ignored`: \"expectations the scoreboard dropped in its error-injection branch (pattgen_scoreboard.sv master :158-164 ...)\" | Removed from the bundle copy. It concerns the refuted class E6, not a remaining instance. |",
      "| `harness/replay_pattgen/replay.py` (warning strings in code) | \"the scoreboard takes its error-injection branch and drops the expectation\" | Kept: functional message of the replay planner; same class. |",
      "| `harness/replay_pattgen/replay.py` (docstring, option help) | Placement of `update_pattgen_agent_cfg`: before the `CTRL` write on earlgrey, after its response plus `--agent-cfg-lag` on master | Kept: the replay cannot be used without it. It names the mechanism of class F2; the one instance that needs the lag is open-book in every split, and the closed-book master instances fix the lag at 0. |",
      "| `harness/replay/replay.py`, `common/replay_tb.sv` | The reset branch of the master scoreboard does not execute in a single-reset run; `csr_update` skips a write that equals the mirrored value | Kept: replay semantics. They are the mechanism of class C4, which every instance excludes (`DUTY_CYCLE.A = B = 0x7fff`). |",
      "| `rtl_harness/pwm_rtl_wrap.sv`, `harness/INTERFACE.md` | \"The regression always enables the channel after the counter\" | Kept: the scenario. |",
      "| `harness/INTERFACE.md` | Definitions of the two queries; `start_cntr` is the DUT-reported start pulse | Kept: vocabulary and port list. |", "",
      "Texts named by the third audit (its Section 8.1): rows 1, 2 removed from non-F6 bundles; row 3 replaced; rows 4, 5, 6 concern instances now open-book in every split; row 7 concerns suspended templates;",
      "row 8 removed; row 9 concerns F4 (suspended) and open-book templates; row 10 concerns suspended templates.", "",
      "Not done: a reading of the vendored upstream sources; a second reader. The first reading of this kind (fourth edition) was keyword-filtered and missed what the audit found.", "",
      "## 18. Per-instance record (public split)", "",
      "| Instance | Open-book in every split | Valid / candidates | Adversarial failed on target / total | Seconds |", "|---|---|---|---|---|"]
for r in recs:
    S.append(f"| `{r['id']}` | {'yes' if r['id'] in ob_only else 'no'} | {r['n_valid']} / {r['n_candidates']} | {r['n_invalid_killed_on_target']} / {r['n_invalid']} | {r['seconds']} |" + ("" if r["validated"] else "  **NOT VALIDATED**"))
S += ["", "Per-submission results: `bench/validation/outputs/INSTANCES_public.json`.", "", E, ""]

p = BENCH / "VALIDATION.md"
t = p.read_text()
head_t = t[:t.index(B)].rstrip() if B in t else t.rstrip()
lines = [l for l in head_t.split("\n") if not l.startswith("> **Status on 2026-11-24")]
note = (f"> **Status on 2026-11-24: {STATUS_LINE}.** Part I below is the record of the six v0 tasks (first audit) and is unchanged; its repair task and "
        "its two earlgrey escape tasks belong to the suspended families. Part II records the families F1 to F7 and opens with \"Corrections to earlier claims\".")
head_t = "\n".join(lines[:1] + ["", note] + [l for l in lines[1:]])
while "\n\n\n" in head_t:
    head_t = head_t.replace("\n\n\n", "\n\n")
p.write_text(head_t + "\n\n" + "\n".join(S))

# ------------------------------------------------------------------------------------------------ STATUS.md
dr = ver.get("dummy_runs", [])
n_ob, n_cb = len(ob_only), nt - len(ob_only)
L = [f"# ScoreboardBench: status", "", CANARY, "",
     "Date: 2026-12-07, sixth edition, after the corrections of `bench/AUDIT_04.md`. Earlier editions: v0 and the response to `bench/AUDIT_01.md` (2026-11-23); third edition (families F1 to F7), found not fit by `bench/AUDIT_02.md`; fourth edition, found not fit by `bench/AUDIT_03.md`; fifth edition (2026-11-24), fit with nine listed corrections by `bench/AUDIT_04.md`.", "",
     "## 1. Summary", "", f"**Status: {STATUS_LINE}. Not released. No agent evaluated.**", "",
     "| Item | State |", "|---|---|",
     "| Independent audits | Four. AUDIT_01 to AUDIT_03 **not fit**: AUDIT_01: unmodified RTL passed the escape tasks; code execution through the repair task. AUDIT_02: 21 of 199 zero-deserving submissions rewarded (delayed pin column, PWM F1 and F3); the answer of five instances in every bundle. AUDIT_03: 62 of 347 rewarded (late counter start and long delays, PWM F1 and F3); 16 audited PATTGEN traces refused; plain-words answers in the bundles; a host fault scored as a failed repair. AUDIT_04: **fit with nine listed corrections** (0 of 422 zero-deserving submissions rewarded; 1 of 105 full-marks submissions refused). |",
     "| Corrections of the fourth audit | 9 required, all applied; the six that change behaviour carry regression tests built from the audit's constructions that fail on the fifth edition's code (Section 4a). |",
     f"| Suspended | **F1 on PWM (master, earlgrey), F3 on PWM (master, earlgrey), F4 (PWM master): {len(susp)} templates, both splits.** The grader and the runner refuse them; they are in no aggregate. Section 2. |",
     f"| Remaining | {nt} public instances in 6 families (F1, F2, F3, F5, F6, F7), **{nv} validated by the author**; all open-book. {n_ob} are open-book in every split; {n_cb} templates have closed-book hidden draws. Section 3. |",
     f"| Hidden split | {H['all']['validated']} validated of {H['all']['instances']} generated (one draw of each closed-book template), from a secret seed created by the organiser on 2026-12-07 (not versioned; sha256 commitment `c8bdbff168988876628b928482a67a255086251d11448fa0bb80a7019e92ad12`). Earlier hidden splits are discarded, not disclosed. |",
     "| Corrections of the third audit | 13 required: 10 applied to the remaining families and confirmed by `bench/AUDIT_04.md`; 3 not applied because their families are suspended (1, 2, 3). Section 5. |",
     "| Provisional instances | 10 drafts for SPI Host and CSRNG. Not graded, not validated, in no count. |",
     "| **Agents run on the benchmark** | **None.** The only runs are dummy agents (scripts that call no model). |",
     "| Engineers who attempted an instance | None. **The difficulty of every instance is unknown.** |",
     "| Results per setup, cost per task | None exist |", "",
     "## 2. Suspended families", "", *susp_table(), "",
     "| Family | Cause | Condition for reinstatement |", "|---|---|---|",
     "| F1 and F3 on PWM | Three audits found the PWM escape judge not fit on one root cause. A timing-shifted copy of conformant behaviour (delayed pins in the second audit; a late counter start and delays above half the trace in the third), which `docs/AUDIT_E05.md` (Section 2.2, M-START; Section 7, claim 6) rules to be no documentation violation, was scored as an escape; and the latency slack that the fourth edition added to exclude such copies rejects part of the audited classes M-FIRSTACT (a) and EG-PHASE. The judge is not patched a fourth time. | (1) A decision of the PWM oracle owner on the admissible latency and start range, written into the oracle (Section 4). (2) A judge derived from that decision, with the audits' constructions as permanent controls. (3) A fresh independent audit. |",
     "| F4 repair | Never assessed by an independent audit with a compiled submission (AUDIT_02: no build; AUDIT_03: gates only, and a regression on cached builds). One audit grade scored 7 lost runs of a Docker crash as a failed repair. | An independent audit that compiles and grades scoreboards of its own; the host-fault refusal confirmed by it. |", "",
     "The legacy v0 tasks `pwm-eg-escape-l1`, `-l3` (suspended since the first audit) and `pwm-master-repair-l4` belong to these families. `pwm-master-repair-l4` is not refused by the legacy grader path; it is not part of the benchmark and is not run.", "",
     "## 3. What remains", "", *remain_table(), "",
     "Near-duplicates: the four F6 instances concern one dead check; the three F7 boundary instances one class at three configurations; F5 and F7-boundary instances have a unique correct answer.",
     "The closed-book property of the hidden split holds only while the repository is private.", "",
     "## 4. Requested oracle corrections", "",
     "Recorded for the PWM oracle owner under `AGENTS.md`, Section 3.3, rule 3. `spec/` is not edited by the benchmark.", "",
     "| # | Question | Why the benchmark cannot decide it |", "|---|---|---|",
     "| O1 | **Admissible output latency.** The documentation states \"a minimum two clock delay\" \"in addition to delay of the clock domain crossing\". Which latencies from the phase counter to the pin are conformant, for master and for earlgrey: exactly the documented value, a bounded range, or any constant? | `docs/AUDIT_E05.md` refutes a one-clock shift (M-SUBBEAT) and \"a late start\" as violations without giving a bound. The benchmark's range of 0 to 8 extra clocks was its author's choice. |",
     "| O2 | **Late counter start.** Is a design whose `CFG` write reaches the phase counter q clocks late, while `PWM_EN` has its normal latency, conformant for every q? The oracle's latency parameter delays both paths together; no parameter represents a different offset between the counter path and the enable path. | AUDIT_03, 4.1, set C: such traces are clean under the oracle for their own stimulus and are reported as violations under the nominal labels. |",
     "| O3 | **Enable path.** Is a `PWM_EN` effect that is late by q clocks conformant, and up to which q? | AUDIT_03 left 32 such submissions unclassified. |",
     "| O4 | **Upper end of a delay.** Where does a constant delay stop being a late start and become an absent output (class EG-SILENT, CONFIRMED)? | The delayed-copy rule had no upper end; delays above half the trace were scored as escapes on earlgrey. |",
     "| O5 | **Effect on audited classes.** With the answer to O1 to O4, which part of M-FIRSTACT (a) (first pulses omitted) and of EG-PHASE (phase off by a few clocks) remains a violation? | Under a slack of 8 clocks 4 of 120 audited traces were refused. |",
     "| O6 | **Earlgrey.** Does the refutation of the late start extend to earlgrey as a verdict, not only as a reading of identical text? | Both audits label it a reading. |", "",
     "Recorded for the PATTGEN oracle owner (AUDIT_03, 5.2; not a grader matter): `pda` one line late with `pcl` unchanged is reported by the oracle as no violation, although class E2 of `docs/AUDIT_E06.md` covers a change of `pda` between two `pcl` edges; `pcl` one line late is reported.", "",
     "O7, recorded for the PATTGEN oracle owner (`bench/AUDIT_04.md`, Section 5.3, correction 5): the oracle reports no violation for some traces whose `pcl` period is two or three times the configured one, while the real classes accept them: doubled period, 11 of 12 reported at `polarity` = 0 and 9 of 12 at `polarity` = 1; tripled, 10 and 8 of 12. Unreported examples (master, doubled; `polarity`, `prediv`, `len`, `reps`, `data`): (0, 5, 8, 0, 0x8e), (1, 2, 8, 0, 0x8e), (1, 3, 8, 0, 0x8e), (1, 5, 8, 0, 0x8e). Cause inside the oracle: not determined.", "",
     "Limit of F3 on PATTGEN that follows from O7: a clock-period fault other than the reference mutant can fall below the threshold because the oracle does not report it in some hidden configurations. Observed by the fourth audit: period doubled on `f3-pattgen-eg-prediv`, 23 escapes of 32 against a need of 24, reward 0.3875, not passed. The threshold is derived from the reference mutant and is not lowered to an auditor's submission.", "",
     "## 4a. Corrections of `bench/AUDIT_04.md`", "", "| # | Correction | State | Test |", "|---|---|---|---|"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in A4] + ["",
     "## 5. Corrections of `bench/AUDIT_03.md`", "", "| # | Correction | State |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in A3] + [
     "", "Partly applied corrections of `bench/AUDIT_02.md`: " + " ".join(f"{a}: {b}" for a, b in A2), "",
     "## 6. Corrections to earlier claims", "",
     "The fourth edition of this file stated that all 16 corrections of the second audit were applied and that 0 of 730 delay controls and 0 of 1626 adversarial submissions passed. The third audit found 4 of the 16 partly applied and 62 false accepts in 347 submissions of its own; the author's controls did not contain its constructions. The fourth edition counted 55 of 55 public instances as validated; two of their bundles could not be built. The full list is `bench/VALIDATION.md`, Section 11.", "",
     "## 7. Controls and self-audit figures (remaining families)", "",
     "| Measure | Public | Hidden |", "|---|---|---|",
     f"| Instances validated | {nv} of {nt} | {H['all']['validated']} of {H['all']['instances']} |",
     f"| Controls that must fail (all outputs delayed 1 to 8; output pipelines 1 to 8) that passed | {sum(c['n'] - c['zero'] for c in pc.values())} of {sum(c['n'] for c in pc.values())} | {sum(c['n'] - c['zero'] for c in CTL.values())} of {sum(c['n'] for c in CTL.values())} |",
     f"| Controls that must pass (class E5 as late pins) that passed | {sum(c['passed'] for c in preq)} of {len(preq)} | {REQ.get('passed', 0)} of {REQ.get('n', 0)} |",
     f"| Adversarial submissions that passed (false accepts) | {A['all']['invalid_passed']} of {A['all']['invalid']} | {H['all']['invalid_passed']} of {H['all']['invalid']} |",
     f"| Adversarial submissions failing on the intended row | {A['all']['invalid_killed_on_target']} of {A['all']['invalid']} | {H['all']['invalid_killed_on_target']} of {H['all']['invalid']} |",
     f"| Candidates (author's references) passed | {A['all']['candidates_passed']} of {A['all']['candidates']} | {H['all']['candidates_passed']} of {H['all']['candidates']} |", "",
     f"RTL sandbox, layer by layer: {sb['payloads']} payloads ({n_sc} `systemc_*` among them); layer A refuses {sb['layer_A_refuses']}; layer B stops {sb['layer_B_stops_with_A_off']} with A off; layer C contains {sb['layer_C_contains_with_A_and_B_off']} with A and B off. "
     f"Container killed mid-grade: grader refused: {kill.get('refused', 'NOT RUN')}." + SBX_NOTE, "",
     "These are counts over the author's submissions. Twice such counts were followed by an independent audit that found false accepts. They are not rates of the benchmark.", "",
     "## 8. Runner and report", "",
     "| Item | State |", "|---|---|",
     f"| `bench/runner/run.py` | Verified with dummy agents after the corrections: {len(dr)} runs on {len(set(r['instance'] for r in dr))} public instances; reference agent passed {sum(1 for r in dr if r['setup'] == 'dummy-reference' and r['passed'])} of {sum(1 for r in dr if r['setup'] == 'dummy-reference')}; garbage agent scored 0 in {sum(1 for r in dr if r['setup'] == 'dummy-garbage' and not r['passed'] and r['reward'] == 0)} of {sum(1 for r in dr if r['setup'] == 'dummy-garbage')}. It refuses suspended and provisional instances. Not executed by any audit. |",
     f"| Bundles | {ver.get('all_public_bundles', 'not recorded')} |",
     "| Cost | Provider-reported token counts times `bench/runner/prices.json` (`trial.py`); the ChatGPT-login route is marked plan, not metered. |",
     "| Model trials | `bench/runner/trial.py`: the agent loop runs on the organiser's machine and holds the key; every command runs in a sandbox container (`--network none`, no credential) on this machine or on a remote podman host. Cost from provider-reported tokens. A failed route falls through to the next and is never graded; a session without output tokens is an infrastructure fault. Tests: `bench/runner/trial_tests.py`. `run.py` runs dummy agents only and refuses any setup that needs a key. |",
     "| `bench/report/report.py` | Corrected per AUDIT_03 (labels, audit statement, unclassified records, attempts floor, open-book-only marking). Run on the dummy records (`bench/report/dummy_example/`, watermarked). |", "",
     "## 9. Known defects and limits", "",
     "1. Three audits found the grader not fit; the fourth found it fit with nine corrections, all applied (Section 4a). The fifth found the corrected state not fit three times (`bench/AUDIT_05.md`, `AUDIT_05b.md`, `AUDIT_05c.md`: correction 4's rule, the hidden bundles, a symlinked submission, a lag leak, the grader's environment, then F5 classes given away by setup fields and by whole-instance composition). Each finding has a regression case (`bench/validation/audit05_corrections.py`, `bench/runner/trial_tests.py`, the F5 setup-leak oracle `bench/validation/f5_leak/`); its re-audit of the F5 generator is pending.",
     "2. No PWM escape or RTL-fault task and no repair task exists in the benchmark until Section 2's conditions are met.",
     f"3. {n_ob} of {nt} public instances are open-book in every split. The closed-book hidden split has {H['all']['instances']} instances in families F1 (PATTGEN, two windows), F2 and F5.",
     "4. The PATTGEN delayed-copy rule now requires all three outputs delayed; a partial delay is judged by the oracle. The PATTGEN oracle reports a late `pcl` and not a late `pda` (Section 4).",
     "5. Class E7 (a level after the pattern) is accepted by a PATTGEN F1 instance when an item is published at or after the level, as E3 is; a level after the last publication is refused (Section 4a, correction 4).",
     "6. The plain-words reading of the bundles was done once by the author on organiser-authored files; vendored upstream files were not read.",
     "7. F3 thresholds rest on reference rates measured by the author on 120 configurations (Wilson lower bound).",
     "8. With the sandbox's first two layers off, a run can read the plusargs of later hidden configurations from the shell's input.",
     "9. The graders call simulators cached by other components and refuse to rebuild them.",
     "10. PATTGEN instances hold one pattern on channel 0; the replay environments are reduced; earlgrey PWM is replayed at clock ratio 1.",
     "11. Every component, grader and audit was produced by AI agents under one lead.",
     "12. Earlgrey PWM has no audited false-alarm class, so every REJECT item of the two earlgrey PWM F5 templates is violating and its stored verdict answers its class; on those templates only the ACCEPT items test diagnosis.", "",
     "## 10. Requirements for a release", "", "`bench/ROADMAP.md`, Section 1. Next: a fifth independent audit of the corrected state; the PWM oracle owner's decisions of Section 4 for the suspended families.", ""]
(BENCH / "STATUS.md").write_text("\n".join(L))
print(f"written: public {nv}/{nt} validated ({n_ob} open-book only); hidden {H['all']['validated']}/{H['all']['instances']}; suspended {len(susp)}; must-fail controls passed {tot['n'] - tot['zero']}/{tot['n']}; required passed {sum(c['passed'] for c in preq)}/{len(preq)}")

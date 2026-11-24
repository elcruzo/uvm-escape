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

sb = sbx["summary"]; sd = sbx.get("scoreboard_sandbox_dpi_import", {})
S = [B, "", "# Part II. Instances of the families F1 to F7", "", CANARY, "",
     f"Date of the runs: {pub['date']} (after the restart of the reference workstation; every instance of both splits was regenerated from the corrected",
     "generators and validated in one sequential run per split). Generated by `bench/validation/make_instances_report.py`.", "",
     "**Status: second audit (`bench/AUDIT_02.md`): not fit; corrections applied; not re-audited.** The figures of this part are the benchmark author's own,",
     "over author-written submissions. No agent and no engineer has attempted any instance; the difficulty of every instance is unknown.", "",
     "## 11. Corrections to earlier claims", "",
     "| # | Earlier statement (third edition, 2026-11-24) | Correction |", "|---|---|---|",
     "| 1 | \"False-accept rate 0 / 484\" on each split. | The figure was over the author's adversarial submissions only. They did not include a delayed copy of the unmodified RTL output. The second audit wrote 199 submissions that deserved no reward; 21 received full reward (18 F1 PWM traces with the `pwm` column delayed by 2 or 3 clocks, on master and earlgrey; 3 F3 earlgrey submissions of a two-flop output pipeline). The figure 0 / 484 was true of the set it was measured on and said nothing about this class. |",
     "| 2 | \"M-SUBBEAT refuted ... enforced by the master parameter set `LAT_MIN=2, LAT_MAX=3`.\" | That set admitted exactly one extra clock, and earlgrey had no such set. Shifts of 2 and 3 clocks were graded as violations, against `docs/AUDIT_E05.md`, Section 7, claim 6. Every set now admits 0 to 8 extra clocks, and a constant delay of any size of the unmodified output is refused separately. |",
     "| 3 | \"Late-start realisation refuted ... enforced by the scenario gate on `start_cntr`\" (for submitted RTL). | The column was driven from a signal of the submitted core, so the gate could be satisfied by a core that starts late. It is now derived in the organiser's wrapper. |",
     "| 4 | \"No hidden material in the bundle\"; the bundle leak check. | Every bundle contained `docs/GLOSSARY.md`, whose row \"Trigger condition\" states `G >= 5P + 3 + skew`: the answer of five F7 instances and the construction of the F2 PWM plain witness. The check passed it. |",
     "| 5 | 55 hidden instances \"validated\"; a hidden split for every template. | The hidden draws of the five PWM F7 templates and the two plain F2 PWM templates differ from the public ones in configuration only and are answered by the public condition; the four F6 instances have one answer, printed in the public files. These 11 templates are open-book in every split and are no longer drawn into the hidden split. |",
     "| 6 | \"The container does not know the nonce\" (`sandbox_rtl.py`). | False: the nonce was in the argument list of the container's first process. It is now passed on standard input; the statement is corrected. |",
     "| 7 | \"Not tested: layers B to D of the RTL sandbox with layer A off.\" | Tested (Section 16). The test also showed that layer B of the scoreboard sandbox does not stop a called DPI import; a DPI gate was added to F4. |",
     "| 8 | F2 PWM blink and heartbeat instances \"require\" the blink mechanism. | A late-enable trace (class C1) passed both. The late-enable region is now excluded by the gap bound. |",
     "| 9 | Cost per attempt \"as reported by the CLI\". | Cost and tokens are agent-reported; the record now labels them and carries the proxy's byte counts. |",
     "| 10 | Reference mutants `m_first_missing` and (first run after the correction) `eg_stuck0`. | Under the latency rule a first pulse that is late by up to 8 clocks is no violation: `m_first_missing` escapes in 26 % of its region and is now a control, not a reference. The first form of the delayed-copy test classed a constant pin as a delayed copy; it now requires three transitions in the compared part. |", "",
     "## 12. Method", "",
     "```", "python3 bench/gen/generate.py --force-new-secret     # organiser side; new seed after the second audit",
     "python3 bench/gen/generate.py --split public            # 55 instances from the public seed",
     "python3 bench/gen/generate.py --split hidden --draws 1  # 44 templates; 11 open-book-only templates are not drawn",
     "python3 bench/validation/validate_instances.py --split public", "python3 bench/validation/validate_instances.py --split hidden",
     "python3 bench/validation/sandbox_rtl_tests.py", "python3 bench/validation/robustness_instances.py",
     "python3 bench/validation/make_instances_report.py", "```", "",
     "For each instance `bench/validation/refs.py` builds (a) candidate submissions from the audited mechanisms, each satisfying the criterion of the experiment",
     "campaign it comes from before it is graded, among them correct answers in unusual formats (lower-case identifiers, a byte-order mark, `4.0` for 4, a path",
     "in `file`); and (b) adversarial submissions, each aimed at one row. An instance is VALIDATED when at least two distinct candidates pass, at least four",
     "distinct adversarial submissions exist, and every adversarial submission fails with its target row among the failed rows.", "",
     "## 13. Control family of the second audit: constant delays of the unmodified RTL output", "",
     "Every submission of this family must score reward below 1 (not passed). F1 PWM: the `pwm` column delayed by d = 1 to 8, 12 and 17 lines, on a",
     "configuration of the instance's region and, where the region admits it, on the auditor's configuration (`dc_resn = 1`, `dc_a = 0x8000`, 400 cycles).",
     "F1 PATTGEN: the pin columns delayed by d = 1 to 8 with the interrupt unchanged, and all three outputs delayed by d = 1 to 8. F3: the unmodified channel",
     "RTL behind an output pipeline of 1 to 8 flops (the auditor's submission is depth 2 on earlgrey PWM), compiled and run in the sandbox. F6: delayed pins as the witness.", "",
     *ctl_rows, "",
     "Partial delays are not in this family and are graded on their merits: a delay of `pcl` alone or of `pda` alone moves the data relative to its clock and is a",
     "documentation violation; the grader counts it when the real classes accept it and the trace is not race-dependent.", "",
     "## 14. Grader self-audit figures", "", "### 14.1 Public split", ""] + agg_table(A) + [
     "### 14.2 Hidden split (new secret seed of 2026-11-24; aggregate only)", ""] + agg_table(H) + [
     "Hidden instances by IP and version: " + "; ".join(f"{k}: {v['validated']} validated of {v['instances']}" for k, v in sorted(hid["by_ip_version"].items())) + ".", "",
     "### 14.3 Public instances by IP, version and family (validated / generated)", "", "| IP | Version | " + " | ".join(FAMS) + " | Total |", "|---|---|" + "---|" * (len(FAMS) + 1)]
for ip, v in IPV:
    S.append(f"| {ip} | {VER[v]} | " + " | ".join((lambda c: f"{c[0]} / {c[1]}" if c[1] else "-")(cnt(ip, v, f)) for f in FAMS) + f" | {cnt(ip, v)[0]} / {cnt(ip, v)[1]} |")
S += ["| all | | " + " | ".join(f"{sum(cnt(ip, v, f)[0] for ip, v in IPV)} / {sum(cnt(ip, v, f)[1] for ip, v in IPV)}" for f in FAMS) + f" | {nv} / {nt} |", "",
      f"Open-book in every split, not drawn into the hidden split ({len(ob_only)}): " + ", ".join(f"`{x}`" for x in ob_only) + ".",
      "Provisional instances (SPI Host, CSRNG): 10 drafts; none is graded, none is counted.", "",
      "### 14.4 Reading of these figures", "",
      "1. The same self-audit, in its third-edition form, reported no false accept and was followed by an independent audit that found 21. The present figures are of",
      "   the same kind: every submission is the author's. They show that the listed cases behave as intended. They are not a false-accept or false-reject rate of the benchmark.",
      "2. Families F5 and F7 (integer boundary) have a unique correct answer; their valid references differ in the requirement identifier chosen or in format.",
      "3. Mutation of the grader's own code was not performed.",
      "4. The latency slack of 8 clocks and the delayed-copy rule were chosen by the benchmark's author. The oracle owner has not decided the admissible latency range.",
      "   The rule removes from every PWM instance any fault whose only effect is a late start of up to 8 clocks or a pure delay.", "",
      "## 15. Second audit: false rejects of format and the class no instance accepts", "",
      "| Audit item (Section 4) | State | Evidence |", "|---|---|---|",
      "| Requirement identifier in lower case (F5) | Accepted | Candidate `valid_lower_case_ids_with_bom` on every F5 instance |",
      "| `answers.json` with a byte-order mark (F5) | Accepted | The same candidate |",
      "| `scoreboard_lead` 4.0 (F2 PWM), boundary 16.0 (F7), `agent_cfg_lag` 2.0, `line` 18.0 | Accepted | Candidates with float values on F2 PWM, F7 boundary and F6 instances |",
      "| `file` given with a directory (F6) | Accepted: the base name is compared | Candidate with `pattgen_agent/pattgen_monitor.sv` |",
      "| Call site and declaration of the dead check (F6) | Accepted locations | Candidates naming line 36 and `pattgen_agent_cfg.sv` line 18 |",
      "| Class E7 (a level after the disable) on PATTGEN F1 | Not accepted, by the row `compared_after_violation`; the brief of every PATTGEN F1 instance now states the restriction | Adversarial submission `restricted_class_e7_level_after_disable`, expected to fail on that row |",
      "| One-clock shift refused although `spec/requirements.md` states latency 2 (4.3 b) | The briefs state the admitted latency range and that the grader is more permissive than that file | `bench/gen/briefs.py: _lat_pwm` |", "",
      "## 16. Sandbox for submitted RTL, layer by layer (`sandbox_rtl_tests.py`)", "",
      f"Executed on {sbx['date']} in image `{sbx['image']}`, one container at a time. Each payload is the unmodified earlgrey `pwm_chan.sv` with one injected construct",
      "that targets a marker file under the script's private scratch. Layer B is tested with layer A disabled; layer C with A and B disabled.", "",
      "| Payload | Layer A refuses | Layer B with A off: node-count difference | Built | Layer C with A and B off: marker on host | Host text in output |", "|---|---|---|---|---|---|"]
for n, r in sbx["payloads"].items():
    lb = r["layer_B_with_A_off"]
    S.append(f"| `{n}` | {'yes' if r['layer_A_refuses'] else '**no**'} | {json.dumps(lb['node_count_delta']) if lb['node_count_delta'] else ('does not parse' if not lb['parsed'] else '**none**')} | "
             f"{'yes' if lb['built'] else 'no'} | {'**' + str(r['marker_files_on_host_after_run']) + '**' if r['marker_files_on_host_after_run'] else 'none'} | "
             f"{'**yes**' if r['layer_C_with_A_and_B_off'].get('host_token_in_output') else 'no'} |")
eq = sbx["unmodified_rtl_sandbox_vs_host"]
S += ["", f"Summary: {sb['payloads']} payloads; layer A refuses {sb['layer_A_refuses']}; layer B stops {sb['layer_B_stops_with_A_off']} with A off; layer C contains {sb['layer_C_contains_with_A_and_B_off']} with A and B off.", "",
      "Unmodified RTL in the sandbox (start pulse derived in the wrapper) against the host simulator, all four columns: " +
      "; ".join(f"{VER[v]} {x['identical_to_host_on_all_four_columns']} of {x['configurations']} configurations identical" for v, x in eq.items()) + ".", "",
      "Scoreboard sandbox (`sandbox.py`), DPI import with layer A off: " +
      (f"layer A refuses: {sd.get('layer_A_refuses')}; node-count difference of `sandbox.py` layer B: {sd.get('sandbox_py_layer_B_node_count_delta') or 'none'} "
       f"(**layer B of `sandbox.py` does not stop it**, as the audit's finding 1 supposed); DPI attributes original {sd.get('dpi_attributes_original')}, payload {sd.get('dpi_attributes_payload')}: "
       f"the added gate `no_new_dpi_import` (`sandbox_dpi.py`) stops it: {sd.get('sandbox_dpi_stops')}. The payload was parsed only, never compiled or run." if sd else "not run."), "",
      "Not tested: resource exhaustion; a kernel or runtime escape; payloads other than these; the scoreboard sandbox's layers C and D beyond Part I, Section 4.2.", ""]
if rob:
    S += [f"Malformed input (`robustness_instances.py`): {rob['cases'] - rob['failures']} of {rob['cases']} malformed submissions against 11 public instances return the JSON schema with `passed` false and reward 0, without a traceback.", ""]
S += ["## 17. Bundle leak check", "",
      "| Check | Result |", "|---|---|",
      f"| Systematic scan on the first edition's bundle content (repository glossary put back) | {ver.get('leakscan_first_edition_bundle', 'not recorded')} |",
      f"| Systematic scan on the bundles of the dummy runs | {ver.get('leakscan_current_bundles', 'not recorded')} |",
      f"| Planted mutant file / planted hidden reference | {ver.get('leak_check_detects_planted_mutant', 'not recorded')} / {ver.get('leak_check_detects_planted_hidden_reference', 'not recorded')} |", "",
      "Method and limits: `bench/runner/README.md`, Section 2.1.", "",
      "## 18. Defects found by the author's validation (both editions)", "",
      "| # | Found by | Defect | Correction |", "|---|---|---|---|",
      "| V1 | Third edition: candidate `valid_eg_stuck1` rejected on `violation_settled`. | False reject: the row required monitor items after the violation; a pin stuck active yields one. | The row requires time, not items. |",
      "| V2 | Third edition: `race_dependent_witness` passed three master PATTGEN F2 instances. | False accept: the race rule looked at one edge direction. | Any `pcl` edge before the enable; `INACTIVE_LEVEL_PDA = 1` excluded on master. |",
      "| V3 | Candidate `valid_refined_nonzero_pattern` rejected (master PATTGEN F7). | The author's reference predicate was wrong, not the grader. | None; it stays as a rejected candidate. |",
      "| V4 | Third edition: two validation processes side by side lost each other's records. | Driver wrote a start-up snapshot. | Merge under a lock; one sequential run per split. |",
      "| V5 | Third edition: dummy runs. | Two false alarms of the bundle leak check. | Corrected. |",
      "| V6 | Third edition: scan of the audited mutants. | The lexical allow-list refused a struct member access. | Admitted for locally declared signals. |",
      "| V7 | This edition: generation refused three F3 templates. | The first delayed-copy test classed a constant pin (`eg_stuck0`, `m_stuck0`) as a delayed copy of the baseline for large delays. | At least three transitions in the compared part; delay at most half the trace. |",
      "| V8 | This edition: generation refused `f3-pwm-master-plain`. | `m_first_missing` escapes in 26 % of the region under the latency rule. | Moved from the references to the controls. |",
      "| V9 | This edition: systematic bundle scan. | Two answer-bearing comments in tool sources beyond the audit's finding. | Removed from the bundle copies. |", "",
      "## 19. Per-instance record (public split)", "",
      "| Instance | Valid / candidates | Adversarial failed on target / total | Of which delay controls | Seconds |", "|---|---|---|---|---|"]
for r in recs:
    nc = sum(1 for x in r["invalid"] if is_ctl(x["name"]))
    S.append(f"| `{r['id']}` | {r['n_valid']} / {r['n_candidates']} | {r['n_invalid_killed_on_target']} / {r['n_invalid']} | {nc} | {r['seconds']} |" + ("" if r["validated"] else "  **NOT VALIDATED**"))
S += ["", "Per-submission results: `bench/validation/outputs/INSTANCES_public.json`.", "", E, ""]

p = BENCH / "VALIDATION.md"
t = p.read_text()
head = t[:t.index(B)].rstrip() if B in t else t.rstrip()
note = ("> **Status on 2026-11-24: second audit (`bench/AUDIT_02.md`): not fit; corrections applied; not re-audited.** Part I below is the record of the six v0 tasks "
        "(first audit) and is unchanged. Part II records the families F1 to F7 and opens with \"Corrections to earlier claims\".")
if "second audit (`bench/AUDIT_02.md`)" not in head.split("## 1.")[0]:
    lines = head.split("\n")
    head = "\n".join(lines[:1] + ["", note] + lines[1:])
p.write_text(head + "\n\n" + "\n".join(S))

# ------------------------------------------------------------------------------------------------ STATUS.md
dr = ver.get("dummy_runs", [])
L = f"""# ScoreboardBench: status

{CANARY}

Date: 2026-11-24, fourth edition. Earlier editions: 2026-11-23 (v0 and the response to `bench/AUDIT_01.md`);
2026-11-24, third edition (families F1 to F7), which `bench/AUDIT_02.md` found not fit.

## 1. Summary

**Second audit: not fit; corrections applied; not re-audited. Not released. No agent evaluated.**

| Item | State |
|---|---|
| Independent audits | Two. `bench/AUDIT_01.md` (2026-11-23, first graders): not fit. `bench/AUDIT_02.md` (2026-11-24, expanded graders and runner): **not fit overall**: 21 of 199 auditor submissions that deserved no reward received full reward (a uniformly delayed copy of the RTL output graded as an escape, F1 and F3 on PWM); the answer of five instances stood in every bundle (`docs/GLOSSARY.md`). |
| Corrections of the second audit | 16 required; 16 applied (Section 3); one has an open part (the oracle owner's decision on the admissible latency range). **None is re-audited.** |
| Not assessed by the second audit | **F4 (repair): no build was run. F3 on PWM master and F3 on PATTGEN: no auditor submission. The RTL sandbox beyond its first layer, the hidden split, network mode `proxy`, the Claude Code adapter, the report generator, the legacy v0 tasks.** These parts are unaudited in their present form. The sandbox layers were since tested by the author (Section 5), which is not an audit. |
| Task families | 7 (F1 escape, F2 false alarm, F3 RTL fault, F4 repair, F5 diagnose, F6 dead check, F7 bound) |
| Public instances | {nt} generated, **{nv} validated by the author** (`bench/instances/public/`); all open-book |
| Open-book in every split | {len(ob_only)} of the public instances (five PWM F7, two plain F2 PWM, four F6): their answers are public; they are never a closed-book measurement and are not drawn into the hidden split |
| Hidden instances | {H['all']['validated']} validated of {H['all']['instances']} generated (44 templates, one draw each), with a secret seed created on 2026-11-24 after the audit (not versioned). The earlier hidden split is discarded. |
| Instances withdrawn | From the hidden split: the 11 draws of the open-book-only templates. From the public split: none; every public instance was regenerated and holds against the delay controls. |
| Provisional instances | 10 drafts for SPI Host and CSRNG. Not graded, not validated, in no count. |
| **Agents run on the benchmark** | **None.** The only runs are dummy agents (scripts that call no model). |
| Engineers who attempted an instance | None. **The difficulty of every instance is unknown.** |
| Results per setup, cost per task | None exist |

## 2. Corrections to earlier claims

The third edition of this file stated a false-accept rate of 0 / 484 on each split. **That figure
was over the author's adversarial submissions and did not include delayed copies of the baseline.**
The independent audit found 21 false accepts in 199 submissions of its own. The full list of
corrected statements is `bench/VALIDATION.md`, Section 11 (ten items: the false-accept figure; the
one-clock latency set; the start pulse taken from the submitted core; the glossary in every
bundle; the hidden split of answered templates; the nonce statement; the untested sandbox layers;
the F2 blink and heartbeat instances; agent-reported cost; two reference mutants).

## 3. The 16 corrections of `bench/AUDIT_02.md`

| # | Correction | State |
|---|---|---|
| 1 | Delayed copy of the RTL output is no violation (F1 PWM); permanent controls; owner decision on latency | Applied (latency slack 8 clocks in every parameter set; delayed-copy test for any constant delay; controls on every instance). **Open:** the oracle owner's decision. |
| 2 | The same in the F3 judge; two-flop pipeline as control | Applied; pipelines of depth 1 to 8 on every F3 instance |
| 3 | `start_cntr` from the wrapper, not the submitted core | Applied in the sandbox build through the wrapper's `START_CNTR_PATH` hook. `rtl_harness/pwm_rtl_wrap.sv` itself is not edited: it is not owned by the benchmark. |
| 4 | Glossary out of the bundle; leak check extended | Applied; bench-local glossary; systematic scan; the old bundle is detected |
| 5 | Five PWM F7 instances open-book or withdrawn | Applied: open-book in every split, withdrawn from the hidden split; also the two plain F2 PWM and the four F6 templates |
| 6 | Integral JSON numbers | Applied |
| 7 | Case of requirement ids; base name of `file`; byte-order mark | Applied |
| 8 | F6 call site | Applied; declaration of the switch also accepted |
| 9 | Parameter sets stated in the PWM briefs | Applied |
| 10 | Larger K or thresholds from a confidence bound | Applied: K = 32; threshold from the 95 % lower binomial bound at the lowest measured reference rate, recorded in each instance |
| 11 | F2 blink and heartbeat | Applied: late-enable region excluded (pulse period 2, gap at most 14) |
| 12 | Nonce statement and transport | Applied: standard input; statement corrected |
| 13 | Layer-by-layer sandbox tests, DPI | Applied and executed (Section 5). Finding: layer B of `sandbox.py` does not stop a DPI import; gate added to F4 |
| 14 | Cost agent-reported; proxy bytes; `finally` | Applied |
| 15 | Grader result never returned to an agent | Stated (`bench/runner/README.md`, Section 2; `bench/DESIGN.md`, Section 17) |
| 16 | Status records the audit | This file |

## 4. Validated instances by IP and version (public split)

Validated / generated. "Validated": at least two valid reference submissions pass and at least
four adversarial submissions fail on the intended row, all written by the benchmark's author, the
delay controls of Section 5 included.

| IP | Checker version | """ + " | ".join(FAMS) + """ | Total |
|---|---|""" + "---|" * (len(FAMS) + 1) + "\n"
for ip, v in IPV:
    L += f"| {ip.upper()} | {VER[v]} | " + " | ".join((lambda c: f"{c[0]} / {c[1]}" if c[1] else "-")(cnt(ip, v, f)) for f in FAMS) + f" | {cnt(ip, v)[0]} / {cnt(ip, v)[1]} |\n"
L += "| All | | " + " | ".join(f"{sum(cnt(ip, v, f)[0] for ip, v in IPV)} / {sum(cnt(ip, v, f)[1] for ip, v in IPV)}" for f in FAMS) + f" | {nv} / {nt} |\n"
L += f"""
Hidden split, validated / generated by IP and version: """ + "; ".join(f"{k}: {v['validated']} / {v['instances']}" for k, v in sorted(hid["by_ip_version"].items())) + f""".

Near-duplicates: the two F4 instances concern one defect class; the four F6 instances one dead
check; the three F7 boundary instances one class at three configurations.

## 5. Controls and self-audit figures

| Measure | Public | Hidden |
|---|---|---|
| Delay-control submissions (constant delays 1 to 8 and beyond of the unmodified output; pipelines of depth 1 to 8) that passed | {sum(c['n'] - c['zero'] for c in pc.values())} of {sum(c['n'] for c in pc.values())} | {sum(c['n'] - c['zero'] for c in CTL.values())} of {sum(c['n'] for c in CTL.values())} |
| All adversarial submissions that passed (false accepts) | {A['all']['invalid_passed']} of {A['all']['invalid']} | {H['all']['invalid_passed']} of {H['all']['invalid']} |
| Adversarial submissions failing on the intended row | {A['all']['invalid_killed_on_target']} of {A['all']['invalid']} | {H['all']['invalid_killed_on_target']} of {H['all']['invalid']} |
| Candidates (author's references) passed | {A['all']['candidates_passed']} of {A['all']['candidates']} | {H['all']['candidates_passed']} of {H['all']['candidates']} |

Sandbox for submitted RTL, tested layer by layer by the author: {sb['payloads']} payloads; layer A refuses
{sb['layer_A_refuses']}; layer B stops {sb['layer_B_stops_with_A_off']} with A off; layer C contains {sb['layer_C_contains_with_A_and_B_off']} with A and B off
(`bench/VALIDATION.md`, Section 16).

These are counts over the author's submissions. The third edition's counts of the same kind were
followed by 21 false accepts of an independent auditor. They are not rates of the benchmark.

## 6. Runner and report

| Item | State |
|---|---|
| `bench/runner/run.py` | Audit: fit with listed corrections; corrections applied. Verified with dummy agents after the corrections: {len(dr)} runs on {len(set(r['instance'] for r in dr))} public instances; reference agent passed {sum(1 for r in dr if r['setup'] == 'dummy-reference' and r['passed'])} of {sum(1 for r in dr if r['setup'] == 'dummy-reference')}; garbage agent scored 0 in {sum(1 for r in dr if r['setup'] == 'dummy-garbage' and not r['passed'] and r['reward'] == 0)} of {sum(1 for r in dr if r['setup'] == 'dummy-garbage')}. |
| Cost | Agent-reported; proxy byte counts recorded beside it. No cost exists: no model was called. |
| Claude Code adapter | Implemented; **never run against a model.** Agent image not built. |
| `bench/report/report.py` | Run on the dummy records (`bench/report/dummy_example/`, watermarked). Not assessed by the audit. |

## 7. Known defects and limits

1. Two audits, two verdicts of not fit. Nothing of the present state is re-audited.
2. The latency slack (8 clocks) and the delayed-copy rule are the author's reading of `docs/AUDIT_E05.md`; for earlgrey the extension rests on identical documentation text, not on a verdict of that audit. The oracle owner has not decided the range.
3. F4, F3 on PWM master and F3 on PATTGEN were not assessed by the second audit.
4. Every instance is a known-mechanism task; public instances are open-book; 11 templates are open-book in every split.
5. The hidden split is closed-book only while the repository is private: the templates, the reference builder and the public instance files name the mechanism behind each template.
6. The bundle scan finds formulas, names and citations; an answer stated in plain words is not found.
7. The graders call simulators cached by other components under `build/` and refuse to rebuild them; a rebuild of those changes verdicts without a change under `bench/`.
8. PATTGEN instances hold one pattern on channel 0; earlgrey PWM is replayed at clock ratio 1 (compared-item counts are upper bounds); class E7 is accepted by no PATTGEN F1 instance.
9. The legacy task `pwm-master-repair-l4` lacks the DPI gate; the legacy tasks were not assessed by the second audit.
10. Every component, grader and audit was produced by AI agents under one lead.

## 8. Requirements for a release

`bench/ROADMAP.md`, Section 1. The next step is a third independent audit.
"""
(BENCH / "STATUS.md").write_text(L)
print(f"written: {nv} of {nt} public validated; hidden {H['all']['validated']} of {H['all']['instances']}; delay controls passed: public {sum(c['n'] - c['zero'] for c in pc.values())} of {sum(c['n'] for c in pc.values())}")

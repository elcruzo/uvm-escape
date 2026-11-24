# Disclosure timeline: public acts to date, repository visibility, planned acts

Date: 2026-11-24. Prepared by: agent (subagent of the lead). Verification instants are given
with each fact. Not audited.

**This document is not legal advice. It records what was made public, when, where and by which
account, and what planned acts would make public. It states no rule of law and no opinion on the
effect of any disclosure.**

## Contents

1. Conventions
2. Summary of public acts
3. Act 1: public gist (reproducer)
4. Act 2: public issue `lowRISC/opentitan#32615`
5. Act 3: follow-up comment
6. Act 4: statements on the company site
6a. Act 5: correcting comment (entry added 2026-11-24)
7. What is not public
8. Third-party publication close in time
9. Per-concept state of disclosure
10. Planned acts and what each would make public
11. The one note on dates
12. Items not established

## 1. Conventions

1. Times are given in UTC (as returned by the GitHub API, field `created_at`) and in US Eastern
   standard time, UTC-05:00, the zone of the reference workstation (`date "+%Z %z"` prints
   `EST -0500`; `docs/PATENT_SEARCH.md`, Section 2.1).
2. The GitHub timestamps were verified three times: by the search (unauthenticated API), by its
   audit (`docs/AUDIT_PATENT_SEARCH.md`, Section 3.1) and for this document on
   2026-11-24T12:21Z with `command gh api` (read-only).
3. A verbatim extract is copied by a script from the local file that the audit compared with the
   live text (`docs/AUDIT_PATENT_SEARCH.md`, Section 3.2: issue and comment identical except a
   trailing newline; gist `README.md` identical except one added paragraph, "Layout note", and
   blank lines). Line numbers refer to the local files. In the gist version of `README.md` the
   lines from the layout note onward are three higher.
4. The concept numbers are those of `docs/patent/INVENTION_DISCLOSURE.md`, Section 5.
5. "Public" means: readable without authentication at the stated URL at the stated instant.

## 2. Summary of public acts

| # | Act | UTC | US Eastern (UTC-05:00) | URL | Account |
|---|---|---|---|---|---|
| 1 | Public gist, 18 files, one revision | 2026-11-24T03:23:33Z (updated 03:23:34Z) | 2026-11-23 22:23:33 | https://gist.github.com/elcruzo/157f6af56a69a8cf09173caa1521e1f0 | `elcruzo` |
| 2 | Issue `lowRISC/opentitan#32615`, state open | 2026-11-24T03:23:51Z | 2026-11-23 22:23:51 | https://github.com/lowRISC/opentitan/issues/32615 | `elcruzo` |
| 3 | Comment `7122264256` on that issue | 2026-11-24T04:42:27Z | 2026-11-23 23:42:27 | https://github.com/lowRISC/opentitan/issues/32615#issuecomment-7122264256 | `elcruzo` |
| 4 | Company site: general statements that touch Concepts 7 and 8 | Served on 2026-11-24T12:33Z. First serving date not established. | Repository commit of the text: 2026-09-28 22:48:22 -0400 (US Eastern daylight time) | https://tapeoutlabs.com/faq ; https://tapeoutlabs.com/benchmarks | Site of Tapeout Labs |
| 5 | Comment `7132279496` on issue `lowRISC/opentitan#32615`: correction of the comment of act 3. Entry added on 2026-11-24 after the first edition of this document; Section 6a. | 2026-11-24T13:03:06Z | 2026-11-24 08:03:06 | https://github.com/lowRISC/opentitan/issues/32615#issuecomment-7132279496 | `elcruzo` |

Acts 1 to 3 fall on the calendar date 2026-11-23 in US Eastern time and 2026-11-24 in UTC. The
repository records 2026-11-23 (`upstream/FILED.md:5`). The issue was unchanged after the comment:
`updated_at` = 2026-11-24T04:42:27Z, `comments` = 1 (verified 2026-11-24T12:21Z). No maintainer
response is recorded. No pull request was opened (`upstream/FILED.md`, section "Follow-up").

Named person in acts 1 to 3: "Reported by Ayomide Caleb Adekoya" (`upstream/ISSUE_FILED.md:176`).
Both acts were carried out "on the owner's instruction" (`upstream/FILED.md`, lines 8 and 33).

## 3. Act 1: public gist (reproducer)

| Item | Value | Evidence |
|---|---|---|
| Created | 2026-11-24T03:23:33Z; 2026-11-23 22:23:33 US Eastern | API field `created_at`; verified 2026-11-24T12:21Z |
| Owner | `elcruzo`; `public` = true; history: one revision; comments: 0 | same request |
| Description | "Reproducer: OpenTitan PWM DV scoreboard reports 'did not MATCH' on a correct late PWM_EN (open-source tools only)" | `command gh api 'users/elcruzo/gists'` |
| Files (18) | `README.md`, `cip_base_pkg.sv`, `clk_rst_if.sv`, `csr_utils_pkg.sv`, `dv_lib_pkg.sv`, `formal_witness_p2.txt`, `late_enable_p2.txt`, `pwm_env_cov_stub.svh`, `pwm_env_pkg.sv`, `pwm_ral_pkg.sv`, `pwm_reg_pkg.sv`, `pwm_rtl_wrap.sv`, `replay_tb.sv`, `repro.py`, `sample_output_run.txt`, `tl_agent_pkg.sv`, `trace_tb.sv`, `uvm12_compat.svh` | API field `files`, same request |
| Local copy | `upstream/repro/` (commit `9a26ebf`; flat layout `80aa964`). 17 of 18 files are byte-identical to the local copy; `README.md` differs by the layout note. | `docs/PATENT_SEARCH.md`, Section 2.1 (the audit compared `README.md` only) |
| Licence statement in the gist | None recorded in the files read. | `docs/PATENT_SEARCH.md`, Section 5, question 21 |

### 3.1 Verbatim extracts (`upstream/repro/README.md`)

What the reproducer runs (lines 6 to 12):

```text
The script runs the **unmodified** `pwm_monitor`, `pwm_item` and `pwm_scoreboard` classes under
Verilator with the Accellera UVM library, on a pin-level trace of PWM channel 0 produced by the
unmodified `pwm_core` RTL. The scoreboard raises
`UVM_FATAL pwm_scoreboard.sv(384) ... PWM :: Channel = [0] did not MATCH` although the trace is the
correct output for the configuration.

This is a reduced environment, not the OpenTitan dvsim bench. See "What is and is not real" below.
```

The two cases, including the formal counterexample (lines 56 to 63):

```text
| Case | `CNTR_EN` update in the core domain | `PWM_EN` update in the core domain | Scoreboard is given `CFG` / `PWM_EN` at | Origin of the trace |
|---|---|---|---|---|
| `late_enable_p2` | cycle 12 | cycle 30 | cycle 9 / cycle 27 (3 cycles earlier) | Simulation of `pwm_core`; regenerated and compared in step 3 |
| `formal_witness_p2` | cycle 6 | after the end of the trace | cycle 2 / cycle 19 | Counterexample of a bounded model check, cut off at 22 cycles; not regenerated by this script |

The lead of the scoreboard over the core-domain update (3 to 4 core cycles) stands for the
register CDC latency of the real design. It was derived by reading `prim_reg_cdc` and the
generated `pwm_reg_top`, not by simulation.
```

The trace format (lines 65 to 68):

```text
Trace format: `key=value` configuration lines, a line `---`, then one line per core clock cycle
after reset release: `<cntr_en> <start_cntr> <pwm> <pwm_en>`, all as seen in the core domain
(`start_cntr` is `pwm_core.clr_phase_cntr`, the signal the real `tb.sv` connects to the monitor).
`formal_witness_p2.txt` has two further columns that the replay does not read.
```

### 3.2 What act 1 makes public, technically

1. The complete source of a reduced replay environment that runs the unmodified PWM `master`
   monitor, item and scoreboard classes under Verilator with the Accellera UVM library, with
   build and run commands (Concept 4, replay engine, for one block and one version).
2. An RTL wrapper and trace testbench for `pwm_core` (`pwm_rtl_wrap.sv`, `trace_tb.sv`).
3. One counterexample of a bounded model check with its configuration and timing, and the
   statement that the scoreboard's lead "stands for the register CDC latency of the real design"
   (Concept 1, one witness; not the method).
4. The repository paths of the origin of each file (table "Origin" of the gist `README.md`),
   including `results/e03/rtl_m_real_trace0.txt`.

## 4. Act 2: public issue `lowRISC/opentitan#32615`

| Item | Value | Evidence |
|---|---|---|
| Created | 2026-11-24T03:23:51Z; 2026-11-23 22:23:51 US Eastern | API field `created_at`; verified 2026-11-24T12:21Z |
| Author | `elcruzo` | API field `user.login` |
| Title | "[pwm,dv] Scoreboard reports "did not MATCH" on correct output when PWM_EN is written after five idle pulse cycles" | API field `title` |
| Text as filed | `upstream/ISSUE_FILED.md`, 17048 characters, 176 lines | commit `80aa964` |
| Subject commit of OpenTitan | `d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd` | `upstream/ISSUE_FILED.md:11` |

### 4.1 Verbatim extracts (`upstream/ISSUE_FILED.md`)

Summary, third sentence (line 7):

```text
This was found by analysis and confirmed by running the unmodified monitor and scoreboard classes in a reduced Verilator environment; it has **not** been reproduced in the full dvsim bench, and by our estimate the existing regression reaches it only rarely (details and limitations below).
```

How the defect was found (lines 104 to 106). This is the only sentence of any public text that
names the formal search:

```text
Found by:

- Bounded model checking of a formal port of this scoreboard and monitor against the unmodified `pwm_core`/`pwm_chan` RTL, searching for a rejection of the design. The port is our own re-implementation and is not part of the evidence below.
```

What was run (line 110):

```text
- The **unmodified** `pwm_monitor.sv`, `pwm_item.sv` and `pwm_scoreboard.sv` (rendered from the template at the commit above by substitution only) were compiled with Verilator 5.050 and the Accellera IEEE 1800.2-2020 UVM library, and driven with pin traces of channel 0 produced by simulating the unmodified `pwm_core`. They raise the fatal at line 384 in the scenario above. A reproducer with exact commands and its output is at https://gist.github.com/elcruzo/157f6af56a69a8cf09173caa1521e1f0.
```

The sweep and the documentation-derived reference model (line 112):

```text
- In a sweep of 990 runs (six configurations, enable delays of 0 to 10 pulse cycles, `L` from 0 to 4), all 247 rejections occurred in runs meeting the `5P + 3 + L` condition and none in the 627 runs not meeting it. At `P = 2` with `L` of 3 or 4, all 8 runs meeting the condition were rejected. Every trace is the output of the unmodified `pwm_core`; a reference model that we wrote from the documentation reports no specification violation in any of them.
```

The reduced environment (line 118):

```text
- The reduced environment replaces `cip_base_pkg`, `tl_agent_pkg`, `csr_utils_pkg`, `clk_rst_if`, `pwm_env_cfg`, `pwm_env_cov`, `pwm_env` and the virtual sequences with small stand-ins. There is no TL-UL traffic: the testbench calls `process_tl_access` for the address and data channel of each write directly, at a chosen clock cycle. It instantiates one monitor (channel 0) and issues one `PWM_EN` write.
```

The fix-evaluation table, with the row on unspecified behaviour and the rows that count compared
items (lines 150 to 156):

```text
| Runs (unmodified scoreboard) | Count | With the change |
|---|---|---|
| Rejected; our reference model reports nothing | 217 | 217 accepted |
| Rejected; blink mode; our reference model flags blink alignment that the documentation leaves unspecified | 30 | 30 accepted |
| Accepted, trigger condition not met | 627 | 627 accepted, number of compared items unchanged in every run |
| Accepted, trigger condition met, plain mode | 96 | 96 accepted, exactly 4 fewer items compared per run (the settle window after the enable) |
| Accepted, trigger condition met, blink mode (`X=3, Y=3`) | 20 | 20 accepted, 21 fewer items compared per run (see caveat 1) |
```

Caveat 1, on a configuration in which no item is compared (line 162):

```text
1. In the one blink configuration we ran (`BLINK_PARAM.X=3, Y=3`), the changed scoreboard compares no item after a late enable. This is what the unmodified scoreboard does for that configuration whenever the trigger condition is not met (0 items compared in 115 of 115 such runs; `ignore_state_change` appears to be re-armed at line 571 in every blink phase before it reaches zero). So for blink mode with small `X`/`Y`, the change removes the rejection by returning to that existing behaviour, not by checking the late-enabled pulses. This applies to all 65 blink runs that meet the trigger condition: 15 of the 217, the 30, and the 20 of the last row.
```

The statements on AI assistance and on the reporter (lines 174 to 176):

```text
Disclosure: this analysis was carried out with AI assistance (Claude). The reproducer output and the numbers above come from actual tool runs, and the line references were checked against the commit cited.

Reported by Ayomide Caleb Adekoya. Reproducer (Verilator >= 5.0 and Python 3 only): https://gist.github.com/elcruzo/157f6af56a69a8cf09173caa1521e1f0.
```

### 4.2 What act 2 makes public, technically

1. One false-alarm mechanism of the PWM `master` scoreboard, its trigger condition and a
   one-line change (a result).
2. One sentence stating that bounded model checking of a formal port against the unmodified RTL,
   searching for a rejection of the design, found it (Concept 1, in one sentence).
3. That a reference model written from the documentation exists and classifies traces
   (Concepts 2 and 3, existence only), and that it flags behaviour "that the documentation
   leaves unspecified" as its own category (Concept 3, one mention).
4. That the unmodified classes were run on pin traces in a reduced environment (Concept 4,
   replay), with the list of real and stand-in components.
5. That the number of compared items per run is counted, and that in one configuration it is 0
   (Concept 7, one observation).
6. That the analysis was carried out with AI assistance (bears on Concept 9; the protocol itself
   is not described).

## 5. Act 3: follow-up comment

| Item | Value | Evidence |
|---|---|---|
| Created | 2026-11-24T04:42:27Z; 2026-11-23 23:42:27 US Eastern; `updated_at` equal | API; verified 2026-11-24T12:21Z |
| Author | `elcruzo` | API field `user.login` |
| Identifier | `7122264256`; 3901 characters | API |
| Text as posted | `upstream/COMMENT_01_FILED.md` | commit `c334d16` |
| Source of the content | `docs/AUDIT_E04.md`, Section 7.2, with two items amended | `upstream/FILED.md`, section "Follow-up comment 1" |

### 5.1 Verbatim extracts (`upstream/COMMENT_01_FILED.md`)

Opening paragraph, the only method statement (lines 1 to 3):

```text
Follow-up, with the same caveats as the report above (reduced Verilator environment, unmodified
monitor and scoreboard classes, traces from the unmodified `pwm_core`; not reproduced in the
dvsim bench).
```

Item 4, the start-up observation (lines 38 to 44):

```text
4. A further start-up observation: `duty_cycle` has no initialiser (line 50), the reset branch
   of `compare_trans` that sets `0x7fff` (lines 422-423) appears not to execute in a single-reset
   run (the task is already blocked in `item_fifo.get()` when reset arrives), and `csr_update`
   skips a `DUTY_CYCLE` write equal to the reset value. A channel run at `A = B = 0x7fff` is then
   predicted with duty 0. The start-up sequence is our reading of the base classes; with our
   environment set up that way, the scoreboard rejects the correct output for that configuration.
   The existing sequences reach it only by a 2^-32 draw.
```

### 5.2 What act 3 makes public, technically

Further false-alarm cases of the same scoreboard (blink and heartbeat timing; `A == B`
heartbeat; an uninitialised `duty_cycle` with a reset branch that does not execute) and
frequency estimates "from source reading". It states no method beyond the opening caveat
(`docs/AUDIT_PATENT_SEARCH.md`, Section 3.3, last row).

## 6. Act 4: statements on the company site

Neither search record examined the company site. The facts below were established for this
document.

| Item | Value | Evidence |
|---|---|---|
| Site | `https://tapeoutlabs.com` | `SITE_URL` in `app/_content/seo.ts:7` of the company-site repository (`/Users/elcruzo/Desktop/Tapeout/landing`) |
| Publicly served | Yes: HTTP 200 for `/`, `/faq`, `/benchmarks`, `/research`, `/blog`, `/llms.txt`, `/llms-full.txt` | unauthenticated `curl`, 2026-11-24T12:33Z |
| Company-site repository | `elcruzo/tapeoutlabs-landing`, visibility PRIVATE, created 2026-07-05T04:09:39Z, last push 2026-10-10T17:53:36Z | `command gh repo view`, 2026-11-24 |
| Commit that introduced the quoted texts | `16f75b9`, 2026-09-28 22:48:22 -0400, "Add Tapeout Evals: the benchmarks page, the launch post and verdict-first copy." | `git log -S` in that repository |
| Date of first public serving | Not established. Deployment records were not read. | - |

### 6.1 Verbatim extracts (as served on 2026-11-24T12:33Z)

FAQ, question "How does it know a passing test actually checked something?" (the sentence is
also in `/llms-full.txt`, line 421 of the served file):

> A pass only counts as evidence if it tested something. Tapeout looks for assertions that pass vacuously because their trigger never happens, covergroups that were never sampled, scoreboards that compared nothing, config_db lookups that silently fell back to defaults, objections that ended a test early and assertions someone disabled while debugging. Results like that are treated as unknown until a real check backs them up.

FAQ, question "Does Tapeout catch bugs that compile cleanly?" (first sentence of the list):

> Implicit nets from a mistyped port name, silent truncation on width mismatches, signed and unsigned mixing, lost carries, unintended latches, incomplete sensitivity lists, blocking assignments in sequential logic, X‑optimism, multiple drivers, missing resets and unsynchronized crossings all compile without an error.

Benchmarks page, two entries with the status "Coming soon":

> Vacuous  Did the passing test check anything?  Assertions that can’t fire, checks against the wrong signal and coverage that counts without looking.

> Silent  Can it catch bugs that compile?  Planted bugs that compile, pass lint and pass every existing test.

### 6.2 What act 4 makes public, technically

1. A statement of aim: the company's product looks for vacuously passing assertions, scoreboards
   that compared nothing, disabled assertions and implicit nets. These are kinds of finding that
   Concept 7 produces. No procedure, no execution on original checker code, no control and no
   finding is stated.
2. Two announced evaluations with one-line descriptions. No task, grader or rule of Concept 8.
3. The served pages checked do not contain the words "ScoreboardBench", "oracle" or "checker
   itself" (`grep -c -i` on the responses for `/benchmarks`, `/research`, `/blog`: 0 each).
4. Not checked: the full text of every other page and of the blog posts.

## 6a. Act 5: correcting comment (entry added 2026-11-24)

This section was added on 2026-11-24 by a documentation agent assigned by the lead, after the
first edition of this document. It is a dated factual entry. It is not audited and it is not
legal advice. The statements of Section 2 on the state of the issue ("`comments` = 1", verified
2026-11-24T12:21Z) describe the state before this act.

| Item | Value | Evidence |
|---|---|---|
| Created | 2026-11-24T13:03:06Z; 2026-11-24 08:03:06 US Eastern; `updated_at` equal | API field `created_at`; `command gh api repos/lowRISC/opentitan/issues/comments/7132279496` (read-only), 2026-11-24T22:00Z |
| Author | `elcruzo` | API field `user.login`, same request |
| Identifier | `7132279496`; 2304 characters | same request |
| Text as posted | `upstream/COMMENT_02_FILED.md` (2304 bytes; `wc -c`) | commit `4ee7f1b` (2026-11-24 08:03:15 -0500) |
| Instruction | "posted on the owner's instruction" | `upstream/FILED.md`, section "Follow-up comment 2: correction" |
| Source of the content | `docs/SELF_REVIEW_02.md`, Section 7: five overstated or incomplete statements of the comment of act 3 | `upstream/FILED.md`, same section |
| State of the issue after the act | open; `comments` = 2, both by `elcruzo`; `updated_at` = 2026-11-24T13:03:06Z; no maintainer comment | `command gh api repos/lowRISC/opentitan/issues/32615` and `.../32615/comments`, 2026-11-24T22:00Z |
| Calendar date | 2026-11-24 in UTC and in US Eastern time | arithmetic on the timestamp |

### 6a.1 Verbatim extract (`upstream/COMMENT_02_FILED.md`)

Opening paragraph, the only method statement (lines 1 to 4):

```text
Corrections to my follow-up comment above. I re-checked it against the data and five statements
were wrong or too narrow. The issue description itself is unchanged, and the same caveats apply
(reduced Verilator environment, unmodified monitor and scoreboard classes, traces from the
unmodified `pwm_core`; not reproduced in the dvsim bench).
```

### 6a.2 What act 5 makes public, technically

1. Corrections of five statements of act 3: the start-up case requires `DC_RESN >= 1`; the scope
   and the pulse-cycle count of the heartbeat case with `A == B`; wider trigger regions of the two
   blink and heartbeat cases; the statement on the February 2025 public report; the rate ranges,
   stated as estimates from reading the sequences (`upstream/COMMENT_02_FILED.md`, items 1 to 5).
2. Results only: further configurations in which the unmodified scoreboard classes reject correct
   output in the reduced environment. It states no method beyond the opening caveat.
3. By this entry's reading of the text, it adds nothing to any row of Section 9. That reading is
   not audited.
4. Not checked: a character-by-character comparison of the stored text with the live text (the
   length agrees); whether the text was edited after 2026-11-24T22:00Z.

## 7. What is not public

| Item | State | Evidence |
|---|---|---|
| Repository `elcruzo/uvm-escape` | **PRIVATE.** `createdAt` 2026-11-23T21:15:08Z (16:15:08 US Eastern); `pushedAt` 2026-11-24T12:02:10Z (07:02:10 US Eastern) at the first check and 2026-11-24T12:38:13Z (07:38:13 US Eastern) at a second check at 12:42Z, still PRIVATE; licence field Apache-2.0; not a fork. | `GH_TOKEN=$(command gh auth token --hostname github.com --user elcruzo) command gh repo view elcruzo/uvm-escape --json visibility,createdAt,pushedAt,isPrivate,licenseInfo,isFork`, run 2026-11-24T12:21Z. An unauthenticated request returns HTTP 404 (`docs/PATENT_SEARCH.md`, Section 2.1). |
| Pushed state | `origin/main` is at `b57fa12` (2026-11-24 07:38:09 -0500), the local head, at 12:42Z. A push sends commits to the private repository; it is not a public act. | `git log origin/main -1`; the `pushedAt` value above |
| Paper draft | `paper/main.tex`, `paper/main.pdf` (45 pages). "Not submitted anywhere." | `paper/README.md`, line 5 |
| Benchmark | No release. No agent run. | `bench/STATUS.md`, Section 1 |
| Company-site pages about this project | Drafted, uncommitted, not deployed: `https://tapeoutlabs.com/benchmarks/scoreboardbench` and `https://tapeoutlabs.com/research/checking-the-checker` return HTTP 404. | `curl`, 2026-11-24T12:33Z; `git status` in the company-site repository |
| Upstream communication beyond acts 2 and 3 | None recorded. | `upstream/FILED.md` |
| Other gists or issues of the account | The API lists one further public gist of 2023-06-24 ("My First Gist") and no other issue in `lowRISC/opentitan`. | `command gh api 'users/elcruzo/gists'`; `command gh api 'search/issues?q=author:elcruzo+repo:lowRISC/opentitan'`, 2026-11-24T12:21Z |
| The documents under `docs/patent/`, `docs/PATENT_SEARCH.md`, `docs/NOVELTY_SEARCH.md`, `docs/PRODUCT_OPTIONS.md` | In the private repository or its working tree. | `git status` |

Material handled by a hosted AI service: the work was carried out with one. The terms under
which that service handles the material were not read (`docs/PATENT_SEARCH.md`, Section 2.3,
item 8). This is a fact for counsel, not a statement that the material is or is not
confidential.

## 8. Third-party publication close in time

| Item | Value | Evidence |
|---|---|---|
| Work | Sanchez Villalobos, Quinn, Tyagi, Luu, Houngninou (Texas A&M University), "Verify the Verifier: Specification-Grounded LLM Cross-Checking for Bugs That Escape UVM Scoreboards", arXiv:2611.26588v1 | `docs/PRIOR_ART_VERIFIED.md`, rows C1, C2 |
| Submitted | "[v1] Thu, 19 Nov 2026 18:45:54 UTC" | same, row C2 |
| Interval to act 1 | 4 days 8 hours 37 minutes before the gist | arithmetic on the two timestamps |
| Subject | The same four OpenTitan blocks at `earlgrey_1.0.0`; 564 inserted bugs; 68 candidate escapes; 41 confirmed; a language model cross-checks passing regression traces against the documentation; a commercial formal tool qualifies assertions | same, rows C3 to C14 |

## 9. Per-concept state of disclosure

Sources: `docs/AUDIT_PATENT_SEARCH.md`, Section 3.3, for Concepts 1 to 6 and 8; this document's
reading of the filed texts and of the company site for Concepts 7 and 9.

| # | Concept | Public on 2026-11-24 | Still not public |
|---|---|---|---|
| 1 | Real-design-in-the-loop search for false failures | One sentence naming the search (issue, line 106); one sentence on the finding (line 7); one 22-cycle counterexample with configuration and timing; the result. | The product machine; the free variables as such; cover and assume statements; the oracle in the machine; exclusion loop; vacuity and planted-defect controls; the undriven-wire abort; the tools; the port; every bounded statement; PATTGEN and SPI Host machines. |
| 2 | Mutation-free escape search | The existence of a documentation-derived reference model (issue, line 112). | The whole search: composition, free pins, query, cells, mutant realisation, every escape result. |
| 3 | Two-layer oracle with admissible readings | One table row: the reference model flags behaviour "that the documentation leaves unspecified" (issue, line 153). | Two layers as a design; parallel hypotheses; the every-reading rule; `silent_id`; the defaults; `STRICT`; all oracle sources. |
| 4 | Differential-replay validation; replay gate | Replay through the unmodified classes; the full reduced environment for PWM `master`; one formal counterexample replayed; the statement that the port "is not part of the evidence below". | Differential validation of the port; the gate rule; four-check classification; the ports; the other three replay engines. |
| 5 | Per-requirement soundness matrix | Nothing. | Everything. |
| 6 | Derivation or learning of a checker model | Nothing. | Everything. |
| 7 | Execution-based detection of dead or vacuous checks | Compared-item counts and one zero-comparison configuration (issue, lines 154 to 162); the start-up observation (comment, item 4); the company site's statement of aim (Section 6). | The procedure; instrumentation; controls with the intended form; the SPI Host, PATTGEN and other PWM findings. |
| 8 | Tool-graded agent benchmark | Nothing about this benchmark. The company site announces evaluations in general terms. | The design, tasks, grader, rule G0, sandbox, audit findings. |
| 9 | Author and auditor protocol with reading rules | "this analysis was carried out with AI assistance (Claude)" (issue, line 174); a reference model "that we wrote from the documentation". | The access lists, the independence logs, the audit procedure, every audit. |

## 10. Planned acts and what each would make public

The acts below are named in the assignment of this package or in repository documents. No date
for any of them is recorded in the repository. The table states content only. Entries are facts
about the drafts as they stood on 2026-11-24; a draft that changes changes its row.

| Planned act | Basis in the record | Would make public (concepts) | Would leave non-public (concepts) |
|---|---|---|---|
| A. Deployment of the drafted company-site pages `/benchmarks/scoreboardbench` (benchmark page) and `/research/checking-the-checker` (technical report) | Uncommitted files in the company-site repository, written 2026-11-24 07:26 to 07:32 -0500: `app/_content/scoreboardbench.ts` (579 lines), `scoreboardbench-v0.json`, two `page.tsx` files; a tile in `app/_content/benchmarks.ts` with the text "Find a trace an existing scoreboard wrongly accepts or wrongly rejects, or repair it. Graded by re-running the real checker classes and the real RTL." | **1** (real RTL drives the port inside the machine; search for the rejection; exclusion of a found class), **2** (oracle and port on the same free inputs in one product machine; cover-mode search), **3** (specification layer with one hypothesis per combination of admissible readings; separate layer for silence), **4** (hand-written port validated by differential replay; a formal trace becomes a result only after replay), **8** (tasks, grading by re-execution, baseline rule, the four sandbox layers, the audit findings), **9** (author barred from the RTL and the testbench; each audit in a separate context with a brief to refute); results E01 to E06 at their audited standing. Basis: keyword counts and lines 151 to 155 and 440 to 458 of the first file, read at 07:35 -0500. | **5**, **6**, **7** as a method (0 matches for matrix, extraction, dead, vacuous in the first file). SPI Host and CSRNG are "described only as in progress". |
| B. arXiv preprint of the paper draft | `paper/main.tex`, second draft, 45 pages, commit `d6817b4`; "Not submitted anywhere" | **1** (subsection "Completeness query with the real RTL in the loop"), **2** ("Product machine and the two queries"; "Counterexample-guided exclusion"), **3** ("Documentation-only oracle with two verdict layers"), **4** ("Faithful checker port"; "Replay on the unmodified classes"; "Fidelity chain"), **8** (section "The benchmark"), **9** ("Audits, and what "independent" means here"; "Recurring overstatements found by audit"); results E01 to E06; individual vacuity observations inside results (PWM regions with nothing compared; the PATTGEN dead check). The section "Artifact availability" describes the repository as the artifact. | **5**, **6** (0 matches for "soundness matrix" and "extraction" in `main.tex`); **7** as a method; E07, E08. |
| C. Open-sourcing the repository `elcruzo/uvm-escape` | `MEMORY.md`, open question Q21 ("Is the repository made public, or is the reproducer published separately?", owner decision); `docs/PRODUCT_OPTIONS.md`, Section 6, item 6 | **All nine**, with source code, to the extent committed at that time: 1 to 4 and 7 to 9 are committed; **6** is committed since `47d58d8`; **5** only if `docs/DESIGN_SOUNDNESS_MATRIX.md`, `harness/formal_matrix/`, `experiments/e09_*.py` and `results/e09/` are committed first. Also public by the same act: the full commit history; `docs/PATENT_SEARCH.md`, `docs/NOVELTY_SEARCH.md` and their audits; `docs/PRODUCT_OPTIONS.md`; `MEMORY.md`; and `docs/patent/` if it is committed. The repository carries `LICENSE` (Apache License 2.0). | Nothing that is committed. |
| D. Further upstream reports (a second issue or comment) | `docs/PRODUCT_OPTIONS.md`, Section 5.1, item 8 ("If the disclosure decision allows: the second upstream report"); `paper/main.tex`, table of planned work ("Reports for the remaining classes after a response or a full-bench reproduction") | Results (further checker defects of PWM, PATTGEN, SPI Host, CSRNG). Method only as far as the text describes it; acts 2 and 3 show that a report can state results with one sentence of method. A report of the SPI Host dead checks would publish findings of **7**. | Depends on the text. |
| E. Release of the benchmark | `bench/ROADMAP.md` (requirements for a v0.1 release; not release-ready) | **8** in full (tasks, grader, sandbox); with the grader necessarily the replay engine (**4**, engine part) and the oracle (**3**, source); the PWM answers. | 1, 2 as formal machines, unless included; 5, 6. |
| F. Any talk, post, message, demonstration or investor material that describes the method | Not recorded. | Whatever it describes. | - |

Order of content, as a fact for scheduling: Concepts 5 and 6 are in no draft intended for
publication; Concepts 1 to 4, 8 and 9 are in both drafts A and B; act C covers everything.

## 11. The one note on dates

The effect of a disclosure date on a later filing differs by jurisdiction. It is the first
question for counsel (`docs/patent/QUESTIONS_FOR_COUNSEL.md`, question 1). This document states
no rule.

## 12. Items not established

| # | Item | What would establish it |
|---|---|---|
| 1 | Whether any public disclosure exists beyond acts 1 to 4 | The owner's own account of talks, messages, posts, demonstrations, investor or customer material, and social-media posts; a review of every page and blog post of the company site. |
| 2 | The date on which the company site first served the texts of Section 6 | The deployment history of the site; a web-archive lookup. |
| 3 | Whether the three texts of acts 1 to 3 changed after 2026-11-24T12:21Z | A repeat of the API requests. |
| 4 | Identity of the 17 gist files other than `README.md` with the local copies | A file-by-file comparison of the API response; the search record states it, the audit did not repeat it. |
| 5 | Whether a maintainer has responded on the issue since 12:21Z | The issue page. |
| 6 | The state of the company-site drafts at the time of any deployment | A reading of the files at that time; they were being written while this document was prepared. |
| 7 | Whether third parties have viewed or copied the gist | Not obtainable from the API fields read. |

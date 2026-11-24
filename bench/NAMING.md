# Benchmark name

Date: 2026-11-23. Status: decided. The benchmark is named **ScoreboardBench**, by Tapeout Labs.

## 1. Decision

| Item | Value |
|---|---|
| Name | **ScoreboardBench** |
| Organisation | Tapeout Labs |
| Form in a results table | `ScoreboardBench v0` (the present design), `ScoreboardBench v0.1` (first release, not made) |
| Subtitle for contexts without hardware vocabulary | "soundness and completeness of UVM monitors and scoreboards" |
| Date of decision | 2026-11-23 |
| Former working title | EscapeBench v0 (Section 2) |

## 2. Former working title and its collision

The working title was "EscapeBench v0". It is rejected for two reasons.

1. Collision. `docs/NAMING.md`, Section 5, records a GitHub search of 2026-11-23 in which the
   name `escapebench` returned `qiancheng0/EscapeBench` (18 stars), an LLM benchmark paper
   repository. The working title is the name of an existing LLM benchmark.
2. Scope. The name describes one of the four answer types (escape). False alarms, bounded claims
   and repairs are not in it.

## 3. Criteria

| # | Criterion |
|---|---|
| N1 | Says what is tested: a verification checker, not a design. |
| N2 | Covers both directions (escape and false alarm). |
| N3 | Does not collide with an existing benchmark or tool. |
| N4 | Short; usable as `<Name> v0.1` in a results table. |
| N5 | Does not imply affiliation with lowRISC, OpenTitan, Accellera or Simra AI (TapeoutBench). |

## 4. Candidates

| Name | Outcome | For | Against |
|---|---|---|---|
| **ScoreboardBench** | **Chosen** | N1: names the artifact every verification engineer recognises. N2: the name states the object, not a direction. N4. | "Scoreboard" alone attracts sports results (the same observation as `docs/NAMING.md`, Section 2, rank 2). The monitor is half of the checker and is not named. |
| CheckerBench | Rejected | N1 and N2: the checker is the object, in either direction. N4. Pairs with the paper's working title "Checking the Checker". | "Checker" is a generic word in software testing; without a subtitle the hardware context is absent. |
| UVM-EscapeBench | Rejected | Continuity with the repository name `uvm-escape`; the prefix separates it from the existing EscapeBench. | Fails N2 as the working title does. Still contains the colliding string. "UVM" is the name of the Accellera / IEEE 1800.2 methodology; the benchmark is intended to extend to checkers that are not UVM (`docs/TARGET_SURVEY.md`, Section 5). |
| EscapeBench | Rejected | Was in use as the working title. | Section 2. |

## 5. Collision check

| Check | Date | Result |
|---|---|---|
| GitHub repository search for `ScoreboardBench`, by the method of `docs/NAMING.md`, Section 5 | 2026-11-23 | No repository of this name found. |

Not checked for `ScoreboardBench`: web search engines, PyPI, npm, Hugging Face datasets, arXiv
titles, trademark registers. No collision check of any kind was run for `CheckerBench` or
`UVM-EscapeBench`.

## 6. Renaming cost and state

The decision is recorded here, in `docs/NAMING.md`, in `bench/STATUS.md` and in `README.md`.
The former working title still occurs in the following places; none has been changed.

| Place | Occurrence | Action |
|---|---|---|
| Headings and prose of `bench/DESIGN.md`, `bench/STATUS.md`, `bench/VALIDATION.md`, `bench/tasks/*.md` | "EscapeBench" | Replace by "ScoreboardBench" in a single pass, by the owner of those files. |
| `bench/graders/grade.py` | Docstring; environment variable prefix `EB_` | The prefix is an interface. It is kept or changed together with the grader freeze (`bench/STATUS.md`, Section 5.1, item 5). |
| `paper/main.tex`, Section 8 | "EscapeBench" | Replace at the next edit of the draft. |
| File names and task identifiers (`pwm-eg-escape-l1`, ...) | Do not contain the working title | No change. Files and task identifiers are not renamed. |

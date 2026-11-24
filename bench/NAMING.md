# Benchmark name

Date: 2026-11-23. Status: working title in use; decision belongs to the owner.

## 1. Working title

**EscapeBench v0.**

Known collision: `docs/NAMING.md`, Section 5, records a GitHub search of 2026-11-23 in which the
name `escapebench` returned `qiancheng0/EscapeBench` (18 stars), an LLM benchmark paper
repository, and rejected the name for the project on that ground. The working title therefore
collides with an existing LLM benchmark of the same name. It should not be published unchanged.

A second weakness: the name describes one of the four answer types (escape). False alarms,
bounded claims and repairs are not in it.

## 2. Criteria

| # | Criterion |
|---|---|
| N1 | Says what is tested: a verification checker, not a design. |
| N2 | Covers both directions (escape and false alarm). |
| N3 | Does not collide with an existing benchmark or tool. |
| N4 | Short; usable as `<Name> v0.1` in a results table. |
| N5 | Does not imply affiliation with lowRISC, OpenTitan, Accellera or Simra AI (TapeoutBench). |

## 3. Alternatives

| Rank | Name | For | Against |
|---|---|---|---|
| 1 | **CheckerBench** | N1 and N2: the checker is the object, in either direction. N4. Pairs with the paper title "Checking the Checker". | "Checker" is a generic word in software testing; without the subtitle "UVM monitors and scoreboards" the hardware context is absent. |
| 2 | **ScoreboardBench** | N1: names the artifact every verification engineer recognises. N4. | "Scoreboard" alone attracts sports results (the same observation as `docs/NAMING.md`, rank 2). The monitor is half of the checker and is not named. |
| 3 | **UVM-EscapeBench** | Continuity with the repository name `uvm-escape`; the prefix separates it from the existing EscapeBench. | Fails N2 as the working title does. Still contains the colliding string. "UVM" is the name of the Accellera / IEEE 1800.2 methodology; the benchmark is intended to extend to checkers that are not UVM (`docs/TARGET_SURVEY.md`, Section 5). |

## 4. Collision check

Not performed for the three alternatives. No GitHub, web, PyPI or trademark search was run for
`CheckerBench`, `ScoreboardBench` or `UVM-EscapeBench`. The method of `docs/NAMING.md`, Section 5,
applies and is to be run before a name is adopted.

## 5. Renaming cost

The working title occurs in the headings and prose of `bench/*.md`, in the docstring of
`bench/graders/grade.py`, in the environment variable prefix `EB_`, and in `paper/main.tex`,
Section 8. Task identifiers (`pwm-eg-escape-l1`, ...) do not contain it.

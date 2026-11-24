# Benchmark name

Date: 2026-11-23. Status: the name is **ScoreboardBench** (decision of the lead, after
`bench/AUDIT_01.md` and `paper/AUDIT_01.md`).

## 1. Name in use

**ScoreboardBench v0.** Prose and titles under `bench/` and in `paper/main.tex` use it.

Kept unchanged, because a consistent change is not trivial and nothing depends on the old name
being absent:

| Item | Form | Reason |
|---|---|---|
| Environment variable | `EB_HIDDEN_SET` | Read by `grade.py`; referenced by the audit and the validation scripts. |
| Docker container names | `eb-build-*`, `eb-run-*` | Internal to `sandbox.py`. |
| Task identifiers | `pwm-eg-escape-l1`, ... | Do not contain the benchmark name; "escape" there is the answer type. |
| File names | `bench/graders/grade.py`, ... | Do not contain the benchmark name. |
| `bench/AUDIT_01.md` | Titled "EscapeBench v0 grader audit" | The audit is another party's document and is not edited. |

## 2. The withdrawn working title

"EscapeBench" collides with `qiancheng0/EscapeBench`, an LLM benchmark paper repository
(`docs/NAMING.md`, Section 5, GitHub search of 2026-11-23). It also named one of the four answer
types only.

## 3. Known weaknesses of the name in use

1. "Scoreboard" alone attracts sports results in a search (`docs/NAMING.md`, rank 2).
2. The monitor is half of a checker and is not named.
3. The benchmark is intended to extend to checkers that are not UVM scoreboards
   (`docs/TARGET_SURVEY.md`, Section 5).

## 4. Collision check

Not performed by the author of this file for "ScoreboardBench": no GitHub, web, PyPI or trademark
search was run here. The method of `docs/NAMING.md`, Section 5, applies and is a requirement of
`bench/ROADMAP.md` before a release.

## 5. Alternatives considered

| Name | For | Against |
|---|---|---|
| CheckerBench | Names the object in either direction; pairs with the paper title. | "Checker" is generic in software testing. |
| UVM-EscapeBench | Continuity with the repository name. | Contains the colliding string; names one answer type. |

# Naming

Date: 2026-11-23. Status: decided and applied. The GitHub repository is `elcruzo/uvm-escape`
(`git remote -v`, 2026-11-23; `CITATION.cff`). The local directory keeps its earlier name; no
file depends on it. The benchmark name is decided in Section 7.

## 1. Criteria

| # | Criterion |
|---|---|
| C1 | Contains or strongly evokes terms that verification engineers and coding agents search for: uvm, scoreboard, checker, formal, testbench, verification gap, escape, conformance. |
| C2 | Short, lowercase-hyphen or openXxx style, pronounceable. |
| C3 | Does not collide with a well-known project. |
| C4 | Does not reuse the prior-art paper title "Verify the Verifier" and does not imply affiliation with lowRISC, OpenTitan or Accellera. |

## 2. Ranked candidates

| Rank | Name | Rationale | Collision findings |
|---|---|---|---|
| 1 | `uvm-escape` | Two search terms in ten characters. "Escape" is the industry word for a bug that passes verification, and "scoreboard escape" is the central object of this project. Pronounceable ("U-V-M escape"). | GitHub repository search: 0 results. Web search: no project, product or paper of this name; results are generic UVM scoreboard material. |
| 2 | `scoreboard-conformance` | Names the artifact (scoreboard) and the method (conformance) exactly; covers both directions (unsound and incomplete). Longer, and "scoreboard" alone attracts sports and game results. | GitHub: 4 results, all unrelated (a devnet miner scoreboard, a karate scoreboard, an IFC parser corpus, a forecasting scoreboard), all 0 stars. |
| 3 | `uvm-checker-conformance` | The most literal description of the method. Three words; reads as a description more than a name. | GitHub: 0 results. |
| 4 | `scoreproof` | One word, memorable, evokes "scoreboard" and "proof". Does not contain "uvm", "checker" or "formal", so it is weak on C1. | GitHub: 3 small unrelated repositories (music-score conversion, a 2048 game), 0 to 1 stars. |
| 5 | `formal-scoreboard` | Strong search terms. Reads as "a scoreboard written for formal tools", which is a different thing from auditing an existing scoreboard. | GitHub: no repository of this name; the query returns general formal/UVM portfolio repositories (0 to 4 stars). |

## 3. Decision

Chosen name: **`uvm-escape`**.

Tagline: *Active formal conformance checking of UVM scoreboards and monitors.*

## 4. Properties of the chosen name

1. C1: "uvm" and "escape" are both primary search terms; the tagline supplies "formal",
   "conformance", "scoreboard" and "monitor" for full-text search.
2. C2: ten characters, lowercase-hyphen.
3. C3: no repository, product or paper of this name was found (Section 5).
4. C4: the name shares no word with the prior-art title. "UVM" is the name of the Accellera /
   IEEE 1800.2 methodology; open-source projects conventionally carry it as a descriptive prefix
   (for example `pyuvm`, `uvm-python`). The README states that the project is not affiliated with
   Accellera, lowRISC or the OpenTitan project.
5. The name describes the unsound direction (escapes). The incomplete direction (false alarms)
   is carried by the tagline and the documentation, not by the name.

## 5. Collision check method

GitHub repository search, run 2026-11-23:

```sh
GH_TOKEN=$(command gh auth token --hostname github.com --user elcruzo) \
  command gh search repos <name> --limit 5
```

Names searched and rejected before ranking:

| Name | Finding |
|---|---|
| `scoreboard-escape` | 5 results, all games. |
| `checker-conformance` | Collides in meaning with established conformance checkers: `w3c/epubcheck` (1995 stars), `spdx/ntia-conformance-checker` (99 stars). |
| `checker-escape` | 5 results, escape-room and game repositories. |
| `openScoreboard` | Several sports-scoreboard projects of exactly this name. |
| `openchecker` | Existing software-compliance projects of this name. |
| `soundboard` | Audio applications (`Soundux/Soundux`, 2085 stars). |
| `escapebench` | `qiancheng0/EscapeBench` (18 stars), an LLM benchmark paper repository. |
| `uvm-conform`, `uvm-conformance` | The query returns a test suite for IEEE 1800.2 simulator conformance; the name would suggest conformance *to* the UVM standard. |
| `scorecheck`, `sbcheck`, `escapecheck`, `checkcheck` | Small unrelated repositories; none contains a C1 search term. |
| `uvm-soundness`, `scoreboard-soundness`, `sbconform`, `uvm-checker-audit`, `checkmate-uvm` | No collision; ranked below the five candidates on C1 or C2. |

Web search, run 2026-11-23, for `"uvm-escape"` / `"uvm escape"` with "scoreboard verification
tool": no project of that name. A second query for `scoreproof`, `openScoreboard` and
`checker-conformance` in the hardware-verification context returned no matching project.

Not checked: PyPI, npm and trademark registers.

## 6. Actions after renaming

| # | Action | State on 2026-11-23 |
|---|---|---|
| 1 | Rename the GitHub repository and update `remote.origin.url`. | Done: `origin` is `https://github.com/elcruzo/uvm-escape.git`. |
| 2 | Update `repository-code` and `url` in `CITATION.cff`. | Done. |
| 3 | Other files. | None depends on the directory or repository name: every path in the documentation is repository-relative. |

## 7. Benchmark name

The benchmark under `bench/` is named **ScoreboardBench**, by Tapeout Labs. Decision date:
2026-11-23. The full record, with criteria, is `bench/NAMING.md`.

| Name | Outcome | Reason |
|---|---|---|
| ScoreboardBench | Chosen | Names the artifact under test without naming a direction. A GitHub repository search on 2026-11-23, by the method of Section 5, found no repository of this name. |
| EscapeBench (working title) | Rejected | Collides with `qiancheng0/EscapeBench`, an existing LLM benchmark (Section 5). Names the escape direction only. |
| CheckerBench | Rejected | "Checker" is generic in software testing; the hardware context is absent without a subtitle. No collision check was run. |
| UVM-EscapeBench | Rejected | Contains the colliding string; names the escape direction only; ties the benchmark to UVM. No collision check was run. |

Not checked for `ScoreboardBench`: web search engines, PyPI, npm, Hugging Face datasets, arXiv
titles, trademark registers.

Files, task identifiers and the environment variable prefix `EB_` are not renamed. The former
working title still occurs in `bench/*.md`, `bench/graders/grade.py` and `paper/main.tex`
(`bench/NAMING.md`, Section 6).

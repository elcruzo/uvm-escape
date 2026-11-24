# Contributing

Project: **uvm-escape**. Date of this file: 2026-11-24. The repository is private and is not
released (`README.md`, Section 16); outside issues and pull requests are not open. This file
states the rules that apply to every contributor, human or agent, and that will apply to outside
contributions if the repository is opened. `README.md`, Section 4, states what exists.

## 1. Before starting

1. Read `README.md`, then `AGENTS.md`. The ground rules in `AGENTS.md` Section 3 apply to human
   and agent contributors alike.
2. Run `make setup` once, then `make rtl-trace` and `make lint`, and confirm that all three
   succeed. `scripts/setup.sh` takes no arguments: any invocation, including `--help`, runs the
   full setup and re-renders `build/ipgen` (`AGENTS.md`, Section 5.1, fact 9). It is not run
   while another job reads `build/ipgen`.
3. Check the ownership tables in `AGENTS.md` Section 7. The paths of its Section 7.2 are under
   concurrent work and are not edited. The delivered oracles, checker ports and replay engines
   are changed only under the conditions of their rows.
4. Use a private name for every scratch file and every formal job (`AGENTS.md`, Section 3.5, L13).

## 2. Rules for a contribution

| # | Rule |
|---|---|
| 1 | A claim about checker behaviour is a result only after replay through the real UVM classes. Until then it is labelled *hypothesis*. |
| 2 | Every factual statement is labelled *verified* (with the command or `file:line`), *secondhand* (with the source) or *hypothesis*. |
| 3 | A spec oracle is derived from documentation only (`AGENTS.md` Section 3.3, for each of the four targets). A contributor who has read the RTL or the checker of a target does not write oracle requirements for it. |
| 4 | The checker models reproduce the real checker, defects included. Behaviour is never corrected in the port. |
| 5 | Files under `artifacts/` are never edited. New vendored material comes with its licence and a `PROVENANCE.txt` entry (repository, commit, date, how it was rendered). The files `upstream/ISSUE_FILED.md` and `upstream/COMMENT_01_FILED.md` record text already published and are never edited. |
| 6 | `third_party/`, `build/` and `.venv/` are never committed. No credential is committed. |
| 7 | Changes under `rtl_harness/` keep `make lint` free of new warnings and keep `make rtl-trace` working for `VARIANT=master` and `VARIANT=eg`. |
| 8 | A change that alters the status of a component or a result updates the status tables in `README.md` and the relevant rows of `MEMORY.md` in the same commit. A subagent states the rows to change in its report; the lead applies them. |
| 9 | Documentation follows the writing standard in `AGENTS.md` Section 9. |
| 10 | An escape counts only if it is baseline-clean, violates the oracle under its default reading, and is accepted by the real classes with a verdict that is neither a timeout, nor invalid, nor race-dependent (`AGENTS.md`, Section 3.5, L8). |
| 11 | No document claims closure, completeness of a class list, unguided discovery, or that the project is the first of its kind (`AGENTS.md`, Sections 3.1, rule 7, and 3.5, L10). A bounded statement carries its exact space, depth, vacuity evidence and planted-defect control (L11). |
| 12 | A result that has an audit is stated at the standing the audit gives it (`AGENTS.md`, Section 3.1, rule 8). Every sentence that states the E02 finding carries its four-part qualification: reduced environment; trigger condition `G >= 5P + 3 + skew`; nearly unreachable by the regression; not reproduced in the full dvsim bench. |
| 13 | No absolute path of a workstation, personal e-mail address or host name is committed. `python3 tools/scrub_paths.py --check` exits 0 before a commit that adds result files. |
| 14 | Nothing is filed, posted or sent to an upstream project, and nothing is published or deployed, by an agent without the owner's instruction. |

## 3. Pull requests

1. One logical change per pull request; small commits with imperative subjects.
2. The description follows `docs/REPORT_TEMPLATE.md` (objective, work performed, results with
   commands, corrections, open items, next steps). Short changes may shorten each section to
   one line.
3. Reported results include the tool versions from `build/TOOL_VERSIONS.txt`.
4. A deliverable is examined by an independent checker before it is used, and the audit is
   committed beside it (`AGENTS.md`, Sections 3.4 and 3.5, L6).

## 4. Reporting a problem

Report: the command run, the full output, the content of `build/TOOL_VERSIONS.txt`, and the
operating system. An error in a document is reported the same way, citing the file and line.
Corrections are made in place and recorded; an earlier error is never silently removed.

## 5. Licence of contributions

The original material is under the Apache License 2.0 (`LICENSE`, `NOTICE`; decided on
2026-11-23, `MEMORY.md`, D18). Contributions are accepted under the same licence.

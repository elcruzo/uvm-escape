# Contributing

Project: **uvm-escape**. Issues and pull requests are welcome. The repository is early research
code; `README.md`, Section 4, states what exists.

## 1. Before starting

1. Read `README.md`, then `AGENTS.md`. The ground rules in `AGENTS.md` Section 3 apply to human
   and agent contributors alike.
2. Run `make setup`, then `make rtl-trace` and `make lint`, and confirm that all three succeed.
3. Check the ownership table in `AGENTS.md` Section 7. `spec/`, `checker_models/` and
   `harness/replay/` are in progress and are not open for outside changes yet.

## 2. Rules for a contribution

| # | Rule |
|---|---|
| 1 | A claim about checker behaviour is a result only after replay through the real UVM classes. Until then it is labelled *hypothesis*. |
| 2 | Every factual statement is labelled *verified* (with the command or `file:line`), *secondhand* (with the source) or *hypothesis*. |
| 3 | The spec oracle is derived from documentation only (`AGENTS.md` Section 3.3). A contributor who has read the RTL or the scoreboard does not write oracle requirements. |
| 4 | The checker models reproduce the real checker, defects included. Behaviour is never corrected in the port. |
| 5 | Files under `artifacts/` are never edited. New vendored material comes with its licence and a `PROVENANCE.txt` entry (repository, commit, date, how it was rendered). |
| 6 | `third_party/`, `build/` and `.venv/` are never committed. |
| 7 | Changes under `rtl_harness/` keep `make lint` free of new warnings and keep `make rtl-trace` working for `VARIANT=master` and `VARIANT=eg`. |
| 8 | A change that alters the status of a component updates the status table in `README.md` and the relevant rows of `MEMORY.md`. |
| 9 | Documentation follows the writing standard in `AGENTS.md` Section 9. |

## 3. Pull requests

1. One logical change per pull request; small commits with imperative subjects.
2. The description follows `docs/REPORT_TEMPLATE.md` (objective, work performed, results with
   commands, corrections, open items, next steps). Short changes may shorten each section to
   one line.
3. Reported results include the tool versions from `build/TOOL_VERSIONS.txt`.

## 4. Reporting a problem

Open an issue with: the command run, the full output, the content of
`build/TOOL_VERSIONS.txt`, and the operating system. An error in a document is reported the
same way, citing the file and line.

## 5. Licence of contributions

The top-level licence is to be decided by the owner (`README.md`, Section 12). Contributions
are accepted after that decision is recorded.

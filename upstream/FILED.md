# Upstream report: filed

| Item | Value |
|---|---|
| Date | 2026-11-23 |
| Issue | https://github.com/lowRISC/opentitan/issues/32615 |
| Title | [pwm,dv] Scoreboard reports "did not MATCH" on correct output when PWM_EN is written after five idle pulse cycles |
| Filed by | GitHub account `elcruzo` (Ayomide Caleb Adekoya), on the owner's instruction |
| Reproducer | https://gist.github.com/elcruzo/157f6af56a69a8cf09173caa1521e1f0 (public gist, 18 files, flat layout) |
| Text as filed | `upstream/ISSUE_FILED.md` |

## Verification before filing

1. `upstream/repro/repro.py` was run from a clean copy in both layouts (subdirectories; flat, as
   in the gist): both cases reproduce `UVM_FATAL pwm_scoreboard.sv(384)`.
2. A duplicate search immediately before filing returned no matching issue.

## Differences between `ISSUE_DRAFT.md` and the text filed

1. The two reproducer placeholders are replaced by the gist URL.
2. One limitation added: the reproducer's start-up (reset held from time zero; every register
   write issued) and the fact that all 990 verdicts are unchanged under the real bench's start-up
   (`harness/replay/validation/startup_fidelity_compare.json`).
3. One disclosure line added: the analysis was carried out with AI assistance.
4. The title omits the parenthetical about `synchronized`.

## Follow-up

Maintainer responses are to be recorded here with dates. No pull request has been opened.

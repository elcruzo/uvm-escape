# Independence log

## 1. Reading rule

1.1 The specification in `spec/` is derived from
`artifacts/opentitan_pwm/master/{README.md, doc/*.md, data/pwm.hjson}`, `harness/INTERFACE.md`,
`tools/trace.py` (trace format; opened at the lead's request), and `spec/AUDIT_01.md`.

## 2. Out-of-scope access

2.1 During the first revision, after the idle-pin treatment (now A-10) had been specified and
implemented, the file `docs/SELF_REVIEW_01.md` was opened by following a reference in
`harness/INTERFACE.md`. That file is outside the permitted sources.

2.2 No requirement, reading, default or parameter was added or changed because of that access.
The content of that file is not reproduced in `spec/`.

2.3 The treatments of A-10/A-22 and REQ-14 in the current revision follow from
`spec/AUDIT_01.md` §4.1 and from the documentation alone.

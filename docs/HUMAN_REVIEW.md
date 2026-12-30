# Human verification review brief

## Request

Ask a verification engineer familiar with UVM and OpenTitan to review the
method and one result. No human review has been recorded yet.

## Suggested session

1. Run `make demo`. Inspect the baseline, escape and severity control in
   `build/demo/`. Confirm that the logging override calls the original
   comparison and that the oracle observes the DUT pins.
2. Read [E11](RESULTS_E11.md) and [its audit](AUDIT_E11.md). Check the scope:
   the defects were found by source inspection and replay, not formal search.
3. For OpenTitan, review [E02](RESULTS_E02.md) and the
   [replay audit](../harness/replay/AUDIT_01.md). Check the sampling order,
   CDC skew assumptions, legal late enable, and whether the reduced environment
   could create a false alarm absent in the full bench.
4. Review [E05](RESULTS_E05.md) and [its audit](AUDIT_E05.md). Check baseline
   cleanliness, silent specification defaults, and the distinction between a
   solver witness and a replayed escape.

## Record

Record reviewer name (with consent), date, commit, commands and tool versions,
findings with file and line, and verdicts for each claim: supported, qualified,
refuted or not checked. Record remaining questions and whether the review was
performed on the full bench. Keep reviewer conclusions separate from author
responses. Do not describe an automated audit as human review.

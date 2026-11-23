# Session report template

Every work session and every subagent deliverable ends with a report in this fixed form. The
six sections appear in this order, with these headings, and none is omitted; a section with
nothing to record contains the single word "None." The writing standard in `AGENTS.md`,
Section 9, applies.

## 1. Skeleton

Copy the block below.

````markdown
# Session report: <short title>

Date: <YYYY-MM-DD>. Author: <agent or person>. Commit range: <first>..<last>, or "uncommitted".

## 1. Objective

One paragraph. The question the session set out to answer or the artifact it set out to
produce, and the criterion by which completion is judged.

## 2. Work performed

Numbered list. One item per action, in the order performed. Each item names the files created
or changed (repository-relative paths).

## 3. Results

One entry per result. Each entry carries an evidence label and the evidence itself.

| # | Result | Label | Evidence |
|---|---|---|---|
| R1 | <statement> | verified / secondhand / hypothesis | <command and relevant output, or file:line> |

Commands are given in full and are runnable from the repository root. A result about checker
behaviour is labelled *verified* only after replay through the real UVM classes.

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|

## 5. Open items

Numbered list. Each item states what is not yet established and what would establish it.
Form: "Not yet established: <statement>. Required: <action>."

## 6. Next steps

Numbered list in priority order. Each item is an action with an owner (agent role or person)
and a completion criterion.
````

## 2. Rules

1. The report is returned to the lead as the final message of the session. A report that
   records a review of earlier work is also committed as `docs/SELF_REVIEW_NN.md`.
2. Durable decisions, pitfalls and open questions from Sections 4 to 6 are copied into
   `MEMORY.md` in the same session.
3. Section 3 contains no result without evidence. A statement without evidence belongs in
   Section 5.
4. Section 4 is filled in whenever the session contradicts anything previously written in this
   repository, including the README status table.

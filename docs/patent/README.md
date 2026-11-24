# docs/patent: factual package for a first meeting with a patent attorney

Date: 2026-11-24. Prepared by: agent (subagent of the lead). Status: first edition; not audited;
not committed.

**Nothing in this folder is legal advice. No document here drafts a legal claim or states that
anything is or is not protectable, anticipated, valid or covered by a third party's right. The
folder states what was built, when, what is public, and what two searches found. Every legal
conclusion is counsel's.**

## 1. What the folder is

| File | Content |
|---|---|
| `INVENTION_DISCLOSURE.md` | The sections of an invention disclosure form, filled from the repository: titles, owner and contributors, field and problem, and nine concepts, each with a technical description, a block diagram, a step list, variants, a worked example, dates, the state of public disclosure, the closest documents of the two search records and the known limitations. |
| `EVIDENCE_INDEX.md` | Per concept: source files, experiment scripts, result files and audits with commit hashes and dates; the commands that reproduce each key result; the dated timeline (experiments, audits, public acts, uncommitted work, every commit). |
| `DISCLOSURE_TIMELINE.md` | Every public act found, with UTC and US Eastern timestamps, URL, account and verbatim extracts; what is not public; the planned acts and the concepts each would make public. |
| `QUESTIONS_FOR_COUNSEL.md` | 24 questions in priority order, each with the facts behind it; a cross-reference to the 23 questions of `docs/PATENT_SEARCH.md`, Section 5. |

Source records, outside this folder: `docs/PATENT_SEARCH.md` and `docs/AUDIT_PATENT_SEARCH.md`;
`docs/NOVELTY_SEARCH.md` and `docs/AUDIT_NOVELTY_SEARCH.md`; `docs/PRIOR_ART_VERIFIED.md` (a
file name of the repository); `upstream/FILED.md`, `ISSUE_FILED.md`, `COMMENT_01_FILED.md`;
`docs/RESULTS_E01.md` to `docs/RESULTS_E08.md` with their audits.

## 2. State of the package

1. Reference state: repository commit `b57fa12` (2026-11-24 07:38:09 -0500) and the working tree
   up to 07:45; GitHub and site checks at 2026-11-24T12:21Z, 12:33Z and 12:42Z.
2. The repository was changing while the package was written. Concepts 5 (soundness matrix) and
   6 (derivation of a checker model) are marked provisional.
3. No independent examiner has checked the package. `AGENTS.md`, Section 3.4, rule 1, requires
   one before the package is used.
4. Items that could not be verified are listed in the last section of each document.

## 3. How to keep it current

| Event | Update |
|---|---|
| Any public act (post, page deployment, preprint, talk, repository made public, upstream report) | Add a row to `DISCLOSURE_TIMELINE.md`, Sections 2 and 9, with both timestamps, the URL, the account and a verbatim extract; move the act out of Section 10. Do this on the day of the act. |
| A new commit that adds or changes a result or an audit | Add the commit to `EVIDENCE_INDEX.md`, Sections 2, 4 and 5; regenerate Section 8 from `git log --reverse --date=iso` (the table is produced by script, not typed). |
| A concept changes state (for example a results document or an audit for E09; a formal model from the extraction route; an audit of E07) | Update the concept's section and the summary table (Section 5) of `INVENTION_DISCLOSURE.md`; remove "provisional" only when an audit file exists. |
| A new search or a professional search report | Add its documents to the "closest documents" tables; do not delete earlier entries. |
| An answer from counsel | Record it in a separate, dated file. Do not edit the questions to match the answers. |
| A correction | Make it in place and list it in a "Corrections" section of the document (`AGENTS.md`, Section 3.4, rule 4). |

Rules for every edit: the evidence labels of `AGENTS.md`, Section 3.1; the writing standard of
its Section 9; no statement of law; none of the phrases excluded by the first paragraph above.
Whether this folder is committed at all is question Q11 for counsel; it is uncommitted today.

## 4. Checklist for the meeting

Bring:

1. The four documents of this folder, and the two search records with their audits.
2. The three filed texts (`upstream/ISSUE_FILED.md`, `upstream/COMMENT_01_FILED.md`, the gist
   `README.md`) and the URLs of Section 2 of the disclosure timeline.
3. The paper draft (`paper/main.pdf`) and the two drafted company-site pages, marked "not
   published".
4. `git log --date=iso` of the repository (Section 8 of the evidence index).
5. The terms of the hosted AI service under which the work was done (Q10).
6. `LICENSE` and `NOTICE` of the repository; the `LICENSE` of the vendored OpenTitan files.

Establish before the meeting (the owner; these are gaps of the record):

1. Every public or semi-public communication about this work outside GitHub: talks, messages,
   posts, demonstrations, investor or customer material.
2. The deployment history of `https://tapeoutlabs.com`, in particular the date on which the
   FAQ sentences quoted in the disclosure timeline, Section 6, were first served.
3. The owner's own dated notes, prompts or transcripts that show his direction of the work; the
   origin memo mentioned by the patent search.
4. The legal form of Tapeout Labs and its relation to the owner; any employer, university or
   funder with a possible claim; any other person who contributed.
5. The jurisdictions of interest.
6. Whether this folder is to be committed and pushed (Q11).

Scheduling fact from the record: the acts A to F of the disclosure timeline, Section 10, are
the acts that would make further concepts public, and Q1, Q4 and Q5 are the questions that
concern them. The effect of disclosure dates differs by jurisdiction and is the first question
for counsel.

Ask first (the full list is in `QUESTIONS_FOR_COUNSEL.md`):

1. Q1: the date each office assigns to the acts of 2026-11-23 US Eastern (2026-11-24 UTC) and
   the filing calendar per jurisdiction.
2. Q4 and Q5: whether to hold further publication, and whether a first filing before it is
   advisable and what it must contain.
3. Q7 and Q8: inventorship where AI systems performed the implementation, and the records to
   preserve.
4. Q12: the owner's question whether evidence at larger scale is needed before filing.
5. Q16: the documents the search marked "possibly — an attorney must construe".

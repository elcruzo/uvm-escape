# Patent-literature search: formal conformance checking of testbench checkers

Date of search and of this document: 2026-11-24. Author: agent (subagent of the lead). Commit
range: uncommitted. Revision 2, after the independent audit `docs/AUDIT_PATENT_SEARCH.md`
(verdict: accurate with listed corrections); the corrections applied are listed in Section 1.9.

Status, stated plainly:

1. **Legal status was not obtained for any document.** Neither this search nor its audit reached
   USPTO Patent Center or any register. Four status lines were read on Google Patents pages
   (D01, D05, D08, D09); the audit could not reproduce them. Whether any patent named here is in
   force, lapsed or expired, and whether any application is pending, granted or abandoned, is
   not known.
2. **No non-US patent database was reached, by the search or by its audit.** Espacenet, WIPO
   Patentscope, Lens.org and DEPATISnet refused or required a challenge. The record is a search
   of the United States full-text collections (USPTO Patent Public Search), plus 22 queries on
   Google Patents before it refused automated queries.
3. **This document is not legal advice** and contains no claim construction (Section 1.2).

## Contents

1. Purpose, limits, method, queries, databases
2. The project's own public disclosure of 2026-11-23
3. Document-by-document record
4. Per-element summary, T1 to T7
5. Questions for the attorney
6. What was not searched

## 1. Purpose, limits, method, queries, databases

### 1.1 Purpose

This document prepares a conversation between the owner of the project and a patent attorney. It
records what published patents and patent applications say about seven technical elements of the
project (Section 1.3), and what the project itself has already made public (Section 2).

### 1.2 Limits

1. **This document is not legal advice.** It contains no opinion on patentability, validity,
   infringement or freedom to operate.
2. It is a search by an AI agent of public databases on 2026-11-24. It is not a professional
   search and it is not exhaustive (Section 6).
3. **No claim construction is performed.** The column "claims read on the project's practice"
   compares the plain words of a claim with what the repository does. Where the answer turns on
   the meaning of a claim term, the entry is "possibly — an attorney must construe". An entry
   "not met" names the claim limitation that the plain words do not match; it is a lay reading
   and not a conclusion of non-infringement.
4. Legal status (in force, expired, abandoned, pending) is recorded only where a database showed
   it. The USPTO full-text record does not show it. Every status must be checked in USPTO Patent
   Center before it is relied on.
5. The claims of a published application are the claims as published. Claims change during
   examination.
6. Evidence labels follow AGENTS.md, Section 3.1. A statement about the content of a patent
   document is *verified* (read directly in the full-text record named in Section 1.5) unless it
   is marked otherwise. No statement of law is made; Section 2.4 lists topics for counsel.

### 1.3 The technical elements

| Id | Element | How the project practises it (verified by reading the cited file) |
|---|---|---|
| T1 | A formal model of a simulation testbench checker (scoreboard and monitor) is composed with the design under test; model checking searches for a trace on which the checker rejects the unmodified design. | Product machine `harness/formal/conf_rtl.sv`: unmodified `pwm_core` and `pwm_chan` (translated by sv2v), the checker port, the oracle; SymbiYosys cover `c_reject` (`docs/RESULTS_E03.md`, Section 2; `docs/RESULTS_E04.md`, Section 1). |
| T2 | A formal model of the checker is composed with an independently derived specification model; the search is for a trace that the checker accepts and the specification forbids, without design mutation. | `pg_conf_free`: pins free, query "the checker port has not rejected, it has compared at least one item, and the oracle has reported a specification violation" (`docs/RESULTS_E06.md`, Section 3.3.1). RTL mutants are used afterwards, in simulation, to realise the mechanisms found (Section 3.4.1 there), and one planted mutant is used as a control in formal stages (Section 3.0 there). |
| T3 | A specification oracle with two verdict layers and several admissible interpretations: a violation only if every interpretation is contradicted; documentation silence reported separately. | `spec/silent_defaults.md`, items 1.1 to 1.4: a deviation from a silent default sets `silent_viol` and never `spec_viol`; hypotheses differ in dwell, alignment and latency. `docs/RESULTS_E06.md`, Section 3.3.1: `req_viol` is the union over the readings alive at the violation. |
| T4 | The formal model of the checker is validated by differential replay against the original checker code executed in a simulator; that replay is the acceptance gate for formal counterexamples. | `docs/RESULTS_E04.md`, Section 3.1 (four checks; check 4 is the real, unmodified UVM classes); `harness/replay/AUDIT_01.md`, Section 2 (the three checker sources are compiled unmodified); AGENTS.md, Section 3.1, rule 1. |
| T5 | Automatic derivation of a synthesizable or formal transition-system model from class-based testbench code. | The audited ports under `checker_models/` are hand-written by a checker-port agent (AGENTS.md, Section 7). In progress on the search date, not audited, created on 2026-11-24 by another agent while this search ran; only the header comments were read: `tools/extract/sv2py.py` (route "translation": the Verilator JSON syntax tree of the class-based SystemVerilog is translated into Python coroutines; "No statement of a translated function is written by hand"), `tools/extract/diff_derived.py` (differential test of the derived model against the real UVM classes), `tools/extract/learn_pattgen.py` (route "learning": active automata learning of the checker's accept/reject behaviour, algorithms `lstar` and `kv`, membership oracles `hand`, `derived`, `replay`). The derived model is a Python program; no synthesizable or SymbiYosys model derived automatically was seen. |
| T6 | A per-requirement soundness or coverage metric of a checker, computed by formal search against a specification. | `docs/RESULTS_E06.md`, Section 3.3.1: every escape lies in one of 56 cells, requirement group (8 values) times monitor state (7 values), one cover statement per cell. Section 3.4.1 there: acceptance counts per design fault, measured by simulation and replay. In progress on the search date, not audited: `docs/DESIGN_SOUNDNESS_MATRIX.md` (2026-11-24; Section 1 read), a matrix of documented requirement against checker verdict with the cell values SOUND within bounds, ESCAPE, EMPTY, NOT DECIDED. |
| T7 | The pipeline as a tool-graded benchmark for AI agents, graded by re-executing the real checker. | `bench/DESIGN.md` (design; "No agent has been run", line 5). |

### 1.4 Method

1. The repository documents named in the assignment were read first: AGENTS.md Sections 3.1 and
   9, `docs/RESULTS_E03.md`, `docs/RESULTS_E04.md` (revision 2; header, Sections 1 to 3.1 and
   3.10), `docs/RESULTS_E06.md` (revision 2; header, Sections 1 to 3.0, 3.3.1, 3.4.1 opening,
   3.5), `spec/silent_defaults.md`, `harness/replay/AUDIT_01.md` Sections 1 to 3,
   `upstream/FILED.md`, `upstream/ISSUE_FILED.md`, `upstream/COMMENT_01_FILED.md`,
   `upstream/repro/README.md`. `harness/replay/README.md` does not exist. Files that other agents
   created during the session (`tools/extract/`, `docs/DESIGN_SOUNDNESS_MATRIX.md`) were read in
   their headers only, after the main search; queries U63 to U66 were added for them.
2. The starting document was US 2024/0419880 A1. The assignment names it as the patent of the
   project's origin memo. `grep -rIl 20240419880` over the repository (excluding `third_party/`,
   `build/`, `.venv/`, `.git/`) returns no file: the memo is not in the repository.
3. From the starting document the search followed its cited documents (five, listed on its Google
   Patents page), its classification (CPC G06F 30/33, G06F 30/3323) and the keyword families of
   the assignment, one element at a time.
4. Each candidate was opened and its independent claims were read (exceptions are named in the
   tables of Section 3). For the documents of Section
   3 the description was searched with regular expressions for the terms of the element concerned
   and the matching passages were read. No description was read from beginning to end.
5. **Quotation rule (AGENTS.md, L1).** Every claim quoted in Section 3 was inserted into this
   file by a script from the `claimsHtml` field of the USPTO full-text record of the document,
   with markup tags removed and white space normalised. No quotation comes from a summarising
   tool. In the USPTO text, `.sub.` marks a subscript.
6. Citations of a document by later documents were followed with the USPTO field `.urpn.` for
   three documents (queries U38 to U40). Forward citations of applications are not indexed in
   that field (query U23 returned nothing).

### 1.5 Databases reached and not reached

| Database | Result on 2026-11-24 | Use |
|---|---|---|
| USPTO Patent Public Search (`ppubs.uspto.gov`), collections US-PGPUB, USPAT, USOCR | Reached. Session: `POST https://ppubs.uspto.gov/api/users/me/session`; search: `POST /api/searches/searchWithBeFamily` (BRS syntax, family filtering on); document: `GET /api/patents/highlight/<guid>?queryId=1&source=<USPAT or US-PGPUB>&includeSections=true&uniqueId=` (without `queryId` the request returns HTTP 400). | All 67 queries of Section 1.7; full text of every document of Section 3. |
| Google Patents (`patents.google.com`) | Reached for 22 queries (`/xhr/query?url=q%3D...`) and four document pages (`/patent/<number>/en`: US20240419880A1, US9443044B2, US11941335B1, US20140089872A1), then every request returned the page "We're sorry... your computer or network may be sending automated queries". Four later attempts in the same session, one of them through the fetch tool (HTTP 503), were refused. The refusal was not circumvented. | Queries G1 to G22 of Section 1.6; status, citation lists and priority dates of D01, D05, D08 and D09. |
| Espacenet (`worldwide.espacenet.com`) | Not reached: HTTP 403 to `curl` and to the fetch tool. | None. |
| WIPO Patentscope (`patentscope.wipo.int`) | Not reached: the result page returned a picture CAPTCHA ("Please select the picture with snow"). Not circumvented. | None. |
| Lens.org | Not reached: the search page is a script-rendered application shell without results; `api.lens.org` returned HTTP 401 (access token required). | None. |
| `freepatentsonline.com`, `patents.justia.com` | Not reached: HTTP 403. | None. |

Consequence: patents and applications published only outside the United States (CN, EP, JP, KR,
WO without a US family member) are covered only by the 22 Google Patents queries.

### 1.6 Queries, Google Patents

The number is `total_num_results` of the response. At most 25 results per query were listed and
their titles read.

| # | Query | Results |
|---|---|---|
| G1 | `"testbench" "scoreboard" "model checking" "false failure"` | 0 |
| G2 | `(testbench OR "verification environment") (scoreboard OR checker OR monitor) ("formal verification" OR "model checking") ("false failure" OR "false fail" OR "false alarm")` | 21 |
| G3 | `"testbench qualification"` | 1 |
| G4 | `"quality of the verification environment" mutation testbench` | 5 |
| G5 | `(scoreboard) ("formal model" OR "formal verification") (testbench) (escape OR "bug escape") specification "reference model"` | 0 |
| G6 | `"formal verification" of "testbench" checker correctness "the checker" "false negative" "false positive" hardware design` | 0 |
| G7 | `"scoreboard" "UVM" "formal" "counterexample" "replay" simulation` | 0 |
| G8 | `"synthesizable testbench" UVM formal` | 0 |
| G9 | `(UVM OR "class-based") testbench (synthesizable OR synthesis) (transactor OR emulation OR acceleration) "automatically" convert classes` | 23 |
| G10 | `"checker completeness" formal` | 1 |
| G11 | `"mutation" "testbench" "checker" "not detected" formal "device under test" coverage "properties"` | 0 |
| G12 | `"functional qualification" testbench mutation` | 3 |
| G13 | `(testbench OR "verification environment") "mutation" (checker OR scoreboard) "formal" "specification" (unsound OR incomplete OR "false negative")` | 10 |
| G14 | `"scoreboard" "formal verification" testbench (convert OR translate OR synthesize) "simulation testbench" "formal testbench"` | 0 |
| G15 | `"simulation testbench" "formal verification" reuse (checker OR monitor OR scoreboard) (synthesizable OR "converted")` | 3 |
| G16 | `"verification environment" "formal" "bug in the testbench" OR "testbench bug" OR "testbench error" "model checking"` | 4 |
| G17 | `"reference model" "scoreboard" "equivalence checking" OR "model checking" "specification" testbench "bug" verification` | 37 (25 listed) |
| G18 | `"testbench" "false failure" simulation design verification` | 2 |
| G19 | `"false fail" testbench "design under test" checker` | 2 |
| G20 | `assignee:certess` | 1 (unrelated) |
| G21 | `inventor:"Mark Hampton" mutation` | 8 |
| G22 | `"formal" "testbench" "verify the testbench" OR "verification of the testbench" OR "validating the testbench" OR "testbench verification" "design under test"` | 172 (19 listed) |
| G23 | `(scoreboard OR "reference model") testbench ("formal verification" OR "model checking") (UVM) (bug OR error) "in the scoreboard" OR "scoreboard error" OR "reference model error"` | refused |
| G24 | `(验证平台 OR testbench) (计分板 OR scoreboard OR 参考模型) (形式验证 OR "formal verification") (误报 OR "false alarm" OR 正确性)` | refused |

### 1.7 Queries, USPTO Patent Public Search

Syntax: BRS. `.clm.` claims, `.ab.` abstract, `.ti.` title, `.as.` assignee, `.in.` inventor,
`.cpc.` classification, `.urpn.` US reference cited, `.pn.` number; `NEARn`, `SAME` (same
paragraph), `ADJ`; `$` truncation. "Families" is `numberOfFamilies` of the response, recorded in
a second pass on the same day. The titles of all families were read for every query. Results
are sorted by publication date, newest first. U1 and U2 are tests of the interface (U2 uses
adjacency where OR was intended and is superseded by U3). U63 to U66 were added late in the
session (Section 1.4, item 1); U67 was added in revision 2.

| # | Query | Families |
|---|---|---|
| U1 | `"9032345".pn.` | 1 |
| U2 | `(testbench "verification environment") AND (scoreboard checker) AND "model checking" AND ("false failure" "false fail" "false alarm")` | 0 |
| U3 | `(testbench OR "test bench" OR "verification environment") AND (scoreboard OR checker OR monitor) AND ("model checking" OR "formal verification" OR "bounded model") AND ("false failure" OR "false fail" OR "false alarm" OR "false negative")  AND (G06F30/3323 OR G06F30/33 OR G06F11/36$).cpc.` | 28 |
| U4 | `(scoreboard) AND ("model checking" OR "formal verification" OR "model checker") AND (UVM OR "universal verification methodology")` | 7 |
| U5 | `(scoreboard SAME (formal OR "model checking" OR "model checker" OR synthesizable))` | 6 |
| U6 | `("formal model" OR "formal representation") NEAR5 (testbench OR "test bench" OR scoreboard OR "verification environment")` | 2 |
| U7 | `((verif$ OR validat$ OR qualif$) NEAR3 (testbench OR "test bench" OR "verification environment" OR scoreboard)).ti.` | 46 |
| U8 | `(testbench OR "test bench") SAME (checker OR scoreboard) SAME (incorrect$ OR erroneous$ OR false$) SAME (fail$ OR reject$ OR flag$) SAME (correct ADJ (design OR behavior OR output))` | 0 |
| U9 | `(onespin).as. AND (completeness OR "gap free" OR "quality of a set of properties" OR "property set")` | 5 |
| U10 | `(specification OR requirement$1) SAME (ambigu$ OR "multiple interpretations" OR "alternative interpretations" OR underspecif$) SAME (assertion$1 OR propert$ OR checker OR "reference model") AND (G06F30/33$ OR G06F30/3323 OR G06F11/36$).cpc.` | 14 |
| U11 | `("multiple interpretations" OR "plurality of interpretations" OR "candidate interpretations" OR "admissible interpretations") AND (assertion$1 OR "formal propert$") AND (specification) AND (hardware OR "circuit design" OR RTL)` | 42 |
| U12 | `(violation SAME (every OR all OR each) SAME interpretation$1) AND (specification) AND ("circuit design" OR RTL OR "hardware design")` | 22 |
| U13 | `(("specification" NEAR3 silent) OR "unspecified behavior" OR "underspecified") SAME (report$ OR flag$ OR classif$) AND ("formal verification" OR "model checking") AND (G06F30/33$).cpc.` | 0 |
| U14 | `("natural language" NEAR5 specification) AND (assertion$1) AND (ambigu$) AND (G06F30/33$).cpc.` | 5 |
| U15 | `(counterexample OR "counter example" OR witness) SAME (replay$ OR "re-simulat$" OR resimulat$) SAME (testbench OR "test bench" OR checker OR scoreboard) AND ("formal verification" OR "model checking") AND (G06F30/33$).cpc.` | 0 |
| U16 | `((testbench OR "test bench" OR checker OR scoreboard OR monitor) NEAR8 (synthesizable OR "formal model") NEAR8 (equivalen$ OR differential OR compar$ OR validat$)) AND (simulation) AND (G06F30/33$).cpc.` | 9 |
| U17 | `(UVM OR "class-based" OR "object-oriented" OR "class based") SAME (testbench OR "test bench") SAME (synthesiz$ OR "formal model" OR "transition system" OR "finite state machine") SAME (convert$ OR translat$ OR compil$ OR transform$ OR deriv$)` | 0 |
| U18 | `("synthesizable testbench" OR "synthesizable test bench" OR "synthesizable transactor" OR "synthesizable checker" OR "synthesizable scoreboard" OR "synthesizable monitor")` | 15 |
| U19 | `(scoreboard OR "reference model") SAME (emulat$ OR accelerat$) SAME (synthesiz$) AND (UVM OR SystemVerilog OR "system verilog")` | 1 |
| U20 | `(requirement$1 SAME (checker OR scoreboard OR assertion$1) SAME (coverage OR metric OR score) SAME (formal$ OR "model check$")) AND (testbench OR "test bench" OR "verification environment") AND (specification) AND (G06F30/33$).cpc.` | 4 |
| U21 | `((benchmark OR evaluat$ OR grad$ OR scor$) NEAR8 ("language model" OR LLM OR "AI agent" OR "artificial intelligence agent")) AND (testbench OR "test bench" OR scoreboard) AND ("formal verification" OR "model checking" OR simulat$) AND (G06F30/$).cpc.` | 10 |
| U22 | `("large language model" OR LLM OR "generative") AND (testbench OR "test bench") AND (scoreboard OR checker) AND (mutat$ OR "bug injection" OR "injected bug$1") AND (G06F30/33$).cpc.` | 0 |
| U23 | `("20240419880" OR "2024/0419880").ref.` | 0 |
| U24 | `(breker OR axiomise OR "real intent").as. AND (testbench OR "test bench" OR scoreboard OR checker) AND (formal OR "model checking")` | 7 |
| U25 | `(arm OR nvidia OR google OR qualcomm OR "advanced micro devices" OR apple OR amazon).as. AND (scoreboard OR (testbench NEAR3 checker)) AND ("formal verification" OR "model checking") AND (G06F30/33$).cpc.` | 1 |
| U26 | `(mentor OR siemens).as. AND (scoreboard OR checker) AND (testbench OR "test bench") AND (formal) AND (mutat$ OR qualif$ OR "testbench quality" OR "checker quality")` | 1 |
| U27 | `(synopsys OR springsoft OR certess).as. AND ((checker OR testbench OR "verification environment") NEAR4 (quality OR qualif$ OR robust$))` | 5 |
| U28 | `(cadence OR jasper).as. AND ((checker OR testbench) NEAR4 (completeness OR quality OR qualif$)) AND formal` | 2 |
| U29 | `(testbench OR "test bench" OR "verification environment") SAME ("too strict" OR overconstrain$ OR "over-constrain$" OR "false error" OR "spurious failure" OR "spurious error" OR "false positive") SAME (checker OR scoreboard OR assertion) AND (G06F30/33$).cpc. AND (formal OR "model checking")` | 2 |
| U30 | `((checker OR scoreboard OR monitor) NEAR6 (unsound OR incomplete OR "miss$ bug$1" OR escape$1)) AND (testbench OR "test bench") AND ("reference model" OR specification) AND (formal OR "equivalence check$") AND (G06F30/33$).cpc.` | 2 |
| U31 | `((checker OR scoreboard OR "verification IP" OR monitor) NEAR5 (bug$1 OR defect$1 OR error$1 OR flaw$1) NEAR8 (testbench OR "test bench" OR "verification environment")) AND ("model checking" OR "formal verification" OR "bounded model checking") AND (G06F30/3323).cpc.` | 2 |
| U32 | `("test oracle" OR "test oracles") AND ("model checking" OR "model checker") AND ((oracle NEAR6 (incorrect OR wrong OR faulty OR unsound OR validat$ OR verif$)))` | 4 |
| U33 | `(testbench OR "test bench") SAME (checker OR scoreboard OR monitor) SAME (compos$ OR combin$ OR instantiat$ OR bind OR bound) SAME ("formal tool" OR "model checker" OR "formal engine" OR "formal verification tool") SAME (specification OR "reference model" OR "golden model")` | 2 |
| U34 | `(("simulation checker" OR "simulation checkers" OR "simulation monitor" OR "simulation testbench") NEAR10 (formal)) AND (reus$ OR convert$ OR translat$ OR port$) AND (G06F30/33$).cpc.` | 4 |
| U35 | `((assertion$1 OR checker$1) NEAR4 (qualit$ OR correct$ OR validat$ OR vacu$)) SAME ("false positive" OR "false negative" OR "false failure") AND (testbench OR "test bench") AND (G06F30/3323).cpc.` | 1 |
| U36 | `(G06F30/3323).cpc. AND (scoreboard)` | 15 |
| U37 | `("design under test" OR "device under test" OR DUT) SAME (unmodified OR "bug-free" OR "bug free" OR "known good" OR golden) SAME (checker OR scoreboard OR testbench) SAME (fail$ OR error) SAME ("testbench bug" OR "checker bug" OR "bug in the checker" OR "error in the testbench" OR "testbench error" OR "testbench issue")` | 0 |
| U38 | `("8359559" OR "20110302541").urpn.` | 2 |
| U39 | `("8166430" OR "7571398" OR "20070226663").urpn.` | 9 |
| U40 | `("7797123" OR "20090319252").urpn.` | 6 |
| U41 | `(transactor$1 NEAR6 (synthes$ OR generat$) NEAR8 (automatic$)) AND (UVM OR SystemVerilog OR "class") AND (emulat$) AND (testbench OR "test bench")` | 0 |
| U42 | `((UVM OR "universal verification methodology") NEAR10 (accelerat$ OR emulat$)) AND (synthesizable NEAR6 (monitor OR scoreboard OR checker OR driver OR testbench))` | 0 |
| U43 | `(("large language model" OR LLM) SAME (specification) SAME (ambigu$ OR inconsisten$ OR underspecif$ OR interpretation$1)) AND (assertion$1 OR "formal propert$" OR testbench) AND (G06F30/$).cpc.` | 0 |
| U44 | `(("reference model" NEAR8 (verif$ OR validat$ OR check$) NEAR8 (formal$ OR "model check$" OR "equivalence")) AND (testbench OR "test bench" OR scoreboard)) AND (specification) AND (G06F30/33$).cpc.` | 4 |
| U45 | `(testbench OR "test bench") AND (mutat$ NEAR6 (testbench OR "test bench" OR checker OR scoreboard OR assertion))  AND (formal OR "model checking") AND (G06F30/33$ OR G06F11/36$).cpc.` | 7 |
| U46 | `((synthesiz$ OR compil$) NEAR5 (testbench OR "test bench")).ab. AND (emulat$ OR formal OR accelerat$)` | 7 |
| U47 | `((class OR classes OR "object-oriented" OR "dynamic object$1") NEAR8 (synthesiz$) NEAR8 (testbench OR "test bench" OR SystemVerilog OR "verification component$1"))` | 0 |
| U48 | `((testbench OR "test bench" OR "verification environment") NEAR6 (convert$ OR translat$ OR transform$) NEAR6 (formal OR "model check$" OR "state machine" OR "transition system"))` | 6 |
| U49 | `((benchmark OR "task set" OR leaderboard) SAME (agent$1 OR "language model$1") SAME (grad$ OR scor$ OR evaluat$) SAME (simulat$ OR "re-execut$" OR execut$) SAME (verification OR testbench OR hardware OR RTL OR Verilog))` | 31 |
| U50 | `((soundness OR completeness) NEAR5 (checker OR scoreboard OR testbench OR monitor)) AND (requirement$1 OR specification) AND (formal OR "model checking") AND (G06F30/33$ OR G06F11/36$).cpc.` | 11 |
| U51 | `(G06F30/3323).cpc. AND (testbench OR "test bench") AND ((specification NEAR6 (oracle OR "golden" OR "independent$")) SAME (checker OR scoreboard OR monitor))` | 1 |
| U52 | `(Grosse.in. AND Hampton.in.)` | 3 |
| U53 | `(scoreboard).clm. AND (formal OR "model checking" OR propert$) AND (G06F30/33$ OR G06F11/$).cpc.` | 13 |
| U54 | `((testbench OR "test bench") NEAR8 (accelerat$ OR emulat$) NEAR8 (behavioral OR "non-synthesizable" OR unsynthesizable) NEAR8 (compil$ OR synthes$ OR convert$))` | 11 |
| U55 | `(("language model$1" OR LLM$1) SAME (benchmark$1 OR evaluat$) SAME (Verilog OR RTL OR "hardware description") SAME (testbench$2 OR simulat$ OR "formal verification")).ab,clm.` | 0 |
| U56 | `(testbench OR "test bench" OR "verification environment") AND ((checker OR scoreboard OR monitor) NEAR10 ("formal model" OR "abstract model" OR "synthesizable model") NEAR10 (original OR simulation) NEAR10 (compar$ OR "cross-check$" OR "co-simulat$" OR equivalen$))` | 0 |
| U57 | `(G06F30/3308 AND G06F30/3323).cpc. AND ((counterexample OR "counter-example" OR witness) NEAR10 (simulat$) NEAR10 (confirm$ OR validat$ OR reproduc$ OR replay$)) AND (testbench OR "test bench") AND (checker OR monitor OR scoreboard)` | 0 |
| U58 | `("scalable-logic coverage evaluation").ti.` | 1 |
| U59 | `(Bingham.in. AND Baumgartner.in.) AND (testbench).ti.` | 1 |
| U60 | `("evaluating a test program quality" OR "evaluating the quality of a computer program").ti.` | 0 |
| U61 | `("playback methodology for verification components").ti.` | 0 |
| U62 | `(Kumaragurunathan.in.)` | 1 |
| U63 | `("automata learning" OR "automaton learning" OR "model learning" OR "L* algorithm" OR Angluin OR "regular inference" OR "model inference") AND (testbench OR "test bench" OR scoreboard OR "verification component" OR "verification IP" OR (checker SAME simulat$)) AND (G06F30/$ OR G06F11/36$).cpc.` | 18 |
| U64 | `((learn$ OR infer$) NEAR6 (automaton OR automata OR "state machine" OR "finite state")) AND ((membership OR equivalence) NEAR3 quer$) AND (hardware OR circuit OR testbench OR "test bench") AND (G06F30/$ OR G06F11/$).cpc.` | 4 |
| U65 | `(("abstract syntax tree" OR "syntax tree") SAME (testbench OR "test bench" OR "verification component" OR UVM OR "class") SAME (translat$ OR convert$ OR transform$)) AND (SystemVerilog OR "system verilog") AND (formal OR emulat$ OR "executable model" OR Python OR "C++")` | 0 |
| U66 | `((matrix OR table) NEAR10 requirement$1 NEAR10 (checker OR scoreboard OR assertion$1 OR testbench OR "test bench")) AND ("formal verification" OR "model checking") AND (escape$1 OR undetect$ OR "not detected" OR unsound OR sound$) AND (G06F30/33$ OR G06F11/36$).cpc.` | 0 |
| U67 | `("7257802" OR "20050144585" OR "7260798" OR "20050198606").urpn.` | 24 |

### 1.8 Assignees and classes covered

| Item | Queries |
|---|---|
| Synopsys, SpringSoft, Certess | G12, G20, G21, U27, U52, U60; documents D02, D07, D10, D12, D20 |
| Cadence, Jasper | G10, U28; documents D05, D06, D15, D19 |
| Siemens, Mentor, OneSpin | U9, U26, U67; documents D03, D04, D22 |
| IBM | starting document; documents D01, D09, D13, D21 |
| Breker, Axiomise, Real Intent | U24 (seven Real Intent documents of 2000 to 2016, none on checker validation; no Breker or Axiomise hit; one Axiomise application, WO 2025/229333 A1 "Deadlock/livelock detection", appeared in G17 and is unrelated) |
| Arm, Nvidia, Google, Qualcomm, AMD, Apple, Amazon | U25 (one hit: US 12,175,178 B1, Section 3.23) |
| Intel | appeared in U18 and U21 (Section 3.23) |
| AI-for-EDA companies | U21, U22, U43, U49, U55; documents D17 |
| CPC G06F 30/33, 30/3308, 30/3323, 30/398, G06F 11/36xx | used as a filter inside keyword queries (the `.cpc.` terms of Section 1.7). No class was enumerated in full. |

### 1.9 Corrections of revision 2

Source: `docs/AUDIT_PATENT_SEARCH.md`, Section 7. Each earlier statement is named with its
correction (AGENTS.md, Section 3.4, rule 4).

| # | Earlier statement | Correction |
|---|---|---|
| 1 | Section 3.14 (D14), T5: dependent claims 5, 6, 16, 17 were read and "none of those recites the behavioural model". | Understated. Claims 14, 18, 19 and 20 recite a synthesizable behavioural model of an active verification component. They are now quoted and entered; claims 2 and 16 are named for T4. |
| 2 | Section 3.8 (D08): claim 18 attributed to the application only. | Wrong. The granted patent has independent claims 1, 13 and 18. Claim 18 is quoted and compared. |
| 3 | Section 3.20 (D20): independent claims 1 and 8. | Incomplete. Claim 15 is a third independent claim. The date 2012-07-30 is not in the USPTO record. |
| 4 | Sections 3 and 4, T5: no document on synthesis of testbench code for emulation. | Omission. US 7,257,802 B2, US 2005/0144585 A1 and US 7,260,798 B2 (Mentor Graphics) are added as D22; US 8,443,316 B1 is moved from "not opened" to "opened". |
| 5 | Section 2.2, T1: the witness's configuration, write times and the scoreboard's lead listed as not disclosed. | Overstated. The gist `README.md` publishes them; only their role as free variables of the search is unpublished. The second sentence on the finding (issue, line 7) is added. The line reference of the gist quotation is corrected. |
| 6 | Sections 2.2, 2.4, 3.3, 3.10, 3.14, 3.21, 4, 5 and 6: sentences that characterised a document as "prior art", a publication as "enabling" or "the first public disclosure", or that stated law. | Reworded into statements of what a document says and when it was published, or into questions for counsel. |
| 7 | Section 2.1: privacy of the repository labelled secondhand. | Verified by the audit (authenticated API, field `private` = true, 2026-11-24). |
| 8 | Section 5, question 2: T2 and T3 "are not" disclosed. | Aligned with Section 2.2: both are published in part. |
| 9 | Section 1.5: document endpoint without `queryId`. | Corrected. |

## 2. The project's own public disclosure of 2026-11-23

### 2.1 Facts of the disclosure

| Item | Value | Evidence |
|---|---|---|
| Venue 1 | Public issue `lowRISC/opentitan#32615`, https://github.com/lowRISC/opentitan/issues/32615 | verified: unauthenticated `GET https://api.github.com/repos/lowRISC/opentitan/issues/32615`, 2026-11-24; state `open` |
| Venue 2 | Public gist `157f6af56a69a8cf09173caa1521e1f0`, 18 files | verified: unauthenticated `GET https://api.github.com/gists/157f6af56a69a8cf09173caa1521e1f0`; field `public` = true; one revision |
| Venue 3 | Follow-up comment `issuecomment-7122264256` on the same issue | verified: unauthenticated `GET .../issues/32615/comments` |
| Time of publication, UTC | Gist created: 2026-11-24T03:23:33Z. Issue created: 2026-11-24T03:23:51Z. Comment created: 2026-11-24T04:42:27Z. | verified: fields `created_at` of the three API responses, 2026-11-24; confirmed independently by the audit (its Section 3.1) |
| The same instants in US Eastern time (UTC-05:00) | 2026-11-23 22:23:33, 22:23:51 and 23:42:27. All three fall on 2026-11-23 in US Eastern time and on 2026-11-24 in UTC. The workstation is in that zone (`date "+%Z %z"` prints `EST -0500`). | verified |
| Date recorded in the repository | 2026-11-23 (`upstream/FILED.md:5`) | verified |
| Publishing account | GitHub account `elcruzo` | verified: field `user.login` of the issue and of the comment |
| Named person | The issue ends "Reported by Ayomide Caleb Adekoya" (`upstream/ISSUE_FILED.md:176`); `upstream/FILED.md:8` records "on the owner's instruction". | verified |
| Statement on AI | "Disclosure: this analysis was carried out with AI assistance (Claude)." (`upstream/ISSUE_FILED.md:174`) | verified |
| Text published | Issue body: 17048 characters; it contains the sentence quoted in item 1 of Section 2.2. Gist: 17 of 18 files are byte-identical to `upstream/repro/`; `README.md` differs by one added paragraph (the layout note). | verified: comparison of the API responses with the local files, 2026-11-24 |
| The repository | `origin` is `https://github.com/elcruzo/uvm-escape.git`. An unauthenticated `GET https://api.github.com/repos/elcruzo/uvm-escape` returns HTTP 404. The authenticated API reports `private` = true. | 404: verified here. Private: verified by the audit (`gh api repos/elcruzo/uvm-escape --jq .private`, 2026-11-24). |

**The two dates.** The publication carries the calendar date 2026-11-23 in the zone of the
workstation and 2026-11-24 in UTC. The repository records 2026-11-23. Which calendar date counts
depends on the office and the rule concerned (Section 5, question 1).

### 2.2 What the published text discloses, element by element

Sources: `upstream/ISSUE_FILED.md` (issue), the gist files as retrieved on 2026-11-24, and
`upstream/COMMENT_01_FILED.md` (comment). Line numbers refer to the local copies; for the gist
`README.md` the local copy is `upstream/repro/README.md`, whose lines are three lower than in
the gist version from the layout note onward.

| Element | Disclosed | Not disclosed |
|---|---|---|
| T1 | 1. The sentence "Bounded model checking of a formal port of this scoreboard and monitor against the unmodified `pwm_core`/`pwm_chan` RTL, searching for a rejection of the design. The port is our own re-implementation and is not part of the evidence below." (issue, line 106). 2. The sentence "This was found by analysis and confirmed by running the unmodified monitor and scoreboard classes in a reduced Verilator environment" (issue, line 7). 3. That a counterexample of that bounded model check exists and has 22 cycles: the gist file `formal_witness_p2.txt`, described as "Counterexample of a bounded model check, cut off at 22 cycles" (`upstream/repro/README.md`, line 59; line 62 of the gist version), with its configuration lines and per-cycle columns, two of which the replay does not read. 4. For that witness, in the gist `README.md` (local lines 51 to 63): the configuration; the cycles at which `CNTR_EN` and `PWM_EN` take effect in the core domain; the cycles at which the scoreboard is given `CFG` and `PWM_EN` ("cycle 2 / cycle 19"); and "The lead of the scoreboard over the core-domain update (3 to 4 core cycles) stands for the register CDC latency of the real design." 5. The result of the search: the false-alarm mechanism, its trigger condition and a one-line change. | The product machine (how the port, the RTL and the write events are composed); that the configuration, the write times and the scoreboard's lead are free variables of the search (their values for one witness are published, item 4); the cover and assume statements; counterexample-guided exclusion of found classes; vacuity and planted-defect controls; the abort on undriven wires; the tools (SymbiYosys, Yosys, sv2v and the solvers are named nowhere in the issue, the comment or the gist: a search of the gist text for `sby`, `symbiyosys`, `yosys`, `sv2v`, `conf_rtl`, `oracle` returns no line; confirmed by the audit); the port itself (no file of `checker_models/` is in the gist); the bounded statements. |
| T2 | Nothing on the search direction "accepted by the checker, forbidden by the specification". The issue states that "a reference model that we wrote from the documentation reports no specification violation in any of them" (line 112): the existence of a documentation-derived reference model, used to classify traces. | The composition of the checker model with the specification model in one formal query; the escape search; free pins; the partition into cells; every escape result (E06). |
| T3 | One row of the fix-evaluation table: "our reference model flags blink alignment that the documentation leaves unspecified" (line 153). It shows that the reference model reports behaviour on which the documentation is silent, as a category of its own. | Two verdict layers as a design; several hypotheses evaluated in parallel; the rule that a violation requires every surviving hypothesis to be contradicted; `silent_id`; the list of silent defaults; `STRICT`. |
| T4 | 1. The replay of pin traces through the unmodified `pwm_monitor.sv`, `pwm_item.sv` and `pwm_scoreboard.sv` under Verilator with the Accellera UVM library, in a reduced environment (issue, lines 110 to 118). 2. The complete source of that reduced replay environment for PWM `master` (gist: `replay_tb.sv`, the stand-in packages, `repro.py`), with the commands to build and run it (gist `README.md`, section "Commands"). 3. By example, that a formal counterexample is replayed through the real classes: `formal_witness_p2` is one of the two replayed traces. 4. That the port "is not part of the evidence". 5. The paths of the originating repository for each gist file (gist `README.md`, table "Origin"), including `results/e03/rtl_m_real_trace0.txt`. | The differential validation of the port against the real classes (cross-check of verdicts and item counts over many traces); the rule that replay is the acceptance gate for every witness; the four-check witness classification; the Python port; the re-simulation check of a witness against the original RTL; the PATTGEN, SPI Host and CSRNG replay engines. |
| T5 | Nothing. The port is called "our own re-implementation". | Any derivation procedure. |
| T6 | Nothing. The issue gives sweep counts (990 runs) and a frequency estimate for one failure class. | The per-requirement partition and every metric. |
| T7 | Nothing. | The benchmark, its tasks and graders. |

The follow-up comment describes further false-alarm cases of the same scoreboard (blink and
heartbeat timing, `A == B` heartbeat, an uninitialised `duty_cycle`). It states no method beyond
"with the same caveats as the report above" (`upstream/COMMENT_01_FILED.md`).

### 2.3 Factual points an attorney will ask about

| # | Point | State of knowledge |
|---|---|---|
| 1 | Exact date and time at which the texts became publicly readable | Section 2.1: 2026-11-24T03:23:33Z (gist), 03:23:51Z (issue), 04:42:27Z (comment). No earlier publication is recorded in the repository; whether one exists is item 4. |
| 2 | Who published, and on whose behalf | Account `elcruzo`; named person in the text; "on the owner's instruction" (`upstream/FILED.md:8`). Whether owner and named person are the same person is not stated in the files read. |
| 3 | Who conceived each element | Not recorded in the files read. The repository attributes work to agents ("oracle agent", "checker-port agent", "lead"); the issue states AI assistance. |
| 4 | Whether anything else has been made public | Not established by this search. Items to check: the visibility and history of `elcruzo/uvm-escape`; `paper/main.pdf` (a draft, AGENTS.md Section 7; no submission is recorded in the files read); `bench/`; any talk, message or post outside the repository. `upstream/FILED.md` records one issue, one gist and one comment and no pull request. |
| 5 | What remains undisclosed | Section 2.2, right column, provided item 4 holds. |
| 6 | How much of T1 the published text lets a reader carry out | Not assessed here; a question for counsel. The text is two sentences, one witness trace and its timing table; Section 2.2 lists what it leaves out. |
| 7 | Third-party publications close in time | arXiv:2611.26588v1, by other authors, carries the submission date 2026-11-19 (`docs/PRIOR_ART_VERIFIED.md`, C2), five days before the instants of Section 2.1. Content as recorded there: inserted design bugs, an LLM cross-check of passing regression traces against the specification, and formal qualification of each scoreboard escape. `docs/LANDSCAPE.md` holds the record of other non-patent work. |
| 8 | Confidentiality of the undisclosed material | The work was carried out with a hosted AI service. The terms under which that service handles the material were not read in this search. |

### 2.4 Disclosure dates: topics to raise with counsel

This subsection states no rule of law. No statute, treaty or office guideline was read in this
search. The items are topics, in the order in which the facts of Sections 2.1 to 2.3 raise them.

1. Whether, and in which jurisdictions, the applicant's own publication of Section 2.1 is taken
   into account against a later application by the same applicant.
2. Whether any jurisdiction of interest disregards such a publication for a period (a "grace
   period"), for how long, under what conditions, and with what procedural steps. The agent's
   general understanding, unverified, is that jurisdictions differ substantially on this point;
   counsel states the rule for each.
3. Whether such a period, where it exists, has any effect on publications by third parties, such
   as the paper of Section 2.3, item 7.
4. Which calendar date each office assigns to the instants of Section 2.1, which fall on
   2026-11-23 in US Eastern time and on 2026-11-24 in UTC.
5. How a priority claim affects the date against which publications are assessed, and therefore
   the order of first filing, further publication and later filings.
6. The publication covers some elements in part and others not at all (Section 2.2). What that
   means for each element is a legal question (Section 5, questions 2 and 3).

## 3. Document-by-document record

Conventions.

1. "Earliest date" is the earliest priority or related-application date in the record. "Status"
   is given only where shown.
2. One independent claim per claim category is quoted when the others repeat it as a system or a
   storage medium; the other independent claims are named.
3. In the element tables, "claims" compares the plain words of the quoted claims with Section
   1.3, and "description" states whether the passages read disclose the element. "No" in the
   column "description" means: not found in the passages read (Section 1.4, item 4).
4. Elements with the same entry share a row.

### 3.1 D01: US 2024/0419880 A1 (starting document)

| Field | Value |
|---|---|
| Title | Scalable-logic coverage evaluation of verification testbenches |
| Applicant | International Business Machines Corporation |
| Inventors | Bingham; Baumgartner; Paruthi |
| Earliest date | 2023-06-19 (filing; no earlier priority shown) |
| Published | 2024-12-19 |
| Status | "Pending" on its Google Patents page, 2026-11-24. No granted patent with this title or by these inventors with "testbench" in the title is in USPAT (queries U58, U59). |
| CPC | G06F 30/3323, G06F 30/33 |
| Cited by it (Google Patents page) | US 2012/0266118 A1 (Synopsys), US 2013/0042145 A1 (Tata), US 2014/0089872 A1 (Infineon; D08), US 9,032,345 B2 (OneSpin; D04), US 11,941,335 B1 (Cadence; D05) |
| Independent claims | 1 (method), 8 (computer program product), 15 (system); 8 and 15 repeat the steps of 1 |

Claim 1 as published:

> 1. A computer-implemented method for applying scalable formal coverage analysis to a testbench, the method comprising: selecting a set of properties proven unhittable in an original testbench to consider for coverage; selecting and mutating one or more gates of a device under test of said original testbench, wherein a mutation property for said set of properties is introduced for each mutated gate of said device under test; determining that a gate is covered in response to said mutation property being hittable while said gate is mutated; and determining that said gate is uncovered in response to said mutation property being unhittable while said gate is mutated.

What the claims cover: a formal coverage analysis of a testbench in which gates of the device
under test are mutated, a mutation property is added per mutated gate for a set of properties
that were proven unhittable on the original testbench, and a gate counts as covered when its
mutation property is hittable.

What the description says about the testbench (paragraphs [0018] to [0021], read): the DUT, a
driver and a checker "together form the testbench, which is subject to formal verification
analysis"; testbench errors ("incorrect drivers driving illegal input scenarios and/or incorrect
properties") are corrected by iteration before the coverage question is asked. The testbench of
this document is a formal testbench of drivers and properties. The passages read do not mention
a simulation scoreboard, UVM, or a model of simulation checker code.

| Element | Claims | Description |
|---|---|---|
| T1 | Not met: the claim requires "selecting and mutating one or more gates of a device under test"; T1 uses the unmodified design. It also requires "properties proven unhittable"; in T1 the rejection cover is reached. | No. The description presupposes that testbench errors have been removed. |
| T2 | Not met for the search itself: no gate is mutated and the pins are free. For the planted-defect control of E06 (a formal stage with one RTL mutant in which a rejection cover is reached): possibly — an attorney must construe "mutating one or more gates", "a mutation property ... introduced for each mutated gate" and "proven unhittable" (the project's unreached covers are bounded). | Discloses the mutation-based question "do the properties notice a changed design", in a formal testbench. Does not disclose a specification model separate from the checker. |
| T6 | Not met: the claimed result is covered or uncovered per gate, not per requirement. | Discloses a formal coverage measure of a testbench per gate. |
| T3, T4, T5, T7 | Not met: no limitation corresponds. | No. |

### 3.2 D02: US 8,359,559 B2

| Field | Value |
|---|---|
| Title | Methods and systems for evaluating checker quality of a verification environment |
| Assignee (record) | Springsoft Inc.; Springsoft USA, Inc. |
| Earliest date | 2010-06-04 (related application); filed 2010-12-23; granted 2013-01-22 |
| Status | Not shown. To be checked. |
| CPC | G06F 30/33, G06F 30/3323 |
| Independent claims | 1 and 13 (methods), 18 and 19 (storage media repeating 1 and 13), 20 (system combining both) |
| Cited by (query U38) | US 9,235,669 B2 (Codasip), US 9,009,635 B1 (Cadence; D15) |

Claims 1 and 13:

> 1. A checker quality evaluation method for a verification environment, comprising: calculating an overall sensitivity for the verification environment wherein the overall sensitivity is a probability that a plurality of problematic design behaviors, which are propagated to a checker system comprising at least one checker, can be detected by the verification environment.

> 13. A checker quality evaluation method for a verification environment, comprising: calculating an individual sensitivity for a respective checker of a checker system, wherein the individual sensitivity is a probability that a plurality of problematic design behaviors which are propagated to one specific probe among a plurality of probes of a design, can be detected by the checker corresponding to the specific probe.

What the claims cover: computing a number, the "sensitivity", defined as the probability that
problematic design behaviours that reach the checkers (or one probe) are detected. The
independent claims do not say how the behaviours are produced or how detection is determined.

Description (passages read): dynamic verification in which stimuli are applied to the design and
to a reference model and the results compared; "not all problematic design behaviors are real
errors". No formal method appears in the passages read (search for `formal`: no relevant match).

| Element | Claims | Description |
|---|---|---|
| T6 | Possibly — an attorney must construe. `docs/RESULTS_E06.md`, Section 3.4.1, reports for each design fault the number of configurations in which the real checker accepts the faulty trace (for example 100 of 100). Whether such a count is "a probability that a plurality of problematic design behaviors, which are propagated to a checker system ..., can be detected by the verification environment" is a question of construction. The formal cell table of Section 3.3.2 there is a reachability result and not a probability. | Discloses a checker-quality number from simulation of problematic behaviours. Does not disclose a per-requirement measure or a formal search. |
| T2 | Not met for the formal search: no probability is calculated. See T6 for the mutant campaign. | Discloses checkers that fail to detect problematic behaviour as the quantity of interest; by simulation. |
| T1, T3, T4, T5, T7 | Not met: no limitation corresponds. | No. |

### 3.3 D03: US 8,166,430 B2 and its parent US 7,571,398 B2

| Field | Value |
|---|---|
| Titles | "Method for determining the quality of a quantity of properties, to be employed for verifying and specifying circuits" (US 8,166,430 B2); "Method for the determination of the quality of a set of properties, usable for the verification and specification of circuits" (US 7,571,398 B2) |
| Assignee (record) | Onespin Solutions GmbH (US 8,166,430 B2); none shown for US 7,571,398 B2 |
| Inventors | Bormann; Busch |
| Earliest date | 2005-09-15 (priority); US 7,571,398 B2 filed 2006-07-24, granted 2009-08-04; US 8,166,430 B2 filed 2009-06-22, granted 2012-04-24 |
| Status | Not obtained. Priority date 2005-09-15. The audit read a term adjustment of 182 days on US 8,166,430 B2. |
| CPC | G06F 30/398, G06F 30/3323 |
| Independent claims | US 8,166,430 B2: 1 to 4 (all four are independent). US 7,571,398 B2: claim 1 read. |
| Cited by (query U39) | Nine families, among them US 9,177,089 B2 and US 9,158,874 B1 (Cadence; D19), US 10,546,083 B1 (Cadence), US 9,760,663 B2 (Synopsys) |

Claims 1 and 3 of US 8,166,430 B2 (claims 2 and 4 apply the same steps a) to c) to the generation
of a specification and to coverage determined by a set of monitors):

> 1. A computer-implemented method of functional verification of a digital circuit, wherein the digital circuit is checked with a set of properties representing a functioning of the digital circuit, wherein a quality factor of the set of properties has a predetermined value and wherein the properties determine a value series of internal values and output values for an input pattern, the input pattern comprising a temporal sequence of values of input values and an initial value of its internal values, the method comprising: a) Determining an existence of at least one subset of interrelated properties (P.sub.0, P.sub.1, . . . P.sub.n); b) Checking by a computer whether a value of a predetermined expression Q(t) is uniquely determined for at least one input pattern at at least one time point by means of an interaction of the least one subset of interrelated properties, whereby at said time point the value of the predetermined expression Q(t) is not uniquely determined by individual ones of the properties and wherein the predetermined expression is only dependent on values of the input values and the output values and the output values at time points; and c) Outputting by a computer the quality factor based on said Q(t).

> 3. A computer-implemented simulation-based verification method of a digital circuit utilizing monitors, wherein a quality of the monitors is determined using a quality factor of a set of properties representing a functioning of the monitors, and wherein the properties determine a value series of internal values and output values for an input pattern, the input pattern comprising a temporal sequence of values of input values and an initial value of its internal values, the method comprising: a) Determining an existence of at least one subset of interrelated properties (P.sub.0, P.sub.1, . . . P.sub.n); b) Checking by a computer whether a value of a predetermined expression Q(t) is uniquely determined for at least one input pattern at least one time point by means of an interaction of the least one subset of interrelated properties, whereby at said time point the value of the predetermined expression Q(t) is not uniquely determined by individual ones of the properties and wherein the predetermined expression is only dependent on values of the input values and the output values and the output values at time points; and c) Outputting by a computer the quality factor based on said Q(t).

What the claims cover: a quality factor of a set of properties, obtained by checking whether an
expression over inputs and outputs is uniquely determined by the interaction of interrelated
properties; in claim 3 the properties represent the functioning of simulation monitors.

Description (passages read): simulation monitors are defined as "Automatic mechanisms for error
detection in simulation"; properties "can also be checked with a simulation ... when they are
transformed into monitors (assertion-based verification)"; the method determines whether a set
of properties recognises every deviation of the input/output behaviour (completeness).

| Element | Claims | Description |
|---|---|---|
| T6 | Possibly — an attorney must construe. On the plain words the project does not perform step b) (no check that an expression Q(t) is uniquely determined by a subset of interrelated properties); its metric is the reachability of escape cells against an oracle. Claim 3 addresses "a quality of the monitors" in simulation-based verification. | Discloses a formal measure of how completely a property set, or monitors derived from it, determines circuit behaviour. This is the closest disclosure found to a formal completeness measure of a simulation checker. It is not per documentation requirement and uses no separate specification oracle. |
| T2 | Not met: no composition of a checker model with a specification model; no trace search for "accepted and forbidden". | Discloses the aim (find what a set of checks leaves undetermined) by a different method, without mutation. |
| T1, T3, T4, T5, T7 | Not met: no limitation corresponds. | No. Monitors are derived from properties, not from class-based testbench code (T5). |

### 3.4 D04: US 9,032,345 B2

| Field | Value |
|---|---|
| Title | Digital circuit verification monitor |
| Assignee (record) | Onespin Solutions GmbH |
| Inventor | Brinkmann |
| Earliest date | 2011-07-11 (priority); filed 2014-03-28; granted 2015-05-12 |
| Status | Not shown. |
| CPC | G06F 30/3323, G06F 30/30 |
| Independent claims | 1 and 4 (methods; they differ in the polarity of the guard input) |

Claim 1:

> 1. A method for providing information relating to the progress and quality of a verification of a digital circuit with model checking by using a computer, wherein the method verifies that a plurality (M) of assignments (s.sub.i) in a set (S) of assignments are observation covered by a proven property (p) for a representation (D) of the digital circuit, each assignment (s.sub.i) having a first side (l.sub.i) and a second side (r.sub.i), the method comprising: a) introducing a guard input (g.sub.i) for each said assignment (s.sub.i); b) introducing a free variable (v.sub.i) for each said assignment (s.sub.i); c) replacing the second side (r.sub.i) of each assignment (s.sub.i) with the expression g.sub.i ? r.sub.i: v.sub.i; d) making sure that for each model checking step each g.sub.i has the same value; e) adding a constraint one_hot(g.sub.l, g.sub.n) such that exactly one guard input (g.sub.i) is true and all others are false in any potential counter-example; f) checking for the existence of counter-examples (c.sub.j) for property (p); g) indicating, by using said computer, that an assignment (s.sub.i) is covered when a counter-example (c.sub.j) is found where (g.sub.i) is true, that the assignment (s.sub.i) is uncovered when no counter-example exists, and that the assignment (s.sub.i) is uncovered for (k) model checking steps if the model checking result is inconclusive at (k) steps after hitting a resource limit; h) adding a constraint not (g.sub.i) if property (p) fails with a counter-example that makes guard input (g.sub.i) true while all other guard inputs are false; and i) iterating this process starting at f) until no more counter-examples exist, or a resource limit for model checking is reached.

What the claims cover: observation coverage of design assignments by a proven property, using a
guard input and a free variable per assignment and iterated model checking.

| Element | Claims | Description |
|---|---|---|
| T1, T2 | Not met: the claim requires replacing the right-hand side of design assignments (steps a to c) and a "proven property (p)"; the project leaves the design unmodified in T1 and frees the pins in T2. | No. |
| T6 | Not met: coverage is per assignment of the design. | Discloses a formal coverage measure of a property per design assignment. |
| T3, T4, T5, T7 | Not met. | No. |

### 3.5 D05: US 11,941,335 B1

| Field | Value |
|---|---|
| Title | Providing concise data for analyzing checker completeness |
| Assignee | Cadence Design Systems, Inc. |
| Earliest date | 2021-01-19 (filing); granted 2024-03-26 |
| Status | "Active" on its Google Patents page, 2026-11-24 (adjusted expiration shown there: 2042-04-13) |
| CPC | G06F 30/3323, G06F 30/327, G06F 30/398, G06F 30/31 |
| Independent claims | 1 (method); five claims in all |
| Cited by (Google Patents page) | US 2024/0419880 A1 (D01); US 12,688,346 B1 (Cadence, "Method and apparatus for mutation coverage testing with incremental sat queries") |

Claim 1:

> 1. A computer-implemented method of checker completeness analysis comprising: with a computer processor, measuring checker coverage following completion of a structural or functional formal verification analysis of a circuit design; with the computer processor, performing register transfer level (RTL) based analysis of holes in the checker coverage to determine a list of interest signals on which one or more checkers can be written to reduce holes in the checker coverage; with the computer processor, ranking each signal in the list of interest signals in an order determined by its respective probable impact on the reduction in holes in the checker coverage; and reporting, via a graphical user interface, the ranked list of interest signals.

What the claim covers: after formal verification, measuring checker coverage, deriving from the
RTL a ranked list of signals on which further checkers can be written, and showing it in a
graphical user interface. "Checker" here is a formal property. The description names cone of
influence, proof core and mutation as the coverage methods.

| Element | Claims | Description |
|---|---|---|
| T6 | Not met: the claim requires a ranked "list of interest signals" reported "via a graphical user interface"; the project reports cells of requirement group and monitor state. | Discloses completeness analysis of formal checkers per signal. |
| T1 to T5, T7 | Not met. | No. |

### 3.6 D06: US 8,990,746 B1

| Field | Value |
|---|---|
| Title | Method for mutation coverage during formal verification |
| Assignee | Cadence Design Systems, Inc. |
| Earliest date | 2014-03-26 (filing); granted 2015-03-24 |
| Status | Not shown. |
| CPC | G06F 30/33, G06F 30/3323 |
| Independent claims | 1 (method), 9 (storage medium), 17 (computing system); same steps |

Claim 1:

> 1. A computer-implemented method for formal verification of an integrated circuit comprising: receiving, via a computing device, an electronic design associated with the integrated circuit; generating one or more faults in a cone of influence of an assertion; placing a constraint configured to model an original design for the one or more faults; initiating formal verification on the electronic design while ignoring all electronic design constraints; determining whether the assertion is passing, wherein the determining includes activating an original design for a subset of faults; if the assertion is passing, activating a single fault from the subset; determining if the assertion is passing; and if the assertion does pass, deleting the single fault from the subset.

| Element | Claims | Description |
|---|---|---|
| T2, T6 | Not met: the claim requires "generating one or more faults in a cone of influence of an assertion", a constraint modelling the original design per fault, and the activate-and-delete loop over a subset of faults. The project's search uses no fault; its planted-defect control uses one textual RTL mutant per run and no such loop. | Discloses fault (mutation) coverage of assertions inside a formal tool. |
| T1, T3, T4, T5, T7 | Not met. | No. |

### 3.7 D07: US 10,592,624 B2, with US 11,010,522 B2 and US 2021/0216694 A1

| Field | Value |
|---|---|
| Titles | "Efficient mechanism of fault qualification using formal verification" (US 10,592,624 B2); "Efficient mechanism for interactive fault analysis in formal verification environment" (US 11,010,522 B2); "Debugging non-detected faults using sequential equivalence checking" (US 2021/0216694 A1) |
| Assignee | Synopsys, Inc. (the record of US 10,592,624 B2 spells it "Synopsis, Inc.") |
| Earliest dates | 2017-06-02; 2017-11-14 (Google Patents result list, query G13); 2019-01-08 |
| Status | Not shown. |
| CPC | G06F 30/3323, G06F 30/33 |
| Independent claims | US 10,592,624 B2: 1, 17, 20 (claim 17 adds a stability constraint and a one-hot constraint over the injected faults; claim 20 was not read in full). US 11,010,522 B2: 1, 18, 20 (claim 1 read). US 2021/0216694 A1: 1, 8, 15 (claim 1 read). |

Claim 1 of US 10,592,624 B2:

> 1. A method implemented on a computer system comprising a processor, the processor executing instructions to effect a method for checking an adequacy of user assertions in a formal verification environment that tests a functionality of a design for an integrated circuit, the method comprising: injecting a plurality of faults into the design for the integrated circuit; and creating a plurality of fault properties based on the plurality of injected faults and the user assertions, wherein the plurality of fault properties are suitable for addition to the formal verification environment, all of the plurality of fault properties can be evaluated in a single run of the formal verification environment, and an evaluation of the plurality of fault properties indicates whether the user assertions are adequate to detect the plurality of injected faults.

Claim 1 of US 2021/0216694 A1 as published:

> 1. A non-transitory computer-readable storage medium storing instructions that, when executed by a computer, cause the computer to perform a method for classifying non-detected faults (NDFs) in a formal verification test-bench used for verifying an integrated circuit (IC) design, the method comprising: constructing a sequential equivalence checking formulation based on the IC design and a set of NDFs, wherein the set of NDFs do not falsify a first set of properties of the IC design, wherein said constructing the sequential equivalence checking formulation comprises creating a second set of properties based on the set of NDFs, wherein each property in the second set of properties corresponds to an NDF in the set of NDFs; using a formal sequential equivalence checking tool to prove the second set of properties in the sequential equivalence checking formulation; and for each property in the second set of properties that is disproven by the formal sequential equivalence checking tool, classifying a corresponding NDF in the set of NDFs as an observable NDF.

What the claims cover: injecting faults into the design and generating fault properties so that
one formal run tells whether the user assertions detect the faults; classifying faults that no
property detects by sequential equivalence checking of the faulty and the original design.

| Element | Claims | Description |
|---|---|---|
| T2, T6 | Not met for the search: no fault is injected. For the planted-defect control of E06: possibly — an attorney must construe whether one mutant per run with a rejection cover is "a plurality of fault properties ... evaluated in a single run"; on the plain words it is not (one fault, one run, no generated fault properties). | Discloses qualification of formal assertions by injected faults; the second document discloses non-detected faults whose effect is observable, which is the formal-assertion counterpart of a scoreboard escape. Both require faults. |
| T1, T3, T4, T5, T7 | Not met. | No. |

### 3.8 D08: US 8,689,155 B1 (application US 2014/0089872 A1)

| Field | Value |
|---|---|
| Title | Method of proving formal test bench fault detection coverage |
| Assignee | Infineon Technologies AG |
| Earliest date | 2012-09-25 (filing); granted 2014-04-01 |
| Status | The Google Patents page of the application shows "Granted", "Active" and an anticipated expiration of 2032-09-25 (2026-11-24). |
| CPC | G06F 30/33, G06F 30/3323 |
| Independent claims | 1 and 13 (methods), 18 (processing unit). Corrected in revision 2: revision 1 attributed claim 18 to the application only. |

Claims 1, 13 and 18 of the patent:

> 1. A method to determine test coverage of a design, comprising: defining a hardware description language (HDL) system architecture within an HDL interface configured to define HDL code, wherein the HDL system architecture comprises a control vector further comprising a binary vector; modifying a component of the HDL system architecture with the HDL interface by operating on the HDL system architecture with the control vector; simulating a functionality of the HDL system architecture with a simulator using a test case of a plurality of test cases to determine if a modification of the component is detected; and verifying a physical system architecture synthesized from the HDL system architecture within a verification tool to determine if the modification of the component is detected.

> 13. A method to determine test coverage of a design, comprising: constructing an abstract representation of the design comprising software code, further within a software code interface, wherein the abstract representation of the design comprises a first feature configured to modify each component of the abstract representation of the design; modifying a component of the abstract representation of the design with the first feature within the software code interface; simulating a function of the abstract representation of the design with one or more test stimuli of a plurality of test stimuli within a simulator to determine if a modification of the component is detected by a simulation; synthesizing the abstract representation of the design into a physical representation of the design within a verification tool; verifying a function of the physical representation of the design within the verification tool to determine if a modification of the component is detected by a verification; and comparing results of the simulation to results of the verification to determine if the modification of the component is detected by the verification.

> 18. A processing unit configured to determine test coverage of a design, comprising: hardware description language (HDL) interface configured to define a processor system architecture as a register transfer level (RTL) abstraction of the design comprising a number of components; a test bench configured to define a plurality of test cases configured to test a functionality of the RTL abstraction of the design; a simulator configured to simulate the plurality of test cases against the RTL abstraction of the design; and an instrumentation tool configured to modify the RTL abstraction of the design by augmenting the RTL abstraction of the design such that a control vector can be injected into the RTL abstraction of the design, wherein the control vector is configured to modify components of the RTL abstraction of the design and comprises a binary vector comprising a number of bits that equals the number of components and configured to be modified such that, for a respective bit, a bit value of zero leaves a corresponding component unaffected, and a bit value of non-zero modifies the corresponding component.

| Element | Claims | Description |
|---|---|---|
| T2, T6 | Not met on the plain words: claim 1 requires a "control vector further comprising a binary vector" that modifies components of the HDL architecture; claim 13 requires a design representation with "a first feature configured to modify each component"; claim 18 requires "an instrumentation tool configured to modify the RTL abstraction of the design" so that a control vector with one bit per component can be injected. The project's search uses no modified design. Its RTL mutants (E06, Section 3.4.1) are separate copies of one source file with a textual substitution, one mutant per run; no control vector selects among components. Whether a set of such mutant copies is an RTL abstraction "augment[ed] ... such that a control vector can be injected" is for an attorney to construe if the mutant campaign is relied on. | Discloses comparing what simulation detects with what a formal property set detects for the same design modification. |
| T4 | Not met: claim 13 compares simulation and formal detection of a design modification; T4 compares a checker model with the checker code on the same trace. | A comparison of simulation results with formal results is disclosed, for a different purpose. |
| T1, T3, T5, T7 | Not met. | No. |

### 3.9 D09: US 9,443,044 B2

| Field | Value |
|---|---|
| Title | Determining a quality parameter for a verification environment |
| Assignee | International Business Machines Corporation |
| Earliest date | 2013-10-24 (priority); filed 2014-10-20; granted 2016-09-13 |
| Status | "Expired - Fee Related" on its Google Patents page, 2026-11-24 |
| CPC | G06F 30/33, G06F 30/3308, G06F 30/327, G06F 30/398 |
| Independent claims | 1 (method), 11 (system), 16 (program product), same steps |

Claim 1:

> 1. A method of determining a quality parameter for a verification environment for a hardware design language description of a hardware design, the method comprising: generating a netlist from the hardware design language description; generating a list of hardware design outputs; generating logical paths in the netlist based on the list of hardware design outputs; generating a modified netlist involving logical paths, wherein the generating the modified netlist comprises: determining for each gate in each of the logical paths in the netlist whether the gate is selected as an insertion point; and selecting a fault type for the selected gate in the netlist and inserting a mutant and associated activation and monitoring logic in the netlist, wherein the fault type, the mutant and monitoring logic of the associated activation and monitoring logic are each selected from a mutant database, wherein the modified netlist is generated; performing a fault simulation based on the modified netlist and collecting simulation result data using the monitoring logic; and determining the quality parameter for the verification environment from the fault simulation and the simulation result data, wherein the generating the netlist, the generating the list, the generating logical paths, the generating the modified netlist, the performing the fault simulation, and the determining the quality parameter are performed using at least one processing circuit.

| Element | Claims | Description |
|---|---|---|
| T2, T6 | Not met: the claim requires a netlist, logical paths from a list of outputs, mutants and monitoring logic "selected from a mutant database", and fault simulation. | Discloses a quality parameter of a simulation verification environment by netlist mutation. Its citation list is a map of the mutation-qualification family (Certess, SpringSoft, Synopsys, Cadence, Infineon). |
| T1, T3, T4, T5, T7 | Not met. | No. |

### 3.10 D10: US 2010/0057424 A1, US 2009/0222774 A1, US 9,342,645 B2

| Field | Value |
|---|---|
| Titles | "Method for evaluating a test program quality"; "Method for evaluating the quality of a computer program"; "Method for testing a computer program" |
| Applicant / assignee | None shown for the two applications (inventors Grosse; Hampton; the WO counterparts name Certess, query G21); Synopsys, Inc. for US 9,342,645 B2 |
| Earliest dates | 2004-07-30 (the two applications); 2006-11-28 (US 9,342,645 B2, granted 2016-05-17) |
| Status | Not shown. No granted US patent of the two applications was identified (query U52 lists the three applications of these inventors only). |
| CPC | G06F 30/33; G06F 11/3688, G06F 30/398 |
| Independent claims read | Claim 1 of each application; claims 1 and 9 of the patent |

Claim 1 of US 2010/0057424 A1 as published:

> 1. A method for rating the quality of a test program for integrated circuits simulated by means of a computer, comprising (a) provision of a first file which describes an integrated circuit; (b) simulation of a mutated integrated circuit which is obtained by incorporating mutations into the integrated circuit described in the first file, where only one of the mutations is ever active, while the other mutations are inactive, and where the mutations are activated in succession; (c) supply of input values to the mutated integrated circuit and recording of the output values produced for these input values by the mutated integrated circuit; (d) comparison of the output values produced by the mutated integrated circuit with expected values which are provided by the test program, where the expected values have been generated in an independent reference system; and (e) rating of the quality of the test program on the basis of the comparison results.

Claim 1 of US 9,342,645 B2:

> 1. A method for testing a circuit specification after changing a first version of the circuit specification into a second version of the circuit specification due to a revision of the circuit specification, the method comprising: receiving, at one or more computer systems, a first set of mutations associated with the first version of the circuit specification and a second set of mutations associated with the second version of the circuit specification; identifying, with the one or more processors associated with one or more computer systems, changed and unchanged mutations in the first set of mutations and in the second set of mutations based on a comparison between the second version of the circuit specification and the first version of the circuit specification, wherein mutations that can be inserted only in the first version of the circuit specification or only in the second version of the circuit specification are identified as changed mutations, and mutations that can be inserted in the first version of the circuit specification and the second version of the circuit specification are identified as unchanged mutations; and generating, with the one or more processor associated with the one or more computer systems, information configured to test the second version of the circuit specification using at least a portion of the identified mutations classified as the changed mutations.

What the claims cover: rating a test program by simulating a circuit with mutations activated
one at a time and comparing the outputs with expected values "generated in an independent
reference system"; and, in the patent, choosing which mutations to re-test after a revision.

| Element | Claims | Description |
|---|---|---|
| T2, T6 | Not met for the formal search: no mutated circuit is simulated. For the mutant campaign of `docs/RESULTS_E06.md`, Section 3.4.1 (one mutant at a time, simulated, the trace judged by the real checker, counts per mutant): possibly — an attorney must construe claim 1 of the application, and must first establish whether any claim of this family was granted and is in force. | Discloses mutation-based rating of a simulation test program, with an independent reference for expected values. The two applications were published on 2009-09-03 and 2010-03-04 and carry the priority date 2004-07-30. |
| T1, T3, T4, T5, T7 | Not met. | No. |

### 3.11 D11: US 2025/0190117 A1

| Field | Value |
|---|---|
| Title | Automated verification environment sanity checker and method thereof |
| Applicant | SK hynix Inc. |
| Earliest date | 2023-12-08 (filing); published 2025-06-12 |
| Status | Not shown (published application). |
| CPC | G06F 3/0679, G06F 3/0614, G06F 3/0653 |
| Independent claims | 1 (apparatus), 11 (method) |

Claim 11 as published:

> 11. A method for operating a verification environment sanity checker coupled to a verification environment including a design under test (DUT) and a verification test bench, the method comprising: receiving, by a fault injector, a component list of DUT components, a particular faults injection script and a features checklist for DUT features; injecting, by the fault injector, to a simulation engine, at least one fault for at least one feature among the DUT features for at least one component of the DUT components based on the components list and the features checklist; simulating, by a simulation engine, the DUT by injecting the fault into the DUT such that the verification test bench tests the feature for the DUT, wherein the injected fault is expected to produce an expected error in the simulating of the DUT; receiving and analyzing, by a verification environment parser, a test result for the DUT associated with the feature; producing, by the verification environment parser, an error list indicating an error of the DUT associated with the feature based on the test result; receiving and analyzing, by the fault injector, the error list from the verification environment parser; and detecting, by the fault injector, whether a faulty operation corresponding to the feature is captured, based on the analysis result and the expected error in the simulation of the DUT.

Description (passages read): the verification testbench "may include an agent ... and a
scoreboard"; faults are injected into the simulated DUT and the tool checks that the environment
reports the expected error.

| Element | Claims | Description |
|---|---|---|
| T2, T6 | Not met: the claim requires a fault injector that receives "a component list of DUT components, a particular faults injection script and a features checklist" and a verification environment parser that produces an error list. | Discloses checking a simulation environment with a scoreboard by injected design faults, per feature of a checklist. No formal method in the passages read. |
| T1, T3, T4, T5, T7 | Not met. | No. |

### 3.12 D12: US 7,797,123 B2

| Field | Value |
|---|---|
| Title | Method and apparatus for extracting assume properties from a constrained random test-bench |
| Assignee | Synopsys, Inc. |
| Earliest date | 2008-06-23 (filing); granted 2010-09-14 |
| Status | Not shown. |
| CPC | G06F 30/3323 |
| Independent claims | 1 (method), 7 (storage medium), 13 (apparatus); same steps |
| Cited by (query U40) | Six families (Synopsys, Rocketick, Breker); none on checker models |

Claim 1:

> 1. A method to facilitate formal property verification of a design-under-test (DUT), the method comprising: receiving a constrained random test-bench for verifying the DUT, wherein the constrained random test-bench includes a first statement which assigns a random value to a random variable according to a constraint; modifying the constrained random test-bench by replacing the first statement with a second statement which assigns a free input variable's value to the random variable; using one or more computers for generating an assume property which models the constraint on the free input variable; and performing formal property verification on the DUT, wherein the formal property verification uses the assume property to constrain the values for the free input variable.

Description, read directly (paragraph (35) of the USPTO text): "If a test-bench is
synthesizable, then it is possible to extract a state machine model of the environment from it.
Conventional formal property verification tools usually accept a synthesizable test-bench as
another module." The examples that follow modify a SystemVerilog `class` with `rand` variables
and `randomize()` calls into "the equivalent formal model of the test-bench".

| Element | Claims | Description |
|---|---|---|
| T5 | Not met on the plain words: the claim requires replacing a statement that "assigns a random value to a random variable according to a constraint" by an assignment from a free input, generating an assume property, and formal property verification of the DUT under it. The header of `tools/extract/sv2py.py` describes a translation of checker methods (monitor, scoreboard) into Python; nothing read indicates that it handles `randomize()` or generates assume properties. If the translator is extended to stimulus classes or to a formal back end, it must be compared with this claim again. | Discloses the conversion of class-based constrained-random test-bench code into a formal model, for the stimulus and constraint side. States as conventional that a synthesizable test-bench can be given to a formal tool as a module. The passages read do not address scoreboards, monitors, queues or analysis ports. |
| T1 | Not met: no checker model; the formal run verifies properties of the DUT under extracted assumptions. | The quoted sentence discloses composing a synthesizable test-bench with the DUT in a formal tool; the purpose is constraining inputs, not finding rejections of a correct design. |
| T2, T3, T4, T6, T7 | Not met. | No. |

### 3.13 D13: US 11,675,009 B2 (and US 11,150,298 B1, same title)

| Field | Value |
|---|---|
| Title | Converting formal verification testbench drivers with nondeterministic inputs to simulation monitors |
| Assignee | International Business Machines Corporation |
| Inventors | Bingham; Paruthi |
| Earliest date | 2020-12-11; US 11,675,009 B2 filed 2021-08-10, granted 2023-06-13 |
| Status | Not shown. |
| CPC | G06F 30/3323; G01R 31/3183xx |
| Independent claims read | Claim 1 of US 11,675,009 B2. The claims of US 11,150,298 B1 were not read. |

Claim 1:

> 1. A computer-implemented method comprising: configuring a sequential circuit simulation monitor to have a design under test (DUT) input interface configured to be coupled to a DUT in a simulation environment; selecting a value for random inputs associated with an original formal verification driver to drive a next stage logic of the sequential circuit simulation monitor, a state of the next stage logic being used by the sequential circuit simulation monitor to generate sequential inputs that correspond to nondeterministic inputs permitted by the original formal verification driver; and using the sequential circuit simulation monitor to identify an input sequence from the simulation environment not permitted by the original formal verification driver based on the sequential inputs.

| Element | Claims | Description |
|---|---|---|
| T5 | Not met: the claimed conversion runs from a formal driver to a simulation monitor; T5 runs from simulation classes to a formal model. | Discloses moving a testbench component between formal and simulation, in the opposite direction, at the level of sequential circuits. Describes a testbench as "a 'driver' ... and a 'checker' which is a sequential circuit that depends on input and output sequences and flags functional errors". |
| T1, T2, T3, T4, T6, T7 | Not met. | No. |

### 3.14 D14: US 2013/0024178 A1

| Field | Value |
|---|---|
| Title | Playback methodology for verification components |
| Applicant | Kumaragurunathan, Narendran (no assignee shown) |
| Earliest date | 2011-07-20 (filing); published 2013-01-24 |
| Status | Not shown. No granted US patent with this title or by this inventor is in USPAT (queries U61, U62). Whether the application is abandoned is to be checked. |
| CPC | G06F 30/331 |
| Independent claims | 1 (method), 9 (system), 15 (storage medium) |
| Dependent claims read | 2, 5, 6, 14, 16, 17, 18, 19, 20. Claims 2 and 16 limit the playback to a software simulation of a passive verification component. Claims 14 and 18 to 20 recite a synthesizable behavioural model of an active verification component. Revision 1 had read 5, 6, 16 and 17 only. |

Claims 1 and 15 as published:

> 1. A method, comprising: a computer system playing back a series of recorded signals relating to a verification component for a circuit under test; wherein the computer system is configured to verify operation of at least a portion of the circuit under test using the verification component.

> 15. A computer-readable storage medium having instructions stored thereon that are executable by a processor of a computer system to cause the computer system to perform operations comprising: recording a series of signals relating to a verification component for a circuit under test; and playing back the recorded series of signals.

Dependent claims 2, 14, 16, 18, 19 and 20 as published:

> 2. The method of claim 1, wherein the playing back includes the computer system providing the series of recorded signals to a software simulation of the verification component, and wherein the verification component is a passive verification component.

> 14. The computer system of claim 9, wherein the playing back includes generating a synthesizable behavioral model of the verification component, and wherein the verification component is an active verification component.

> 16. The computer-readable storage medium of claim 15, wherein the verification component is a passive verification component; and wherein playing back the recorded series of signals comprises playing back to a software simulation of the passive verification component.

> 18. The computer-readable storage medium of claim 15, wherein the verification component is an active verification component; and wherein playing back the recorded series of signals comprises building a synthesizable behavioral model of the active verification component.

> 19. The computer-readable storage medium of claim 18, wherein the operations further comprise configuring an emulator to emulate the synthesizable behavioral model of the active verification component and at least a portion of the circuit under test.

> 20. The computer-readable storage medium of claim 18, wherein the operations further comprise using hardware description language (HDL) data, Verilog data, or graphic database system II (GDSII) data to build the synthesizable behavioral model of the active verification component.

Description (paragraphs [0020] to [0023], read): "signals are captured from an emulator,
recorded, and then played back to one or more passive verification components that are simulated
in software"; a passive verification component "may be a 'checker'" or an assertion; for active
components a "hardware-synthesizable behavioral model" is constructed from recorded inputs and
outputs.

| Element | Claims | Description |
|---|---|---|
| T4 | Possibly — an attorney must construe, after the status of the application has been obtained. The replay engine records pin traces of the design and plays them back to the unmodified monitor and scoreboard in a simulator. Published claim 1 recites "playing back a series of recorded signals relating to a verification component for a circuit under test" and verifying the circuit "using the verification component"; dependent claims 2 and 16 add that the playback is to "a software simulation" of "a passive verification component". The description gives a checker as an example of a passive component ([0022]). The claims as published recite no formal model, no comparison of two checker implementations and no counterexample. | The application, published on 2013-01-24, describes the replay of recorded design signals into simulated checkers. The passages read do not describe replay as a validation of a formal checker model or as an acceptance gate for formal counterexamples. |
| T5 | Corrected in revision 2. Dependent claims 14 and 18 to 20 recite "generating" or "building a synthesizable behavioral model" of the verification component; claim 19 adds emulating that model with the circuit under test, claim 20 the data from which it is built. Each of these claims is limited by its words to "an active verification component". The description defines a passive component as one "not configured to provide data to a circuit under test" and names a checker as an example ([0022]); a monitor and scoreboard supply no data to the design. On the plain words the limitation "active verification component" is therefore not met by a model of a checker; whether it is, is for an attorney to construe. The claims recite no derivation from class source code, no formal model and no automata learning. | The application, published on 2013-01-24, describes in its abstract constructing "a representative behavior model of a verification component" by providing input signals to the simulated component, recording its output signals, and synthesizing the model to hardware; [0020] speaks of "a hardware-synthesizable behavioral model of the active verification component". The subject is a model of a testbench component obtained from its observed input and output behaviour, for emulation. The passages read describe extraction for one particular simulation; they do not mention automata learning, membership or equivalence queries, class-based code, or formal verification (the word "formal" does not occur in the description). |
| T1, T2, T3, T6, T7 | Not met. | No. The word "formal" does not occur in the description. |

### 3.15 D15: US 9,009,635 B1

| Field | Value |
|---|---|
| Title | System and method for simulator assertion synthesis and digital equivalence checking |
| Assignee | Cadence Design Systems, Inc. |
| Earliest date | 2013-03-15 (provisional); filed 2013-05-03; granted 2015-04-14 |
| Status | Not shown. |
| CPC | G06F 30/33, G06F 30/3308, G06F 30/36, G06F 30/367, G06F 30/396, G06F 30/30 |
| Independent claims | 1 (method), 10 (medium), 19 (system). Claims 10 and 19 open with the same input step; they were not compared with claim 1 word by word. |

Claim 1:

> 1. A processor-implemented method comprising: using a processor: inputting at least one user-supplied assertion, a stimulus, and a test bench; for each of a plurality of different verification tools, simulating the test bench and capturing simulation results; evaluating result differences between the verification tools with an assertion status difference engine that dynamically determines assertion equivalences; and identifying and outputting differences indicating an assertion inconsistency.

Description (abstract and passages read): equivalent assertions are generated "in different
forms for different verification tools, which may be analog or digital"; the test bench is
simulated in each tool and an "assertion status difference engine" reports differences, so that
"Errors in verification tool implementation and user assertion coding can be detected."

| Element | Claims | Description |
|---|---|---|
| T4 | Possibly — an attorney must construe. The project runs two implementations of one checker (the port, in Yosys and in Python; the original classes, in Verilator) on the same traces and compares verdicts. On the plain words the claim concerns one "user-supplied assertion" simulated in "a plurality of different verification tools" and an engine that "dynamically determines assertion equivalences"; the project compares a hand-written port with the original code and uses no such engine. | Discloses differential execution of a checking artefact across tools to find errors in the artefact or the tools. Closest disclosure found to the differential half of T4. No formal counterexample and no acceptance gate. |
| T1, T2, T3, T5, T6, T7 | Not met. | No. |

### 3.16 D16: US 2023/0148108 A1

| Field | Value |
|---|---|
| Title | Computer-implemented verification of a hardware design implementation against a natural language description of the hardware design or software code against a natural language description of a software application |
| Applicant | Graf Research Corporation |
| Earliest date | 2021-11-10 (related application); filed 2022-06-27; published 2023-05-11 |
| Status | Not shown. A later application of the same applicant, US 2025/0390661 A1 (filed 2025-08-27), appeared in query U14 and was not opened. |
| CPC | G06F 30/398, G06F 30/33, G06F 40/30, G06F 40/284, G06F 8/10 |
| Independent claims | 1, 20, 29, 30, 45, 52. Claims 1 and 30 were read; claim 30 adds a user interface in which the description file is written and messages that assist the writer. |

Claim 1 as published:

> 1. A computer system for design verification, comprising: at least one computer including at least one hardware processor; and storage to store program instructions executable in the at least one computer that, when executed by the at least one hardware processor, cause the at least one computer to: obtain a natural language description file corresponding to a design, where the design is a hardware design or a software design; process the natural language description file to extract semantic expressions; generate one or more intermediate representation data structures from selected ones of the semantic expressions, where each intermediate representation data structure includes natural language design objects, natural language design object properties, and relationships between natural language design objects and/or natural language design object properties; and transform each intermediate representation data structure into one or more corresponding design verification statements derived from the natural language description file for subsequent evaluation against one or more design implementation files corresponding to the design.

Description (passages read): the intermediate representation is used "to resolve ambiguities in
each bounded sentence and to infer relationships of the design not stated in the natural
language description file"; the tool can assist writers "by avoiding ambiguous statements".

| Element | Claims | Description |
|---|---|---|
| T3 | Possibly — an attorney must construe, for the way the oracle is produced and not for its two layers. The project's oracle is written from the documentation by an AI agent, with `requirements.md` between documentation and code. Whether that is a computer system that "process[es] the natural language description file to extract semantic expressions", generates "intermediate representation data structures" of the recited content, and transforms each into "design verification statements" turns on those terms. No limitation of the claim corresponds to several interpretations, a second verdict layer, or a separate report of silence. | Discloses generating verification statements from natural-language documentation and treats ambiguity as something to be resolved to one reading. It does not disclose keeping several admissible readings, or a verdict that requires all of them to be contradicted. |
| T1, T2, T4, T5, T6, T7 | Not met. | No. |

### 3.17 D17: US 2026/0080137 A1 and US 2026/0080138 A1

| Field | Value |
|---|---|
| Titles | "Circuit Verification Code Generation Systems and Methods Background"; "System for Correction of Circuit Verification Code" |
| Applicant | ChipStack Inc |
| Earliest date | 2024-09-19 (filing); both published 2026-03-19 |
| Status | Not shown (published applications). |
| CPC | G06F 30/33, G06F 30/3323; G06F 30/31, G06F 30/3308, G06N 3/045, G06N 3/08 |
| Independent claims | US 2026/0080137 A1: claim 1. US 2026/0080138 A1: claims 1 and 11. |

Claim 1 of US 2026/0080137 A1 as published:

> 1. A method for circuit design verification, the method comprising: receiving, by a computer system, a circuit design; parsing, by the computer system, the circuit design to extract ports, parameters, and a design hierarchy; and processing, by the computer system, the circuit design using one or more large language models (LLMs) to obtain a model of the circuit design.

Claims 1 and 11 of US 2026/0080138 A1 as published:

> 1. A method generating training data comprising: receiving, by a computer system, a plurality of error codes for an electronic design automation (EDA) tool; generating a plurality of training data entries by, for each training data entry: prompting a first large language model (LLM) to modify functional code to generate error-producing code that will result in an error code of the plurality of error codes when processed by the EDA tool; using the error-producing code as an input of the each training data entry; and using the functional code as a desired output of the each training data entry; and training, by the computer system, a second LLM to correct errors, with the plurality of training data entries.

> 11. A method for correcting verification code comprising: receiving, by a computer system, verification code for verifying a circuit design by an electronic design automation (EDA) tool; submitting, by the computer system, a prompt to an LLM to correct the verification code; and receiving, by the computer system, corrected code from the LLM in response to the prompt.

Description of the first (passages read): large language models generate a model of the design,
a simulation test plan or a formal verification plan, unit tests and formal assertions, with a
repair stage.

| Element | Claims | Description |
|---|---|---|
| T7 | Not met: neither claim recites a benchmark, a grader, or the evaluation of an agent. The first claim as published is short ("processing ... the circuit design using one or more large language models (LLMs) to obtain a model of the circuit design"); any future step of the project in which a language model reads RTL to produce a model would have to be compared with it. In the project as read, the RTL is translated by sv2v and the oracle author may not read the RTL (AGENTS.md, Section 3.3). | No benchmark of agents and no grading by the real checker in the passages read. |
| T4 (correction of the checker ports) | Possibly — an attorney must construe claim 11 of US 2026/0080138 A1 as published: "receiving ... verification code for verifying a circuit design by an electronic design automation (EDA) tool; submitting ... a prompt to an LLM to correct the verification code; and receiving ... corrected code from the LLM". In the project, AI agents write and correct the checker ports and propose a change to the scoreboard. The claim is that of a pending application and is short in its plain words. | Discloses LLM repair of generated verification code. No differential replay. |
| T1, T2, T3, T5, T6 | Not met. | No. |

### 3.18 D18: US 11,526,643 B1

| Field | Value |
|---|---|
| Title | Enumerating coverage based on an architectural specification |
| Assignee | Amazon Technologies, Inc. |
| Earliest date | 2021-03-29 (filing); granted 2022-12-13 |
| Status | Not shown. |
| CPC | G06F 30/3323 |
| Independent claims read | Claim 1 of 16 |

Claim 1:

> 1. A computer-implemented method, comprising: providing a formal model to a formal solver, the formal model comprising rules for generating valid solutions for a design-under-test (DUT) based on a variable associated with the DUT, wherein each valid solution corresponds to a respective combination of fields of the variable that satisfies the rules; receiving a request to query the formal solver for all combinations of one or more fields of the variable; querying the formal solver to solve the formal model for all the combinations of the one or more fields of the variable, wherein querying the formal solver includes: receiving, from the formal solver, a valid solution for the DUT; recording the valid solution for the DUT; and adding, to the formal model, a rule that invalidates the recorded valid solution for the DUT in subsequent solves of the formal model; and processing results of the query to determine enumerated valid coverage points for the DUT.

| Element | Claims | Description |
|---|---|---|
| T6 | Not met on the plain words: the claim enumerates "all combinations of one or more fields of the variable" to obtain "enumerated valid coverage points for the DUT"; the project does not enumerate coverage points. | Discloses coverage points derived from a formal model of a specification. |
| T1 | Not met on the plain words, with one shared step: the counterexample-guided exclusion of `docs/RESULTS_E04.md` (Section 1) removes a found class and searches again, and the claim recites "adding, to the formal model, a rule that invalidates the recorded valid solution ... in subsequent solves". The claim applies that step to valid solutions of a rule model, the project to rejection witnesses. An attorney must construe if the exclusion loop is to be relied on. | No. |
| T2, T3, T4, T5, T7 | Not met. | No. |

### 3.19 D19: US 9,177,089 B2

| Field | Value |
|---|---|
| Title | Formal verification coverage metrics for circuit design properties |
| Assignee | Cadence Design Systems, Inc. |
| Earliest date | 2013-03-14 (related application); filed 2014-09-01; granted 2015-11-03 |
| Status | Not shown. |
| CPC | G06F 30/3323, G06F 30/30 |
| Independent claims read | Claim 1 of 20 |

Claim 1:

> 1. A computer-implemented method for circuit design verification, comprising: performing formal verification on a circuit design to prove correctness of at least one property of the circuit design, the circuit design having a cone of influence representing a portion of the circuit design; identifying multiple proof cores of the circuit design, at least a first proof core of the multiple proof cores being a portion of the cone of influence and being sufficient to prove unsatisfiability of a representation of the at least one property; and generating, by a computing system, a coverage metric that is indicative of a level of formal verification coverage provided by the at least one property at least by determining an intersection between a coverage model and at least a part of the multiple proof cores of the circuit design.

| Element | Claims | Description |
|---|---|---|
| T6 | Not met: the claim requires "identifying multiple proof cores" and a metric from their intersection with a coverage model; the project computes no proof core. | Discloses a formal coverage metric of properties over design structure. |
| T1 to T5, T7 | Not met. | No. |

### 3.20 D20: US 8,997,034 B2

| Field | Value |
|---|---|
| Title | Emulation-based functional qualification |
| Assignee | Synopsys, Inc. |
| Earliest date | Filed 2013-07-30; granted 2015-03-31. The USPTO record shows no priority or related application. The date 2012-07-30 appeared in a Google Patents result list (query G4) and is not confirmed. |
| Status | Not shown. |
| CPC | G06F 30/331, G06F 30/398 |
| Independent claims | 1 (test system), 8 (method), 15 (computer-readable medium; the steps of claim 8 as code). All three read. |

Claim 8:

> 8. A method for functional qualification of an integrated circuit design, the method comprising: receiving, at one or more computer systems, an integrated circuit design having one or more mutations; programing, with one or more processors associated with the one or more computer systems, a prototype board according to the integrated circuit design and a verification module; storing, with one or more processors associated with the one or more computer systems, a set of test patterns and response generated by a simulation of the integrated circuit using the set of test patterns in a memory of the prototyping board; and receiving, at the one or more computer systems, mutation information from the verification module based on the set of test patterns stored in the memory of the prototyping board.

| Element | Claims | Description |
|---|---|---|
| T2, T5, T6 | Not met on the plain words: claims 1, 8 and 15 each require programming "a prototype board according to the integrated circuit design and a verification module" and storing test patterns and simulated responses in a memory of that board. The project uses no prototype board or emulator; its mutants are simulated in software. | Mutation-based qualification moved to hardware, with a "verification module" programmed onto the board beside the mutated design. The document appeared under the phrase "synthesizable testbench" (query U18). The description was not searched further; how the verification module is obtained was not read. |
| T1, T3, T4, T7 | Not met. | No. |

### 3.21 D21: automata-learning documents (learning route of T5)

Found by queries U63 and U64, which were added after the prototype `tools/extract/learn_pattgen.py`
appeared (Section 1.3). The first independent claim and the abstract of each were read; the
descriptions were not searched.

| Document | Title | Assignee | Earliest date | Independent claims |
|---|---|---|---|---|
| US 6,526,544 B1 | Directly verifying a black box system | Lucent Technologies Inc. | 1999-09-14 (filing); granted 2003-02-25 | Claim 1 read; four claims in all |
| US 7,685,547 B1 | Method, system, and computer program product for generating automated assumption for compositional verification | Cadence Design Systems, Inc. | 2007-07-02 (filing); granted 2010-03-23 | 1, 34, 45; claim 1 read |
| US 10,970,449 B2 | Learning framework for software-hardware model generation and verification | International Business Machines Corporation | 2017-09-20 (filing); granted 2021-04-06 | 1, 15, 17; claim 1 read |

Status: not obtained for any of the three. Filing dates are in the table.

Claim 1 of US 6,526,544 B1:

> 1. A system for directly checking a black box system for a property, the black box system being a finite state machine having an unknown internal structure, the system comprising: a searcher operable to determine at least one accepting sequence from a specification automaton, the accepting sequence describing a string of inputs; and a tester in communicative relation to the black box system, the tester operable to reset the black box system to an initial state and to apply the accepting sequence to the black box system, the black box system operable to transition to a next state when an input of the string is enabled and to signal the tester when an input of the string is disabled.

Claim 1 of US 7,685,547 B1:

> 1. A computer-implemented method for generating automated assumption for compositional verification of an electronic circuit design, comprising: using a processor for: identifying a first set and a second set of behaviors of the electronic circuit design; iteratively computing a minimal incomplete deterministic finite automaton (IDFA) based at least in part upon the first and the second sets of behaviors; determining a deterministic finite automaton (DFA) by generalizing from the minimal IDFA, wherein the DFA is determined by performing a learning process to gather information from the IDFA; and storing the DFA on a tangible computer readable medium or displaying the DFA on a display device.

Claim 1 of US 10,970,449 B2:

> 1. A computer-implemented method comprising: receiving input data including: a required occurrence that an abstract model is required to produce, a concrete software model representing a software behavior, the software behavior corresponding to execution of software logic, and a set of all symbols allowed to occur in any string that can be defined in a specified regular language, each symbol representing an individual event occurring during execution of the software logic, each string describing a sequence of events representing the software behavior; checking whether a first event in a first sequence of events produced by the concrete software model satisfies the required occurrence; learning the specified regular language representing the software behavior according to the concrete software model that produces the first event, the learned regular language being represented by strings; learning a function call hierarchy of the software behavior, wherein the function call hierarchy is the sequence of functions executed by the program; modifying code of the concrete software model by adding at least one additional variable that generates an observable event in response to one or more conditions being met, and the function call hierarchy that generated the observable event, wherein the concrete software model is configured such that at least one hidden event is generated when one or more conditions are met, the hidden event not being observable by any program routine outside of the concrete software model, and further wherein the observable event being observable by a program routine outside of the concrete software model; generating an abstract software model of the software behavior, the generated abstract software model satisfying the required occurrence, wherein the abstract software model is generated using assume-guarantee reasoning; and outputting the generated abstract software model.

| Element | Claims | Description |
|---|---|---|
| T5 (learning route) | US 6,526,544 B1: not met on the plain words (the claim recites a searcher that takes accepting sequences from a specification automaton and a tester that applies them to a black box; no model of the black box is learned). US 7,685,547 B1: possibly — an attorney must construe, if the project's learner computes a minimal incomplete deterministic finite automaton from two sets of behaviours and generalises it by a learning process; the header read names the algorithms `lstar` and `kv` and no such step, and the claim concerns "automated assumption for compositional verification of an electronic circuit design". US 10,970,449 B2: not met on the plain words (the claim requires a concrete software model, learning "a function call hierarchy", modifying the code of the concrete model to add an observable event, and assume-guarantee reasoning). | The abstracts disclose black-box checking of a system against a specification automaton (1999), learning a deterministic finite automaton as an assumption (2007), and learning a regular language that represents the behaviour of hardware or software logic (2017). None of the abstracts concerns a testbench checker as the system to be learned. |
| T1 to T4, T6, T7 | Not met. | Not searched. |

### 3.22 D22: US 7,257,802 B2, its publication US 2005/0144585 A1, and US 7,260,798 B2

Added in revision 2 (audit, Section 4). All three were read in the USPTO full-text record.

| Field | Value |
|---|---|
| Titles | "Method and system for hardware accelerated verification of digital circuit design and its testbench" (US 7,257,802 B2 and US 2005/0144585 A1); "Compilation of remote procedure calls between a timed HDL model on a reconfigurable hardware platform and an untimed model on a sequential computing platform" (US 7,260,798 B2) |
| Assignee | Mentor Graphics Corporation (none shown on the application) |
| Inventors | Daw; Gupta; Krishnamurthy (first family). Gupta; Kulshrestha; Badaya; Krishnamurthy; Banerjee (second) |
| Earliest date | 2003-12-29 (priority, all three) |
| Filed, published, granted | US 7,257,802 B2: filed 2004-10-26, published as US 2005/0144585 A1 on 2005-06-30, granted 2007-08-14. US 7,260,798 B2: filed 2004-12-29, granted 2007-08-21. |
| Status | Not obtained. |
| Independent claims | US 7,257,802 B2: claim 1 only (22 claims). US 2005/0144585 A1 as published: claims 1 and 24 (32 claims). US 7,260,798 B2: claim 1 only (21 claims). |

Claim 1 of US 7,257,802 B2:

> 1. A method for verifying a circuit design by mapping a circuit design and an associated testbench onto a reconfigurable hardware platform, said method comprising the steps of: synthesizing the circuit design into a structural model; mapping the structural model of the circuit design onto a reconfigurable hardware platform; transforming a behavioral model of a testbench into a structural model maintaining exact simulation semantics of the behavioral model, said structural model including a plurality of finite state machines (FSMs) corresponding to each time advancing and time non-advancing block of code in said behavioral model; mapping and executing said finite state machines onto the reconfigurable hardware platform, generating a global scheduler for synchronized execution of said finite state machines; automatically partitioning portions of said structural model of the testbench for execution on a sequential computation platform; and automatically synthesizing an interface for interaction between the reconfigurable hardware platform and the sequential computation platform to enable execution of said portions partitioned by the computation platform.

Claims 1 and 24 of US 2005/0144585 A1 as published:

> 1. A method for verifying a digital circuit design by mapping the design as well as its testbench onto a reconfigurable hardware platform, said method comprising the steps of: synthesizing the design into a structural model; transforming a behavioral model of the testbench into a structural model maintaining exact simulation semantics, said structural model comprising a plurality of finite state machines (FSMs) corresponding to each timed and untimed parallel block of code in said behavioral model; mapping and executing said FSMs onto the reconfigurable hardware platform, generating a global scheduler for synchronized execution of said FSMs; automatically partitioning portions of said testbench for execution on a sequential computation platform; and automatically synthesizing an interface for interaction between the reconfigurable hardware platform and the sequential computation platform to enable execution of said portions partitioned by the computation platform.

> 24. A method for verifying a digital circuit design, said method comprising steps of: mapping the design onto a reconfigurable hardware platform; transforming a behavioral model of a testbench into a structural model, said structural model comprising a plurality of finite state machines (FSMs) corresponding to a plurality of timed and untimed parallel blocks of code in said behavioral model; and mapping said FSMs onto the reconfigurable hardware platform.

Claim 1 of US 7,260,798 B2:

> 1. A method for creating a system for verifying a digital circuit design using a testbench that comprises an HDL component and an HAL component, the method comprising: synthesizing the digital circuit design into a structural model; transforming the HDL component of the testbench into a structural model maintaining exact simulation semantics, wherein the structural model includes a plurality of finite state machines (FSMs) corresponding to timed and untimed parallel blocks of code in the behavioral model; mapping the FSMs onto a reconfigurable hardware platform; and automatically synthesizing a communication interface between the FSMs running on the reconfigurable hardware platform and the HAL component of the testbench running on a sequential computation platform.

What the claims cover, in their words: verifying a circuit design by synthesizing the design
into a structural model; "transforming a behavioral model of a testbench into a structural
model maintaining exact simulation semantics", that model being a plurality of finite state
machines corresponding to the time-advancing and time non-advancing blocks of code; mapping and
executing those machines on "a reconfigurable hardware platform" with a generated global
scheduler; automatically partitioning portions of the testbench for execution on "a sequential
computation platform"; and automatically synthesizing the interface between the two platforms.
Claim 24 of the application as published is shorter: mapping the design onto the platform,
transforming the behavioural testbench into finite state machines, and mapping those machines
onto the platform. US 7,260,798 B2 claims the same transformation for the HDL component of a
testbench and a synthesized communication interface to the component that stays on the
workstation.

What the claims do not cover, in their words: every independent claim requires a reconfigurable
hardware platform onto which the design or the state machines are mapped. No claim recites a
formal tool, a model checker, a property, a specification model, a class, or a comparison of the
transformed testbench with the original.

Description (passages read, paragraphs (47) and (48) of the USPTO text of US 7,257,802 B2): "both
the DUT and the testbench may be implemented onto the same reconfigurable hardware platform. Such
a configuration is shown in FIG. 14, where a stimulus generator 1401, a checker 1402, and the DUT
1403 are all implemented on a reconfigurable hardware platform 1400 such as a hardware
emulator"; "the stimulus generator 1401 and the checker 1402 may be implemented using finite
state machines". A search of the description for `class`, `object-oriented`, `formal`,
`scoreboard` and `monitor` returns no relevant match (the only match is the word "classified");
the audit reports the same for `class`, `object-oriented` and `formal`. The testbench code of the
description is behavioural HDL, not class-based code.

Citing documents (query U67, 24 families; all titles read). Three were opened because their
titles concern the transformation of behavioural or assertion code; none mentions formal
verification, model checking, class-based or object-oriented code, or a scoreboard in its
description (pattern search, 0 matches each).

| Citing document | Title | Assignee | Filed | First independent claim, in brief |
|---|---|---|---|---|
| US 8,161,439 B2 | Method and apparatus for processing assertions in assertion-based verification of a logic design | Cadence | 2008-02-11 | An assertion evaluation engine encoded as a non-deterministic finite automaton and implemented in reconfigurable hardware of an accelerator, with a hardware FIFO of evaluation attempts. |
| US 8,161,436 B1 | Method and system for transforming fork-join blocks in a hardware description language (HDL) specification | Xilinx | 2009-10-20 | Rewriting each sub-statement of a fork-join block as a free-running HDL process with synchronisation variables. |
| US 8,156,457 B2 | Concurrent simulation of hardware designs with behavioral characteristics | Synopsys | 2009-09-24 | A data-flow representation of an HDL description that preserves behavioural and synthesizable characteristics, from which code is generated and executed concurrently. |

The other 21 citing families concern emulation debug, simulation profiling, high-level synthesis
and unrelated software; none has a title on class-based testbenches or formal use. Nothing
closer to class-based or formal use was found by following the citations.

Also opened in revision 2: US 8,443,316 B1 (publication US 2013/0117722 A1; Synopsys;
"Accelerating coverage convergence and debug using symbolic properties and local multi-path
analysis"; filed 2011-11-09; granted 2013-05-14; independent claims 1, 7, 13 with the same
steps). Its claim 1 recites "generating symbolic variables and symbolic expressions for
variables and variable expressions, respectively, in hardware code of the design and a test
bench", collecting symbolic properties over multiple simulation runs and solving constraints "to
generate directed stimuli for the design". It derives stimuli; it derives no model of a checker.

| Element | Claims | Description |
|---|---|---|
| T5 | Not met on the plain words by the project as read: every independent claim of the three documents requires mapping onto "a reconfigurable hardware platform". The prototype `tools/extract/sv2py.py` translates class methods into Python coroutines for a software kernel, and the audited ports are hand-written SystemVerilog given to a formal tool; neither is mapped onto reconfigurable hardware. The step "transforming a behavioral model of a testbench into a structural model ... including a plurality of finite state machines" is the part an attorney must construe if a derived checker model is ever emulated or prototyped. Status not obtained; the priority date is 2003-12-29. | The documents, published from 2005-06-30, describe the automatic transformation of behavioural testbench code, a checker included, into synthesizable finite state machines that keep the simulation semantics. They do not describe class-based (object-oriented) testbench code, and they do not describe giving the transformed testbench to a formal tool. Their purpose is hardware-accelerated simulation. |
| T1 | Not met: no formal search. | The checker is placed with the design on one platform (FIG. 14) for accelerated simulation; no search for a rejection of a correct design is described in the passages read. |
| T4 | Not met: "maintaining exact simulation semantics" is a property of the claimed transformation; no claim recites a comparison of the transformed testbench with the original on recorded traces. | Not found in the passages read. |
| T2, T3, T6, T7 | Not met. | No. |

### 3.23 Documents opened and set aside

Each was opened because its title or a query hit suggested relevance; the first independent
claim and the abstract were read; none has a limitation that corresponds to T1 to T7 as
practised.

| Document | Title | Assignee | Filed | Why set aside |
|---|---|---|---|---|
| US 7,454,729 B1 | Method and system for validating testbench | Altera | 2005-11-16 | Claims concern timing values after place and route and a dummy register in a testbench checker wrapper. |
| US 12,175,178 B1 | Fuzzy scoreboard | Amazon | 2021-12-06 | Claims a testbench that compares signatures of expected and actual data streams. |
| US 10,664,637 B2 | Testbench restoration based on capture and replay | Mentor Graphics | 2015-12-28 | Claims restoring an emulation testbench to a checkpoint from recorded messages. Replay serves restart, not validation of a model. |
| US 2023/0052788 A1 | Software-Defined Synthesizable Testbench | Intel | 2022-10-20 | Claims an integrated circuit with a testbench processor generating test streams. |
| US 12,724,070 B1 | Seamless universal verification methodology | Amazon | 2023-06-27 | Claims regeneration of UVM class scripts from a configuration object. |
| US 9,047,427 B1 | Method and system for performing verification of an electronic design | Cadence | 2011-11-03 | Claims verification across a transaction-level and an RTL model of the design. |
| US 2017/0031806 A1 | Method for verifying hardware/software co-designs | IBM | 2015-07-30 | Claims composition of an abstracted hardware model with a software model for a safety property. |
| US 8,359,561 B2 | Equivalence verification between transaction level models and RTL at the example to processors | OneSpin | 2008-11-21 | Claims equivalence of an architecture description and an implementation of a processor. |
| US 9,684,744 B2 | Verification of system assertions in simulation | Rocketick | 2015-10-15 | Claims compiling assertions into a graph of processing elements for simulation. |
| US 12,688,346 B1 | Method and apparatus for mutation coverage testing with incremental sat queries | Cadence | 2023-06-15 | Claims an incremental per-signal mutation coverage loop. Same family of ideas as D05 and D06. |

Titles seen in result lists and not opened, which a professional search should open: US
7,412,674 B1 (Jasper, "System and method for measuring progress for formal verification of a
design using analysis region"); US 10,546,083 B1 and US 9,158,874 B1 (Cadence, formal coverage);
US 9,760,663 B2 (Synopsys, "Automatic generation of properties to assist hardware emulation");
US 2015/0254383 A1 (StarDFX, concurrent simulation for test quality); US 2012/0266118 A1
(Synopsys, coverage convergence using symbolic properties); US 7,694,253 B2
(University of California, mutant-based input sequence generation); US 8,127,261 B2 (IBM, "System
for quickly specifying formal verification environments"); US 2026/0154581 A1 (Quantiphi, "System
and method for evaluating artificial intelligence agents"); US 2025/0328786 A1 (a framework to
evaluate LLMs); US 2026/0023539 A1 (Intel, agentic LLM for synthesizable RTL); US 2025/0298721 A1
(Microsoft, "Generative AI-based tool for debug"); CN 121881937 A ("Chip verification platform
verification quality analysis method", seen as a citing document of D09); US 8,612,905 B1 and US
7,661,050 B2 and CN 114741123 A (leads of the audit, its Section 4, not opened there either); and CN 120974998 A
("Verification platform code inspection methods", query G22).

## 4. Per-element summary, T1 to T7

Every entry is limited to the search of Section 1 (United States full text, plus 22 worldwide
queries) and to the reading depth of Section 6. "Nothing found" is a statement about this
search, not about the literature. The last column lists claims for counsel to examine; it is
not a clearance result, and an empty entry does not mean that no relevant claim exists.

| Element | Closest documents | What the documents found describe | Claims whose plain words were compared with the project's practice |
|---|---|---|---|
| T1 | D12 (a synthesizable test-bench composed with the DUT in a formal tool, for input constraints); D01 (testbench errors of a formal testbench corrected by iteration); D15 (errors in assertion coding found by cross-tool comparison) | Nothing found discloses model checking a formal model of a simulation scoreboard or monitor against the unmodified design to find a false failure. Queries U3 to U6, U8, U29 to U31, U33, U35, U37, G1, G2, G6, G16, G18, G19 are the direct attempts; none returned such a document. | Nothing found. D18 shares one step with the exclusion loop (Section 3.18). |
| T2 | D01, D02, D06, D07, D09, D10, D11 (all by design mutation or fault injection); D03 (completeness of a property set, without mutation) | The mutation route is disclosed many times since 2004. Nothing found discloses composing a checker model with an independently derived specification model and searching free behaviours for "accepted and forbidden". D03 pursues a related aim for property sets by a different method. | Nothing found for the mutation-free search. For the project's use of RTL mutants (planted-defect controls; the campaign of E06, Section 3.4.1): D01, D07 and D10 are marked "possibly — an attorney must construe". |
| T3 | D16 | Nothing found discloses an oracle with several admissible interpretations and a separate layer for documentation silence. D16 treats ambiguity as something to resolve. Queries U10 to U14, U43. | Nothing found for the two layers. D16 is marked "possibly" for the generation of verification statements from documentation. |
| T4 | D14 (replay of recorded signals into simulated checkers); D15 (cross-tool differential check of assertions); D08 (simulation and formal detection compared) | The replay mechanism alone is disclosed (D14, 2011). Differential checking of a checking artefact across tools is disclosed (D15, 2013). Nothing found discloses the combination: validating a formal model of testbench checker code against the original code in a simulator, and gating formal counterexamples on that replay. Queries U15, U16, U56, U57, G7. | D14 (published claims, status unknown) and D15 are marked "possibly — an attorney must construe". Nothing found claims the combination. |
| T5 | D22 (behavioural testbench, checker included, transformed automatically into synthesizable finite state machines for a reconfigurable hardware platform; priority 2003-12-29); D12 (class-based constrained-random stimulus converted for formal property verification; filed 2008-06-23); D14 (synthesizable behavioural model of a verification component built from recorded inputs and outputs; filed 2011-07-20); D21 (automata learning in formal verification); D13 (formal driver to simulation monitor) | Automatic derivation of a synthesizable state-machine model from testbench code, with the checker, is described for behavioural (not class-based) code and for emulation (not formal use) in D22. The conversion of class-based code for a formal tool is described for the stimulus and constraint side in D12, which also states that a synthesizable test-bench can be given to a formal tool as a module. A model of a testbench component obtained from its observed behaviour is described in D14. Automata learning is described for abstract models of designs and for assumptions (D21). Not found in any document read: translating class-based scoreboard or monitor code into a formal model, or learning an automaton of a checker's accept/reject behaviour. Queries U17 to U19, U41, U42, U46 to U48, U54, U63 to U65, U67, G8, G9, G14, G15; the audit ran 15 further queries on T1 and T5 and reports the same for class-based code. | D22 (every independent claim requires a reconfigurable hardware platform); D12 (requires replacing a randomisation statement and generating an assume property); D14, claims 14 and 18 to 20 (limited to an active verification component; published application); D21 (their own learning procedures). On the plain words none of these limitations is met by the prototype of Section 1.3, which was read in its headers only. |
| T6 | D02 (checker sensitivity as a probability); D03 (quality factor of properties and monitors); D01, D04, D05, D19 (formal coverage per gate, assignment, signal, proof core); D18 | Checker-quality and coverage metrics are disclosed in several forms. Nothing found discloses a metric per documentation requirement obtained by formal search against a specification oracle. Queries U20, U50, U51, U66. | D02 and D03 are marked "possibly — an attorney must construe". |
| T7 | D17 | Nothing found. Queries U21, U22, U49, U55. Patent applications on AI-agent evaluation filed since mid-2025 are largely unpublished on the search date. | Nothing found. |

## 5. Questions for the attorney

Disclosure and timing.

1. The earliest public disclosure recorded in the repository is that of 2026-11-24T03:23:33Z
   (gist) and 03:23:51Z (issue), which is 2026-11-23 in US Eastern time, the zone of the
   publisher. Whether an earlier one exists is not established (Section 2.3, item 4). Which date does each office of interest use, and what is the latest safe filing
   date in each?
2. Given that disclosure, what is the grace-period position in the United States, at the EPO,
   and in any other jurisdiction of interest? Does the position differ per element? Section
   2.2 records that the published text contains parts of T1 and T4, a mention each for T2 (the
   existence of a documentation-derived reference model) and T3 (behaviour "that the
   documentation leaves unspecified"), and nothing on T5, T6 and T7.
3. Can the undisclosed elements still be protected where no grace period applies? In particular:
   does the single sentence on T1 (issue, line 106), with a published counterexample trace but
   without the method, tools or model, count as a disclosure that anticipates or renders obvious
   a claim to the T1 method? Does the published replay environment anticipate T4?
4. Does the follow-up comment of 2026-11-24T04:42Z, or the planned further upstream
   communication (`docs/AUDIT_E04.md`, Section 7.2), change the answer? Should further public
   communication be held until a filing decision is made?
5. Is a provisional or other first filing advisable before any further disclosure, and what must
   it contain to support the undisclosed elements?
6. Does the third-party paper arXiv:2611.26588v1 (2026-11-19) count against T2 and T6, given
   that it is mutation-based and uses a language model and a commercial formal tool? Does a
   grace period help against it anywhere?

Ownership and inventorship.

7. Who are the inventors, given that the work was carried out by AI agents under the direction
   of the owner, and that the issue states AI assistance? What records of human contribution
   should be preserved?
8. Does any employer, university or funder have a claim to the work? (No such fact is in the
   files read.)
9. Does the use of a hosted AI service affect the confidentiality of the undisclosed material?

Subject matter.

10. Which of T1 to T7 are of a kind that the offices of interest treat as patentable subject
    matter (software-implemented verification methods; a benchmark and grading procedure)?
11. Which elements are better kept as unpublished know-how or published defensively?

Freedom to operate, raised by specific claims.

12. US 8,359,559 B2 (D02), claims 1 and 13: do per-fault acceptance counts of a checker, as in
    `docs/RESULTS_E06.md` Section 3.4.1, fall under "calculating an overall sensitivity ...
    wherein the overall sensitivity is a probability ..."? What is the status of this patent?
13. US 8,166,430 B2 (D03), claims 3 and 4: is the family still in force (priority 2005-09-15)?
    If so, how are "quality factor" and steps a) to c) construed?
14. US 2013/0024178 A1 (D14): was it granted under another number or abandoned? Its published
    claims 1, 2 and 16 concern the replay of recorded signals into a (passive) verification
    component; its published claims 14 and 18 to 20 concern a synthesizable behavioural model
    of an active verification component.
15. US 9,009,635 B1 (D15), claim 1: does a comparison of a checker port with the original
    checker across tools fall under it?
16. US 2024/0419880 A1 (D01, pending), US 10,592,624 B2 (D07) and the Certess family (D10): do
    the project's uses of RTL mutants (planted-defect controls in formal stages; the simulation
    campaign of E06) fall under any claim in force? Should D01 be monitored until grant?
17. Derivation of checker models (T5). The project has begun to derive checker models
    mechanically (`tools/extract/`: translation of the class source; automata learning with the
    real classes as membership oracle). How do the following bear on that work and on any claim
    the owner might draft: US 7,257,802 B2 and US 7,260,798 B2 (D22; behavioural testbench to
    finite state machines on a reconfigurable hardware platform; priority 2003-12-29; status
    not obtained); US 7,797,123 B2 (D12); the documents of D21; and US 2013/0024178 A1 (D14;
    published 2013-01-24), whose description and claims 14 and 18 to 20 concern a behavioural
    model of a verification component?
18. US 2023/0148108 A1 (D16), US 2026/0080137 A1 and US 2026/0080138 A1 (D17), all published
    applications: do they bear on producing an oracle from documentation with a language model,
    on a model of a design produced by a language model, or on the correction of verification
    code by a language model (claim 11 of the last)? Should they be monitored?
19. Does research use, as opposed to commercial use, change any of the answers 12 to 18 in the
    jurisdictions of interest?

OpenTitan and open-source material.

20. Does the research use of OpenTitan matter? Its licence is to be read by counsel (the files
    read here do not state it, and it was not read in this search). Does filing on methods demonstrated on
    OpenTitan, or asserting such a patent, interact with that licence?
21. The gist republishes OpenTitan-derived files (`pwm_reg_pkg.sv`, a generated RAL package) and
    the project's own harness without a licence statement being recorded in the files read. Does
    that publication grant any rights in the project's code, and does it matter for a later
    filing?
22. Do the open-source tools in the pipeline (Yosys, SymbiYosys, sv2v, Verilator, the Accellera
    UVM library) impose conditions relevant to a patent filing or to a commercial tool?

Search.

23. Is a professional prior-art and freedom-to-operate search warranted before a filing
    decision, in view of Section 6?

## 6. What was not searched

1. **Databases.** Espacenet, WIPO Patentscope, Lens.org and USPTO Patent Center were not
   searched (Section 1.5). The audit did not reach them either, nor EPO OPS, the EPO Register
   or DEPATISnet (its Section 1.2). Google Patents was searched with 22 queries only; the audit
   did not reach it. Non-US documents
   without a US family member are essentially outside this record; Chinese-language filings on
   verification platforms are numerous in the 22 result lists and were not examined.
2. **Unpublished applications.** An application that has been filed and not yet published is
   not in any database searched. The most recent filing dates seen in the results are in 2026
   for a few applications and thin out from mid-2025; counsel states the publication rules. T7
   and all language-model-related subject matter are the most affected.
3. **Legal status, assignments, continuations.** Legal status was not obtained for any
   document. The status lines of D01, D05, D08 and D09 were read on Google Patents pages and
   could not be reproduced by the audit. Assignments and continuations were not checked. Family
   members outside the United States were not listed.
4. **Classification.** No CPC class was enumerated. G06F 30/3323, G06F 30/33, G06F 30/3308, G06F
   30/398 and G06F 11/36xx were used as filters on keyword queries only.
5. **Citations.** Backward citations were followed for D01 and D09 (via their Google Patents
   pages). Forward citations were followed for D02, D03, D12 and D22 only. The examiner's search
   record of D01 was not read.
6. **Depth of reading.** For the documents of Section 3 the independent claims named as read
   in each table were read; the others are named there. Dependent claims were not analysed,
   except those of D14 named in Section 3.14. The audit notes dependent claim 6 of D02
   ("modifying the first design behaviors, and inputting the modified first design behaviors to
   the checker system"), which was not analysed here.
   Descriptions were searched by pattern and read in the matching passages only. The claims of
   US 11,150,298 B1 were not read.
7. **Assignees.** Breker and Axiomise returned no relevant US document; this was not confirmed
   in another database. Nvidia, Arm, Google and Qualcomm were covered by one combined query
   (U25). Start-up companies were covered by keywords, not by name, except ChipStack (found by
   keyword).
8. **Terminology.** Queries used English terms of the UVM vocabulary (scoreboard, monitor,
   checker, testbench, reference model, verification environment). Documents that describe the
   same thing in other words (for example "result checker", "self-checking model", "golden
   model comparator", "verification IP") may have been missed. One query used Chinese terms and
   was refused.
9. **Non-patent literature.** Out of scope here. The repository's record is `docs/LANDSCAPE.md`
   and `docs/PRIOR_ART_VERIFIED.md`; `README.md`, Section 8.3, names two items still unread.
   This record contains no non-patent literature; counsel decides what an assessment must
   include.
10. **Work in progress.** The derivation prototype (`tools/extract/`) and the soundness matrix
    (`docs/DESIGN_SOUNDNESS_MATRIX.md`) appeared during the session. They were covered by four
    added queries (U63 to U66) and a reading of file headers. Terms specific to them (program
    translation of hardware verification languages, grammar inference, conformance testing of
    learned models, requirement traceability matrices) were not searched further.
11. **Review.** Revision 1 was examined by an independent checker
    (`docs/AUDIT_PATENT_SEARCH.md`: accurate with listed corrections; all 31 claim quotations of
    revision 1 verbatim). The text added in revision 2 (Sections 1.9, 3.22, the added claims of
    Sections 3.8 and 3.14, and the rewordings) has not been examined. The "possibly" and "not
    met" entries are a lay reading (Section 1.2).
12. **Reproduction.** The search scripts were scratch files outside the repository and were
    removed after the session; Sections 1.5 to 1.7 give the endpoints and every query string.
    The quoted claims can be checked against the USPTO record of each document.

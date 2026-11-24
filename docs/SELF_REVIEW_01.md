# Self-review 01 — audit of the first work session (2026-11-23)

## 1. Scope and method

Every claim made in the first session was re-tested against primary evidence (source files, the
GitHub API, tool output). Each receives one verdict: **INCORRECT** (corrected), **VERIFIED**,
**UNVERIFIED**, or **OVERSTATED**.

## 2. Corrections

| # | Claim as originally made | Verdict | Evidence and correction |
|---|---|---|---|
| E1 | "The paper used *tag* `earlgrey_1.0.0` (commit 5f6c2406)" | **ACCURATE as a report of the paper; the paper's designation is inexact** | The paper writes "(tag earlgrey_1.0.0)" and, in reference [13], "release tag earlgrey_1.0.0, commit 5f6c2406" (`docs/PRIOR_ART_VERIFIED.md`, C15–C16). No such tag exists (`gh api .../git/refs/tags/earlgrey_1.0.0` → 404). `earlgrey_1.0.0` is a release *branch*; 5f6c2406 (2026-10-01) is on it, 424 commits behind its head. PROVENANCE.txt rewritten. |
| E2 | INTERFACE v1 scenario: channel registers and `PWM_EN` written *before* `CFG.CNTR_EN` | **INCORRECT as a model of the regression** | Every master sequence writes `PWM_EN=1` *after* the counter is enabled (smoke: cfg → channel regs → en; rand_output/perf/phase: channel regs → cfg → en). v1 therefore lies entirely outside the regression's write order, and the master scoreboard's SettleTime/synchronisation logic exists precisely for the en-after-counter case that v1 excludes. v1 results may be reported only as "config-before-enable" results. A v2 scenario with a free PWM_EN write time is required before any claim about master. |
| E3 | "On master RTL the pin goes active before CNTR_EN rises, stretching the first pulse" (reported as a finding) | **OVERSTATED** | True of the RTL, but only under the E2 write order, which no regression sequence uses. It is an off-regression behaviour of unknown spec status, not a finding. |
| E4 | "The paper's three defects are real in earlgrey" | **VERIFIED after the fact** | The period filter and the 0%/100% filter had been read; the phase claim had not. Evidence: the `phase` field *is* compared (`UVM_DEFAULT`), but both the monitor (pwm_monitor.sv:59-61) and the scoreboard (pwm_scoreboard.sv:436) compute it from the *period* with the same formula; PHASE_DELAY never enters either side. The claim holds; the mechanism is an anchored comparison. |

## 3. Assumptions tested

| # | Assumption | Verdict | Evidence |
|---|---|---|---|
| U1 | Wrapper drives `qe` in the same cycle as the new `q` | **VERIFIED** | `pwm_reg_top.sv:1185-1193, 1282`: `cfg_qe` is a flop of `&cfg_flds_we`; `prim_subreg` updates `q` on the same edge. |
| U2 | "DC_RESN=15 is never exercised by the master regression" (from one function) | **VERIFIED, with narrowed scope** | All four functional call sites use `rand_pwm_cfg_reg()` (`$urandom_range(0,14)`) or the constant 1 (smoke). CSR tests may write 15 but do not check outputs. Earlgrey: 0..14 as well. |
| U3 | `scripts/setup.sh` reproduces the inputs | **VERIFIED** | Run in an empty directory: exit 0, generated RTL + scoreboard byte-identical, earlgrey commit present. Tool versions are now recorded in build/TOOL_VERSIONS.txt. |
| U4 | Paper numbers (41/68; PWM 15/24; Xcelium; JasperGold 2024.09; "cannot activate new behavior") | **VERIFIED, with two corrections** | The full TeX source and PDF were read (docs/PRIOR_ART_VERIFIED.md): 20 claims confirmed, 4 corrected. (i) The phrase "cannot activate new behavior", which earlier reports presented as a quotation, does not occur in the paper; it was produced by an automated summary. The paper's wording is "Activating a non-activated mutant would require new stimulus, which is outside the scope of this work". (ii) The paper is not confined to regression traces: each JasperGold counterexample is replayed as a directed UVM test (36 of 41 reproduce with the scoreboard passing). |
| U5 | Sampling alignment between trace lines, the clocking block, and synthesizable models | **UNDER-SPECIFIED** | INTERFACE v1 did not define it. The convention is now defined in INTERFACE.md and is binding; every deliverable is checked against it. |

## 4. Methodological limitations

* **M1 — Scope of the independence control.** The brief for the documentation-only oracle was
  written after the RTL and scoreboard had been read. It suggested a default (`PIN_LATENCY = 2`,
  since withdrawn), enumerated expected ambiguities, and INTERFACE.md names the DUT signal
  behind `start_cntr`. Separately, the documentation itself was written by the RTL authors and its
  waveforms show RTL-internal signals (`pwm_out_d/q`). The oracle is independent of the *checker*,
  not of the *design*. Consequence: a spec/RTL agreement is weak evidence; a spec/checker
  disagreement is still meaningful.
* **M2 — Master docs applied to the earlgrey checker.** The docs differ in one semantic line
  (`0<d<T` → `0≤d≤T`). Any earlgrey verdict involving 0%/100% duty must be evaluated against the
  earlgrey text too.
* **M3 — Tense in the plan.** The fidelity chain is now stated as a requirement, not as an
  accomplished fact.
* **M4 — Single channel, static configuration.** The earlgrey filters and the master ignore
  windows are driven by mid-run register writes and blink transitions; v1 excludes the former.
* **M5 — Warnings suppressed** (`-Wno-fatal -Wno-WIDTH`) when building the RTL harness. Re-linted
  with `-Wall`: one unused-bits warning in the wrapper; no functional warnings.
* **M6 — Licence.** The Apache-2.0 LICENSE file now accompanies the vendored sources.
* **M7 — Deliverables built on interface v1.** Three components were commissioned against an
  interface containing E2 and U5. Each is audited by an independent checker before use.

## 5. Established results
* Both checker versions and both RTL versions are pinned and the real RTL simulates
  (period/duty sanity-checked by hand on two configurations each).
* The master scoreboard no longer has the earlgrey period filter or the active/inactive filter,
  and compares a measured phase: the prior-art PWM ground truth applies to the earlgrey commit only.
* The master monitor's time reference is the DUT-internal `clr_phase_cntr` — still a hypothesis.

# Self-review 01 — examiner's audit of the first work session (2026-11-23)

Every claim made so far, re-tested against evidence. Verdicts: **WRONG** (corrected),
**UNVERIFIED→VERIFIED**, **UNVERIFIED** (still), **OVERSTATED**, **OK**.

## Errors

| # | Claim as originally made | Verdict | Evidence / correction |
|---|---|---|---|
| E1 | "The paper used *tag* `earlgrey_1.0.0` (commit 5f6c2406)" | **WRONG** | No such tag exists (`gh api .../git/refs/tags/earlgrey_1.0.0` → 404, which I saw and ignored). `earlgrey_1.0.0` is a release *branch*; 5f6c2406 (2026-10-01) is on it, 424 commits behind its head. PROVENANCE.txt rewritten. |
| E2 | INTERFACE v1 scenario: channel registers and `PWM_EN` written *before* `CFG.CNTR_EN` | **WRONG as a model of the regression** | Every master sequence writes `PWM_EN=1` *after* the counter is enabled (smoke: cfg → channel regs → en; rand_output/perf/phase: channel regs → cfg → en). v1 therefore lies entirely outside the regression's write order, and the master scoreboard's SettleTime/synchronisation logic exists precisely for the en-after-counter case that v1 excludes. v1 results may be reported only as "config-before-enable" results. A v2 scenario with a free PWM_EN write time is required before any claim about master. |
| E3 | "On master RTL the pin goes active before CNTR_EN rises, stretching the first pulse" (reported as a finding) | **OVERSTATED** | True of the RTL, but only under my E2 write order, which no regression sequence uses. It is an off-regression behaviour of unknown spec status, not a finding. |
| E4 | "The paper's three defects are real in earlgrey" | **Asserted before checking one of the three** | I had read the period filter and the 0%/100% filter, but not the phase claim. Now checked: the `phase` field *is* compared (`UVM_DEFAULT`), but both the monitor (pwm_monitor.sv:59-61) and the scoreboard (pwm_scoreboard.sv:436) compute it from the *period* with the same formula; PHASE_DELAY never enters either side. The claim holds, for a reason I had not established: a textbook anchored comparison. |

## Unverified assumptions

| # | Assumption | Verdict | Evidence |
|---|---|---|---|
| U1 | Wrapper drives `qe` in the same cycle as the new `q` | **VERIFIED** | `pwm_reg_top.sv:1185-1193, 1282`: `cfg_qe` is a flop of `&cfg_flds_we`; `prim_subreg` updates `q` on the same edge. |
| U2 | "DC_RESN=15 is never exercised by the master regression" (from one function) | **VERIFIED, narrowed** | All four functional call sites use `rand_pwm_cfg_reg()` (`$urandom_range(0,14)`) or the constant 1 (smoke). CSR tests may write 15 but do not check outputs. Earlgrey: 0..14 as well. |
| U3 | `scripts/setup.sh` reproduces the inputs | **VERIFIED** | Was committed without ever being run. Now run in an empty directory: exit 0, generated RTL + scoreboard byte-identical, earlgrey commit present. Tool versions were not recorded (fixed). |
| U4 | Paper numbers (41/68; PWM 15/24; Xcelium; JasperGold 2024.09; "cannot activate new behavior") | **UNVERIFIED** | All of these come from a small-model summary of the arXiv HTML, not from text I read. A direct download for grepping failed. Treat as secondhand until the PDF is read. |
| U5 | Sampling alignment between trace lines, the clocking block, and synthesizable models | **UNDER-SPECIFIED** | INTERFACE v1 did not define it; each agent was told to "document your choice". Three components could each be self-consistent and mutually off by one. Now defined in INTERFACE.md; all deliverables must be re-checked against it. |

## Methodological weaknesses

* **M1 — Independence control is weaker than I claimed.** The "docs-only" oracle agent received a
  brief written by me *after* I had read the RTL and scoreboard. The brief suggests a default
  (`PIN_LATENCY = 2`), enumerates the ambiguities I expected, and INTERFACE.md names the DUT signal
  behind `start_cntr`. Separately, the documentation itself was written by the RTL authors and its
  waveforms show RTL-internal signals (`pwm_out_d/q`). The oracle is independent of the *checker*,
  not of the *design*. Consequence: a spec/RTL agreement is weak evidence; a spec/checker
  disagreement is still meaningful.
* **M2 — Master docs applied to the earlgrey checker.** The docs differ in one semantic line
  (`0<d<T` → `0≤d≤T`). Any earlgrey verdict involving 0%/100% duty must be evaluated against the
  earlgrey text too.
* **M3 — Plan stated intentions as facts.** "Each link is checked, not assumed" described work
  not yet done. Reworded.
* **M4 — Single channel, static configuration.** The earlgrey filters and the master ignore
  windows are driven by mid-run register writes and blink transitions; v1 excludes the former.
* **M5 — Warnings suppressed** (`-Wno-fatal -Wno-WIDTH`) when building the RTL harness. Re-linted
  with `-Wall`: only an unused-bits warning in my wrapper. Acceptable.
* **M6 — Licence.** Apache-2.0 sources were copied into the repo without the LICENSE file. Fixed.
* **M7 — Brief quality.** Three agents were launched against an interface containing E2 and U5.
  Their outputs must each be reviewed by a separate checker before use.

## What survives
* Both checker versions and both RTL versions are pinned and the real RTL simulates
  (period/duty sanity-checked by hand on two configurations each).
* The master scoreboard no longer has the earlgrey period filter or the active/inactive filter,
  and compares a measured phase: the prior-art PWM ground truth applies to the earlgrey commit only.
* The master monitor's time reference is the DUT-internal `clr_phase_cntr` — still a hypothesis.

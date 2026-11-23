# Results E01 — Real RTL judged by the documentation-only oracle

Date: 2026-11-23. Fidelity link 2 of docs/RESEARCH_PLAN.md.

## 1. Objective

Establish whether the specification oracle (`spec/`, derived from the PWM documentation alone)
accepts the behaviour of the real OpenTitan PWM RTL (master, lowRISC/opentitan@d19cc6e4), and
classify every disagreement as an RTL defect, an oracle over-constraint, or a documentation
ambiguity. An oracle that rejects correct RTL would produce false "escapes" in the conformance
search; this experiment calibrates it.

## 2. Method

1. `experiments/e01_rtl_vs_oracle.py` draws random single-channel configurations (plain, blink and
   heartbeat modes; `DC_RESN` in {0,1,2,3,4,15}; `CLK_DIV` in 0..3; edge-biased duty, phase and
   blink values), simulates `pwm_core` under Verilator and asks `spec/pwm_spec_model.py` which
   requirements the trace violates.
2. Two register-write orders are used (`harness/INTERFACE.md`):
   * **v2** — `PWM_EN` takes effect at a random cycle after the counter starts. This is the order
     of every regression sequence.
   * **v1** — `PWM_EN` takes effect before the counter starts. No regression sequence does this.
3. `experiments/e01b_triage_enable.py` re-judges each disagreeing run from two pulse periods
   after `PWM_EN`, under each combination of four documented ambiguity settings, and reports the
   smallest combination under which the RTL trace is accepted.

Commands:

```
python3 experiments/e01_rtl_vs_oracle.py --variant master --order v2 --n 400 --seed 1 --out results/e01_master_v2.json
python3 experiments/e01_rtl_vs_oracle.py --variant master --order v1 --n 400 --seed 1 --param CHECK_IDLE=0 --out results/e01_master_v1.json
python3 experiments/e01b_triage_enable.py --order v2
python3 experiments/e01b_triage_enable.py --order v1
```

## 3. Results

### 3.1 Agreement under the oracle's default settings

| Order | Runs | Agree | Disagree | Plain mode | Blink mode | Heartbeat mode |
|---|---|---|---|---|---|---|
| v2 (regression order) | 400 | 339 | 61 | 197 of 197 agree | 63 of 101 agree | 79 of 102 agree |
| v1, `CHECK_IDLE=0` | 400 | 319 | 81 | 186 of 205 agree | 67 of 95 agree | 66 of 100 agree |
| v1, default (`CHECK_IDLE=1`) | 400 | 223 | 177 | — | — | — |

### 3.2 Attribution of the disagreements

| Attribution (smallest sufficient set) | Ambiguity | v2 | v1 |
|---|---|---|---|
| Partial pulse cycle at enable counts as the first cycle of the blink/heartbeat sequence | A-08, A-21 | 40 | 0 |
| The above, plus the tail of a wrapping pulse follows the duty of the cycle in which it started | A-08, A-21, A-07 | 17 | 0 |
| Tail of a wrapping pulse follows the duty of the cycle in which it started | A-07 | 1 | 47 |
| Heartbeat with A = B holds A | A-09 | 3 | 2 |
| Start-up only: agreement from two pulse periods after enable under default settings | A-22 | 0 | 32 |
| **Unexplained** | — | **0** | **0** |

### 3.3 Findings

1. **No RTL defect is indicated.** All 142 disagreements are accounted for by five documented
   ambiguities. In plain PWM mode under the regression write order the RTL and the oracle agree
   on every run.
2. **A-07 (wrapping pulse across a duty change).** The RTL keeps a pulse contiguous: a pulse that
   starts in one pulse cycle and ends in the next retains the duty with which it started. The
   oracle's default applies the new duty at the counter wrap, which splits the pulse. The
   documentation sentence "the pulse will start in one pulse cycle and end in the next" supports
   the RTL's reading. The oracle default requires revision.
3. **A-08/A-21 (blink sequence start at a mid-cycle enable).** The RTL counts the partial pulse
   cycle in which `PWM_EN` arrives as the first of the X+1 cycles. The documentation states only
   that the following pulse "may be unpredictable". Both readings are admissible; the oracle must
   accept both.
4. **A-09 (heartbeat with A = B).** The RTL holds the duty at A. The literal reading of the
   documentation gives A, A+step, A. The checker-port author reports that the master scoreboard
   follows the literal reading and rejects the RTL; this is an *incompleteness candidate* for the
   conformance search and is not yet replayed through the real UVM classes.
5. **A-22 (channel enabled while the counter is stopped; v1 only).** The RTL drives the pin active
   before `CNTR_EN` when phase delay and duty permit, lengthening the first pulse. The
   documentation does not define the output in this state. With the default `CHECK_IDLE=1` the
   oracle reports this as a violation of REQ-14 in 164 of 400 runs; the correct classification is
   *specification-silent*, not *specification-violating*.

## 4. Corrections to earlier claims

1. The first E01 run reported 138 disagreements of 300 under order v2. 90 of those were caused by
   the RTL harness writing `INVERT` late while the oracle treats it as static. The harness now
   writes `DUTY_CYCLE`, `BLINK_PARAM`, `PWM_PARAM` and `INVERT` at cycles 1 to 4 and only `PWM_EN`
   at a free cycle, matching `pwm_rand_output_vseq`. The flag `--chan-wr-at` is replaced by
   `--en-wr-at`.

## 5. Consequences for the conformance search

1. A trace is reported as a specification violation only if it violates the oracle under **every
   admissible reading** of A-07, A-08/A-21 and A-09. The harness therefore instantiates the
   oracle once per reading and conjoins the violation outputs.
2. Violations that exist only under `CHECK_IDLE=1` are reported in a separate class,
   *specification-silent behaviour*.
3. The oracle requires one addition: a parameter selecting whether the partial pulse cycle at
   enable counts toward the blink sequence (finding 3). The existing parameters cover the rest.

## 6. Open items

1. The same experiment on the earlgrey RTL against the earlgrey documentation.
2. `DC_RESN=15` is exercised only within the first pulse cycle because of trace length.
3. The independent audit of the oracle (`spec/AUDIT_01.md`) is in progress.

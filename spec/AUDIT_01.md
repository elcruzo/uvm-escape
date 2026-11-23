# AUDIT_01: independent examination of the PWM specification oracle

## 1. Scope and method

1.1 Deliverable examined: `spec/requirements.md` (REQ-01..REQ-25), `spec/ambiguities.md`
(A-01..A-23), `spec/pwm_spec_oracle.sv`, `spec/pwm_spec_model.py`, `spec/test_oracle_equiv.py`.
None of these files was modified.

1.2 Sources read by the examiner: the files above, `harness/INTERFACE.md`, `tools/trace.py`,
`artifacts/opentitan_pwm/master/{README.md, doc/*.md, data/pwm.hjson}`, and
`artifacts/opentitan_pwm/earlgrey_1.0.0/doc/theory_of_operation.md` (diff only). No file under
`rtl/`, `dv/`, `pwm_monitor/`, `checker_models/`, `rtl_harness/`, `third_party/` or `docs/` was
opened. No RTL simulation was run; Icarus was run only on the oracle itself, through
`test_oracle_equiv.py`.

1.3 Contamination note. `ambiguities.md` A-23 states an RTL-derived fact (the pin is driven active
before CNTR_EN under config-before-enable). The examiner read that sentence as part of the
deliverable. The classification of A-22/REQ-14 below rests on documentation text only and was
argued without using it, but the examiner was not blind to it.

1.4 Method: the documentation was read first and a list of behavioural statements formed; each REQ
quote was then compared with the cited text; each default was tested against the question "does
any sentence or figure state this?"; six hand-computed waveforms and twelve probe traces were run
through `pwm_spec_model.py`; five requirements were traced through the SV.

1.5 Abbreviations: ToO = theory_of_operation.md, PG = programmers_guide.md, RM = README.md,
HJ = pwm.hjson. Classes: **F** forced by the docs; **R** reasonable reading; **I** interpretation
not forced by the docs; **U** unsupported.

## 2. Requirement-by-requirement table

Quotes: all quoted text is present in the cited file and section, with link markup removed. Three
quotes are abbreviated rather than verbatim (REQ-01 formula transliterated from LaTeX; REQ-15
drops the `PWM_PARAM_0.` prefixes; REQ-24 "every (X+1) PWM cycles" is HJ HTBT_EN "once every
(BLINK_PARAM.X+1) PWM cycles", cited as "HJ X/Y"). None alters meaning.

| REQ | Class | Note |
|-----|-------|------|
| 01 | F | Beat = CLK_DIV+1 clocks (HJ, ToO, figure 1). |
| 02 | F | Not checked directly (bit 1 of `req_viol` is never set); stated in A-18. |
| 03 | F | |
| 04 | R | "exactly one clock cycle" and both figures give E+1. The same passage calls the delay "typical"; A-03 discusses "minimum" but not "typical". Reference event is `sync(CFG.CNTR_EN)` by figure label; identifying it with the harness `cntr_en` rests on INTERFACE.md. Parameterised (sum only). |
| 05 | F / R | Output register and one-cycle delay: F. "LAT = 2 exactly": R (text says "minimum two"). Placing INVERT after the register is added content, unobservable with static INVERT. |
| 06 | F | For w > 0. |
| 07 | F / R | F at full resolution; R at reduced resolution (`FALL_MODE`). |
| 08 | R | Window semantics is derived (edge text + wrap sentence + figure 2 channel 1); no quoted sentence states it. Derivation is sound. |
| 09 | F / R | Duty truncation: F. Phase truncation: R ("same comparison ... most significant bits"). |
| 10 | R | DC formula gives 0 for MSB(duty)=0; the edge sentence is self-coincident there and gives no precedence. No parameter. "At least one low beat" is F. |
| 11 | F | Text and figure 2 channel 1, including pulse cycle 0. |
| 12a | F / R | F for INVERT=0 ("output is low if a PWM channel is disabled"); R for INVERT=1. |
| 12b | I | "take effect immediately" does not give `EN_LAT = 1`; the end of the excused window (next rise beat) is not in the docs. `EN_LAT`, `EN_CHANGE_DC` are parameters; the window extent is not. See 4.5. |
| 12c | F | |
| 12d | I | The docs state one reset condition for the blink counter (BLINK_EN cleared). Restart on PWM_EN re-enable, "first pulse cycle that begins with en_p = 1", and "any clock with en_p = 0" are inferred from the synchronisation procedure, which also clears BLINK_EN. **Enforced with no parameter** (v2 traces only; vacuous in v1). See 4.6. |
| 13 | F | |
| 14 | F (quote) / I (math) | The quotes concern the phase counter. The restatement "pin = INVERT for k < 0, whatever EN is" is not stated; the author concedes this. Title ("Counter idle") does not describe what is enforced (pin idle). Parameterised, **default ON**. See 4.1. |
| 15 | F / R | Constant A: F. HTBT_EN ignored when BLINK_EN=0: R. |
| 16 | F / I | Pattern A×(X+1), B×(Y+1): F. Alignment "pulse cycle 0 is the first of the X+1" when BLINK_EN precedes CNTR_EN: I (see 4.4). |
| 17 | F | Same alignment caveat as REQ-16. |
| 18 | F / R | Step and rate: F. "Units" = 2^-16: R. |
| 19 | F / U | F for B > A. The `max(1, ...)` clause extends the rule to A == B, a case the docs exclude ("This all assumes B > A"; then B < A). That extension is unsupported. See 4.2. |
| 20 | R / I | Return to A and repeat: R. Dwell of X+1 (not 2(X+1)) at A on return: I, **no parameter**. See 4.3. |
| 21 | R | "similar but with all the signs reversed". |
| 22 | F | |
| 23 | F / R | Lattice preserved ("all other points ... unaffected"): F. Clamp values 0 / 0xFFFF: R. |
| 24 | R | Duty changes at phase-counter wrap rather than at the rising edge; `WRAP_MODE` covers the tail. Bit 23 never set; stated. |
| 25 | U | `start_cntr` is not a documented signal. Correctly OFF by default. |

Compliance with "an interpretation must not be enforced by default without a parameter":
violated by REQ-12d (A-21), REQ-20 dwell (A-11), and the unparameterised extent of the REQ-12b
window. REQ-14, REQ-19 (A==B) and REQ-16 alignment have parameters but enforce by default.

## 3. Missing requirements

Documentation statements with behavioural content and no REQ. Items 3.1–3.5 are vacuous under the
static v1 scenario but are not declared as exclusions by REQ number; A-17 covers them only
generically. The oracle reads all configuration ports live, so a mid-run change would be judged
against behaviour the documentation contradicts (3.1–3.3).

3.1 ToO: "changes to CFG.CLK_DIV or CFG.DC_RESN only take effect when CFG.CNTR_EN is disabled"
(figure 1 shows `clk_div_int` latched one cycle after `sync(CNTR_EN)` rises). No REQ.

3.2 ToO: "changes to the BLINK_PARAM_0 register or to ... HTBT_EN_0 only take effect when
BLINK_EN_0 is deasserted". No REQ.

3.3 ToO: "This counter is reset whenever BLINK_EN_0 is cleared ... the pattern starts from the
beginning whenever the blink enable bit is reasserted". Quoted in A-21 only; no REQ; the SV does
not reset `dw_q`/`bph_q`/`v_q` on `blink_en` low.

3.4 ToO: "Changes to DUTY_CYCLE_0.A_0 may also be effective immediately, but only when blinking is
disabled"; PHASE_DELAY changes "take effect immediately"; PG: "These changes will take place
immediately" (covers A, PHASE_DELAY, INVERT, EN). Only the EN part is treated (REQ-12b).

3.5 CNTR_EN deassertion and re-assertion (figure 1, second half: counter returns to 0, restarts
one cycle after re-assertion with the new divider). REQ-14 quotes the reset sentence; no REQ
covers restart, and the pin behaviour at deassertion is enforced without documentation (4.7).

3.6 HJ `pwm` output description ("this output is always enabled ... pwm_en_o"). Not on the harness
port list; no REQ and no exclusion note.

3.7 HJ reset values (CNTR_EN=0, EN=0, DC_RESN=7, CLK_DIV=0x8000, A=B=0x7fff) and REGWEN locking.
No REQ; outside the harness port list; no exclusion note.

3.8 PG ordering: frequency is set (CNTR_EN asserted) as a separate procedure and the channel
procedure ends with "Set PWM_EN.EN_0 to turn the channel on". The documentation gives no procedure
in which a channel is enabled while the counter is stopped. This bears directly on 4.1 and is not
recorded in either document.

3.9 Multi-channel statements (shared counter, synchronous blink) are outside the single-channel
harness; REQ-12c/d touch them; no exclusion note.

## 4. Defaults that convert documentation silence into violations

Class S = the documentation is silent (or explicitly excludes the case) and the oracle, at
default parameters, raises `spec_viol`. These must be OFF by default or reported on an output
separate from `spec_viol` ("spec-silent"). Class H = the default is supported by a reading of the
text, but the text is hedged or a figure admits an alternative; a violation attributable only to
this default must be reported with that qualification.

| # | Item | Class | Finding |
|---|------|-------|---------|
| 4.1 | A-22 / A-10 / REQ-14, `CHECK_IDLE = 1`, `CHECK_IDLE_INV = 1`: pin = INVERT while EN = 1 and the phase counter is not running (t < E+2) | **S** | No sentence covers it. "Output is low if a PWM channel is disabled" concerns EN = 0 only. Two documentation-derived inferences conflict: (i) figure 2 draws `pwm_out_d` low before the first beat, but the figure does not show PWM_EN; (ii) the author's own adopted level comparator (A-04), applied to the documented reset value of the counter (0, drawn in both figures), gives an active output for PD = 0 or a wrapping pulse, and ToO says the output "rises when the phase counter equals PHASE_DELAY". PG never enables a channel before the counter (3.8). Neither reading is forced. Probe P1: pin active before CNTR_EN, EN = 1 → `REQ-14`; P1d (INVERT = 1, active at E+1) → `REQ-13, REQ-14`. Note: `CHECK_IDLE` also gates the EN = 0 pre-start check, which *is* forced; the parameter must be split so that turning the silent part off keeps the forced part. |
| 4.2 | A-09 / REQ-19, `HB_EQ_MODE = 0`: heartbeat with A == B must alternate A, A+s | **S** | ToO: "(This all assumes B > A. If B < A ...)". A == B is excluded from the description. Default must be mode 2. Probe P2: constant A → violation, attributed to `REQ-22` (misattribution). |
| 4.3 | A-11 / REQ-20: A held X+1 pulses on return (no parameter) | **S** | Figure truncated after one A pulse. "returns to A and the whole process repeats" + "starts with X+1 pulses at A" supports X+1 and 2(X+1) equally. Probe P5: 2(X+1) → violation (`REQ-18`). Needs a parameter or don't-care. |
| 4.4 | A-08 / REQ-16/17, `BLINK_START_DELAY = 0` | **H** | Text: sequence "starts with X+1 pulses at A". The docs do not say how the sequence aligns when BLINK_EN is set before CNTR_EN, and the heartbeat figure shows BLINK_EN high throughout pulse cycle 1 with the X+1 dwell drawn in cycles 2–3 (three A cycles after enable). Probe P4: one extra initial A cycle → `REQ-07, REQ-08, REQ-16`. The parameter is single-valued; a set {0, 1} or a separate tag is required. |
| 4.5 | A-20 / REQ-12b: excused window ends at the next rise beat | **S** (v2) | "the shape of the following pulse may be unpredictable". If EN changes while the output is low, the "following pulse" begins at the next rise beat, exactly where the oracle resumes strict checking. Probe P6: deformed following pulse → `REQ-03, REQ-06`. The window must extend through the end of the pulse that follows the change. |
| 4.6 | A-21 / REQ-12d: blink sequence restarts on re-enable (no parameter) | **S** (v2) | Only BLINK_EN clear is a documented reset. Readings (b) free-running and (c) held are admitted by the author and not parameterised. |
| 4.7 | A-17: on CNTR_EN deassertion the idle check resumes in the same cycle | **S** (outside v1) | Probe P3: pin returning to idle one cycle after `cntr_en` falls → `REQ-14`; same cycle → accepted. This contradicts the oracle's own output register (REQ-05). A-17 says the latency "is not specified" yet the code enforces zero. |
| 4.8 | A-03 / REQ-04/05, `LAT_MIN = LAT_MAX = 2` | **H** | Supported: "exactly one clock cycle" + "an additional delay cycle" + both figures, relative to `sync(CNTR_EN)`. Hedges: "typical", "minimum two clock delay". Latency < 2 is a violation on any reading; latency > 2 contradicts "exactly one" but not "minimum two". Acceptable as default; report late-latency findings with the hedge. |
| 4.9 | A-01 / REQ-10: duty 0 gives no pulse (no parameter) | **H** | Supported by the DC formula and "ranges from 0"; alternative (b) contradicts "0 to 99.998%"; alternative (c) contradicts the formula. Acceptable as default. |

Other defaults: A-02, A-05, A-06 (`FALL_MODE 0`), A-07 (`WRAP_MODE 0`), A-14, A-15, A-16, A-19 are
supported readings; A-06 and A-07 are parameterised. A-07's default (level, current duty) is
supported by "compares ... to the current duty cycle" but the S/R reading is supported by "rises
when / falls when"; `WRAP_MODE = 1` would be the neutral default.

## 5. Independence assessment

5.1 Vocabulary. A search of `spec/` for implementation-internal identifiers (strobes, core/channel
module names, blink/heartbeat counter names, testbench terms) found none. Every signal name used
(`phase_ctr`, `pwm_out_d/q`, `cycle_end`, `beat_end`, `clk_div_int`, `duty_cycle`) appears in the
ToO figures; `clr_phase_cntr` and `.q` come from `harness/INTERFACE.md`.

5.2 Direction of the disclosed exposure. The one disclosed RTL fact contradicts the retained
default (4.1). The default was therefore not shaped to agree with the RTL. The examiner cannot
verify the chronology claim ("defaults predate that read"); `requirements.md`, `ambiguities.md`
and the SV share one modification time.

5.3 Items that read as written after the exposure: A-22 as a separate entry (numbered after the v2
entries, duplicating A-10), the unnumbered paragraph after REQ-12 ("What the docs say about
'channel enabled but counter not running'"), and the precise statement of the alternative
("compares against the stopped counter at phase 0, so the pin can be active before CNTR_EN").
Each is derivable from the documentation (see 4.1 (ii)), so they are not evidence of imported
content, but they are defensive argument for a pre-existing default rather than neutral
derivation. The correct neutral outcome of that derivation is class S, not an enforced default.

5.4 A-23 embeds an RTL-derived statement and a prediction about RTL behaviour in a file declared
documentation-only. The disclosure is proper; its location is not. It should be moved out of
`spec/` so later readers of the specification are not exposed.

5.5 INTERFACE.md (a permitted source) itself carries RTL-derived content (`start_cntr` semantics,
"no regression sequence does this"). REQ-25 and A-12 handle this correctly (unused, off).

5.6 A-08's hypothetical ("counts from a cycle-end event could spend X+2 pulses at A") is specific,
but derivable from the heartbeat figure. No finding.

5.7 Conclusion: no requirement or default shows content that the documentation and INTERFACE.md
could not have supplied. Independence is impaired procedurally (5.3, 5.4), not substantively.

## 6. Implementation spot-checks and reproduction

6.1 SV against requirements.md (read, not simulated):
REQ-01/03 (`div_q`, `p_q`, `beat_end`, `cyc_end`): conforms.
REQ-09 (`r = phase_delay >> sh`, `width_of`): conforms, both FALL_MODEs.
REQ-12a/13 (`v0 = d_lvl ^ invert`; `!en_p` → `invert`): conforms.
REQ-16 (`dw_q` against `blink_x`/`blink_y`, `bph_q`): conforms.
REQ-19/20/23 (`reached`, `tow_q`, `v_q == a20` turn-around, `v_sat`, 20-bit signed lattice):
conforms; range is sufficient (|v| ≤ 2^17).
Deviations from the written requirements: none found. Deviations from the documentation: 3.3
(no reset on `blink_en` low), 4.7.

6.2 Hand-computed waveforms (derived from the documentation before running the model):

| # | Case | Hand result (pin, t from reset release) | Model |
|---|------|------------------------------------------|-------|
| H1 | Fig. 2 ch0: CLK_DIV=0, RESN=3, PD=0, A=9/16, E=1 | 0,0,0 then (1×9, 0×7) repeating | agrees |
| H2 | Fig. 2 ch1: PD=15/16, A=3/16, E=1 | 0,0,0, 1,1, 0×13, then (1×3, 0×13) | agrees |
| H3 | CLK_DIV=1, RESN=1, A=0x4000, PD=0x8000, E=0 | 0,0 then (0,0,0,0,1,1,0,0) repeating | agrees |
| H4 | Blink X=1, Y=0, RESN=1, A=1/4, B=3/4, E=0 | 0,0 then (1000,1000,1110) repeating | agrees |
| H5 | Heartbeat fig. scaled to RESN=4 (A=3, B=21, step 5, X=1) | widths 3,3,8,8,13,13,18,18,23,23,18,18,13,13,8,8,3,3,8,8 of 32 | agrees (depends on 4.3) |
| H6 | H1 with INVERT=1 | complement of H1 from t=3; t=2 high; t<2 undetermined | agrees |

No disagreement. The 16-bit sequence for A=3, B=21, X=1, Y=4 reproduces the figure.

6.3 Probes: results are cited in section 4 (P1–P6). Additional: latency 3 → `REQ-03..07`;
duty below one LSB with a one-beat pulse → `REQ-10` (plus tags); EN=0 static, pin low → clean.

6.4 Reproduction. `python3 spec/pwm_spec_model.py`: all 20 checks PASS, `SELFTEST OK`, exit 0.
`python3 spec/test_oracle_equiv.py --n 60`: 11 parameter sets × 60 legal traces and 60 bit-flips
OK; latency range [1,3] OK (out-of-range rejected in 54/60, remainder indistinguishable);
trace round-trip OK; `EQUIV OK`. Both reproduce.

6.5 Limit of that evidence: the equivalence test shows that two implementations by one author
agree with each other. It is not evidence that either agrees with the documentation; only the
self-test figures (and 6.2) bear on that.

6.6 Earlgrey comparison. The single semantic difference is ToO line 20: earlgrey "Since
0<d<T, the duty cycle ranges from 0 to 1"; master "Since 0≤d≤T". (Line 53 "these values" / "this
value" is not behavioural.) Under the earlgrey text the first quote of REQ-10 no longer supports
"0 allowed" and mildly opposes it; the DC(x) formula and "ranges from 0 to 99.998%" are identical
in both versions and still give DC(0) = 0 and maximum 1 − 2^-(R+1). No requirement's verdict
differs; REQ-10 remains class R on weaker citation, and its lack of a parameter (4.9) becomes
harder to defend.

## 7. Verdict

**Fit with listed corrections.** The pulse-shape, resolution, polarity, blink and heartbeat
core (REQ-01..13, 15..18, 21..24) is a faithful and correctly implemented reading of the
documentation. The deliverable is not fit to be used as-is for classifying behaviour as
"spec-violating", because at default parameters `spec_viol` conflates documented requirements
with class-S defaults.

Required corrections:

1. 4.1: split `CHECK_IDLE*` into EN = 0 (forced, keep on) and EN = 1 pre-start (silent); turn the
   latter off by default or route it to a separate "spec-silent" output. Retitle REQ-14.
2. 4.2: default `HB_EQ_MODE = 2`; fix the REQ-22 attribution.
3. 4.3: parameterise the A dwell on return, or make the second X+1 window don't-care.
4. 4.5, 4.6: extend the EN-change window through the following pulse; parameterise or
   don't-care the A-21 readings (before any v2 use).
5. 4.7: don't-care for at least one cycle after `cntr_en` falls, or assert the v1 assumption.
6. 4.4: accept {0, 1} extra initial A cycles or tag separately.
7. Section 3: add explicit exclusions (or REQs) for 3.1–3.9; make the oracle go don't-care, not
   live-follow, if a "static" input changes while running.
8. 5.4: move the A-23 disclosure out of `spec/`.
9. Record the "typical" hedge in A-03 and the three abbreviated quotes.

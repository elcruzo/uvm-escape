# AUDIT_01: independent examination of the PATTGEN specification oracle

## 1. Scope and method

1.1 Deliverable examined: `spec_pattgen/requirements.md` (REQ-01..REQ-17), `ambiguities.md`
(A-01..A-19), `silent_defaults.md` (S-01..S-08), `pattgen_spec_oracle.sv`, `pattgen_spec_model.py`,
`test_oracle_equiv.py`, `SELFCHECK.md`, `INDEPENDENCE_LOG.md`, and `tools/pattgen_trace.py`. None of
these files was modified.

1.2 Sources read by the examiner: the files above; `harness/pattgen/INTERFACE.md`;
`artifacts/opentitan_pattgen/master/{README.md, doc/*.md, data/pattgen.hjson}` in full
(`checklist.md` by keyword search); the same files of `earlgrey_1.0.0` as a `diff` against master
plus the head of its `README.md`; `spec/AUDIT_01.md` (headings and first 40 lines, for form only).
No file under any `rtl/`, `dv/`, `pattgen_agent/`, `checker_models/`, `rtl_harness/`, `third_party/`,
`docs/`, `bench/`, `paper/`, `results/` directory, `harness/replay*` or
`harness/pattgen/INTERFACE_CHECKER.md` was opened. No RTL simulation was run; Icarus Verilog was
run only on the oracle itself, through `test_oracle_equiv.py`. Directory listings of the two
artifact directories exposed file names only.

1.3 Method. The documentation of both versions was read before the deliverable and a list of
behavioural statements was formed (1.5). Every `*"..."*` quotation in `requirements.md` (65),
`ambiguities.md` and `silent_defaults.md` was matched mechanically, as a whitespace-normalised
substring with link markup removed, against the six documentation files of each version. Each
restatement and each bound was tested against the question "does a sentence or figure state
this?". Twenty-seven hand-computed traces were run through `pattgen_spec_model.judge_trace` under
both versions. Five requirements were traced through the SV.

1.4 Abbreviations: ToO, PG, RG, IF, RM, HJ as in `requirements.md` 1.1; suffix -M / -E for the
version. Classes: **F** forced by the documentation; **R** reasonable reading; **I**
interpretation not forced; **U** unsupported.

1.5 Examiner's list of what the documentation requires (formed before reading the deliverable).

| # | Statement | Source | Version |
|---|-----------|--------|---------|
| E1 | `pcl` half period is `CLK_RATIO + 1` core cycles; period `2 (CLK_RATIO + 1)` | ToO, PG, RM-M figure | both |
| E2 | internal clock is 0 in IDLE; `pcl = internal clock XOR polarity`; `pcl` starts low (polarity 0) or high (polarity 1) | ToO, PG | both |
| E3 | `pda` changes on the falling (polarity 0) or rising (polarity 1) edge of `pcl`; one bit per `pcl` period | HJ, ToO, PG | both |
| E4 | `DATA_CH0_0` first, then `DATA_CH0_1`; LSB first inside a register | PG (register order, both); RM-M (LSB first, master only) | see left |
| E5 | `LEN + 1` bits; `REPS + 1` transmissions | HJ, PG | both |
| E6 | no gap between repetitions | RM-M sentence; ToO counter description | sentence in master only |
| E7 | on completion: `pda` and `pcl` at the configured inactive levels | ToO-M, HJ, PG | master |
| E8 | on completion: "the `pda` data lines reset to zero"; `pcl` not mentioned; HJ, RG, PG of the same version state the inactive levels | ToO-E against HJ/RG/PG | earlgrey |
| E9 | while disabled: `pcl`, `pda` at the inactive levels (HJ, PG); the ToO derivation and the PG polarity figure give `pcl = polarity` | HJ, PG, ToO | both |
| E10 | inactive outputs are constant | RM-M | master only |
| E11 | enabling starts the pattern from the beginning; no latency is stated; the two PG figures show 0 and 1 column | ToO, PG | both |
| E12 | disabling halts and equals a reset; no latency is stated | ToO | both |
| E13 | an interrupt is raised on completion; no latency is stated; the state bit is `rw1c` and is cleared by writing 1 | ToO, RG, IF, HJ, RM-M | both |
| E14 | configuration is taken only while disabled; only `ENABLE` acts on an enabled channel | ToO, RM-M | both (second clause master) |
| E15 | restart by reset or disable and re-enable | ToO | both |
| E16 | outputs are driven from flops and do not glitch | RM-M | master only |
| E17 | a write of `INACTIVE_LEVEL_*` changes the pins of a disabled channel | PG | both |

The deliverable covers E1..E17 by a REQ or an exclusion, except as listed in section 3.

## 2. Requirement-by-requirement table

2.1 Quotations. All 65 quotations in `requirements.md` are verbatim (link markup removed) and are
present in the cited file of the cited version. Two quotations in `ambiguities.md` are not
verbatim: A-03 2.3.2 writes *"`pcl` is directly driven by ..."* for "The FSM clock output, `pcl`,
is directly driven by ..." (a comma dropped), and A-15 abbreviates the HJ sentence with an
ellipsis. Neither alters meaning.

2.2 Table. "Spec layer" states whether an interpretation reaches `spec_viol` unparameterised.

| REQ | Class (examiner) | Restatement against quotation | Spec layer |
|-----|------------------|-------------------------------|------------|
| 01 | F | Follows. RM-M "period of `2*N` cycles" is correctly resolved in A-16 #1 by the same paragraph and its figure. | correct |
| 02 | F | Follows from ToO (internal clock reset to 0, counter runs in ACTIVE) and PG "start low". | correct |
| 03 | F (edge, one bit per period); **I** (same-cycle alignment) | "`pda` is constant within a slot; a slot boundary coincides with a falling edge of `pcl_int`" adds cycle-exact alignment. ToO: the bit counter "increments on every falling edge"; a counter that advances in the cycle after the edge is not contradicted by any sentence, and the figures do not resolve one cycle when a column is a half period. A-07 calls this class R; the summary table of `ambiguities.md` calls it "Forced". | **unparameterised interpretation** (4.6) |
| 04 | F (master); R (earlgrey) | Follows. In earlgrey the LSB-first order rests on the figure labels `DATA[0]`, `DATA[1]`; no other reading has support. | acceptable |
| 05 | F | Follows. | correct |
| 06 | F (count); F (no gap, master); R (no gap, earlgrey) | `T = 2 N B P` follows from REQ-01, REQ-03, REQ-05. In earlgrey the no-gap property has no sentence; it follows from ToO-E (nested counters, `pda` from the multiplexer while ACTIVE). | acceptable |
| 07 | levels: F (master), envelope (earlgrey); completion instant `k = T`: **I** | The level tables follow. "END begins at `k = T`" adds a cycle count; ToO states the transition "when this reset occurs" without a cycle; the PG figure cannot resolve one cycle (4.5). | **unparameterised interpretation** (4.5) |
| 08 | F as sets | Follows; the master envelope for `pcl` is required by the ToO derivation and the PG polarity figure. The `SETTLE` bound is I (4.4). | sets correct; bound see 4.4 |
| 09 | F (master); R (earlgrey) | Follows for IDLE, END and after disable. The oracle also applies it to the interval `E <= t < S` (4.7), which the restatement of REQ-10 adds. | see 4.7 |
| 10 | F (pattern starts after enable); **I** (bounds 0..3); **I** (pins during the latency) | The bound is a parameter but its default is in the specification layer (4.1). | parameterised; default not supported |
| 11 | F | Follows. | correct |
| 12 | F (return to disabled levels); **I** (bound) | Parameterised; default in the specification layer (4.2). | parameterised; default not supported |
| 13 | R (no done before completion); **I** (last sentence: no done after a disable before completion) | The last sentence has no quotation. "raise if pattern generation ... is complete" does not state "only if"; a halted pattern is not addressed by any sentence (4.8). `DONE_EARLY = 1` widens only. | abort clause unparameterised |
| 14 | F (event occurs); **U** as a number (deadline) | No sentence gives a deadline. `DONE_MAX = 8` is in the specification layer by default (4.3). | parameterised; default not supported |
| 15 | F | Excluded (X-01); exclusion justified by INTERFACE.md 1.1. | n/a |
| 16 | F | Excluded (X-02); justified by INTERFACE.md 1.2. | n/a |
| 17 | F (master) | Not observable in a cycle-sampled trace. | n/a |

2.3 No requirement is unsupported as a whole. The unsupported content is confined to numeric
bounds (REQ-10, REQ-12, REQ-14, A-09) and to three cycle-exact statements that are enforced
without a parameter (REQ-03 alignment, REQ-07 instant, REQ-10 pins during the latency).

2.4 `requirements.md` 1.3 defines class R as "enforced in the specification layer". This
definition is weaker than the governing principle: a reading that is reasonable but has an
uncontradicted alternative is not a contradiction under every admissible reading.
`ambiguities.md` 1.1 itself states "A reading is admissible unless a sentence or figure of the
same version contradicts it"; by that criterion the alternatives of 4.5, 4.6 and 4.7 are
admissible.

## 3. Missing requirements

| # | Documentation statement | Status in the deliverable | Required action |
|---|-------------------------|---------------------------|-----------------|
| 3.1 | RG `INTR_STATE.done_ch0` is `rw1c`; ToO: "To clear the interrupts, a value of `1` must be written"; IF: type Event. The state bit therefore stays set until written. | No REQ. A-12 classes persistence "Undefined"; a fall of `intr_done` is S-07 only (probe W6h: no `req_viol`). | State as a REQ with an explicit exclusion (the scenario does not say whether software clears the bit). The present treatment is safe for false violations and can hide a spontaneous de-assertion. |
| 3.2 | ToO: restart only "by resetting or disabling and re-enabling": after completion the channel stays inactive while `enable` stays high. | Enforced through REQ-07/REQ-09 for all `k >= T`; not stated and the sentence is quoted only under the excluded REQ-16. | State in REQ-07. |
| 3.3 | RM-M: "The only field that has an effect when the channel is enabled is the associated `ENABLE_CH*` field". | Not quoted; covered by REQ-15 / X-01. | Quote under REQ-15. |
| 3.4 | PG: "The value of the output changes when these CSR fields are set" (E17). | X-07 only; no REQ number. | Acceptable; record as an excluded requirement. |
| 3.5 | HJ `CTRL.ENABLE_CH0` tag comment: "DUT can operate with zero values programmed to registers". | Not cited. The all-zero configuration is handled (`T = 2`). | Cite; no change of behaviour. |
| 3.6 | REQ-13, last sentence (no done after a halted pattern). | Requirement without quotation. | Move to the silent layer or parameterise (4.8). |
| 3.7 | ToO "Interrupts": the clear sentence differs between versions. | Not in `requirements.md` section 8. | Add (no effect, X-04). |

No other statement with behavioural content lacks a REQ or an exclusion.

## 4. Silence converted into violations, and bounds

Each entry states the oracle's behaviour, the documentation support, a probe (hand trace run
through `judge_trace`, same result under both versions unless stated), and the safe setting.

4.1 **Start latency, `LAT_MIN..LAT_MAX = 0..3` (REQ-10, A-01).** No sentence gives a latency. The
figures support 0 columns (polarity figure) and 1 column (inactive-level figure). A-01 reads the
column of the polarity figure as one half period and the column of the inactive-level figure as
one clock cycle; in the inactive-level figure `pcl` toggles every column, so a column is one half
period there too, and the figure equally supports a latency of `PREDIV + 1` cycles. Probes: W6a
(latency 4, `prediv = 1`) gives `REQ-04, REQ-10, REQ-11`; W6a2 (latency 6 = one half period at
`prediv = 5`) gives the same. Legal behaviour can be reported as a violation. Direction of the
opposite error: with the idle levels equal to the start levels, a first half period lengthened by
up to `LAT_MAX` cycles is accepted (W6k); this is inherent in an unobservable start and grows with
`LAT_MAX`. The documentation supports no upper bound. Safe setting: `LAT_MAX` at least
`max(3, PREDIV + 1)` for a specification verdict, or any larger value the state budget allows; a
finding that carries bit REQ-10 is not a specification violation until it survives a widened
`LAT_MAX`. Note that a latency above `LAT_MAX` is reported with bits REQ-04 and REQ-11 as well,
which name forced requirements; the attribution overstates the finding.

4.2 **Disable window, `DIS_MAX = 3` (REQ-12, A-08).** No sentence or figure gives a disable
latency. Probes W6d, W6d2 (pattern continues 4 and 5 cycles after `enable` falls) give `REQ-12`.
Inside the window all pin behaviour is accepted, which can hide an illegal value for up to three
cycles; this is unavoidable without a documented latency. Safe setting: the bound has no
documentary support; a finding on REQ-12 alone is not a specification violation unless it
survives a widened `DIS_MAX`. The fixed value belongs on the silent layer (S-05 already holds the
default of one cycle).

4.3 **Done deadline, `DONE_MAX = 8` (REQ-14, A-10).** No sentence gives a deadline; INTERFACE.md
1.4 permits checking `intr_done` "only where the documentation defines it". Probe W6b (done 12
cycles after the first END cycle) gives `REQ-14`; with `DONE_MAX = 0` the same trace is accepted
with S-06. The default converts silence into a specification violation. Safe setting:
`DONE_MAX = 0` in the specification layer; the deadline belongs on the silent layer. On a finite
trace the forced part of REQ-14 (the event occurs) is then checkable only as "not raised by the
end of the trace", which should be reported separately from `spec_viol`.

4.4 **Settle window, `SETTLE = 2` (REQ-08, A-09).** INTERFACE.md does not fix the distance between
the configuration write and line 0, and no document gives the latency from a configuration field
to the pins. Probe W6e (pins reach the inactive levels at line 3 instead of line 2) gives `REQ-08`
at line 2 in master and `REQ-09` at line 3 in earlgrey. Safe setting: no value is supported; a
finding on REQ-08 or REQ-09 at a line below about `SETTLE + 2`, before `enable`, is not a
specification violation unless it survives a widened `SETTLE`. Widening hides nothing that the
documentation defines.

4.5 **Completion instant `k = T` (REQ-07, A-06). Not parameterised.** ToO: the FSM transitions to
END "when this reset occurs"; no cycle is given, and the argument of A-01 2.1.3 (a state register
adds a cycle) is applied by the author to the start and to the disable but not to the END
transition. The PG figure does not resolve one cycle when a column is a half period, and in that
figure the inactive levels equal the last active levels. Probe W6c (one further cycle with
`pcl = polarity`, `pda = data[0]` before the inactive levels) gives `REQ-07`. This is an
interpretation in the specification layer without a parameter. Safe setting: a window parameter
(for example `END_MAX`, cycles `T .. T + END_MAX - 1` don't-care or restricted to the continued
pattern) with the exact instant on the silent layer.

4.6 **Same-cycle alignment of `pda` with the `pcl` edge (REQ-03, A-07). Not parameterised.**
Probe W6f (`pda` one cycle after the falling edge, `prediv = 1`) gives `REQ-03, REQ-04`. The text
states the edge, not the cycle. The examiner rates the same-cycle reading as the most natural one
and the risk as low, but it is class I by the author's own admissibility criterion and should be a
parameter or a second hypothesis.

4.7 **Pins between `enable` and the first active cycle (REQ-09/REQ-10).** The oracle requires the
pre-enable level to persist unchanged through `E <= t < S`. The only support is one column of the
inactive-level figure. Probe W6j (the latency cycle shows `pcl = polarity` instead of
`inact_pcl`, then a correct pattern) gives `REQ-04, REQ-09, REQ-10, REQ-11`. Safe setting: during
the latency interval admit the full REQ-08 set without the constancy constraint; keep constancy on
the silent layer.

4.8 **Done after a halted pattern (REQ-13, A-14).** Probe W6i (pattern disabled in mid-flight,
`intr_done` rises later) gives `REQ-13`. No sentence addresses a halted pattern. Reasonable, not
forced. Safe setting: silent layer, or a parameter.

4.9 **`DONE_EARLY = 1`.** Widening only; admits `intr_done` in the last active cycle (probe W6g
accepted, W6g2 two cycles early gives `REQ-13`). The documentation ties the event to the END
transition and supports neither 0 nor 1. The setting 1 is the safe one. The SV parameter is a
single bit while `requirements.md` writes `T - DONE_EARLY` as if it were an integer.

4.10 **`PREDIV_W = 8` (X-06).** For `prediv >= 256` both layers are silent (probe W6l: arbitrary
pins, no verdict). This hides everything for such configurations; INTERFACE.md states that the
harness constrains `prediv` to small values. The harness bound must be at most `2^PREDIV_W - 1`.

4.11 **Envelopes.** The envelopes for the disabled `pcl` level (both versions) and for the
earlgrey END and idle levels are the correct response to contradictory documents and convert no
silence into a violation. They admit, in earlgrey, `pda = 0` with `inact_pda = 1`; this is
required by ToO-E.

4.12 Summary of bounds.

| Bound | Default | Documentation support | Risk: legal reported | Risk: illegal hidden | Safe setting |
|-------|---------|-----------------------|----------------------|----------------------|--------------|
| `LAT_MIN..LAT_MAX` | 0..3 | 0 and 1 column in figures; no number of cycles | yes (W6a, W6a2) | lengthened first half period | `LAT_MAX >= max(3, PREDIV+1)`; REQ-10 findings re-run widened |
| `DIS_MAX` | 3 | none | yes (W6d) | any pins for 3 cycles | bound on the silent layer; REQ-12 findings re-run widened |
| `SETTLE` | 2 | none | yes (W6e) | none of substance | widen on any early REQ-08/09 finding |
| `DONE_EARLY` | 1 | none for either value | no | done one cycle early | 1 |
| `DONE_MAX` | 8 | none | yes (W6b) | none | 0 in the specification layer |
| completion instant | exact, no parameter | none at cycle level | yes (W6c) | n/a | add a window parameter |
| `pda`/`pcl` alignment | exact, no parameter | edge only | yes (W6f), low likelihood | n/a | add a parameter or hypothesis |

`SELFCHECK.md` 5.3 already directs that findings resting on REQ-10, REQ-12 or REQ-14 be re-run
with a widened bound. That instruction is correct and insufficient: it omits `SETTLE` findings and
the three unparameterised items 4.5 to 4.7, and it leaves the default verdict output in conflict
with the governing principle.

## 5. Version differences

5.1 The examiner's `diff` of the six documentation files of the two versions gives: ToO (input
list, signal names, "overflows" wording, the END sentence, the interrupt-clear sentence), PG
(wording only), RG (`ALERT_TEST.regwen`), RM (earlgrey has the feature list only); IF, HJ and
`checklist.md` are identical.

5.2 The author's claim is confirmed with one qualification. In the oracle, `DOC_VERSION` enters
only the three level sets (SV lines 202 to 205): the END `pcl` level, and the `pda` level in END,
in IDLE and after disable. All three derive from the completion sentence (D-1) and from the
absence of the inactive-level inputs in the ToO-E input list (D-2). Qualification: the extension of
"reset to zero" from END to the disabled state (A-04) is an inference from D-1, not a statement;
it widens only.

5.3 Differences not listed in `requirements.md` section 8: the ToO "Interrupts" clear sentence
(master "a value of `1` must be written"; earlgrey "bit `1` must be written the corresponding
bits"). No effect on the oracle (X-04).

5.4 Differences listed and without effect on the oracle although they change the documentary
basis (D-4): the earlgrey README lacks "LSB-first", "no gaps between repeats", "constant" and the
flop statement. The oracle enforces REQ-04, REQ-06 and REQ-09 identically in both versions. The
examiner accepts this for REQ-04 and REQ-06 (2.2). For REQ-09 in earlgrey the constancy of the
inactive pins rests on inference only; it is class R and unparameterised.

5.5 Observation. The earlgrey HJ is byte-identical to the master HJ (including `version: "1.1.0"`)
and the earlgrey RG and PG document the `INACTIVE_LEVEL_*` fields, while ToO-E has no such input.
The documentation alone cannot determine which document is stale; the envelope treatment is the
correct response. INTERFACE.md allows the harness to tie `inact_*` to 0 "if absent in a version";
with that tie the earlgrey envelopes reduce to `pda = 0` and `pcl in {0, polarity}`.

## 6. Independence assessment

6.1 Identifiers. Every design-internal name used in the deliverable (`pcl_int`, `clk_cnt`,
`bit_cnt`, `rep_cnt`, `clk_div`, `clk_int`, `bit_ctr`, `repeat_ctr`, `pattgen_fsm`,
`pattgen_chan`, `IDLE`, `ACTIVE`, `END`) occurs in ToO or RM-M. The SV uses its own names
(`clk_q`, `pint_q`, `bit_q`, `rep_q`, `fin_q`). No register strobe, synchroniser, or signal absent
from the documentation appears.

6.2 Values that the documentation does not give, and their stated derivation.

| Item | Stated derivation | Assessment |
|------|-------------------|------------|
| `LAT_DEF = 1`, hypotheses 0..3 | two PG figures; RM-M "driven straight from flops" | derivable; the choice of 2 as "state register and output register" is a structural guess, not a documented fact |
| `DONE_EARLY = 1` ("a design whose pins are registered one stage after its state shows the state bit one cycle before the pins reach END") | RM-M flop sentence | the most specific structural conjecture in the deliverable; derivable from RM-M, widening only; not evidence of contamination, not excludable from the documents alone |
| `DIS_DEF = 1`, `DIS_MAX = 3` | same structural argument | derivable |
| `SETTLE = 2` | RM-M "updated on the posedge of every clock cycle that the channel is not enabled"; PG figure | derivable |
| `DONE_MAX = 8` | none | arbitrary; no sign of fitting |

6.3 No requirement or default describes a behaviour that the documentation does not mention. The
envelopes follow the documentary contradictions exactly and are not narrowed toward either
reading, which is what an author without knowledge of the implementation would produce.

6.4 Defects of the log. (a) `INDEPENDENCE_LOG.md` 1.3 lists `tools/trace.py`; the deliverable uses
and ships `tools/pattgen_trace.py`, which the log does not list. (b) 1.4 records reading parts of
the PWM deliverable (`spec/requirements.md`, `spec/ambiguities.md`, `spec/silent_defaults.md`,
`spec/pwm_spec_oracle.sv`, `spec/test_oracle_equiv.py`, `spec/pwm_spec_model.py`); whether the
author's reading rule permitted these is for the commissioning party to confirm. They concern a
different IP and the examiner found no PATTGEN content traceable to them.

6.5 Conclusion: from the documents alone, no requirement or default appears shaped by knowledge
outside the documentation. The structural conjectures of 6.2 cannot be proven independent; all of
them widen the admissible set.

## 7. Implementation spot-checks and reproduction

7.1 SV spot-checks (`pattgen_spec_oracle.sv`).

| REQ | SV location | Result |
|-----|-------------|--------|
| 01 | lines 140, 160 to 173: `half_end = (clk_q == prediv)`, toggle of `pint_q` | agrees |
| 02 | lines 149, 155: `pint_q ^ polarity`, `pint_q` reset to 0 | agrees |
| 03/05/06 | lines 163 to 170: bit counter advances when `pint_q` falls, wraps at `len`, `fin_q` at `reps` | agrees |
| 07/08 | lines 200 to 205: `ip*`, `id*`, `ep*`; master END `pcl` = `inact_pcl` only, earlgrey adds `polarity`; `pda` adds 0 in earlgrey | agrees with the tables of REQ-07 and REQ-08 |
| 12 | lines 306 to 324: after the window, REQ-08 set and constancy; cause REQ-09 or REQ-12 | agrees |
| 13/14 | lines 147, 328 to 335 | agrees; `DONE_EARLY` is one bit (4.9) |

7.2 Hand-computed traces. Line numbers are trace lines; "accepted" means no `req_viol`.

| Id | Trace | Hand result | Model, master | Model, earlgrey | Agreement |
|----|-------|-------------|---------------|-----------------|-----------|
| W1 | PG polarity figure, channel 0: `prediv=1, len=2, data=0b101`, latency 0 | legal; S-01 | accepted; S-01, S-06 | same | yes (S-06 follows from S-01) |
| W2 | PG polarity figure, channel 1: `polarity=1`, idle `pcl=1`, `inact_pcl=0` | legal; S-01, S-02 | accepted; S-01, S-02, S-06, S-08 | same | yes |
| W2b | W2 with END `pcl` = `polarity` | master REQ-07 at line 15; earlgrey legal | REQ-07 at 15 | accepted | yes |
| W3 | `prediv=1, len=1, reps=1, data=0b01`, latency 1: `pda` = 1111 0000 1111 0000 | legal, no silent id | accepted, none | same | yes |
| W3g | W3 with one bit slot of inactive level between the repetitions | master: violation (RM-M "no gaps"); earlgrey: no sentence, ToO-E counters give no gap | REQ-05, REQ-06 at 12 | REQ-05, REQ-06 at 12 | yes; in earlgrey the verdict rests on ToO-E, not on a no-gap sentence (2.2, REQ-06) |
| W3h | W3 with one repetition only | violation | REQ-05, REQ-06 (and REQ-13 from the early done of the trace) at 12 | same | yes |
| W4a | `polarity=1, inact_pcl=0, inact_pda=1`, register levels before enable and after completion | legal, no silent id | accepted, none | same | yes |
| W4b | W4a with idle `pda = 0` | master REQ-08 at line 2; earlgrey legal, S-03 | REQ-08 at 2 | accepted; S-03, S-08 | yes |
| W4c | W4a with END `pda = 0` | master REQ-07 at line 8; earlgrey legal, S-03 | REQ-07 at 8 | accepted; S-03 | yes |
| W4d | idle `pcl` alternating between the two admissible levels | violation REQ-09 | REQ-09 at 3 | REQ-09 at 3 | yes |
| W5 | PG inactive-level figure: `prediv=0, len=3, data=0b1010, inact=1/1`, latency 1, disable after completion | legal, no silent id | accepted, none | same | yes |
| W6a..W6l | bound probes | see section 4 | | | n/a |

No disagreement between a hand result determined by the documentation and the model was found.
The idle state before enable and after completion is treated differently per version exactly as
`requirements.md` REQ-07 and REQ-08 state (W2b, W4b, W4c).

7.3 Attribution. W3g and W3h report REQ-05 together with REQ-06 although the length is correct;
W6a reports REQ-04 and REQ-11 for a pure latency excess. `requirements.md` 9.1 declares this
coarseness. A consumer must not read `req_viol` bits as individually established.

7.4 Reproduction.

| Command | Result |
|---------|--------|
| `python3 spec_pattgen/pattgen_spec_model.py` | `69/69 checks passed`, `SELFTEST OK`; reproduces SELFCHECK section 2 |
| `python3 spec_pattgen/test_oracle_equiv.py --n 30 --seed 1` | `EQUIV OK`, exit code 0, about 58 s; every class of every parameter set shown reports `fail 0` (ACCEPT 30/30 accepted, FLIP 30/30 rejected); REQ-01..REQ-14 and S-01..S-08 each observed. Reduced count; the 12178-trace figure of SELFCHECK 3.1 (`--n 150`) was not re-run. |

7.5 Limits. The equivalence test compares two implementations by one author and says nothing
about agreement with the documentation (SELFCHECK 5.1 states this). The self-test D3 reproduces
the polarity figure only under latency 0 with one column equal to one half period, and D4
reproduces the inactive-level figure only with one column equal to one clock cycle (`prediv = 0`);
the two figures are thus read with different column units (4.1).

## 8. Verdict

8.1 **Fit with listed corrections.**

8.2 Grounds. All quotations are verbatim and correctly located. Every forced statement of the
documentation is represented. The contradictions between and within the two versions are handled
by envelopes that favour neither reading. The implementation agrees with the requirements on all
hand traces and the two implementations agree with each other. No sign of knowledge from outside
the documentation was found.

8.3 Corrections required before a `spec_viol` from this oracle is reported as a specification
violation.

| # | Correction | Section |
|---|------------|---------|
| C1 | Remove the done deadline from the specification layer by default (`DONE_MAX = 0`); keep it on the silent layer. | 4.3 |
| C2 | Start latency: default `LAT_MAX >= max(3, PREDIV + 1)` or a documented re-run rule that is part of the verdict procedure; record in A-01 that the inactive-level figure supports a latency of one half period. | 4.1 |
| C3 | Parameterise the completion instant (END window) or move the exact instant to the silent layer. | 4.5 |
| C4 | Parameterise or hypothesise the `pda` / `pcl` alignment. | 4.6 |
| C5 | Relax the pin constraint in `E <= t < S` to the REQ-08 set without constancy. | 4.7 |
| C6 | Move the fixed disable bound and the done-after-halt clause to the silent layer, or state the re-run rule for REQ-12 and REQ-13 (abort case) in `requirements.md`. | 4.2, 4.8 |
| C7 | Extend the re-run rule of SELFCHECK 5.3 to `SETTLE` (early REQ-08/REQ-09 findings). | 4.4 |
| C8 | Add the missing statements of section 3 (3.1, 3.2, 3.3, 3.5, 3.7) and correct the class of A-06 and A-07 in the summary table of `ambiguities.md` from "Forced" to their actual class. | 3, 2.2 |
| C9 | Correct `INDEPENDENCE_LOG.md` 1.3 (`tools/pattgen_trace.py`). | 6.4 |

8.4 Until C1 to C7 are applied, a `spec_viol` is a specification violation in the sense of the
governing principle only if `req_viol` contains none of REQ-10, REQ-12, REQ-14, is not a REQ-07
at the first END cycle, is not a REQ-03 at a slot boundary, is not a REQ-08/REQ-09 before
`enable` within a few lines of `SETTLE`, is not a REQ-13 after a disable, and survives a re-run
with widened `LAT_MAX`, `DIS_MAX`, `SETTLE` and `DONE_MAX = 0`.

# AUDIT E05: adversarial audit of the escape classes of the OpenTitan PWM scoreboards

Date: 2026-11-23. Subject: `docs/RESULTS_E05.md`, `results/e05/`, `experiments/e05_escapes.py`,
`experiments/e05_mutants.py`, `experiments/e05_eg_baseline.py`, `harness/formal/conf_top2.sv`,
`harness/formal/run_unsound.sh`, `harness/formal/validate_escape_witness.py`,
`rtl_harness/mutants/`. Auditor: independent agent; received the artifacts, not the author's
conclusions beyond the report under audit.

Verdict vocabulary: CONFIRMED, CONFIRMED WITH QUALIFICATION, REFUTED. Evidence labels follow
`AGENTS.md`, Section 3.1. Abbreviations: `eS`, `eM`, `eV`, `eT` and `mS`, `mM`, `mV`, `mT` as in
the report (scoreboard, monitor, base sequence, testbench of `earlgrey_1.0.0` and `master`);
ToO = `doc/theory_of_operation.md` of the version named.

## 1. Scope and method

1. The audit attempted to refute each class of the report on five counts: documentation
   violation under every admissible reading; acceptance by the real classes and whether anything
   was compared; realism of the replay timing and reachability by the regression; distinctness of
   mechanism; plausibility and acceptance rate of the realising mutant.
2. Sources read in the original: `eS` (all), `eM` (all), `eT`, all earlgrey sequences
   (`pwm_base_vseq`, `pwm_smoke_vseq`, `pwm_rand_output_vseq`, `pwm_perf_vseq`), `pwm_env_cfg.sv`
   and `pwm_env.sv` of earlgrey; `mM` (all), `mS:24-51, 96-180, 272-434, 563-573`, `mT:61`, master
   `pwm_base_vseq` and `pwm_smoke_vseq`; ToO of both versions (all; `diff` of the two);
   `dv_base_scoreboard.sv`, `dv_base_env_cfg.sv`, `clk_rst_if.sv`, `csr_utils_pkg.sv` at the master
   commit and `csr_utils_pkg.sv` at 5f6c2406 (`git show`); both `pwm_chan.sv` (`diff`); every
   mutant (`diff` against its base).
3. Executed (scratch under `build/audit_e05/`; no existing file was modified; nothing was
   committed):
   * `extra.py A`: all 31 stored witnesses replayed again with their recorded write times.
   * `camp.py --n 120 --seed 905`: all 27 campaigns of `e05_mutants.py` on fresh random
     configurations (seed string `audit:905:<campaign>`), the three conditions enforced per run
     (baseline RTL oracle-clean and accepted; mutant flagged under every parameter set; real
     classes replayed at lead 3 or 4). The audit driver imports the campaign definitions and
     regions from `e05_mutants.py` and does not write under `results/`. Per-row records:
     `build/audit_e05/camp_<campaign>_a.json`.
   * `extra.py B`: one trace of 20 000 cycles (about 2 500 monitor items) per class.
   * `extra.py C`: 28 hand-constructed pin-level traces (master) for the classes without an RTL
     mutant or with a disputed one.
   * `extra2.py`: boundary sweep of the master blink region; EG-RESETDC with and without the
     `DUTY_CYCLE` write; emulation of an earlgrey bus-to-core clock ratio of 2 and 3.
   * `htbt.py`: earlgrey and master RTL on nine blink and heartbeat configurations (D2, D3).
4. Not done. The full OpenTitan bench was not run (no commercial simulator). Statements about
   the real bench's clocks, sequences, reset and CSR paths are by source reading. No formal stage
   was re-run; the stage table was checked against the stored logs and witnesses only. The
   classification code of `validate_escape_witness.py` and the SystemVerilog of the exclusion
   defines were read in part, not verified line by line. `mS:436-610` was read only at the lines
   cited.
5. "Fresh trace" below means a trace generated in this audit from the mutant or from the class
   description with a new random configuration. Counts are given as accepted / flagged.

## 2. Per-class verdict table

Replay results are from this audit. "n_cmp" is `n_compared` (minimum, median, maximum over the
accepted fresh traces). "Long" is the 20 000-cycle trace: `n_items`, `n_compared`.

### 2.1 Earlgrey (`earlgrey_1.0.0`, 5f6c2406)

| Class | Documentation sentence violated (earlgrey ToO) | Replay on fresh traces | Mechanism lines | Regression-reachable | Verdict | Qualification |
|---|---|---|---|---|---|---|
| EG-UNOBSERVED | "Clearing PWM_EN.EN_0 disables the channel, suppressing all output pulses." (ToO:94) | `eg_en_ignored`: 110 / 112 ACCEPT; n_cmp 0, 18, 34; long: 2492, 2490 | `eM:32-36`; `eV:51-56`; `eS:239,242` | Yes: every sequence writes `PWM_EN` last. | CONFIRMED | Accepted and compared, but the compared items are the legal pulses after the enable; the violating interval is never sampled. Rate 0.982 (report: 0.968). |
| EG-BLINKX0 | Any; the class is a disabled checker, not a specific violation. Tested with a halved duty: "DC(x)=x/2^16" and the MSB formula (ToO:36-46). | `eg_duty_half`: 120 / 120 ACCEPT; n_cmp 0 in all; long: 2498, 0 | `eS:37`, `eS:397-399`, `eS:246`, `eS:265` | **Yes.** `pwm_smoke_vseq.sv:33-39` writes `X = 0`; `pwm_perf_vseq.sv:55-57` writes `X` in {0, 1}. | CONFIRMED | Nothing is ever compared, however long the trace: `subcycle_cnt` stays 1 outside heartbeat (`eS:37`; modified only in `eS:310-389`), so `eS:397-399` sets the counter to 2 before every test at `eS:246`. The report's open item 5 is resolved: the earlgrey smoke test lies in the region. |
| EG-STARTWIN | "the shape of the following pulse may be unpredictable" (ToO:137) excuses one pulse only; the rise and fall sentences (ToO:100) apply to the others. | `eg_first_pulse`: 109 / 109 ACCEPT; n_cmp 12, 16, 30 | `eS:35`, `eS:238-240`, `eS:267` | Yes: any configuration. | CONFIRMED WITH QUALIFICATION | The mutant holds the pin active through three pulse-cycle boundaries; a constant pin produces no item, so the deviation ends before item 0. The mutant therefore shows EG-SILENT and the start window together, not a deviation carried by items 0 and 1. The mutant is contrived (a 16-line state machine); its header says "first pulse-cycle boundary", its code counts three. |
| EG-PERIOD | "f_PWM = f_core clk / (2^(DC_RESN+1) (CLK_DIV+1))" (ToO:60-64) | `eg_period`: 120 / 120 ACCEPT; n_cmp 0 in all; long: 1249, 0 | `eS:248-249` | Yes; see Section 2.3: the bench itself enters the region when the clocks differ. | CONFIRMED | Stated by the prior art (C19). For a persistently wrong period nothing is compared at any length. |
| EG-PHASE | "the channel output rises when the phase counter equals PWM_PARAM_0.PHASE_DELAY_0" (ToO:100) | `eg_phase_ignored`: 112 / 112 ACCEPT; n_cmp 13, 17, 32; long: 2498, 2496 | `eM:59-61`, `eS:436,444`; `eS:149` written, never read | Position shift: yes. Non-zero `PHASE_DELAY`: by reading, **no**: `pwm_rand_output_vseq.sv:45` multiplies by the integer expression `2**(-16)`, which is 0; `pwm_perf_vseq` and `pwm_smoke_vseq` do not assign the field. Not simulated. | CONFIRMED | Accepted and compared: the only earlgrey class in which every item is compared and matches. Stated by the prior art (C17) and by `MEMORY.md` P6. The formal witness `eg_plain_4` carries the tag COMPARED, not PHASE: it is a start-up position error, not a wrong `PHASE_DELAY`. |
| EG-RESETDC | As EG-BLINKX0 (tested with a halved duty). | `eg_duty_half`, write omitted: 87 / 87 ACCEPT; n_cmp 0; long: 2497, 0. With the write issued: REJECT in 3 of 3 runs that produce items. | `eS:41` (no initialiser), `eS:160-171`, `eS:431`, `eS:248`; `csr_utils_pkg.sv:135` at 5f6c2406 | No, except by a directed test: `eV:63-66` draws A and B from [1, 0xFFFF]; both equal to 0x7fff with probability about 2^-32. | CONFIRMED WITH QUALIFICATION | Same filter as EG-DC0 (`eS:248`) with a different cause (the scoreboard's duty mirror stays 0). Not a class of its own (Section 3). The stored witness `eg_plain_5` is accepted with and without the write (n_cmp 1 and 0); the report's statement that the replay rejects with the write issued is false for that witness and true for the mutant traces. |
| EG-DC0 | "DC(x; DC_RESN) = MSB(x; DC_RESN+1) / 2^(DC_RESN+1)" and "rounded down to the next lowest multiple" (ToO:43-46) | `eg_min_pulse`: 120 / 120 ACCEPT; n_cmp 0; long: 2497, 0 | `eS:248` | **Yes.** `pwm_perf_vseq.sv:52-54` sets A = B = bit `i` of {0xFFFF, 1, 0}, that is 0 or 1: every perf run predicts 0%. | CONFIRMED WITH QUALIFICATION | The earlgrey text also says "Since 0<d<T" (ToO:20; master: "0≤d≤T"), which read alone excludes a zero-width pulse. The formula and "rounded down" decide; the violation does not hold under a reading that gives ToO:20 priority. Stated by the prior art (C18). Nothing is compared at any length while the prediction is 0%. |
| EG-SETTLEWIN | "The sequence starts with X+1 pulses at DUTY_CYCLE.A, followed by Y+1 pulses at DUTY_CYCLE.B" (ToO:167) | `eg_duty_half`, `X = 1, Y <= 1`: 120 / 120 ACCEPT; n_cmp 0; long: 2498, 0. `X = 3, Y = 3`: **REJECT** (2498, 1248). | setters `eS:299,322,335,342,358,368,376`; gate `eS:246`, `eS:265` | Total blindness: no (`eV:77-81` draws X, Y from [1, 65535]; perf has X, Y in {0, 1} but lies in EG-DC0). Two unchecked items per transition: yes. | CONFIRMED WITH QUALIFICATION | A persistent fault escapes only for `X = 1, Y <= 1`. Elsewhere the class hides a deviation confined to two items per predicted transition; no mutant realises that form. Same gate as EG-BLINKX0. The witness `eg_blink_0` (`X = 2, Y = 7`, n_cmp 0 in 14 items) owes its later uncompared items to other filters. |
| EG-SILENT | Stuck inactive: ToO:100 (rise). Stuck active: "the allowed duty cycle in principle ranges from 0 to 99.998%" (ToO:40). | `eg_stuck0`: 120 / 120, n_items 0; `eg_stuck1`: 120 / 120, n_items 1, n_cmp 0; long: 0 items and 1 item | `eM:38-65` (an item only at a transition to active); no timeout in `eS`; `eS:459-464` only prints FIFO contents | Yes: any configuration. | CONFIRMED | No item is ever produced; nothing is compared at any length. The mapping of the paper's "100%" to this class is the author's interpretation (Section 5e). |

Earlgrey totals: 5 CONFIRMED, 4 CONFIRMED WITH QUALIFICATION, 0 REFUTED.

### 2.2 Master (d19cc6e4)

| Class | Documentation sentence violated (master ToO) | Replay on fresh traces | Mechanism lines | Regression-reachable | Verdict | Qualification |
|---|---|---|---|---|---|---|
| M-UNOBSERVED | "the output is low if a PWM channel is disabled" (ToO:107) | 6 / 6 pin-level traces ACCEPT (pin active for 1 to 10 cycles before the counter start); n_cmp 18 to 26 | `mM:137-143`, `mM:197-204` | Yes: any configuration. | CONFIRMED WITH QUALIFICATION | Pin level only; no RTL fault realises it (the report says so). Compared items are the legal part. |
| M-IGNORED | (a) ToO:94 ("suppressing all output pulses"); (b) any, tested with halved duty and stuck output | (a) `m_en_ignored`: 120 / 120, n_cmp 12, 16, 31; `m_first_pulse`: 81 / 108 = **0.750** (report: 0.842). (b) `m_duty_half`: 119 / 119, `m_stuck0`: 120 / 120, n_cmp 0; long: 2498, 0 | gate `mS:375`, `mS:394-402`; arming `mS:46`, `mS:171`, `mS:571`; `mS:300-304`; `mS:358` with `mS:390` | (a) Yes. (b) **Yes:** `pwm_smoke_vseq.sv` (master) sets `BlinkEn = 1`, `X = 0`, `Y = 0`. | CONFIRMED WITH QUALIFICATION | (b) The region is understated. Measured boundary (Section 2.4): blink `X <= 3` and `Y <= 3`; heartbeat `X <= 3`. In it the baseline has n_cmp 0 over 6 000 and 20 000 cycles. By source: `prev_item` is assigned only after a comparison (`mS:390`), so `mS:358` never fires and `synchronized` is never set; `mS:571` re-arms the counter at every predicted transition. The master smoke test lies in the region. `m_first_pulse` is contrived. |
| M-FULLCYCLE | "falls when the phase counter equals PHASE_DELAY + duty_cycle" (ToO:100); "0 to 99.998%" (ToO:40) | `m_fullcycle`: 120 / 120, n_cmp 11, 16, 30, equal to the baseline's in all 120; single merged pulse, pin level: 8 / 8 ACCEPT, n_cmp 27 to 44; long: 2498, 2494 | `mM:162`, `mM:163-177`, `mM:179-195` | Yes: any plain configuration. | CONFIRMED | Hand trace in Section 6.1. Accepted and compared: the 100% cycle is itself compared and matches. The mutant (alternating merged pulses) is contrived; the pin-level traces with one merged pulse carry the finding. A pin stuck active where 0% is specified is rejected (0 of 6), so the defect is the stale count, not a general blindness to 100%. |
| M-FIRSTACT | Late: ToO:100 with ToO:137 (one pulse excused). Early: ToO:107. | Late, `m_first_missing`: 117 / 120 = 0.975 (report: 0.96); n_cmp 11, 19, 30. Early: not re-run. | (a) `mM:165-168`; (b) `mS:158-175` | Yes. | CONFIRMED WITH QUALIFICATION | The mutant suppresses pulses through three boundaries; the idle items of that interval fall in the four-item window of M-IGNORED(a), so the mutant does not separate the two classes. The early variant has pin-level witnesses only; the files `m_blink_1_*` and `m_htbt_1_*` in `results/e05/` are such witnesses from the aborted runs and contradict the stage table (Section 8). |
| M-RESYNC | "The sequence starts with BLINK_PARAM_0.X_0+1 pulses at DUTY_CYCLE_0.A_0" (ToO:167) | `m_blink_short`: 50 / 72 = **0.694** (report: 0.709); 48 of 120 not flagged; n_cmp 42, 51, 63; long: 2498, 2494 | `mS:355-364`, `mS:307-330`, `mS:300-304` | Yes: blink with `X, Y >= 4`. | CONFIRMED WITH QUALIFICATION | The documentation does not fix the alignment of the blink sequence to the enable (requirements REQ-12d admits five alignments); 40% of the fresh configurations are not violations under every alignment. The mutant constant (3) is tuned to the window. |
| M-START | Late start: none under every admissible reading (see qualification). Restart: "The PWM phase counter is reset whenever CFG.CNTR_EN is disabled" and the pulse-cycle sentences (ToO:56-66). | `m_late_start`: 116 / 116 ACCEPT, 85 with n_cmp > 0. Restart form, pin level: 4 / 7 ACCEPT (n_cmp 26 to 34), 3 REJECT | `mT:61`, `mM:137-143`, `mM:69-84`, `mM:107`, `mM:165-168` | Late start: not applicable. Restart: needs a design fault that pulses `clr_phase_cntr`. | CONFIRMED WITH QUALIFICATION | Mechanism confirmed (Section 6.2). **The realisation is refuted.** `m_late_start` inserts three flops between the `CFG` register and the counter. The documentation states the latency "in addition to delay of the clock domain crossing" (ToO:144) and refers it to `sync(CFG.CNTR_EN)`; a longer synchroniser is conformant and is indistinguishable at the bus and the pin. The "violation" exists only relative to the harness signal `cntr_en`. The class survives in the form of the formal witness `m_start_0` (start pulses repeated, one while `cntr_en = 0`) and of a mid-run counter restart, at pin level only. |
| M-SUBBEAT | None under every admissible reading. | `m_extra_reg`, `CLK_DIV` 1..3: 120 / 120 ACCEPT, n_cmp 10, 14, 21; `CLK_DIV = 0`: 0 / 120 | `mM:107` (integer division), `mM:165-168` | Not applicable. | REFUTED as an escape class | The acceptance is reproduced. The violation rests on the oracle's choice `LAT_MAX = 2` (requirements REQ-05). The passage reads "This delay is typical", "exactly one clock cycle", "an additional delay cycle", "in total a minimum two clock delay" (ToO:140-144). "Minimum" admits three. A uniform one-clock shift is unobservable at the documented interface because the CDC delay is unspecified. What survives is an observation about the checker: it enforces the two-clock latency at `CLK_DIV = 0` and not at `CLK_DIV >= 1`. |

Master totals (seven entries): 1 CONFIRMED, 5 CONFIRMED WITH QUALIFICATION, 1 REFUTED.

### 2.3 Replay timing and the earlgrey clock abstraction

1. Master. The campaigns and the hand-made traces use a scoreboard lead of 3 or 4 core cycles and
   `PWM_EN` after `CNTR_EN`, the realistic range of `harness/replay/AUDIT_01.md`, Section 4.1.
   Acceptance does not depend on the lead in any class (per-lead counts in
   `build/audit_e05/camp_*_a.json`; for example `m_resync` 24 / 38 at lead 3 and 26 / 34 at
   lead 4). The stage witnesses of the chains without `MIN_SKEW` have lead 0 to 2 (`m_blink_0`: 1;
   `m_start_0`: 2; `eg_blink_0`: 1; `eg_silent_0`: 0); these witnesses alone would not carry a
   class. No class depends on a write order the regression cannot produce.
2. Earlgrey, lead. `pwm_reg_top.sv` of earlgrey instantiates `prim_reg_cdc` (21 references), so
   the lead of 3 to 4 core cycles applies when the clocks are equal. Derived by reading.
3. Earlgrey, clock ratio. The earlgrey monitor is clocked by the bus clock (`eT:55`:
   `pwm_if(.clk(clk), ...)`). `pwm_env.sv:32-33` sets the core clock to
   `get_clk_core_freq()`, which draws an integer frequency from [bus / `clk_ratio`, bus] with
   `clk_ratio` in 1..4 (`pwm_env_cfg.sv:24-25, 46-59`). The clocks are equal only when the draw
   returns the maximum: about one seed in four. When the core clock is slower, the monitor counts
   bus cycles, the prediction counts core cycles (`eS:429-433`), the periods differ and
   `eS:249` drops every item.
4. Emulation (`extra2.py`: every core cycle repeated k times; six configurations of the control
   region `eg_ctl_duty`):

   | Ratio k | Unmodified earlgrey RTL: verdict, n_cmp | `eg_duty_half`: verdict |
   |---|---|---|
   | 1 | ACCEPT, 30 to 34 | REJECT in 6 of 6 |
   | 2 | ACCEPT, 0 | ACCEPT in 6 of 6, n_cmp 0 |
   | 3 | ACCEPT, 0 | ACCEPT in 6 of 6, n_cmp 0 |

5. Effect of the equal-clock abstraction on each earlgrey class. The abstraction is the case
   most favourable to the checker. With unequal clocks no class is lost: every class is still
   accepted. EG-PHASE, EG-STARTWIN and EG-UNOBSERVED lose their comparisons (n_cmp becomes 0) and
   collapse into EG-PERIOD. The control `eg_ctl_duty` (0 of 200 accepted) holds at ratio 1 only.
   Every `n_compared > 0` of the earlgrey tables is an upper bound for the real bench.
   Label: verified in the replay with an integer ratio; by reading for the real bench (a
   fractional ratio; not simulated).

### 2.4 Boundary of the master blink region (M-IGNORED b)

`extra2.py`, 6 000 cycles, lead 3, `DC_RESN = 2`. Entry: baseline n_cmp / verdict on `m_duty_half`
(A accept, R reject).

| | Y=0 | Y=1 | Y=2 | Y=3 | Y=4 | Y=5 | Y=6 |
|---|---|---|---|---|---|---|---|
| X=0 | 0/A | 0/A | 0/A | 0/A | 743/R | 743/R | 743/R |
| X=1 | 0/A | 0/A | 0/A | 0/A | 742/R | 742/R | 742/R |
| X=2 | 0/A | 0/A | 0/A | 0/A | 741/R | 741/R | 741/R |
| X=3 | 0/A | 0/A | 0/A | 0/A | 740/R | 740/R | 740/R |
| X=4 | 738/R | 737/R | 736/R | 735/R | 739/R | 739/R | 739/R |
| X=5, 6 | 743/R | 743/R | 743/R | 743/R | 743/R | 743/R | 743/R |

Heartbeat (`Y = 0x7ff`): `X` 0..3: baseline n_cmp 0 of 748 items, mutant accepted; `X` 4..6:
baseline n_cmp 731, mutant rejected.

## 3. Duplicates and the status of the enumeration

### 3.1 Mapping to mechanisms

| Mechanism (original lines) | Classes of the report | Count |
|---|---|---|
| Earlgrey settle counter: gate `eS:246`, decrement `eS:265` | EG-BLINKX0 (setter `eS:397-399`, a defect: permanent), EG-SETTLEWIN (setters `eS:299` ff., by design: two items per transition) | one mechanism, two triggers |
| Earlgrey 0% filter `eS:248` | EG-DC0 (specified 0%), EG-RESETDC (mirror never written, `eS:41`) | one mechanism, two triggers |
| Earlgrey period filter `eS:249` (same `if` statement as `eS:248`) | EG-PERIOD | one |
| Earlgrey start window `eS:35,238` | EG-STARTWIN | one |
| Earlgrey monitor gating `eM:32-36` | EG-UNOBSERVED | one |
| Earlgrey monitor emits on edges only `eM:40-63` | EG-SILENT | one |
| Earlgrey phase field `eM:59-61`, `eS:436` | EG-PHASE | one |
| Master ignore gate `mS:375` | M-IGNORED (a) window, (b) permanent re-arm | one mechanism, two triggers |
| Master monitor start `mM:137-143` | M-UNOBSERVED | one |
| Master stale active count `mM:162,179-195` | M-FULLCYCLE | one |
| Master resynchronisation `mS:355-364` | M-RESYNC | one |
| Master: no absolute time reference for the pulse train (`mT:61`, `mM:69-84`, `mM:107`, `mM:165-168`) | M-START, M-SUBBEAT, M-FIRSTACT (a) | one blind spot, three lines of entry |
| Master enabled prediction from the address phase `mS:158-175` | M-FIRSTACT (b) | one |

1. Earlgrey: nine classes, seven distinct mechanisms. Evidence that EG-RESETDC is not separate:
   the chain `eg_real` ends unreached with `X_DC0` and without `X_RESETDC`
   (`eg_real_6`); the witness `eg_plain_5` carries both tags. Its appearance as a class in
   `eg_plain` is an effect of the order of the exclusions.
2. Master: seven entries, six distinct mechanisms, of which one (the time reference) carries one
   surviving form (restart), one refuted realisation (late start) and one refuted class
   (sub-beat).

### 3.2 What the enumeration proves

1. The partition is by the scoreboard's handling of the covering item of the first violation.
   Its cells were written from the checker source. A chain that excludes every cell ends
   unreached by construction; the report states this. The terminal results `eg_plain_7`,
   `eg_real_6`, `eg_blink_1`, `eg_htbt_1` prove nothing about the checker.
2. The master chains that end unreached without `X_COMPARED` are presented as bounded
   statements. They are weaker than presented. `X_UNOBSERVED`, `X_FULLCYCLE` and part (b) of
   `X_FIRSTACT` exclude trace patterns, not checker decisions. `X_IGNORED` and `X_RESYNC` are
   blanket exclusions (the report concedes that `X_RESYNC` is broader than its mechanism). The
   oracle is sticky and only the first violation is classified, so each exclusion removes every
   trace that begins with an excluded pattern, including traces that contain a later,
   independent, compared-and-matched violation of an unknown kind.
3. Direct evidence: `m_div1_0` is unreached through step 59 in a space (`CLK_DIV <= 1`) in which
   the report itself exhibits accepted traces the oracle flags (M-SUBBEAT, 200 of 200). An
   unreached result of these chains therefore does not imply absence of escapes in the stated
   space, on the report's own definition of a violation.
4. The regions were sampled, not derived: the region of M-IGNORED (b) was stated as `X, Y <= 2`
   and is `X, Y <= 3`; the earlgrey clock ratio, which disables comparison in most seeds, lies
   outside the model.
5. **No bounded guarantee exists for the escape direction.** The enumeration establishes that
   each listed cell is non-empty, with a witness accepted by the real classes. It establishes
   neither that the list is complete, nor that it is complete within the stated depth and
   configuration space.

## 4. Mutant re-measurement table

120 fresh configurations per campaign (`camp.py`, seed 905), lead 3 or 4, `PWM_EN` after
`CNTR_EN`. "Flagged": baseline clean and accepted, mutant violates the specification layer under
every parameter set. "Plausible" is the auditor's judgement of the fault from its diff.

| Campaign | Mutant (diff) | Plausible design fault | Baseline unclean / rejected | Flagged | Accepted | n_cmp > 0 | Rate (audit) | Rate (report) |
|---|---|---|---|---|---|---|---|---|
| `eg_unobserved` | `eg_en_ignored`: enable no longer gates the comparator | yes | 3 / 5 | 112 | 110 | 99 | 0.982 | 0.968 |
| `eg_blinkx0` | `eg_duty_half`: duty shifted right by one | yes | 0 / 0 | 120 | 120 | 0 | 1.0 | 1.0 |
| `eg_resetdc` | `eg_duty_half` | yes | 0 / 0 | 87 | 87 | 0 | 1.0 | 1.0 |
| `eg_startwin` | `eg_first_pulse`: state machine, pin active to the third boundary | contrived | 0 / 0 | 109 | 109 | 109 | 1.0 | 1.0 |
| `eg_period` | `eg_period`: beat one clock too long | yes | 0 / 0 | 120 | 120 | 0 | 1.0 | 1.0 |
| `eg_dc0` | `eg_min_pulse`: 0% rounded up to one beat | yes | 0 / 0 | 120 | 120 | 0 | 1.0 | 1.0 |
| `eg_phase` | `eg_phase_ignored`: phase delay forced to 0 | yes | 0 / 0 | 112 | 112 | 112 | 1.0 | 1.0 |
| `eg_settlewin` | `eg_duty_half`, `X = 1, Y <= 1` | yes | 0 / 0 | 120 | 120 | 0 | 1.0 | 1.0 |
| `eg_silent0`, `eg_silent1` | `eg_stuck0`, `eg_stuck1` | yes | 0 / 0 | 120, 120 | 120, 120 | 0, 0 | 1.0 | 1.0 |
| `eg_ctl_duty` (control) | `eg_duty_half` | yes | 0 / 0 | 120 | 0 | 0 | 0.0 | 0.0 |
| `m_blindstart_en` | `m_en_ignored` | yes | 0 / 0 | 120 | 120 | 120 | 1.0 | 1.0 |
| `m_blindstart_fp` | `m_first_pulse`: state machine | contrived | 0 / 0 | 108 | 81 | 81 | **0.750** | 0.842 |
| `m_firstact_late` | `m_first_missing`: state machine | contrived | 0 / 0 | 120 | 117 | 117 | 0.975 | 0.960 |
| `m_fullcycle` | `m_fullcycle`: every second inactive interval driven active | contrived | 0 / 0 | 120 | 120 | 120 | 1.0 | 1.0 |
| `m_late_start` | `m_late_start`: `CFG` delayed three flops before the core | not a fault at the documented interface | 0 / 4 | 116 | 116 | 85 | 1.0 | 0.995 |
| `m_blink_small`, `m_blink_small_s0` | `m_duty_half`, `m_stuck0`, `X, Y <= 2` | yes | 0 / 0 | 119, 120 | 119, 120 | 0, 0 | 1.0 | 1.0 |
| `m_resync` | `m_blink_short`: first A phase three pulse cycles short | tuned constant | 0 / 0 | 72 | 50 | 50 | **0.694** | 0.709 |
| `m_subbeat` | `m_extra_reg`: second output register | plausible change; not a violation under every reading | 0 / 0 | 120 | 120 | 120 | 1.0 | 1.0 |
| `m_ctl_subbeat_div0`, `m_ctl_blink_large`, `m_ctl_duty`, `m_ctl_phase`, `m_ctl_stuck0` (controls) | as named | | 0 / 0 | 120 each | 0 each | 0 | 0.0 | 0.0 |
| `m_resetdc` (M11) | `m_stuck0` | yes | 0 / 0 | 89 | 0 | 0 | 0.0 | 0.0 |
| `m_ctl_en_ignored_late` (boundary probe) | `m_en_ignored` | yes | 0 / 101 | 19 | 6 | 6 | 0.316 | 0.595 |

1. Every rate of 1.0 is reproduced. The three rates below 1.0 that the report states for master
   are reproduced within sampling error for `m_resync` (0.69 against 0.71) and
   `m_firstact_late`; `m_blindstart_fp` is lower (0.75 against 0.84; 95% interval of the audit
   sample about 0.66 to 0.83). The boundary probe is not reproducible at its sample size
   (19 valid runs).
2. The condition "ACCEPT with the recorded n_compared" holds in the following sense: in the
   vacuous classes n_cmp is 0 in every accepted run; in `m_fullcycle` n_cmp equals the baseline's
   in 120 of 120 runs.
3. Four of the eighteen mutants are state machines or tuned constants built to fit a window
   (`eg_first_pulse`, `m_first_pulse`, `m_first_missing`, `m_fullcycle`; `m_blink_short` by its
   constant). They demonstrate reachability by some RTL, not that a natural fault escapes.
   R2 and R4 of the report ("each realised by an RTL mutant") require that distinction.
4. Side observation, not pursued: the earlgrey checker rejects the unmodified earlgrey RTL in 5
   of 120 configurations of `eg_unobserved` (blink and heartbeat included; report: 11 of 200).

## 5. The specific doubts

**(a) EG-RESETDC and the omitted `DUTY_CYCLE` write.** Resolved: the omission is what the real
bench does. `set_duty_cycle` calls `csr_update` (`eV:58-61`). `csr_update` at 5f6c2406 begins
with `if (!csr.needs_update()) return;` (`csr_utils_pkg.sv:135`; line 137 at the master commit,
which is the line the report cites). The `DUTY_CYCLE` fields are generated with `.volatile(0)`
(`harness/replay/gen/eg/pwm_ral_pkg.sv`), so `needs_update` compares desired and mirrored value
only; after reset the mirror is 0x7fff7fff and no bus write is issued for `A = B = 0x7fff`.
The earlgrey scoreboard has no reset model for `duty_cycle` (`eS:41`, `eS:452-457`). Two
limits: (i) the region is reached by the random sequences with probability about 2^-32 per
channel, so the class is a directed-test finding; (ii) the stored witness does not discriminate
(accepted both ways); the mutant traces do (REJECT with the write, ACCEPT without).
Label: verified by reading and by replay; the real bench was not run.

**(b) M11: port accepts, replay rejects.** Resolved by reading in favour of the port for a
single-reset run. `dv_base_env_cfg.sv:31` initialises `under_reset = 0`. `compare_trans` is
forked at the start of `run_phase` (`mS:96-112`), finds `under_reset = 0` and blocks in
`item_fifo.get` (`mS:343`). `monitor_reset` (`dv_base_scoreboard.sv`) sets `under_reset` only
when `rst_n` is 0; in the real `clk_rst_if` `o_rst_n` is an uninitialised `logic` and
`apply_reset` drives it low after a delay, so the flag rises after the task has blocked. The
task leaves `get` only when an item arrives; the monitor emits none during reset
(`mM:122-131`). The reset branch `mS:410-431` therefore does not execute, and `duty_cycle`
keeps its declaration value 0 (`mS:50`). The replay harness holds `rst_n` low from time 0 and
executes the branch; on this point the replay is the unfaithful side, as
`checker_models/AUDIT_01.md` D1 states. Consequence for the real bench, by reading: at
`A = B = 0x7fff` with the write skipped (`mV:123`, `csr_update`) the scoreboard predicts 0%
against a DUT at 50%, so the expected outcome on correct RTL is a rejection, and a stuck-inactive
output would be accepted, as the hypothesis says. The region has probability about 2^-32 in the
random sequences. The report's disposition ("not confirmable; not counted") is correct; its
statement that it is not established which side matches the bench is too cautious. Not executed.

**(c) The narrowed earlgrey soundness control.** The narrowing was legitimate. The control
copy removes one conjunct of `eS:248-249` (`i_per == e_per`); the other two remain. The first
query admitted covering items with a wrong period for which the prediction also has an active
count of 0; such an item is still dropped by the copy. The narrowed condition (`fper_d &&
!fdc_d`, `conf_top2.sv:210`) is applied to the live model and to the copy alike, and the failed
attempt is kept in `results/e05/controls_first_attempt.*`. Limits: the narrowing was chosen after
the failure; each control tests the sensitivity of the encoding to one filter and says nothing
about completeness; the first-attempt witness was not stored, so its membership in the 0% region
is inferred, not shown.

**(d) The three earlgrey RTL deviations.**

| # | Claim | Finding | Fixed on master |
|---|---|---|---|
| D1 | No output register although both documentation versions state one. | CONFIRMED. `earlgrey_1.0.0/rtl/pwm_chan.sv:186` is a continuous assignment; `pwm_core.sv:121` and `pwm.sv:76` pass it through. ToO:143-144 is identical in both versions. **Not new:** the prior art states it ("the documentation describes an output register that delays the pin by one cycle; the RTL drives the output combinationally", `docs/PRIOR_ART_VERIFIED.md`, lines 280-281). The report labels this "secondhand"; the record holds it as a verified quotation. | Yes: `master/rtl/pwm_chan.sv:240-248`, "Register the output to prevent glitches". |
| D2 | Heartbeat with `A > B` does not reverse. | REFUTED as worded; a narrower deviation is confirmed. With `A > B` and no underflow the earlgrey RTL reverses correctly (`A = 0xc000, B = 0x4000`: 12, 10, 8, 6, 4, 6, 8, 10, 12; also with overshoot and with `X = 1`). The deviation occurs when the duty leaves the 16-bit range, **in both directions**: `A = 0xffff, B = 0`: 15, 13, ..., 1, 0, 13, 11, ...; `A = 0, B = 0xffff`: 0, 2, ..., 14, 15, 2, 4, .... Sentence violated: "the most extreme value in the duty_cycle sequence is truncated ... All other points in the heartbeat sequence are unaffected by this truncation" (ToO:205-207). The report's rule 3 (search restricted to `B > A`) does not delimit the clean region; the per-witness baseline rule does. | Yes: master gives 15, ..., 1, 0, 1, 3, ... and 0, ..., 14, 15, 14, 12, ...; oracle-clean. |
| D3 | Blink with `X + Y + 1 >= 2^16` never reaches B. | CONFIRMED by reading (`pwm_chan.sv:40-45, 59-60`: the truncated sum is at most `X`, so `blink_ctr_q > X` never holds) and by simulation (`X = 2, Y = 0xffff` and `X = 5, Y = 0xfffa`: constant duty A). The bench authors knew of an overflow (`eV:74-76`); their constraint `X <= MAX_16 - Y` still admits `X + Y = 65535`, which overflows. | Yes: separate down-counter per phase (`master/rtl/pwm_chan.sv:81-103`). |

**(e) "All three rediscovered without guidance".** OVERSTATED.
1. The three statements were known to the author before the search: from the paper
   (`PRIOR_ART_VERIFIED.md` C17 to C19), from `MEMORY.md` P6 (phase), and from the docstring of
   `harness/replay/replay.py` (period skip, `X = 0`). The cells of the partition were written from
   the same source lines (`eS:248-249`).
2. Because the cells partition the space and are excluded one by one, every non-empty cell is
   returned eventually. The order (UNOBSERVED, BLINKX0, STARTWIN, PERIOD at the fourth query,
   COMPARED at the fifth, RESETDC, DC0 at the seventh) is the order of the author's exclusions;
   "unguided" means only that no class-specific requirement was added to the query.
3. Constraints: plain mode, `DC_RESN <= 1`, `CLK_DIV = 0`, equal clocks, calibrated oracle.
4. "Never measures the phase delay": the solver returned a compared-and-matched position error
   (`eg_plain_4`, tag COMPARED, first violation at start-up); the attribution to `PHASE_DELAY`
   is by argument (note 1 of the report) and by the mutant, not by the witness.
5. "0% and 100%": the 0% half is `eg_plain_6`. The 100% half is mapped to EG-SILENT, which
   required a different query (`MIN_ITEMS = 0`) and is a monitor property, not the scoreboard
   skip the paper describes; the scoreboard's 100% test (`inactive_cnt != 0`, `eS:248`) is dead
   code by the report's own analysis.
6. Accurate wording: the three statements of the paper correspond to non-empty cells of a
   partition written from the checker source; a witness of each was produced by the solver
   without a class-specific query and confirmed on the real classes; the 100% half needed a
   modified query.

## 6. Hand traces for FULLCYCLE and START

Notation: `P = (1 + clk_div) * 2^(dc_resn+1)` (`mM:79`), `a` the active clocks of a legal pulse,
`ce = clk_elapsed`, `cc = count_cycles`, `ac = active_cycles`, `pcs = pulse_cycle_start`.

### 6.1 M-FULLCYCLE (CONFIRMED)

Legal pulses rise at `ce = t0, t0 + P, ...`. The pulse that rises at `t1` stays active until the
fall of the next pulse at `t1 + P + a`.

| Sample (`ce`) | Pin | Branch | State after |
|---|---|---|---|
| `t1 - P + a` | falls | `mM:159-162` | `ac = a`, `cc = 0` |
| `t1` | rises | `mM:163-177`: `send_item(cc = P - a, ac = a)`, the legal previous pulse | `pcs = t1`, `cc = 0`; **`ac` is not cleared** |
| `t1 + 1 .. t1 + P - 1` | active | no edge; `ce < pcs + P` | |
| `t1 + P` | active | no edge; `mM:179` true; `mM:192`: `send_item(P - ac, ac) = (P - a, a)` | `pcs = t1 + P`, `ac = 0`, `cc = 0` (`mM:193-195`) |
| `t1 + P + a` | falls | `mM:162` | `ac = cc = a` |
| `t1 + 2P` | rises | `send_item(P - a, a)` | legal |

The item sent at `t1 + P` describes a pulse cycle in which the pin was active for all `P` clocks
as `period = P`, `active_cnt = a`, `inactive_cnt = P - a`. Its phase is
`((t1 + P - 2) / (1 + clk_div)) * 2^(15 - dc_resn)` modulo 2^16 (`mM:107`), equal to the phase of
the item at `t1` because `P / (1 + clk_div) * 2^(15 - dc_resn) = 2^16`. Every field equals the
prediction; `mS:372` matches. Executed: eight pin-level traces with one merged pulse after nine
legal pulses, lead 3 or 4: 8 of 8 ACCEPT with 27 to 44 comparisons; the oracle flags each
(REQ-07 at the first clock held active). The contrast case confirms the cause: a missing pulse
yields `send_item(P, 0)` one cycle later (`ac` was cleared at `mM:194`) and is rejected.

### 6.2 M-START (mechanism CONFIRMED; realisation REFUTED)

`start_cntr` is `dut.u_pwm_core.clr_phase_cntr` (`mT:61`). Let the pulse occur at core cycle `E'`,
with `r = MSB(PHASE_DELAY)` and `C = 1 + clk_div`.

| Sample | Event | Monitor |
|---|---|---|
| `E'` | `cfg.active && start_cntr` (`mM:137`) | `mM:139-143`, `mM:69-84`: `ce = 0`, `first_activation = 1`, `pcs = 2`, `monitoring = 1` |
| `E' + 2 + r*C` | first rise | `ce = 2 + r*C`; swallowed (`mM:165-168`); `pcs = ce` |
| `E' + 2 + r*C + P` | second rise | `send_item`; phase `((2 + r*C + P - 2) / C) * 2^(15 - dc_resn) = r * 2^(15 - dc_resn)` modulo 2^16 |

The phase equals the prediction from `channel_param.PhaseDelay` (`mS:519`). `E'` appears nowhere
in an item; the scoreboard never sees `start_cntr`. Any displacement of the counter start that
moves `clr_phase_cntr` with it is invisible. Confirmed.

Whether such a displacement is a documentation violation is a separate question. For a late
first start it is not (Section 2.2). For a restart while `CNTR_EN` stays asserted it is: the pulse
period is broken at the pin. On a second start pulse the monitor again executes `mM:69-84` and
swallows the next rise, so the broken interval is not reported. Executed: seven pin-level traces
with a restart ten pulse cycles into the run, not a multiple of the period: 4 ACCEPT with 26 to
34 comparisons, 3 REJECT (the idle branch `mM:179` fires with counts that the restart did not
clear, `mM:69-84` resets neither `cc` nor `ac`). The stored witness `m_start_0` is of this form:
its `start_cntr` column is 1 at lines 6, 14 and 17, the first while `cntr_en = 0`.

## 7. What survives, stated as the claims a paper may make

1. Earlgrey PWM checker (5f6c2406), reduced replay environment, equal clocks: seven distinct
   mechanisms (nine trigger regions) by which pin behaviour that violates the documentation is
   accepted by the unmodified monitor and scoreboard. Three are stated by arXiv:2611.26588
   (period filter, 0% filter, phase); four are additional (monitor gating before the enable,
   edge-only item generation, start window, settle counter with its permanent form at `X = 0`).
2. In six of the nine regions nothing is compared, and by source reading nothing is compared at
   any trace length (EG-BLINKX0, EG-PERIOD for a persistent period error, EG-DC0, EG-RESETDC,
   EG-SILENT, and EG-SETTLEWIN restricted to `X = 1`, `Y <= 1`). Two regions are entered by named regression sequences: `pwm_smoke_vseq` (`X = 0`)
   and `pwm_perf_vseq` (duty 0 or 1). By source reading, with the bus clock faster than the core
   clock (about three seeds in four) the earlgrey scoreboard compares nothing in any sequence;
   reproduced in the replay with integer ratios 2 and 3; not run on the real bench.
3. Master PWM checker (d19cc6e4): a monitor defect by which a pulse cycle of 100% duty between
   legal pulses is reported with the previous pulse's active count and is compared and matched
   (M-FULLCYCLE); confirmed by hand trace, by eight pin-level traces and by an RTL mutant.
4. Master: with blink enabled and `X <= 3`, `Y <= 3` (heartbeat: `X <= 3`) no item is compared;
   a halved duty and a stuck output are accepted; `pwm_smoke_vseq` is in the region.
5. Master: the start window (four items), the unsampled interval before the counter start, the
   position of the first pulse after the enable and the first blink transition are unchecked,
   each with the qualification of Section 2.2; acceptance rates 0.69 to 1.0 on fresh samples.
6. Master: the checker's time reference is a DUT-internal pulse; a mid-run counter restart that
   repeats the pulse is accepted in part of the cases (4 of 7, pin level). No statement about a
   late start or a one-clock latency is supported as a documentation violation.
7. Earlgrey RTL against documentation: D3 (blink, `X + Y + 1 >= 2^16`) and the narrowed D2
   (heartbeat reversal after 16-bit saturation, both directions); both are corrected on master.
   D1 is prior art.
8. No completeness claim and no bounded guarantee for the escape direction.
9. Every claim carries: reduced replay environment; one channel; static configuration; one rise
   of `CNTR_EN` and of `PWM_EN`; the oracle (revision 2) is not independently audited, and the
   violated sentence was checked by this audit for the classes of Section 2 only.

## 8. Required corrections to `docs/RESULTS_E05.md`

| # | Location | Correction |
|---|---|---|
| 1 | Status line; R2; R4 | Replace "nine classes" by nine trigger regions of seven mechanisms; merge EG-RESETDC into EG-DC0 and EG-SETTLEWIN with EG-BLINKX0 as triggers. State which mutants are constructed to fit a window (Section 4, item 3). |
| 2 | Section 3.3, EG-RESETDC; Section 3.8, I2 | "with the write issued the replay rejects" is false for the stored witness `eg_plain_5` (ACCEPT, n_compared 1). State the mutant result instead. Add the reachability (about 2^-32). Cite `csr_utils_pkg.sv:135` for the earlgrey commit. |
| 3 | Section 3.4; R3 | Replace "rediscovered without guidance" by the wording of Section 5e, item 6. |
| 4 | Section 3.1, D1; R1 | D1 is stated by the prior art (verified quotation); it is not a finding of E05. |
| 5 | Section 3.1, D2 and rule 3 | The deviation is the saturation case in both directions, not `A > B`. `B > A` does not delimit the clean region. |
| 6 | Section 3.5, M-IGNORED; Section 3.6, M1 | Region of part (b): `X <= 3` and `Y <= 3`; heartbeat `X <= 3`. Add that the master smoke test is inside. |
| 7 | Section 3.5, M-START; R4; Section 3.6, M4 | `m_late_start` does not realise a documentation violation. State the class in the restart form, pin level only, 4 of 7. |
| 8 | Section 3.5, M-SUBBEAT; R8 | Withdraw as an escape class; keep as an observation on the checker's latency check at `CLK_DIV >= 1`, with the reading of ToO:140-144 on which a violation would depend. |
| 9 | Section 3.5, bounded statements; Section 3.2, item 4c | Withdraw "bounded statements that no further compared-and-matched escape exists". State that no bounded guarantee exists (Section 3.2 of this audit); cite `m_div1_0` against M-SUBBEAT. |
| 10 | Section 3.7.2 | `m_blindstart_fp`: 0.75 on the audit sample; report both. `m_ctl_en_ignored_late`: sample too small for a rate. |
| 11 | Section 5, items 5 and 7 | Both are resolved by reading: the sequences in the regions (Sections 2.1, 2.2); the earlgrey clock ratio (Section 2.3). Add the clock ratio as a limitation of every earlgrey `n_compared`. |
| 12 | Section 3.6, M11 | The port is the faithful side for a single-reset run (Section 5b); keep "not counted". |
| 13 | `results/e05/` | `m_blink_1_*` and `m_htbt_1_*` are witnesses of aborted runs for stages the table reports as unreached. Remove them or record them as witnesses of the early variant of M-FIRSTACT. |
| 14 | Section 3.7, stage table | Mark the witnesses with lead 0 to 2 as outside the realistic range; the class evidence at lead 3 to 4 is the mutant campaigns. |
| 15 | `rtl_harness/mutants/eg_first_pulse`, `m_first_pulse` | Header comment says "first pulse-cycle boundary"; the code counts three. |

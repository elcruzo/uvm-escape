| Stage | Defines (base; exclusions) | Parameters | Depth | Result | Wall s | Witness class (all tags) | Real UVM: verdict, n_items, n_compared | Baseline RTL clean | Lead (CFG, PWM_EN) |
|---|---|---|---|---|---|---|---|---|---|
| `eg_blink_0` | BLINK_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 52 | reached, step 43 | 47 | SETTLEWIN (SETTLEWIN) | ACCEPT, 14, 0 | True | 1, 0 |
| `eg_blink_1` | BLINK_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 52 | unreached, unreached through step 51 | 54 | none | n/a | n/a | n/a |
| `eg_blink_cmp_0` | BLINK_ONLY ORACLE_EG X_PHASE; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 48 | reached, step 43 | 272 | COMPARED (COMPARED) | ACCEPT, 10, 1 | True | 2, 0 |
| `eg_div1_0` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_CLK_DIV=1 MAX_DC_RESN=0 | 56 | unreached, unreached through step 55 | 270 | none | n/a | n/a | n/a |
| `eg_htbt_0` | HTBT_ONLY HTBT_UP ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=3 | 52 | reached, step 43 | 69 | SETTLEWIN (SETTLEWIN) | ACCEPT, 14, 0 | True | 2, 0 |
| `eg_htbt_1` | HTBT_ONLY HTBT_UP ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=3 | 52 | unreached, unreached through step 51 | 88 | none | n/a | n/a | n/a |
| `eg_plain_0` | PLAIN_ONLY ORACLE_EG; none | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 27 | 45 | UNOBSERVED (UNOBSERVED, STARTWIN) | ACCEPT, 6, 2 | True | 2, 2 |
| `eg_plain_1` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 32 | 46 | BLINKX0 (BLINKX0, STARTWIN) | ACCEPT, 6, 0 | True | 2, 2 |
| `eg_plain_2` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 32 | 140 | STARTWIN (STARTWIN) | ACCEPT, 6, 2 | True | 2, 2 |
| `eg_plain_3` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 147 | PERIOD (PERIOD) | ACCEPT, 8, 5 | True | 1, 0 |
| `eg_plain_4` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 139 | COMPARED (COMPARED) | ACCEPT, 8, 1 | True | 2, 0 |
| `eg_plain_5` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 115 | RESETDC (RESETDC, DC0) | ACCEPT, 8, 0 | True | 2, 0 |
| `eg_plain_6` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 37 | 84 | DC0 (DC0) | ACCEPT, 9, 0 | True | 0, 1 |
| `eg_plain_7` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 761 | none | n/a | n/a | n/a |
| `eg_real_0` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; none | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 27 | 42 | UNOBSERVED (UNOBSERVED, BLINKX0, STARTWIN) | ACCEPT, 7, 0 | True | 3, 4 |
| `eg_real_1` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 32 | 45 | BLINKX0 (BLINKX0, STARTWIN) | ACCEPT, 6, 0 | True | 3, 4 |
| `eg_real_2` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 32 | 131 | STARTWIN (STARTWIN) | ACCEPT, 6, 3 | True | 3, 4 |
| `eg_real_3` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 39 | 181 | PERIOD (PERIOD) | ACCEPT, 10, 0 | True | 3, 3 |
| `eg_real_4` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 39 | 146 | COMPARED (COMPARED) | ACCEPT, 9, 2 | True | 3, 3 |
| `eg_real_5` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 40 | 122 | DC0 (DC0) | ACCEPT, 12, 0 | True | 3, 4 |
| `eg_real_6` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_DC0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | unreached, unreached through step 55 | 709 | none | n/a | n/a | n/a |
| `eg_silent_0` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=24 MIN_ITEMS=0 MAX_DC_RESN=1 | 48 | reached, step 33 | 34 | SILENT (SILENT) | ACCEPT, 1, 0 | True | 0, 0 |
| `m_blink_0` | BLINK_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | reached, step 50 | 146 | RESYNC (RESYNC) | ACCEPT, 21, 17 | True | 1, 0 |
| `m_blink_1` | BLINK_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT X_RESYNC | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 368 | none | n/a | n/a | n/a |
| `m_div1_0` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_CLK_DIV=1 MAX_DC_RESN=0 | 60 | unreached, unreached through step 59 | 472 | none | n/a | n/a | n/a |
| `m_htbt_0` | HTBT_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | reached, step 50 | 131 | RESYNC (RESYNC) | ACCEPT, 21, 17 | True | 1, 0 |
| `m_htbt_1` | HTBT_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT X_RESYNC | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 253 | none | n/a | n/a | n/a |
| `m_plain_0` | PLAIN_ONLY HONEST_START X_RESETDC; none | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 35 | 47 | UNOBSERVED (UNOBSERVED, IGNORED) | ACCEPT, 9, 2 | True | 1, 2 |
| `m_plain_1` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 40 | 56 | IGNORED (IGNORED) | ACCEPT, 8, 0 | True | 0, 0 |
| `m_plain_2` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 49 | 109 | FULLCYCLE (FULLCYCLE) | ACCEPT, 21, 17 | True | 1, 0 |
| `m_plain_3` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 50 | 128 | FIRSTACT (FIRSTACT) | ACCEPT, 19, 15 | True | 0, 2 |
| `m_plain_4` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | unreached, unreached through step 59 | 690 | none | n/a | n/a | n/a |
| `m_real_0` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; none | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 35 | 43 | UNOBSERVED (UNOBSERVED, IGNORED) | ACCEPT, 11, 7 | True | 3, - |
| `m_real_1` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 43 | 56 | IGNORED (IGNORED) | ACCEPT, 17, 10 | True | 3, 3 |
| `m_real_2` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 53 | 128 | FIRSTACT (FIRSTACT) | ACCEPT, 19, 15 | True | 3, 4 |
| `m_real_3` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 53 | 125 | FULLCYCLE (FULLCYCLE) | ACCEPT, 20, 16 | True | 3, 4 |
| `m_real_4` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED X_FIRSTACT X_FULLCYCLE | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | unreached, unreached through step 59 | 299 | none | n/a | n/a | n/a |
| `m_resetdc_0` | PLAIN_ONLY HONEST_START; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 52 | unreached, unreached through step 51 | 124 | none | n/a | n/a | n/a |
| `m_silent_0` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=0 MAX_DC_RESN=1 | 52 | unreached, unreached through step 51 | 132 | none | n/a | n/a | n/a |
| `m_start_0` | PLAIN_ONLY X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 48 | 98 | START (START, COMPARED) | ACCEPT, 12, 8 | True | 2, 0 |
| `m_start_1` | PLAIN_ONLY X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT HONEST_START | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | unreached, unreached through step 59 | 667 | none | n/a | n/a | n/a |

| Campaign | Class | Mutant | Configurations | Baseline unclean (oracle) | Baseline rejected (checker) | Valid | Flagged by oracle | Accepted by real UVM | of these with n_compared > 0 | Acceptance rate |
|---|---|---|---|---|---|---|---|---|---|---|
| `eg_unobserved` | EG-UNOBSERVED | `eg_en_ignored` | 200 | 4 | 11 | 185 | 185 | 179 | 163 | 0.9676 |
| `eg_blinkx0` | EG-BLINKX0 | `eg_duty_half` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_resetdc` | EG-RESETDC | `eg_duty_half` | 200 | 0 | 0 | 200 | 152 | 152 | 0 | 1.0 |
| `eg_startwin` | EG-STARTWIN | `eg_first_pulse` | 200 | 0 | 0 | 200 | 176 | 176 | 176 | 1.0 |
| `eg_period` | EG-PERIOD | `eg_period` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_dc0` | EG-DC0 | `eg_min_pulse` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_phase` | EG-PHASE | `eg_phase_ignored` | 200 | 0 | 0 | 200 | 179 | 179 | 179 | 1.0 |
| `eg_settlewin` | EG-SETTLEWIN | `eg_duty_half` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_silent0` | EG-SILENT | `eg_stuck0` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_silent1` | EG-SILENT | `eg_stuck1` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_ctl_duty` | control | `eg_duty_half` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_blindstart_en` | M-IGNORED | `m_en_ignored` | 200 | 0 | 0 | 200 | 200 | 200 | 200 | 1.0 |
| `m_blindstart_fp` | M-IGNORED | `m_first_pulse` | 200 | 0 | 0 | 200 | 184 | 155 | 155 | 0.8424 |
| `m_fullcycle` | M-FULLCYCLE | `m_fullcycle` | 200 | 0 | 0 | 200 | 200 | 200 | 200 | 1.0 |
| `m_late_start` | refuted:late-start | `m_late_start` | 200 | 0 | 3 | 197 | 197 | 196 | 160 | 0.9949 |
| `m_resetdc` | M-RESETDC | `m_stuck0` | 200 | 0 | 0 | 200 | 151 | 0 | 0 | 0.0 |
| `m_blink_small` | M-BLINKSMALL | `m_duty_half` | 200 | 0 | 0 | 200 | 198 | 198 | 0 | 1.0 |
| `m_blink_small_s0` | M-BLINKSMALL | `m_stuck0` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `m_ctl_blink_large` | control | `m_duty_half` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_ctl_duty` | control | `m_duty_half` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_ctl_phase` | control | `m_phase_ignored` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_ctl_stuck0` | control | `m_stuck0` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_firstact_late` | M-FIRSTACT | `m_first_missing` | 200 | 0 | 0 | 200 | 200 | 192 | 192 | 0.96 |
| `m_resync` | M-RESYNC | `m_blink_short` | 200 | 0 | 0 | 200 | 110 | 78 | 78 | 0.7091 |
| `m_ctl_en_ignored_late` | boundary probe | `m_en_ignored` | 200 | 0 | 158 | 42 | 42 | 25 | 25 | 0.5952 |
| `m_subbeat` | refuted:M-SUBBEAT | `m_extra_reg` | 200 | 0 | 0 | 200 | 200 | 200 | 200 | 1.0 |
| `m_ctl_subbeat_div0` | control | `m_extra_reg` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_start_restart` | M-START | `m_restart` | 200 | 0 | 0 | 200 | 200 | 105 | 105 | 0.525 |

| Control | Checker models | Defines | Depth | Expected | Result | Wall s | OK |
|---|---|---|---|---|---|---|---|
| `ctl_eg_period_live` | live | PLAIN_ONLY ORACLE_EG X_UNOBSERVED X_BLINKX0 X_RESETDC REQ_PERIOD | 44 | reached | reached, step 35 | 120 | True |
| `ctl_eg_period_nofilter` | build/formal/esc_control_models | PLAIN_ONLY ORACLE_EG X_UNOBSERVED X_BLINKX0 X_RESETDC REQ_PERIOD | 44 | unreached | unreached, unreached through step 43 | 230 | True |
| `ctl_m_ignored_live` | live | PLAIN_ONLY HONEST_START X_RESETDC X_UNOBSERVED REQ_IGNORED | 48 | reached | reached, step 40 | 48 | True |
| `ctl_m_ignored_nowindow` | build/formal/esc_control_models | PLAIN_ONLY HONEST_START X_RESETDC X_UNOBSERVED REQ_IGNORED | 48 | unreached | unreached, unreached through step 47 | 35 | True |

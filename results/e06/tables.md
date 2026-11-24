## Stage table

| Stage | Top | Version | RTL | Defines | Parameters | Depth | Solver | Status | Wall (s) | Covers reached / unreached | Witness kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `b1_e` | `pg_conf_rtl` | eg | eg | CHECKER_EG | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 326.4 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b1_m` | `pg_conf_rtl` | master | master | - | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 334.0 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b1r_e` | `pg_conf_rtl` | eg | eg | PDA0 CHECKER_EG | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 40.9 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b1r_m` | `pg_conf_rtl` | master | master | PDA0 | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 40.9 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b2_e` | `pg_conf_rtl` | eg | eg | X_IDLE_EDGE CHECKER_EG | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 294.4 | 1 / 5 | VACUITY WITNESS: 1 |
| `b2_m` | `pg_conf_rtl` | master | master | X_IDLE_EDGE | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 289.3 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b2b_m` | `pg_conf_rtl` | master | master | X_IDLE_EDGE | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 MIN_AGENT=14 | 47 | yices | DONE | 142.8 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b3_e` | `pg_conf_rtl` | eg | eg | X_IDLE_EDGE X_AGENT_LATE CHECKER_EG | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 377.9 | 1 / 5 | VACUITY WITNESS: 1 |
| `b3_m` | `pg_conf_rtl` | master | master | X_IDLE_EDGE X_AGENT_LATE | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 358.9 | 1 / 5 | VACUITY WITNESS: 1 |
| `b4_e` | `pg_conf_rtl` | eg | eg | REG_RANGE CHECKER_EG | MAX_PREDIV=1 MAX_LEN=3 MAX_REPS=1 END=61 | 63 | yices | DONE | 921.6 | 1 / 5 | VACUITY WITNESS: 1 |
| `b4_m` | `pg_conf_rtl` | master | master | REG_RANGE | MAX_PREDIV=1 MAX_LEN=3 MAX_REPS=1 END=61 | 63 | yices | DONE | 1053.1 | 1 / 5 | VACUITY WITNESS: 1 |
| `b4c_e` | `pg_conf_rtl` | eg | e06_ctl_bit_order_e | REG_RANGE CHECKER_EG | MAX_PREDIV=1 MAX_LEN=3 MAX_REPS=1 END=61 | 63 | yices | DONE | 111.3 | 4 / 2 | ORACLE WITNESS: 1; REJECTION, SPEC VIOLATION BY RTL: 1; VACUITY WITNESS: 1 |
| `b4c_m` | `pg_conf_rtl` | master | e06_ctl_bit_order_m | REG_RANGE | MAX_PREDIV=1 MAX_LEN=3 MAX_REPS=1 END=61 | 63 | yices | DONE | 195.7 | 4 / 2 | ORACLE WITNESS: 1; REJECTION, SPEC VIOLATION BY RTL: 1; VACUITY WITNESS: 1 |
| `b5_e` | `pg_conf_rtl` | eg | eg | X_IDLE_EDGE X_AGENT_LATE CHECKER_EG | MAX_PREDIV=3 MAX_LEN=1 MAX_REPS=0 END=45 | 47 | yices | DONE | 157.4 | 1 / 5 | VACUITY WITNESS: 1 |
| `b5_m` | `pg_conf_rtl` | master | master | X_IDLE_EDGE X_AGENT_LATE | MAX_PREDIV=3 MAX_LEN=1 MAX_REPS=0 END=45 | 47 | yices | DONE | 383.4 | 1 / 5 | VACUITY WITNESS: 1 |
| `c1_e_reg` | `pg_conf_free` | eg | - | REG_RANGE CHECKER_EG | END=26 | 28 | yices | DONE | 232.2 | 42 / 73 | CONFIRMED ESCAPE: 31; CONTROL WITNESS: 2 |
| `c1_e_reg_lb` | `pg_conf_free` | eg | - | REG_RANGE LAT0 CHECKER_EG | END=26 | 28 | yices | DONE | 91.0 | 41 / 74 | CONFIRMED ESCAPE: 30; CONTROL WITNESS: 2 |
| `c1_m_reg` | `pg_conf_free` | master | - | REG_RANGE | END=26 | 28 | yices | DONE | 328.0 | 38 / 77 | CONFIRMED ESCAPE: 27; CONTROL WITNESS: 2 |
| `c1_m_reg_lb` | `pg_conf_free` | master | - | REG_RANGE LAT0 | END=26 | 28 | yices | DONE | 142.5 | 37 / 78 | CONFIRMED ESCAPE: 26; CONTROL WITNESS: 2 |
| `c1n_e_reg` | `pg_conf_free` | eg | - | REG_RANGE NORACE CHECKER_EG | END=28 | 30 | yices | DONE | 349.4 | 42 / 73 | CONFIRMED ESCAPE: 31; CONTROL WITNESS: 2 |
| `c1n_e_reg_lb` | `pg_conf_free` | eg | - | REG_RANGE NORACE LAT0 CHECKER_EG | END=28 | 30 | yices | DONE | 150.9 | 41 / 74 | CONFIRMED ESCAPE: 30; CONTROL WITNESS: 2 |
| `c1n_m_reg` | `pg_conf_free` | master | - | REG_RANGE NORACE | END=28 | 30 | yices | DONE | 372.5 | 38 / 77 | CONFIRMED ESCAPE: 27; CONTROL WITNESS: 2 |
| `c1n_m_reg_lb` | `pg_conf_free` | master | - | REG_RANGE NORACE LAT0 | END=28 | 30 | yices | DONE | 153.1 | 37 / 78 | CONFIRMED ESCAPE: 26; CONTROL WITNESS: 2 |
| `c2_e` | `pg_conf_free` | eg | - | CHECKER_EG | END=26 | 28 | yices | DONE | 381.7 | 42 / 73 | CONFIRMED ESCAPE: 31; CONTROL WITNESS: 2 |
| `c2_m` | `pg_conf_free` | master | - | - | END=26 | 28 | yices | DONE | 543.5 | 38 / 77 | CONFIRMED ESCAPE: 27; CONTROL WITNESS: 2 |
| `c2n_e` | `pg_conf_free` | eg | - | NORACE CHECKER_EG | END=26 | 28 | yices | DONE | 347.3 | 42 / 73 | CONFIRMED ESCAPE: 31; CONTROL WITNESS: 2 |
| `c2n_m` | `pg_conf_free` | master | - | NORACE | END=26 | 28 | yices | DONE | 566.9 | 38 / 77 | CONFIRMED ESCAPE: 27; CONTROL WITNESS: 2 |
| `c3_e` | `pg_conf_free` | eg | - | CFG_INTRACE NO_NOMINAL CHECKER_EG | MAX_REPS=0 END=32 | 34 | yices | DONE | 95.3 | 24 / 35 | CONFIRMED ESCAPE: 21; CONTROL WITNESS: 2 |
| `c3_m` | `pg_conf_free` | master | - | CFG_INTRACE NO_NOMINAL | MAX_REPS=0 END=32 | 34 | yices | DONE | 137.5 | 23 / 36 | CONFIRMED ESCAPE: 20; CONTROL WITNESS: 2 |
| `c4_e` | `pg_conf_free` | eg | - | NODONE REG_RANGE CHECKER_EG | END=14 | 16 | yices | DONE | 4.4 | 2 / 1 | ACCEPTED WITHOUT COMPARE (NOT AN ESCAPE): 1; CONTROL WITNESS: 1 |
| `c4_m` | `pg_conf_free` | master | - | NODONE REG_RANGE | END=14 | 16 | yices | DONE | 6.6 | 2 / 1 | ACCEPTED WITHOUT COMPARE (NOT AN ESCAPE): 1; CONTROL WITNESS: 1 |
| `c5_e_reg` | `pg_conf_free` | eg | - | REG_RANGE NORACE NO_NOMINAL CHECKER_EG | MAX_LEN=3 MIN_LEN=2 END=42 | 44 | yices | DONE | 591.3 | 24 / 35 | CONFIRMED ESCAPE: 21; CONTROL WITNESS: 2 |
| `c5_m_reg` | `pg_conf_free` | master | - | REG_RANGE NORACE NO_NOMINAL | MAX_LEN=3 MIN_LEN=2 END=42 | 44 | yices | DONE | 353.1 | 22 / 37 | CONFIRMED ESCAPE: 19; CONTROL WITNESS: 2 |
| `cc_e` | `pg_conf_free` | eg | - | REG_RANGE NORACE NO_NOMINAL CHECKER_EG | END=26 | 28 | yices | DONE | 124.6 | 24 / 35 | CONFIRMED ESCAPE: 11; CONTROL WITNESS: 2; NOT CONFIRMED: 10 |
| `cc_m` | `pg_conf_free` | master | - | REG_RANGE NORACE NO_NOMINAL | END=26 | 28 | yices | DONE | 168.7 | 22 / 37 | CONFIRMED ESCAPE: 7; CONTROL WITNESS: 2; NOT CONFIRMED: 12 |
| `cx_e_reg` | `pg_conf_free` | eg | - | REG_RANGE NORACE REST_ONLY CHECKER_EG | XMASK=56'h007a07260f0c1c END=28 | 30 | yices | DONE | 77.5 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_e_reg_lb` | `pg_conf_free` | eg | - | REG_RANGE NORACE REST_ONLY LAT0 CHECKER_EG | XMASK=56'h007a07260f0c1c END=28 | 30 | yices | DONE | 24.9 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_m_reg` | `pg_conf_free` | master | - | REG_RANGE NORACE REST_ONLY | XMASK=56'h007a04260f0c1c END=28 | 30 | yices | DONE | 84.0 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_m_reg_lb` | `pg_conf_free` | master | - | REG_RANGE NORACE REST_ONLY LAT0 | XMASK=56'h007a04260f0c1c END=28 | 30 | yices | DONE | 24.3 | 2 / 1 | CONTROL WITNESS: 2 |

## B stages: covers

| Stage | c_reject | c_reject_clean | c_vac | c_few | c_specviol | c_specviol_lb | Rejection witness |
|---|---|---|---|---|---|---|---|
| `b1_e` | step 20 | unreached | step 25 | unreached | unreached | unreached | CONFIRMED FALSE ALARM; cfg polarity=0 inact_pcl=1 inact_pda=1 len=0 reps=0 prediv=0 data=0x0; agent line 10; RTL identical=True; port rejects=True; UVM REJECT n_compared=1 order_ok=True; spec=[]; `b1_e_trace0.txt` |
| `b1_m` | step 20 | unreached | step 25 | unreached | unreached | unreached | CONFIRMED FALSE ALARM; cfg polarity=0 inact_pcl=1 inact_pda=1 len=0 reps=0 prediv=0 data=0x2; agent line 12; RTL identical=True; port rejects=True; UVM REJECT n_compared=1 order_ok=True; spec=[]; `b1_m_trace0.txt` |
| `b1r_e` | step 20 | unreached | step 25 | unreached | unreached | unreached | CONFIRMED FALSE ALARM; cfg polarity=0 inact_pcl=1 inact_pda=0 len=0 reps=0 prediv=0 data=0x3; agent line 10; RTL identical=True; port rejects=True; UVM REJECT n_compared=1 order_ok=True; spec=[]; `b1r_e_trace0.txt` |
| `b1r_m` | step 20 | unreached | step 25 | unreached | unreached | unreached | CONFIRMED FALSE ALARM; cfg polarity=0 inact_pcl=1 inact_pda=0 len=0 reps=0 prediv=0 data=0x1; agent line 12; RTL identical=True; port rejects=True; UVM REJECT n_compared=1 order_ok=True; spec=[]; `b1r_m_trace0.txt` |
| `b2_e` | unreached | unreached | step 25 | unreached | unreached | unreached | - |
| `b2_m` | step 21 | unreached | step 25 | unreached | unreached | unreached | CONFIRMED FALSE ALARM; cfg polarity=1 inact_pcl=1 inact_pda=1 len=0 reps=0 prediv=0 data=0x100000002; agent line 13; RTL identical=True; port rejects=True; UVM REJECT n_compared=1 order_ok=True; spec=[]; `b2_m_trace0.txt` |
| `b2b_m` | step 22 | unreached | step 27 | unreached | unreached | unreached | CONFIRMED FALSE ALARM; cfg polarity=1 inact_pcl=1 inact_pda=0 len=0 reps=0 prediv=0 data=0x1; agent line 14; RTL identical=True; port rejects=True; UVM REJECT n_compared=1 order_ok=True; spec=[]; `b2b_m_trace0.txt` |
| `b3_e` | unreached | unreached | step 25 | unreached | unreached | unreached | - |
| `b3_m` | unreached | unreached | step 25 | unreached | unreached | unreached | - |
| `b4_e` | unreached | unreached | step 25 | unreached | unreached | unreached | - |
| `b4_m` | unreached | unreached | step 25 | unreached | unreached | unreached | - |
| `b4c_e` | step 22 | unreached | step 25 | unreached | step 17 | step 17 | REJECTION, SPEC VIOLATION BY RTL; cfg polarity=1 inact_pcl=0 inact_pda=0 len=1 reps=0 prediv=0 data=0xa; agent line 10; RTL identical=True; port rejects=True; UVM REJECT n_compared=1 order_ok=True; spec=['REQ-04', 'REQ-10', 'REQ-11']; `b4c_e_trace1.txt` |
| `b4c_m` | step 22 | unreached | step 25 | unreached | step 17 | step 17 | REJECTION, SPEC VIOLATION BY RTL; cfg polarity=1 inact_pcl=0 inact_pda=0 len=1 reps=0 prediv=0 data=0x9; agent line 12; RTL identical=True; port rejects=True; UVM REJECT n_compared=1 order_ok=True; spec=['REQ-01', 'REQ-02', 'REQ-13']; `b4c_m_trace1.txt` |
| `b5_e` | unreached | unreached | step 25 | unreached | unreached | unreached | - |
| `b5_m` | unreached | unreached | step 25 | unreached | unreached | unreached | - |

## C stage `c1_e_reg` (eg; REG_RANGE CHECKER_EG; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | True | step 17, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace31.txt` | `c1_e_reg_trace30.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace24.txt` | `c1_e_reg_trace19.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace25.txt` | `c1_e_reg_trace22.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace26.txt` | `c1_e_reg_trace18.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace27.txt` | `c1_e_reg_trace21.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace6.txt` | `c1_e_reg_trace6.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace4.txt` | `c1_e_reg_trace4.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace7.txt` | `c1_e_reg_trace7.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 5 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace17.txt` | `c1_e_reg_trace12.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | True | step 13, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace23.txt` | `c1_e_reg_trace15.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace14.txt` | `c1_e_reg_trace8.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace5.txt` | `c1_e_reg_trace5.txt` |
| IDLE_WAIT | 13 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace28.txt` | `c1_e_reg_trace20.txt` |
| IDLE_POST | 11 | CONFIRMED ESCAPE | REQ-09 | 6 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace13.txt` | `c1_e_reg_trace11.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | True | - | `c1_e_reg_trace9.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace16.txt` | `c1_e_reg_trace10.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace0.txt` | `c1_e_reg_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | True | step 10, CONFIRMED ESCAPE, race=True, `c1_e_reg_trace2.txt` | `c1_e_reg_trace2.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace1.txt` | `c1_e_reg_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_e_reg_trace3.txt` | `c1_e_reg_trace3.txt` |

Unreached cells (36): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `c1_e_reg_lb` (eg; REG_RANGE LAT0 CHECKER_EG; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | True | step 17, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace30.txt` | `c1_e_reg_lb_trace29.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1_e_reg_lb_trace26.txt` | `c1_e_reg_lb_trace20.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace25.txt` | `c1_e_reg_lb_trace19.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=False, `c1_e_reg_lb_trace24.txt` | `c1_e_reg_lb_trace18.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace23.txt` | `c1_e_reg_lb_trace17.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace5.txt` | `c1_e_reg_lb_trace5.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace4.txt` | `c1_e_reg_lb_trace4.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace7.txt` | `c1_e_reg_lb_trace7.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-07 REQ-10 REQ-11 | 5 | 1 | True | True | - | `c1_e_reg_lb_trace12.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c1_e_reg_lb_trace22.txt` | `c1_e_reg_lb_trace16.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace13.txt` | `c1_e_reg_lb_trace8.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace6.txt` | `c1_e_reg_lb_trace6.txt` |
| IDLE_WAIT | 13 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace27.txt` | `c1_e_reg_lb_trace21.txt` |
| IDLE_POST | 11 | CONFIRMED ESCAPE | REQ-09 | 6 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=False, `c1_e_reg_lb_trace15.txt` | `c1_e_reg_lb_trace11.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | True | - | `c1_e_reg_lb_trace10.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1_e_reg_lb_trace14.txt` | `c1_e_reg_lb_trace9.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c1_e_reg_lb_trace0.txt` | `c1_e_reg_lb_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_e_reg_lb_trace2.txt` | `c1_e_reg_lb_trace2.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_e_reg_lb_trace1.txt` | `c1_e_reg_lb_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | True | step 10, CONFIRMED ESCAPE, race=True, `c1_e_reg_lb_trace3.txt` | `c1_e_reg_lb_trace3.txt` |

Unreached cells (36): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `c1_m_reg` (master; REG_RANGE; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | True | step 17, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace27.txt` | `c1_m_reg_trace26.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace23.txt` | `c1_m_reg_trace18.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace25.txt` | `c1_m_reg_trace19.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace22.txt` | `c1_m_reg_trace17.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace24.txt` | `c1_m_reg_trace16.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace6.txt` | `c1_m_reg_trace6.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace7.txt` | `c1_m_reg_trace7.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1_m_reg_trace5.txt` | `c1_m_reg_trace5.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 4 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace14.txt` | `c1_m_reg_trace11.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c1_m_reg_trace20.txt` | `c1_m_reg_trace12.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 6 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1_m_reg_trace15.txt` | `c1_m_reg_trace8.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1_m_reg_trace4.txt` | `c1_m_reg_trace4.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | True | - | `c1_m_reg_trace9.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=True, `c1_m_reg_trace13.txt` | `c1_m_reg_trace10.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c1_m_reg_trace0.txt` | `c1_m_reg_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_m_reg_trace3.txt` | `c1_m_reg_trace3.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_m_reg_trace2.txt` | `c1_m_reg_trace2.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_m_reg_trace1.txt` | `c1_m_reg_trace1.txt` |

Unreached cells (38): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `c1_m_reg_lb` (master; REG_RANGE LAT0; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | False | step 17, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace26.txt` | `c1_m_reg_lb_trace25.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1_m_reg_lb_trace22.txt` | `c1_m_reg_lb_trace16.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1_m_reg_lb_trace20.txt` | `c1_m_reg_lb_trace15.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace23.txt` | `c1_m_reg_lb_trace17.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace21.txt` | `c1_m_reg_lb_trace18.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace5.txt` | `c1_m_reg_lb_trace5.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace4.txt` | `c1_m_reg_lb_trace4.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace7.txt` | `c1_m_reg_lb_trace7.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 | 5 | 1 | True | True | - | `c1_m_reg_lb_trace11.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | True | step 13, CONFIRMED ESCAPE, race=False, `c1_m_reg_lb_trace19.txt` | `c1_m_reg_lb_trace14.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1_m_reg_lb_trace12.txt` | `c1_m_reg_lb_trace8.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace6.txt` | `c1_m_reg_lb_trace6.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | True | - | `c1_m_reg_lb_trace10.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace13.txt` | `c1_m_reg_lb_trace9.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c1_m_reg_lb_trace0.txt` | `c1_m_reg_lb_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_m_reg_lb_trace2.txt` | `c1_m_reg_lb_trace2.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1_m_reg_lb_trace1.txt` | `c1_m_reg_lb_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | True | step 10, CONFIRMED ESCAPE, race=True, `c1_m_reg_lb_trace3.txt` | `c1_m_reg_lb_trace3.txt` |

Unreached cells (38): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `c1n_e_reg` (eg; REG_RANGE NORACE CHECKER_EG; DONE; unreached cells are empty up to step 29)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | False | step 17, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace31.txt` | `c1n_e_reg_trace30.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace26.txt` | `c1n_e_reg_trace21.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace29.txt` | `c1n_e_reg_trace23.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace27.txt` | `c1n_e_reg_trace22.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace28.txt` | `c1n_e_reg_trace18.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace5.txt` | `c1n_e_reg_trace5.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace6.txt` | `c1n_e_reg_trace6.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace4.txt` | `c1n_e_reg_trace4.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 5 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace17.txt` | `c1n_e_reg_trace9.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace20.txt` | `c1n_e_reg_trace13.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace15.txt` | `c1n_e_reg_trace8.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace11.txt` | `c1n_e_reg_trace11.txt` |
| IDLE_WAIT | 13 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace25.txt` | `c1n_e_reg_trace19.txt` |
| IDLE_POST | 11 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace16.txt` | `c1n_e_reg_trace12.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | False | - | `c1n_e_reg_trace7.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace14.txt` | `c1n_e_reg_trace10.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace0.txt` | `c1n_e_reg_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace3.txt` | `c1n_e_reg_trace3.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace2.txt` | `c1n_e_reg_trace2.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_e_reg_trace1.txt` | `c1n_e_reg_trace1.txt` |

Unreached cells (36): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 29, 'c_esc_rest': 9}.

## C stage `c1n_e_reg_lb` (eg; REG_RANGE NORACE LAT0 CHECKER_EG; DONE; unreached cells are empty up to step 29)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-13 | 7 | 1 | True | False | step 17, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace30.txt` | `c1n_e_reg_lb_trace29.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace24.txt` | `c1n_e_reg_lb_trace18.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace25.txt` | `c1n_e_reg_lb_trace19.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace23.txt` | `c1n_e_reg_lb_trace17.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace26.txt` | `c1n_e_reg_lb_trace20.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace9.txt` | `c1n_e_reg_lb_trace9.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace11.txt` | `c1n_e_reg_lb_trace11.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace8.txt` | `c1n_e_reg_lb_trace8.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-07 REQ-10 REQ-11 | 5 | 1 | True | False | - | `c1n_e_reg_lb_trace12.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace21.txt` | `c1n_e_reg_lb_trace13.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 5 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace16.txt` | `c1n_e_reg_lb_trace4.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace7.txt` | `c1n_e_reg_lb_trace7.txt` |
| IDLE_WAIT | 13 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace28.txt` | `c1n_e_reg_lb_trace22.txt` |
| IDLE_POST | 11 | CONFIRMED ESCAPE | REQ-09 | 6 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace15.txt` | `c1n_e_reg_lb_trace5.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | False | - | `c1n_e_reg_lb_trace10.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace14.txt` | `c1n_e_reg_lb_trace6.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace0.txt` | `c1n_e_reg_lb_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace2.txt` | `c1n_e_reg_lb_trace2.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace1.txt` | `c1n_e_reg_lb_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_e_reg_lb_trace3.txt` | `c1n_e_reg_lb_trace3.txt` |

Unreached cells (36): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 29, 'c_esc_rest': 9}.

## C stage `c1n_m_reg` (master; REG_RANGE NORACE; DONE; unreached cells are empty up to step 29)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | False | step 17, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace27.txt` | `c1n_m_reg_trace26.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace23.txt` | `c1n_m_reg_trace16.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace24.txt` | `c1n_m_reg_trace19.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace22.txt` | `c1n_m_reg_trace17.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace25.txt` | `c1n_m_reg_trace18.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace5.txt` | `c1n_m_reg_trace5.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace6.txt` | `c1n_m_reg_trace6.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace4.txt` | `c1n_m_reg_trace4.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 4 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace13.txt` | `c1n_m_reg_trace9.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace20.txt` | `c1n_m_reg_trace12.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 5 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace15.txt` | `c1n_m_reg_trace7.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace8.txt` | `c1n_m_reg_trace8.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | False | - | `c1n_m_reg_trace11.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace14.txt` | `c1n_m_reg_trace10.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace0.txt` | `c1n_m_reg_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace3.txt` | `c1n_m_reg_trace3.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace2.txt` | `c1n_m_reg_trace2.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_m_reg_trace1.txt` | `c1n_m_reg_trace1.txt` |

Unreached cells (38): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 29, 'c_esc_rest': 9}.

## C stage `c1n_m_reg_lb` (master; REG_RANGE NORACE LAT0; DONE; unreached cells are empty up to step 29)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | False | step 17, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace26.txt` | `c1n_m_reg_lb_trace25.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace23.txt` | `c1n_m_reg_lb_trace16.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace21.txt` | `c1n_m_reg_lb_trace19.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace20.txt` | `c1n_m_reg_lb_trace15.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace22.txt` | `c1n_m_reg_lb_trace18.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace7.txt` | `c1n_m_reg_lb_trace7.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace5.txt` | `c1n_m_reg_lb_trace5.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace8.txt` | `c1n_m_reg_lb_trace8.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 4 | 1 | True | False | - | `c1n_m_reg_lb_trace9.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace17.txt` | `c1n_m_reg_lb_trace12.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 5 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace13.txt` | `c1n_m_reg_lb_trace4.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace6.txt` | `c1n_m_reg_lb_trace6.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | False | - | `c1n_m_reg_lb_trace11.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace14.txt` | `c1n_m_reg_lb_trace10.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace0.txt` | `c1n_m_reg_lb_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace2.txt` | `c1n_m_reg_lb_trace2.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace1.txt` | `c1n_m_reg_lb_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c1n_m_reg_lb_trace3.txt` | `c1n_m_reg_lb_trace3.txt` |

Unreached cells (38): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 29, 'c_esc_rest': 9}.

## C stage `c2_e` (eg; CHECKER_EG; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | True | step 17, CONFIRMED ESCAPE, race=False, `c2_e_trace31.txt` | `c2_e_trace30.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c2_e_trace28.txt` | `c2_e_trace19.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c2_e_trace29.txt` | `c2_e_trace20.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c2_e_trace26.txt` | `c2_e_trace22.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c2_e_trace25.txt` | `c2_e_trace23.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c2_e_trace8.txt` | `c2_e_trace8.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c2_e_trace9.txt` | `c2_e_trace9.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2_e_trace7.txt` | `c2_e_trace7.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 6 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=False, `c2_e_trace17.txt` | `c2_e_trace12.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | True | step 13, CONFIRMED ESCAPE, race=True, `c2_e_trace18.txt` | `c2_e_trace16.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 6 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=True, `c2_e_trace15.txt` | `c2_e_trace4.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2_e_trace6.txt` | `c2_e_trace6.txt` |
| IDLE_WAIT | 13 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c2_e_trace27.txt` | `c2_e_trace21.txt` |
| IDLE_POST | 11 | CONFIRMED ESCAPE | REQ-09 | 6 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=True, `c2_e_trace14.txt` | `c2_e_trace5.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | True | - | `c2_e_trace11.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | True | step 12, CONFIRMED ESCAPE, race=True, `c2_e_trace13.txt` | `c2_e_trace10.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c2_e_trace0.txt` | `c2_e_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | True | step 10, CONFIRMED ESCAPE, race=True, `c2_e_trace3.txt` | `c2_e_trace3.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c2_e_trace1.txt` | `c2_e_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | True | step 10, CONFIRMED ESCAPE, race=True, `c2_e_trace2.txt` | `c2_e_trace2.txt` |

Unreached cells (36): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `c2_m` (master; ; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | True | step 17, CONFIRMED ESCAPE, race=False, `c2_m_trace27.txt` | `c2_m_trace26.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2_m_trace21.txt` | `c2_m_trace17.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c2_m_trace22.txt` | `c2_m_trace18.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c2_m_trace24.txt` | `c2_m_trace16.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | True | step 14, CONFIRMED ESCAPE, race=True, `c2_m_trace23.txt` | `c2_m_trace20.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c2_m_trace5.txt` | `c2_m_trace5.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c2_m_trace6.txt` | `c2_m_trace6.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c2_m_trace4.txt` | `c2_m_trace4.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 4 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2_m_trace14.txt` | `c2_m_trace11.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c2_m_trace19.txt` | `c2_m_trace15.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=True, `c2_m_trace13.txt` | `c2_m_trace10.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | True | step 11, CONFIRMED ESCAPE, race=True, `c2_m_trace7.txt` | `c2_m_trace7.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | True | - | `c2_m_trace8.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2_m_trace12.txt` | `c2_m_trace9.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c2_m_trace0.txt` | `c2_m_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | True | step 10, CONFIRMED ESCAPE, race=True, `c2_m_trace3.txt` | `c2_m_trace3.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c2_m_trace1.txt` | `c2_m_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | True | step 10, CONFIRMED ESCAPE, race=True, `c2_m_trace2.txt` | `c2_m_trace2.txt` |

Unreached cells (38): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `c2n_e` (eg; NORACE CHECKER_EG; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | False | step 17, CONFIRMED ESCAPE, race=False, `c2n_e_trace31.txt` | `c2n_e_trace30.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_e_trace24.txt` | `c2n_e_trace21.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_e_trace26.txt` | `c2n_e_trace18.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_e_trace27.txt` | `c2n_e_trace23.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_e_trace25.txt` | `c2n_e_trace19.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2n_e_trace11.txt` | `c2n_e_trace11.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2n_e_trace9.txt` | `c2n_e_trace9.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2n_e_trace10.txt` | `c2n_e_trace10.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 6 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2n_e_trace14.txt` | `c2n_e_trace12.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c2n_e_trace22.txt` | `c2n_e_trace15.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 6 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2n_e_trace16.txt` | `c2n_e_trace4.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2n_e_trace8.txt` | `c2n_e_trace8.txt` |
| IDLE_WAIT | 13 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_e_trace28.txt` | `c2n_e_trace20.txt` |
| IDLE_POST | 11 | CONFIRMED ESCAPE | REQ-09 | 6 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2n_e_trace17.txt` | `c2n_e_trace5.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | False | - | `c2n_e_trace7.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2n_e_trace13.txt` | `c2n_e_trace6.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c2n_e_trace0.txt` | `c2n_e_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c2n_e_trace2.txt` | `c2n_e_trace2.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c2n_e_trace1.txt` | `c2n_e_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c2n_e_trace3.txt` | `c2n_e_trace3.txt` |

Unreached cells (36): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `c2n_m` (master; NORACE; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | False | step 17, CONFIRMED ESCAPE, race=False, `c2n_m_trace27.txt` | `c2n_m_trace26.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_m_trace24.txt` | `c2n_m_trace19.txt` |
| CLK_WAIT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_m_trace22.txt` | `c2n_m_trace17.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_m_trace25.txt` | `c2n_m_trace18.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | step 14, CONFIRMED ESCAPE, race=False, `c2n_m_trace23.txt` | `c2n_m_trace16.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2n_m_trace10.txt` | `c2n_m_trace10.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2n_m_trace11.txt` | `c2n_m_trace11.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2n_m_trace9.txt` | `c2n_m_trace9.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 | 6 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2n_m_trace14.txt` | `c2n_m_trace7.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | step 13, CONFIRMED ESCAPE, race=False, `c2n_m_trace20.txt` | `c2n_m_trace15.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 6 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2n_m_trace12.txt` | `c2n_m_trace6.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | step 11, CONFIRMED ESCAPE, race=False, `c2n_m_trace8.txt` | `c2n_m_trace8.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | False | - | `c2n_m_trace4.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | step 12, CONFIRMED ESCAPE, race=False, `c2n_m_trace13.txt` | `c2n_m_trace5.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | step 9, CONFIRMED ESCAPE, race=False, `c2n_m_trace0.txt` | `c2n_m_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c2n_m_trace3.txt` | `c2n_m_trace3.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c2n_m_trace1.txt` | `c2n_m_trace1.txt` |
| DONE_WAIT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | step 10, CONFIRMED ESCAPE, race=False, `c2n_m_trace2.txt` | `c2n_m_trace2.txt` |

Unreached cells (38): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `c3_e` (eg; CFG_INTRACE NO_NOMINAL CHECKER_EG; DONE; unreached cells are empty up to step 33)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 28 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 18 | 1 | True | True | - | `c3_e_trace21.txt` |
| CLK_COLLECT | 25 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 15 | 1 | True | True | - | `c3_e_trace15.txt` |
| CLK_WAIT | 25 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 15 | 1 | True | True | - | `c3_e_trace17.txt` |
| DATA_COLLECT | 25 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 15 | 1 | True | False | - | `c3_e_trace18.txt` |
| DATA_WAIT | 25 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 15 | 1 | True | False | - | `c3_e_trace19.txt` |
| START_SAMPLED | 23 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 13 | 1 | True | True | - | `c3_e_trace8.txt` |
| START_COLLECT | 23 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 13 | 1 | True | False | - | `c3_e_trace13.txt` |
| START_WAIT | 23 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 | 13 | 1 | True | True | - | `c3_e_trace9.txt` |
| START_POST | 23 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-07 REQ-10 REQ-11 | 17 | 1 | True | False | - | `c3_e_trace11.txt` |
| END_WAIT | 24 | CONFIRMED ESCAPE | REQ-07 | 16 | 1 | True | True | - | `c3_e_trace14.txt` |
| END_POST | 23 | CONFIRMED ESCAPE | REQ-07 | 16 | 1 | True | False | - | `c3_e_trace10.txt` |
| IDLE_PRECFG | 21 | CONFIRMED ESCAPE | REQ-08 | 9 | 1 | True | False | - | `c3_e_trace2.txt` |
| IDLE_PREEN | 21 | CONFIRMED ESCAPE | REQ-08 | 11 | 1 | True | False | - | `c3_e_trace0.txt` |
| IDLE_WAIT | 25 | CONFIRMED ESCAPE | REQ-09 | 17 | 1 | True | True | - | `c3_e_trace16.txt` |
| IDLE_POST | 23 | CONFIRMED ESCAPE | REQ-09 | 17 | 1 | True | False | - | `c3_e_trace12.txt` |
| IDLE_AFTERDIS | 23 | CONFIRMED ESCAPE | REQ-09 | 20 | 1 | True | True | - | `c3_e_trace6.txt` |
| DIS_AFTERDIS | 23 | CONFIRMED ESCAPE | REQ-12 | 20 | 1 | True | True | - | `c3_e_trace7.txt` |
| DONE_PREEN | 21 | CONFIRMED ESCAPE | REQ-09 REQ-13 | 11 | 1 | True | False | - | `c3_e_trace1.txt` |
| DONE_SAMPLED | 22 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 13 | 1 | True | False | - | `c3_e_trace4.txt` |
| DONE_COLLECT | 22 | CONFIRMED ESCAPE | REQ-13 | 13 | 1 | True | True | - | `c3_e_trace5.txt` |
| DONE_WAIT | 22 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 13 | 1 | True | True | - | `c3_e_trace3.txt` |

Unreached cells (35): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 26, 'c_few': 33, 'c_esc_rest': 21}.

## C stage `c3_m` (master; CFG_INTRACE NO_NOMINAL; DONE; unreached cells are empty up to step 33)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 28 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 18 | 1 | True | True | - | `c3_m_trace20.txt` |
| CLK_COLLECT | 25 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 15 | 1 | True | False | - | `c3_m_trace16.txt` |
| CLK_WAIT | 26 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 16 | 1 | True | True | - | `c3_m_trace19.txt` |
| DATA_COLLECT | 25 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 15 | 1 | True | True | - | `c3_m_trace15.txt` |
| DATA_WAIT | 26 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 16 | 1 | True | True | - | `c3_m_trace18.txt` |
| START_SAMPLED | 23 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 13 | 1 | True | True | - | `c3_m_trace12.txt` |
| START_COLLECT | 23 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 13 | 1 | True | True | - | `c3_m_trace10.txt` |
| START_WAIT | 23 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 13 | 1 | True | True | - | `c3_m_trace11.txt` |
| START_POST | 23 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 17 | 1 | True | True | - | `c3_m_trace13.txt` |
| END_WAIT | 24 | CONFIRMED ESCAPE | REQ-07 | 16 | 1 | True | True | - | `c3_m_trace14.txt` |
| END_POST | 23 | CONFIRMED ESCAPE | REQ-07 | 17 | 1 | True | False | - | `c3_m_trace9.txt` |
| IDLE_PRECFG | 21 | CONFIRMED ESCAPE | REQ-09 | 10 | 1 | True | False | - | `c3_m_trace1.txt` |
| IDLE_PREEN | 22 | CONFIRMED ESCAPE | REQ-08 | 12 | 1 | True | True | - | `c3_m_trace6.txt` |
| IDLE_AFTERDIS | 23 | CONFIRMED ESCAPE | REQ-09 | 20 | 1 | True | False | - | `c3_m_trace7.txt` |
| DIS_AFTERDIS | 23 | CONFIRMED ESCAPE | REQ-12 | 20 | 1 | True | False | - | `c3_m_trace8.txt` |
| DONE_PRECFG | 21 | CONFIRMED ESCAPE | REQ-09 REQ-13 | 11 | 1 | True | False | - | `c3_m_trace2.txt` |
| DONE_PREEN | 21 | CONFIRMED ESCAPE | REQ-13 | 12 | 1 | True | True | - | `c3_m_trace0.txt` |
| DONE_SAMPLED | 22 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 13 | 1 | True | True | - | `c3_m_trace3.txt` |
| DONE_COLLECT | 22 | CONFIRMED ESCAPE | REQ-13 | 13 | 1 | True | False | - | `c3_m_trace5.txt` |
| DONE_WAIT | 22 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 13 | 1 | True | True | - | `c3_m_trace4.txt` |

Unreached cells (36): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 26, 'c_few': 33, 'c_esc_rest': 21}.

## C stage `c5_e_reg` (eg; REG_RANGE NORACE NO_NOMINAL CHECKER_EG; DONE; unreached cells are empty up to step 43)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | False | - | `c5_e_reg_trace17.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 3 | 1 | True | False | - | `c5_e_reg_trace6.txt` |
| CLK_WAIT | 15 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 5 | 1 | True | False | - | `c5_e_reg_trace15.txt` |
| DATA_SAMPLED | 17 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 7 | 1 | True | False | - | `c5_e_reg_trace20.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `c5_e_reg_trace7.txt` |
| DATA_WAIT | 15 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 5 | 1 | True | False | - | `c5_e_reg_trace14.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | - | `c5_e_reg_trace5.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | - | `c5_e_reg_trace3.txt` |
| START_WAIT | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 | 6 | 1 | True | False | - | `c5_e_reg_trace18.txt` |
| START_POST | 15 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 9 | 1 | True | False | - | `c5_e_reg_trace11.txt` |
| END_WAIT | 16 | CONFIRMED ESCAPE | REQ-07 | 8 | 1 | True | False | - | `c5_e_reg_trace16.txt` |
| END_POST | 15 | CONFIRMED ESCAPE | REQ-07 | 8 | 1 | True | False | - | `c5_e_reg_trace9.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | - | `c5_e_reg_trace4.txt` |
| IDLE_WAIT | 17 | CONFIRMED ESCAPE | REQ-09 | 9 | 1 | True | False | - | `c5_e_reg_trace19.txt` |
| IDLE_POST | 15 | CONFIRMED ESCAPE | REQ-09 | 9 | 1 | True | False | - | `c5_e_reg_trace10.txt` |
| IDLE_AFTERDIS | 15 | CONFIRMED ESCAPE | REQ-09 | 12 | 1 | True | False | - | `c5_e_reg_trace13.txt` |
| DIS_AFTERDIS | 15 | CONFIRMED ESCAPE | REQ-12 | 12 | 1 | True | False | - | `c5_e_reg_trace12.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | - | `c5_e_reg_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | - | `c5_e_reg_trace2.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | - | `c5_e_reg_trace1.txt` |
| DONE_WAIT | 14 | CONFIRMED ESCAPE | REQ-13 | 5 | 1 | True | False | - | `c5_e_reg_trace8.txt` |

Unreached cells (35): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 18, 'c_few': 43, 'c_esc_rest': 9}.

## C stage `c5_m_reg` (master; REG_RANGE NORACE NO_NOMINAL; DONE; unreached cells are empty up to step 43)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 6 | 1 | True | False | - | `c5_m_reg_trace17.txt` |
| CLK_COLLECT | 13 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `c5_m_reg_trace6.txt` |
| CLK_WAIT | 15 | CONFIRMED ESCAPE | REQ-01 REQ-02 | 5 | 1 | True | False | - | `c5_m_reg_trace13.txt` |
| DATA_SAMPLED | 17 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 7 | 1 | True | False | - | `c5_m_reg_trace18.txt` |
| DATA_COLLECT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `c5_m_reg_trace7.txt` |
| DATA_WAIT | 15 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 5 | 1 | True | False | - | `c5_m_reg_trace14.txt` |
| START_SAMPLED | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | - | `c5_m_reg_trace5.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | - | `c5_m_reg_trace3.txt` |
| START_WAIT | 16 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 8 | 1 | True | False | - | `c5_m_reg_trace16.txt` |
| START_POST | 15 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 8 | 1 | True | False | - | `c5_m_reg_trace12.txt` |
| END_WAIT | 16 | CONFIRMED ESCAPE | REQ-07 | 8 | 1 | True | False | - | `c5_m_reg_trace15.txt` |
| END_POST | 15 | CONFIRMED ESCAPE | REQ-07 | 8 | 1 | True | False | - | `c5_m_reg_trace11.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | - | `c5_m_reg_trace4.txt` |
| IDLE_AFTERDIS | 15 | CONFIRMED ESCAPE | REQ-09 | 12 | 1 | True | False | - | `c5_m_reg_trace9.txt` |
| DIS_AFTERDIS | 15 | CONFIRMED ESCAPE | REQ-12 | 12 | 1 | True | False | - | `c5_m_reg_trace10.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | - | `c5_m_reg_trace0.txt` |
| DONE_SAMPLED | 10 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-10 REQ-13 | 1 | 1 | True | False | - | `c5_m_reg_trace2.txt` |
| DONE_COLLECT | 10 | CONFIRMED ESCAPE | REQ-13 | 1 | 1 | True | False | - | `c5_m_reg_trace1.txt` |
| DONE_WAIT | 14 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 REQ-13 | 5 | 1 | True | False | - | `c5_m_reg_trace8.txt` |

Unreached cells (37): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 18, 'c_few': 43, 'c_esc_rest': 9}.

## C stage `cc_e` (eg; REG_RANGE NORACE NO_NOMINAL CHECKER_EG; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | NOT CONFIRMED | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 6 | 1 | True | False | - | `cc_e_trace21.txt` |
| CLK_COLLECT | 13 | NOT CONFIRMED | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `cc_e_trace14.txt` |
| CLK_WAIT | 13 | NOT CONFIRMED | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `cc_e_trace17.txt` |
| DATA_SAMPLED | 14 | NOT CONFIRMED | REQ-03 REQ-04 REQ-05 REQ-06 | 4 | 1 | True | False | - | `cc_e_trace19.txt` |
| DATA_COLLECT | 13 | NOT CONFIRMED | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `cc_e_trace16.txt` |
| DATA_WAIT | 13 | NOT CONFIRMED | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `cc_e_trace18.txt` |
| START_SAMPLED | 11 | NOT CONFIRMED | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | - | `cc_e_trace8.txt` |
| START_COLLECT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | - | `cc_e_trace7.txt` |
| START_WAIT | 11 | CONFIRMED ESCAPE | REQ-04 REQ-10 REQ-11 | 1 | 1 | True | False | - | `cc_e_trace9.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-01 REQ-02 REQ-04 REQ-07 REQ-10 REQ-11 | 5 | 1 | True | False | - | `cc_e_trace11.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | - | `cc_e_trace13.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 6 | 1 | True | False | - | `cc_e_trace10.txt` |
| IDLE_PREEN | 11 | CONFIRMED ESCAPE | REQ-08 | 1 | 1 | True | False | - | `cc_e_trace6.txt` |
| IDLE_WAIT | 13 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | False | - | `cc_e_trace15.txt` |
| IDLE_POST | 11 | CONFIRMED ESCAPE | REQ-09 | 5 | 1 | True | False | - | `cc_e_trace12.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | False | - | `cc_e_trace4.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | - | `cc_e_trace5.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | - | `cc_e_trace0.txt` |
| DONE_SAMPLED | 10 | NOT CONFIRMED | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 REQ-13 | 1 | 1 | True | False | - | `cc_e_trace3.txt` |
| DONE_COLLECT | 10 | NOT CONFIRMED | REQ-13 | 1 | 1 | True | False | - | `cc_e_trace2.txt` |
| DONE_WAIT | 10 | NOT CONFIRMED | REQ-13 | 1 | 1 | True | False | - | `cc_e_trace1.txt` |

Unreached cells (35): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `cc_m` (master; REG_RANGE NORACE NO_NOMINAL; DONE; unreached cells are empty up to step 27)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | 16 | NOT CONFIRMED | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 6 | 1 | True | False | - | `cc_m_trace19.txt` |
| CLK_COLLECT | 13 | NOT CONFIRMED | REQ-01 REQ-02 | 3 | 1 | True | False | - | `cc_m_trace13.txt` |
| CLK_WAIT | 13 | NOT CONFIRMED | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `cc_m_trace15.txt` |
| DATA_SAMPLED | 14 | NOT CONFIRMED | REQ-03 REQ-04 REQ-05 REQ-06 | 4 | 1 | True | False | - | `cc_m_trace17.txt` |
| DATA_COLLECT | 13 | NOT CONFIRMED | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `cc_m_trace14.txt` |
| DATA_WAIT | 13 | CONFIRMED ESCAPE | REQ-03 REQ-04 REQ-05 REQ-06 | 3 | 1 | True | False | - | `cc_m_trace16.txt` |
| START_SAMPLED | 11 | NOT CONFIRMED | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | - | `cc_m_trace9.txt` |
| START_COLLECT | 11 | NOT CONFIRMED | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | - | `cc_m_trace8.txt` |
| START_WAIT | 11 | NOT CONFIRMED | REQ-01 REQ-02 REQ-10 | 1 | 1 | True | False | - | `cc_m_trace10.txt` |
| START_POST | 11 | CONFIRMED ESCAPE | REQ-04 REQ-07 REQ-10 REQ-11 | 6 | 1 | True | False | - | `cc_m_trace7.txt` |
| END_WAIT | 12 | CONFIRMED ESCAPE | REQ-07 | 4 | 1 | True | False | - | `cc_m_trace12.txt` |
| END_POST | 11 | CONFIRMED ESCAPE | REQ-07 | 6 | 1 | True | False | - | `cc_m_trace6.txt` |
| IDLE_PREEN | 11 | NOT CONFIRMED | REQ-08 | 1 | 1 | True | False | - | `cc_m_trace11.txt` |
| IDLE_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-09 | 8 | 1 | True | False | - | `cc_m_trace4.txt` |
| DIS_AFTERDIS | 11 | CONFIRMED ESCAPE | REQ-12 | 8 | 1 | True | False | - | `cc_m_trace5.txt` |
| DONE_PREEN | 9 | CONFIRMED ESCAPE | REQ-13 | 0 | 1 | True | False | - | `cc_m_trace0.txt` |
| DONE_SAMPLED | 10 | NOT CONFIRMED | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 REQ-13 | 1 | 1 | True | False | - | `cc_m_trace3.txt` |
| DONE_COLLECT | 10 | NOT CONFIRMED | REQ-13 | 1 | 1 | True | False | - | `cc_m_trace2.txt` |
| DONE_WAIT | 10 | NOT CONFIRMED | REQ-13 | 1 | 1 | True | False | - | `cc_m_trace1.txt` |

Unreached cells (37): CLK_PRECFG, CLK_PREEN, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_AFTERDIS, IDLE_PRECFG, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DONE_PRECFG, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 27, 'c_esc_rest': 9}.

## C stage `cx_e_reg` (eg; REG_RANGE NORACE REST_ONLY CHECKER_EG; DONE; unreached cells are empty up to step 29)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|

Unreached cells (56): CLK_PRECFG, CLK_PREEN, CLK_SAMPLED, CLK_COLLECT, CLK_WAIT, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_COLLECT, DATA_WAIT, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_SAMPLED, START_COLLECT, START_WAIT, START_POST, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_WAIT, END_POST, END_AFTERDIS, IDLE_PRECFG, IDLE_PREEN, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, IDLE_AFTERDIS, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DIS_AFTERDIS, DONE_PRECFG, DONE_PREEN, DONE_SAMPLED, DONE_COLLECT, DONE_WAIT, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 29, 'c_esc_rest': None}.

## C stage `cx_e_reg_lb` (eg; REG_RANGE NORACE REST_ONLY LAT0 CHECKER_EG; DONE; unreached cells are empty up to step 29)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|

Unreached cells (56): CLK_PRECFG, CLK_PREEN, CLK_SAMPLED, CLK_COLLECT, CLK_WAIT, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_COLLECT, DATA_WAIT, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_SAMPLED, START_COLLECT, START_WAIT, START_POST, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_WAIT, END_POST, END_AFTERDIS, IDLE_PRECFG, IDLE_PREEN, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, IDLE_AFTERDIS, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DIS_AFTERDIS, DONE_PRECFG, DONE_PREEN, DONE_SAMPLED, DONE_COLLECT, DONE_WAIT, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 29, 'c_esc_rest': None}.

## C stage `cx_m_reg` (master; REG_RANGE NORACE REST_ONLY; DONE; unreached cells are empty up to step 29)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|

Unreached cells (56): CLK_PRECFG, CLK_PREEN, CLK_SAMPLED, CLK_COLLECT, CLK_WAIT, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_COLLECT, DATA_WAIT, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_SAMPLED, START_COLLECT, START_WAIT, START_POST, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_WAIT, END_POST, END_AFTERDIS, IDLE_PRECFG, IDLE_PREEN, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, IDLE_AFTERDIS, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DIS_AFTERDIS, DONE_PRECFG, DONE_PREEN, DONE_SAMPLED, DONE_COLLECT, DONE_WAIT, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 29, 'c_esc_rest': None}.

## C stage `cx_m_reg_lb` (master; REG_RANGE NORACE REST_ONLY LAT0; DONE; unreached cells are empty up to step 29)

| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |
|---|---|---|---|---|---|---|---|---|---|

Unreached cells (56): CLK_PRECFG, CLK_PREEN, CLK_SAMPLED, CLK_COLLECT, CLK_WAIT, CLK_POST, CLK_AFTERDIS, DATA_PRECFG, DATA_PREEN, DATA_SAMPLED, DATA_COLLECT, DATA_WAIT, DATA_POST, DATA_AFTERDIS, START_PRECFG, START_PREEN, START_SAMPLED, START_COLLECT, START_WAIT, START_POST, START_AFTERDIS, END_PRECFG, END_PREEN, END_SAMPLED, END_COLLECT, END_WAIT, END_POST, END_AFTERDIS, IDLE_PRECFG, IDLE_PREEN, IDLE_SAMPLED, IDLE_COLLECT, IDLE_WAIT, IDLE_POST, IDLE_AFTERDIS, DIS_PRECFG, DIS_PREEN, DIS_SAMPLED, DIS_COLLECT, DIS_WAIT, DIS_POST, DIS_AFTERDIS, DONE_PRECFG, DONE_PREEN, DONE_SAMPLED, DONE_COLLECT, DONE_WAIT, DONE_POST, DONE_AFTERDIS, OTHER_PRECFG, OTHER_PREEN, OTHER_SAMPLED, OTHER_COLLECT, OTHER_WAIT, OTHER_POST, OTHER_AFTERDIS.

Controls: {'c_clean': 14, 'c_few': 29, 'c_esc_rest': None}.

## Mutants

| Mutant | Mechanism | Version | n | Activated | Spec-violating (default) | Spec-violating (LAT_OPEN=0) | Baseline spec-violating | Baseline rejected | UVM accept / reject (lag 0) | Escapes (default) | Escapes (LAT_OPEN=0) | master lag 2: accept / reject / escapes | REQ ids |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pcl_period` | K2 | master | 200 | 200 | 164 | 189 | 0 | 0 | 200 / 0 | 164 | 189 | 200 / 0 / 164 | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 REQ-13 |
| `pcl_period` | K2 | eg | 200 | 200 | 167 | 190 | 0 | 0 | 200 / 0 | 167 | 190 | - | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 REQ-13 |
| `pcl_first_half` | K2 | master | 200 | 127 | 32 | 47 | 0 | 0 | 200 / 0 | 32 | 47 | 200 / 0 / 32 | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 REQ-13 |
| `pcl_first_half` | K2 | eg | 200 | 140 | 43 | 65 | 0 | 0 | 200 / 0 | 43 | 65 | - | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 REQ-13 |
| `pda_half` | K1 | master | 200 | 200 | 197 | 197 | 0 | 0 | 200 / 0 | 197 | 197 | 200 / 0 / 197 | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 |
| `pda_half` | K1 | eg | 200 | 200 | 195 | 195 | 0 | 0 | 200 / 0 | 195 | 195 | - | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 |
| `pda_glitch` | K1 | master | 200 | 127 | 115 | 127 | 0 | 0 | 200 / 0 | 115 | 127 | 200 / 0 / 115 | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 |
| `pda_glitch` | K1 | eg | 200 | 140 | 128 | 140 | 0 | 0 | 200 / 0 | 128 | 140 | - | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 |
| `extra_rep` | K3 | master | 200 | 200 | 158 | 189 | 0 | 0 | 200 / 0 | 158 | 189 | 200 / 0 / 158 | REQ-07 |
| `extra_rep` | K3 | eg | 200 | 200 | 161 | 192 | 0 | 0 | 200 / 0 | 161 | 192 | - | REQ-07 REQ-09 |
| `pda_idle_inv` | K1 | master | 200 | 200 | 200 | 200 | 0 | 0 | 200 / 0 | 200 | 200 | 200 / 0 / 200 | REQ-08 |
| `pda_idle_inv` | K1 | eg | 200 | 200 | 200 | 200 | 0 | 0 | 200 / 0 | 200 | 200 | - | REQ-08 |
| `pcl_idle_end` | K3, K4 | master | 200 | 200 | 162 | 200 | 0 | 0 | 200 / 0 | 162 | 200 | 200 / 0 / 162 | REQ-07 |
| `pcl_idle_end` | K3, K4 | eg | 200 | 200 | 108 | 108 | 0 | 0 | 200 / 0 | 108 | 108 | - | REQ-07 |
| `pcl_idle_polarity` | K3 | master | 200 | 83 | 45 | 83 | 0 | 0 | 200 / 0 | 45 | 83 | 122 / 78 / 0 | REQ-07 |
| `pcl_idle_polarity` | K3 | eg | 200 | 92 | 0 | 0 | 0 | 0 | 200 / 0 | 0 | 0 | - |  |
| `done_early` | K5 | master | 200 | 200 | 200 | 200 | 0 | 0 | 152 / 48 | 152 | 152 | 152 / 48 / 152 | REQ-13 |
| `done_early` | K5 | eg | 200 | 200 | 200 | 200 | 0 | 0 | 154 / 46 | 154 | 154 | - | REQ-13 |
| `pda_after_dis` | K1 | master | 200 | 200 | 162 | 200 | 0 | 0 | 200 / 0 | 162 | 200 | 200 / 0 / 162 | REQ-12 |
| `pda_after_dis` | K1 | eg | 200 | 200 | 163 | 200 | 0 | 0 | 200 / 0 | 163 | 200 | - | REQ-12 |
| `ctl_bit_order` | control | master | 200 | 63 | 60 | 63 | 0 | 0 | 137 / 63 | 0 | 0 | 137 / 63 / 0 | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 REQ-13 |
| `ctl_bit_order` | control | eg | 200 | 63 | 56 | 63 | 0 | 0 | 137 / 63 | 0 | 0 | - | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 REQ-13 |
| `ctl_short` | control | master | 200 | 136 | 122 | 136 | 0 | 0 | 64 / 136 | 0 | 0 | 64 / 136 / 0 | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-13 |
| `ctl_short` | control | eg | 200 | 132 | 113 | 132 | 0 | 0 | 68 / 132 | 0 | 0 | - | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-13 |

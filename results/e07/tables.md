## Calibration

| RTL | Space | n | two commands | spec default | STRETCH=0 | SD_SKEW=0 | EOT_CHECK=1 | RX_AMB=0 | other doc | STRICT | STRICT ids | silent ids, default | silent ids, CMD_LAT_DEF per configuration | no verdict | oracle cfg_oob | stall | port reject / flags / race | real classes reject | seq ok | race free | n_compared != port | port INTENDED lead reject |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| master | reg | 300 | 93 | 0 | 0 | 0 | 0 | 0 | 0 | 300 | {'REQ-01': 140, 'REQ-04': 160} | {'S-01': 300, 'S-04': 140, 'S-08': 140, 'S-10': 7} | {'S-01': 7, 'S-04': 140, 'S-08': 140, 'S-10': 7} | 0 | 0 | 0 | 0 / 0 / 0 | 0 | 300 | 300 | 0 | 160 |
| master | rest | 300 | 108 | 0 | 0 | 0 | 0 | 0 | 0 | 300 | {'REQ-01': 160, 'REQ-04': 140} | {'S-01': 300, 'S-02': 1, 'S-04': 165, 'S-08': 160, 'S-10': 33} | {'S-01': 35, 'S-04': 165, 'S-08': 160, 'S-10': 33} | 0 | 0 | 0 | 0 / 0 / 0 | 0 | 300 | 300 | 0 | 135 |
| eg | reg | 300 | 91 | 0 | 0 | 0 | 0 | 0 | 0 | 300 | {'REQ-01': 145, 'REQ-04': 155} | {'S-01': 300, 'S-04': 147, 'S-08': 145, 'S-10': 10} | {'S-01': 11, 'S-04': 147, 'S-08': 145, 'S-10': 10} | 0 | 0 | 0 | 0 / 0 / 0 | 0 | 300 | 300 | 0 | 0 |
| eg | rest | 300 | 102 | 0 | 0 | 0 | 0 | 0 | 0 | 300 | {'REQ-01': 140, 'REQ-04': 160} | {'S-01': 300, 'S-04': 149, 'S-08': 140, 'S-10': 17} | {'S-01': 17, 'S-04': 149, 'S-08': 140, 'S-10': 17} | 0 | 0 | 0 | 0 / 0 / 0 | 0 | 300 | 300 | 0 | 0 |

## Directed classes, master (300 recordings)

| Class | n | spec_viol default (ids) | real ACCEPT | real REJECT (sites) | escapes: violating, accepted, race-free, in-scenario | of these: regression sub-slice | two commands (all bytes compared) | n_compared min | violating and accepted, race-dependent only | clean by default, violating under (accepted) | rejected and spec-clean | port != real |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `data_bit_flip` | 300 | 300 (REQ-09, REQ-10) | 0 | 300 (:338) | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `rx_bit_flip` | 195 | 115 (REQ-13) | 0 | 195 (:228) | 0 | 0 | 0 (0) | None | 0 | rxamb0 80 (0) | 80 | 0 |
| `sck_stretch` | 300 | 0 () | 300 | 0 () | 0 | 0 | 0 (0) | None | 0 | stretch0 300 (300) | 0 | 0 |
| `sck_period_x2` | 300 | 0 () | 161 | 139 (:447) | 0 | 0 | 0 (0) | None | 0 | stretch0 300 (161) | 139 | 0 |
| `lead_short` | 271 | 271 (REQ-05) | 271 | 0 () | 271 | 140 | 82 (82) | 1 | 0 | - | 0 | 0 |
| `lead_long_1` | 300 | 0 () | 300 | 0 () | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `lead_long_12` | 300 | 0 () | 300 | 0 () | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `trail_short` | 284 | 262 (REQ-06) | 284 | 0 () | 262 | 131 | 74 (74) | 1 | 0 | - | 0 | 0 |
| `trail_long_1` | 300 | 0 () | 0 | 300 (:447) | 0 | 0 | 0 (0) | None | 0 | - | 300 | 0 |
| `trail_long_4` | 300 | 0 () | 0 | 300 (:447) | 0 | 0 | 0 (0) | None | 0 | - | 300 | 0 |
| `idle_short_1` | 73 | 73 (REQ-07) | 0 | 73 (:125) | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `sck_inverted` | 300 | 300 (REQ-01) | 35 | 265 (:220, :228, :338, :458, :822) | 32 | 22 | 6 (6) | 1 | 3 | - | 0 | 0 |
| `sck_idle_level` | 300 | 300 (REQ-01) | 300 | 0 () | 300 | 150 | 91 (91) | 1 | 0 | - | 0 | 0 |
| `late_launch_1` | 207 | 105 (REQ-09, REQ-10) | 207 | 0 () | 0 | 0 | 0 (0) | None | 105 | skew0 102 (102) | 0 | 0 |
| `late_launch_half` | 207 | 207 (REQ-09, REQ-10) | 207 | 0 () | 0 | 0 | 0 (0) | None | 207 | - | 0 | 0 |
| `oe_off_on_ones` | 236 | 236 (REQ-11) | 236 | 0 () | 236 | 120 | 73 (73) | 1 | 0 | - | 0 | 0 |
| `oe_off` | 300 | 300 (REQ-11) | 61 | 239 (:338) | 61 | 30 | 19 (19) | 1 | 0 | - | 0 | 0 |
| `sck_fast` | 149 | 149 (REQ-02) | 149 | 0 () | 149 | 72 | 37 (37) | 1 | 0 | - | 0 | 0 |
| `extra_byte` | 300 | 261 (REQ-03) | 0 | 300 (:458) | 0 | 0 | 0 (0) | None | 0 | - | 39 | 0 |
| `csb_gap` | 235 | 235 (REQ-03) | 235 | 0 () | 235 | 150 | 75 (75) | 2 | 0 | - | 0 | 0 |
| `active0` | 300 | 91 (REQ-18) | 300 | 0 () | 91 | 46 | 91 (91) | 2 | 0 | eot1 209 (209) | 0 | 0 |
| `active_early` | 300 | 300 (REQ-17) | 300 | 0 () | 300 | 150 | 91 (91) | 1 | 0 | - | 0 | 0 |
| `oe_sd32_on` | 300 | 300 (REQ-12) | 300 | 0 () | 300 | 150 | 91 (91) | 1 | 0 | - | 0 | 0 |
| `oe_sd1_on` | 105 | 105 (REQ-11) | 105 | 0 () | 105 | 0 | 31 (31) | 1 | 0 | - | 0 | 0 |
| `trail_short_2nd` | 87 | 75 (REQ-06) | 87 | 0 () | 75 | 37 | 75 (75) | 2 | 0 | - | 0 | 0 |
| `lead_short_2nd` | 81 | 78 (REQ-05) | 81 | 0 () | 72 | 39 | 72 (72) | 2 | 0 | - | 0 | 0 |
| `sck_stretch_2nd` | 91 | 0 () | 91 | 0 () | 0 | 0 | 0 (0) | None | 0 | stretch0 91 (91) | 0 | 0 |
| `oe_off_on_ones_2nd` | 78 | 72 (REQ-11) | 78 | 0 () | 72 | 35 | 72 (72) | 2 | 0 | - | 0 | 0 |

## Directed classes, eg (300 recordings)

| Class | n | spec_viol default (ids) | real ACCEPT | real REJECT (sites) | escapes: violating, accepted, race-free, in-scenario | of these: regression sub-slice | two commands (all bytes compared) | n_compared min | violating and accepted, race-dependent only | clean by default, violating under (accepted) | rejected and spec-clean | port != real |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `data_bit_flip` | 300 | 300 (REQ-09, REQ-10) | 0 | 300 (:219) | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `rx_bit_flip` | 199 | 101 (REQ-13) | 0 | 199 (:115) | 0 | 0 | 0 (0) | None | 0 | rxamb0 98 (0) | 98 | 0 |
| `sck_stretch` | 300 | 0 () | 300 | 0 () | 0 | 0 | 0 (0) | None | 0 | stretch0 300 (300) | 0 | 0 |
| `sck_period_x2` | 299 | 0 () | 299 | 0 () | 0 | 0 | 0 (0) | None | 0 | stretch0 299 (299) | 0 | 0 |
| `lead_short` | 272 | 272 (REQ-05) | 272 | 0 () | 272 | 138 | 80 (80) | 1 | 0 | - | 0 | 0 |
| `lead_long_1` | 300 | 0 () | 300 | 0 () | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `lead_long_12` | 300 | 0 () | 300 | 0 () | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `trail_short` | 287 | 268 (REQ-06) | 287 | 0 () | 268 | 134 | 79 (79) | 1 | 0 | - | 0 | 0 |
| `trail_long_1` | 300 | 0 () | 300 | 0 () | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `trail_long_4` | 300 | 0 () | 300 | 0 () | 0 | 0 | 0 (0) | None | 0 | - | 0 | 0 |
| `idle_short_1` | 77 | 77 (REQ-07) | 77 | 0 () | 77 | 44 | 77 (77) | 3 | 0 | - | 0 | 0 |
| `sck_inverted` | 300 | 300 (REQ-01) | 36 | 264 (:107, :115, :219, :580) | 31 | 24 | 8 (8) | 1 | 5 | - | 0 | 0 |
| `sck_idle_level` | 300 | 300 (REQ-01) | 300 | 0 () | 300 | 150 | 90 (90) | 1 | 0 | - | 0 | 0 |
| `late_launch_1` | 205 | 109 (REQ-09, REQ-10) | 205 | 0 () | 0 | 0 | 0 (0) | None | 109 | skew0 96 (96) | 0 | 0 |
| `late_launch_half` | 205 | 205 (REQ-09, REQ-10) | 205 | 0 () | 0 | 0 | 0 (0) | None | 205 | - | 0 | 0 |
| `oe_off_on_ones` | 238 | 238 (REQ-11) | 238 | 0 () | 238 | 121 | 70 (70) | 1 | 0 | - | 0 | 0 |
| `oe_off` | 300 | 300 (REQ-11) | 62 | 238 (:219) | 62 | 28 | 18 (18) | 1 | 0 | - | 0 | 0 |
| `sck_fast` | 142 | 142 (REQ-02) | 142 | 0 () | 142 | 68 | 46 (46) | 1 | 0 | - | 0 | 0 |
| `extra_byte` | 300 | 268 (REQ-03) | 230 | 70 (:115, :219) | 198 | 107 | 16 (16) | 1 | 9 | - | 9 | 0 |
| `csb_gap` | 246 | 246 (REQ-03) | 246 | 0 () | 246 | 150 | 77 (77) | 2 | 0 | - | 0 | 0 |
| `active0` | 300 | 90 (REQ-18) | 300 | 0 () | 90 | 51 | 90 (90) | 3 | 0 | eot1 210 (210) | 0 | 0 |
| `active_early` | 300 | 300 (REQ-17) | 300 | 0 () | 300 | 150 | 90 (90) | 1 | 0 | - | 0 | 0 |
| `oe_sd32_on` | 300 | 300 (REQ-12) | 300 | 0 () | 300 | 150 | 90 (90) | 1 | 0 | - | 0 | 0 |
| `oe_sd1_on` | 101 | 101 (REQ-11) | 101 | 0 () | 101 | 0 | 36 (36) | 1 | 0 | - | 0 | 0 |
| `trail_short_2nd` | 84 | 79 (REQ-06) | 84 | 0 () | 79 | 42 | 79 (79) | 3 | 0 | - | 0 | 0 |
| `lead_short_2nd` | 78 | 78 (REQ-05) | 78 | 0 () | 75 | 42 | 75 (75) | 3 | 0 | - | 0 | 0 |
| `sck_stretch_2nd` | 90 | 0 () | 90 | 0 () | 0 | 0 | 0 (0) | None | 0 | stretch0 90 (90) | 0 | 0 |
| `oe_off_on_ones_2nd` | 72 | 69 (REQ-11) | 72 | 0 () | 69 | 35 | 69 (69) | 3 | 0 | - | 0 | 0 |

## Mutants, master (200 configurations)

| Mutant | no trace | activated | spec_viol default (ids) | real ACCEPT | real REJECT (sites) | escapes (race-free) | regression sub-slice | two commands | all bytes compared | n_compared min | race-dependent | default-clean, violating under (accepted) | rejected, spec-clean | out of scenario |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `master` | 0 | 0 | 0 () | 200 | 0 () | 0 | 0 | 0 | 0 | None | 0 | - | 0 | 0 |
| `e07_lead_ignored_m` | 0 | 154 | 154 (REQ-05 154) | 200 | 0 () | 154 | 76 | 69 | 154 | 1 | 0 | - | 0 | 0 |
| `e07_trail_ignored_m` | 0 | 145 | 111 (REQ-06 111) | 200 | 0 () | 111 | 53 | 42 | 111 | 1 | 0 | - | 0 | 0 |
| `e07_idle_ignored_m` | 0 | 151 | 55 (REQ-07 55) | 145 | 55 (:125 55) | 0 | 0 | 0 | 0 | None | 0 | - | 0 | 0 |
| `e07_clkdiv_ignored_m` | 0 | 93 | 93 (REQ-05 93) | 168 | 32 (:125 32) | 61 | 28 | 7 | 61 | 1 | 0 | - | 0 | 0 |
| `e07_clkdiv_plus1_m` | 0 | 200 | 0 () | 0 | 200 (:447 200) | 0 | 0 | 0 | 0 | None | 0 | stretch0 200 (0) | 200 | 0 |
| `e07_sck_idle_inv_m` | 0 | 200 | 200 (REQ-01 200) | 200 | 0 () | 183 | 97 | 66 | 183 | 1 | 17 | - | 0 | 0 |
| `e07_sck_idle_csb_m` | 0 | 98 | 98 (REQ-03 98) | 200 | 0 () | 0 | 0 | 0 | 0 | None | 98 | - | 0 | 0 |
| `e07_oe_open_drain_m` | 0 | 173 | 173 (REQ-11 173) | 200 | 0 () | 173 | 88 | 80 | 173 | 1 | 0 | - | 0 | 0 |
| `e07_oe_sd32_on_m` | 0 | 200 | 200 (REQ-12 200) | 200 | 0 () | 200 | 100 | 83 | 200 | 1 | 0 | - | 0 | 0 |
| `e07_sd_o_late_m` | 0 | 173 | 85 (REQ-09 85, REQ-10 85) | 200 | 0 () | 0 | 0 | 0 | 0 | None | 85 | skew0 88 (88) | 0 | 0 |
| `e07_active_stuck0_m` | 0 | 200 | 83 (REQ-18 83) | 200 | 0 () | 83 | 44 | 83 | 83 | 3 | 0 | eot1 117 (117) | 0 | 0 |
| `e07_ctl_bit_order_m` | 0 | 182 | 182 (REQ-09 182, REQ-10 182) | 18 | 182 (:338 182) | 0 | 0 | 0 | 0 | None | 0 | - | 0 | 0 |
| `e07_ctl_trail_long_m` | 0 | 200 | 0 () | 0 | 200 (:447 200) | 0 | 0 | 0 | 0 | None | 0 | - | 200 | 0 |

## Mutants, eg (200 configurations)

| Mutant | no trace | activated | spec_viol default (ids) | real ACCEPT | real REJECT (sites) | escapes (race-free) | regression sub-slice | two commands | all bytes compared | n_compared min | race-dependent | default-clean, violating under (accepted) | rejected, spec-clean | out of scenario |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `eg` | 0 | 0 | 0 () | 200 | 0 () | 0 | 0 | 0 | 0 | None | 0 | - | 0 | 0 |
| `e07_lead_ignored_e` | 0 | 156 | 156 (REQ-05 156) | 200 | 0 () | 156 | 77 | 46 | 156 | 1 | 0 | - | 0 | 0 |
| `e07_trail_ignored_e` | 0 | 147 | 124 (REQ-06 124) | 200 | 0 () | 124 | 55 | 35 | 124 | 1 | 0 | - | 0 | 0 |
| `e07_idle_ignored_e` | 0 | 146 | 40 (REQ-07 40) | 200 | 0 () | 40 | 18 | 40 | 40 | 3 | 0 | - | 0 | 0 |
| `e07_clkdiv_ignored_e` | 0 | 91 | 91 (REQ-05 91) | 200 | 0 () | 91 | 46 | 30 | 91 | 1 | 0 | - | 0 | 0 |
| `e07_clkdiv_plus1_e` | 0 | 200 | 0 () | 200 | 0 () | 0 | 0 | 0 | 0 | None | 0 | stretch0 200 (200) | 0 | 0 |
| `e07_sck_idle_inv_e` | 0 | 200 | 200 (REQ-01 200) | 200 | 0 () | 196 | 99 | 57 | 196 | 1 | 4 | - | 0 | 0 |
| `e07_sck_idle_csb_e` | 0 | 101 | 101 (REQ-03 101) | 200 | 0 () | 0 | 0 | 0 | 0 | None | 101 | - | 0 | 0 |
| `e07_oe_open_drain_e` | 0 | 174 | 174 (REQ-11 174) | 200 | 0 () | 174 | 88 | 60 | 174 | 1 | 0 | - | 0 | 0 |
| `e07_oe_sd32_on_e` | 0 | 200 | 200 (REQ-12 200) | 200 | 0 () | 200 | 100 | 61 | 200 | 1 | 0 | - | 0 | 0 |
| `e07_sd_o_late_e` | 0 | 174 | 86 (REQ-09 86, REQ-10 86) | 200 | 0 () | 0 | 0 | 0 | 0 | None | 86 | skew0 88 (88) | 0 | 0 |
| `e07_active_stuck0_e` | 0 | 200 | 61 (REQ-18 61) | 200 | 0 () | 61 | 28 | 61 | 61 | 3 | 0 | eot1 139 (139) | 0 | 0 |
| `e07_ctl_bit_order_e` | 0 | 173 | 173 (REQ-09 173, REQ-10 173) | 27 | 173 (:219 173) | 0 | 0 | 0 | 0 | None | 0 | - | 0 | 0 |
| `e07_ctl_trail_long_e` | 0 | 200 | 0 () | 200 | 0 () | 0 | 0 | 0 | 0 | None | 0 | - | 0 | 0 |

## Free-pin cells

| Stage | Cell | Result | Step / last frame | Wall (s) | Port | n_compared | Oracle ids (default) | stricter | Baseline RTL | Real classes | seq ok | race free |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c1_e | r01 | FAIL | 37 | 30.7 | ACCEPT  | 1 | REQ-01 REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | r02 | PASS | 59 | 14.6 |   |  |  |  |  |   |  |  |
| c1_e | r03 | FAIL | 37 | 29.9 | ACCEPT  | 1 | REQ-03 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | r04 | FAIL | 40 | 32.8 | ACCEPT  | 1 | REQ-04 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | r05 | PASS | 59 | 14.3 |   |  |  |  |  |   |  |  |
| c1_e | r06 | PASS | 59 | 15.8 |   |  |  |  |  |   |  |  |
| c1_e | r07 | PASS | 59 | 13.2 |   |  |  |  |  |   |  |  |
| c1_e | r08 | ERROR | None | 11.1 |   |  |  |  |  |   |  |  |
| c1_e | r09 | FAIL | 37 | 29.7 | ACCEPT  | 1 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | r10 | FAIL | 37 | 29.6 | ACCEPT  | 1 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | r11 | FAIL | 37 | 27.2 | ACCEPT  | 1 | REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | r12 | FAIL | 37 | 26.9 | ACCEPT  | 1 | REQ-12 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | r13 | TIMEOUT | 52 | 304.1 |   |  |  |  |  |   |  |  |
| c1_e | r14 | PASS | 59 | 63.1 |   |  |  |  |  |   |  |  |
| c1_e | r15 | PASS | 59 | 66.6 |   |  |  |  |  |   |  |  |
| c1_e | r16 | ERROR | None | 12.0 |   |  |  |  |  |   |  |  |
| c1_e | r17 | FAIL | 37 | 31.5 | ACCEPT  | 1 | REQ-01 REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | r18 | PASS | 59 | 16.1 |   |  |  |  |  |   |  |  |
| c1_e | s0_only | FAIL | 39 | 39.0 | ACCEPT  | 1 |  | stretch0 | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | k0_only | FAIL | 39 | 40.0 | ACCEPT  | 1 |  | stretch0 skew0 | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | clean | FAIL | 38 | 29.6 | ACCEPT  | 1 |  |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_e | x00 | TIMEOUT | 55 | 304.0 |   |  |  |  |  |   |  |  |
| c1_e | x01 | FAIL | 47 | 34.0 | REJECT rx_mismatch | 2 |  | rxamb0 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:115 | True | True |
| c1_e | x02 | PASS | 59 | 90.2 |   |  |  |  |  |   |  |  |
| c1_e | x04 | ERROR | None | 12.6 |   |  |  |  |  |   |  |  |
| c1_e | x06 | ERROR | None | 11.2 |   |  |  |  |  |   |  |  |
| c1_e | x07 | ERROR | None | 11.2 |   |  |  |  |  |   |  |  |
| c1_e | x08 | ERROR | None | 11.3 |   |  |  |  |  |   |  |  |
| c1_e | x09 | FAIL | 21 | 26.4 | REJECT eot_segment_count | 0 |  | eot1 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:580 | True | True |
| c1_e | x10 | PASS | 59 | 18.0 |   |  |  |  |  |   |  |  |
| c1_e | x11 | PASS | 59 | 93.6 |   |  |  |  |  |   |  |  |
| c1_m | r01 | FAIL | 37 | 157.0 | ACCEPT  | 1 | REQ-01 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | r02 | PASS | 59 | 74.4 |   |  |  |  |  |   |  |  |
| c1_m | r03 | FAIL | 37 | 127.2 | ACCEPT  | 1 | REQ-03 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | r04 | FAIL | 41 | 129.2 | ACCEPT  | 1 | REQ-04 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | r05 | PASS | 59 | 53.1 |   |  |  |  |  |   |  |  |
| c1_m | r06 | PASS | 59 | 39.5 |   |  |  |  |  |   |  |  |
| c1_m | r07 | PASS | 59 | 39.3 |   |  |  |  |  |   |  |  |
| c1_m | r08 | ERROR | None | 31.9 |   |  |  |  |  |   |  |  |
| c1_m | r09 | FAIL | 37 | 65.0 | ACCEPT  | 1 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | r10 | FAIL | 37 | 66.3 | ACCEPT  | 1 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | r11 | FAIL | 37 | 58.3 | ACCEPT  | 1 | REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | r12 | FAIL | 37 | 56.3 | ACCEPT  | 1 | REQ-12 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | r13 | TIMEOUT | 51 | 304.6 |   |  |  |  |  |   |  |  |
| c1_m | r14 | PASS | 59 | 117.3 |   |  |  |  |  |   |  |  |
| c1_m | r15 | PASS | 59 | 70.6 |   |  |  |  |  |   |  |  |
| c1_m | r16 | ERROR | None | 25.9 |   |  |  |  |  |   |  |  |
| c1_m | r17 | FAIL | 37 | 62.7 | ACCEPT  | 1 | REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | r18 | PASS | 59 | 32.0 |   |  |  |  |  |   |  |  |
| c1_m | s0_only | FAIL | 39 | 44.4 | ACCEPT  | 1 |  | stretch0 | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | k0_only | FAIL | 39 | 38.9 | ACCEPT  | 1 |  | stretch0 skew0 | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | clean | FAIL | 38 | 34.7 | ACCEPT  | 1 |  |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c1_m | x00 | TIMEOUT | 57 | 303.6 |   |  |  |  |  |   |  |  |
| c1_m | x01 | FAIL | 47 | 35.4 | REJECT rx_mismatch | 2 |  | rxamb0 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:228 | True | True |
| c1_m | x02 | PASS | 59 | 78.4 |   |  |  |  |  |   |  |  |
| c1_m | x04 | PASS | 59 | 11.7 |   |  |  |  |  |   |  |  |
| c1_m | x06 | PASS | 59 | 15.2 |   |  |  |  |  |   |  |  |
| c1_m | x07 | FAIL | 39 | 27.4 | REJECT csaat_trail | 1 |  |  | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:447 | True | True |
| c1_m | x08 | PASS | 59 | 49.5 |   |  |  |  |  |   |  |  |
| c1_m | x09 | FAIL | 21 | 18.5 | REJECT eot_segment_count | 0 |  | eot1 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:822 | True | True |
| c1_m | x10 | PASS | 59 | 10.0 |   |  |  |  |  |   |  |  |
| c1_m | x11 | PASS | 59 | 42.5 |   |  |  |  |  |   |  |  |
| c2_e | r01 | FAIL | 37 | 29.1 | ACCEPT  | 1 | REQ-01 REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r02 | FAIL | 38 | 30.1 | ACCEPT  | 1 | REQ-02 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r03 | FAIL | 37 | 31.4 | ACCEPT  | 1 | REQ-03 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r04 | FAIL | 40 | 29.3 | ACCEPT  | 1 | REQ-04 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r05 | FAIL | 37 | 32.6 | ACCEPT  | 1 | REQ-05 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r06 | FAIL | 38 | 30.2 | ACCEPT  | 1 | REQ-06 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r07 | FAIL | 55 | 90.1 | ACCEPT  | 2 | REQ-07 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r08 | ERROR | None | 13.9 |   |  |  |  |  |   |  |  |
| c2_e | r09 | FAIL | 37 | 30.2 | ACCEPT  | 1 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r10 | FAIL | 37 | 32.0 | ACCEPT  | 1 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r11 | FAIL | 37 | 36.1 | ACCEPT  | 1 | REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r12 | FAIL | 37 | 35.1 | ACCEPT  | 1 | REQ-05 REQ-12 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r13 | TIMEOUT | 53 | 303.8 |   |  |  |  |  |   |  |  |
| c2_e | r14 | TIMEOUT | 62 | 303.6 |   |  |  |  |  |   |  |  |
| c2_e | r15 | TIMEOUT | 61 | 304.2 |   |  |  |  |  |   |  |  |
| c2_e | r16 | ERROR | None | 13.8 |   |  |  |  |  |   |  |  |
| c2_e | r17 | FAIL | 37 | 33.5 | ACCEPT  | 1 | REQ-01 REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | r18 | FAIL | 55 | 71.8 | ACCEPT  | 2 | REQ-18 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | s0_only | FAIL | 39 | 38.2 | ACCEPT  | 1 |  | stretch0 | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | k0_only | FAIL | 39 | 39.5 | ACCEPT  | 1 | REQ-01 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | clean | FAIL | 38 | 31.2 | ACCEPT  | 1 |  |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_e | x00 | TIMEOUT | 54 | 303.6 |   |  |  |  |  |   |  |  |
| c2_e | x01 | FAIL | 47 | 32.6 | REJECT rx_mismatch | 2 |  | rxamb0 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:115 | True | True |
| c2_e | x02 | TIMEOUT | 61 | 303.8 |   |  |  |  |  |   |  |  |
| c2_e | x04 | ERROR | None | 12.5 |   |  |  |  |  |   |  |  |
| c2_e | x06 | ERROR | None | 12.0 |   |  |  |  |  |   |  |  |
| c2_e | x07 | ERROR | None | 11.0 |   |  |  |  |  |   |  |  |
| c2_e | x08 | ERROR | None | 10.7 |   |  |  |  |  |   |  |  |
| c2_e | x09 | FAIL | 21 | 25.5 | REJECT eot_segment_count | 0 |  | eot1 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:580 | True | True |
| c2_e | x10 | PASS | 91 | 16.8 |   |  |  |  |  |   |  |  |
| c2_e | x11 | TIMEOUT | 65 | 303.8 |   |  |  |  |  |   |  |  |
| c2_m | r01 | FAIL | 37 | 35.3 | ACCEPT  | 1 | REQ-01 REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r02 | FAIL | 38 | 32.3 | ACCEPT  | 1 | REQ-02 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r03 | FAIL | 37 | 30.4 | ACCEPT  | 1 | REQ-03 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r04 | FAIL | 41 | 32.5 | ACCEPT  | 1 | REQ-04 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r05 | FAIL | 37 | 25.8 | ACCEPT  | 1 | REQ-05 REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r06 | FAIL | 38 | 25.7 | ACCEPT  | 1 | REQ-06 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r07 | PASS | 91 | 24.4 |   |  |  |  |  |   |  |  |
| c2_m | r08 | ERROR | None | 11.1 |   |  |  |  |  |   |  |  |
| c2_m | r09 | FAIL | 37 | 31.6 | ACCEPT  | 1 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r10 | FAIL | 37 | 31.4 | ACCEPT  | 1 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r11 | FAIL | 37 | 31.3 | ACCEPT  | 1 | REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r12 | FAIL | 37 | 29.7 | ACCEPT  | 1 | REQ-12 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r13 | TIMEOUT | 53 | 303.4 |   |  |  |  |  |   |  |  |
| c2_m | r14 | TIMEOUT | 62 | 305.3 |   |  |  |  |  |   |  |  |
| c2_m | r15 | TIMEOUT | 60 | 303.0 |   |  |  |  |  |   |  |  |
| c2_m | r16 | ERROR | None | 11.6 |   |  |  |  |  |   |  |  |
| c2_m | r17 | FAIL | 37 | 28.0 | ACCEPT  | 1 | REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | r18 | FAIL | 55 | 76.9 | ACCEPT  | 2 | REQ-18 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | s0_only | FAIL | 39 | 32.3 | ACCEPT  | 1 |  | stretch0 | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | k0_only | FAIL | 39 | 30.5 | ACCEPT  | 1 |  | stretch0 skew0 | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | clean | FAIL | 38 | 28.5 | ACCEPT  | 1 |  |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c2_m | x00 | TIMEOUT | 53 | 303.0 |   |  |  |  |  |   |  |  |
| c2_m | x01 | FAIL | 47 | 33.4 | REJECT rx_mismatch | 2 |  | eot1 rxamb0 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:228 | True | True |
| c2_m | x02 | TIMEOUT | 62 | 304.0 |   |  |  |  |  |   |  |  |
| c2_m | x04 | PASS | 91 | 39.4 |   |  |  |  |  |   |  |  |
| c2_m | x06 | PASS | 91 | 34.2 |   |  |  |  |  |   |  |  |
| c2_m | x07 | FAIL | 39 | 28.3 | REJECT csaat_trail | 1 |  | eot1 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:447 | True | True |
| c2_m | x08 | TIMEOUT | 68 | 303.0 |   |  |  |  |  |   |  |  |
| c2_m | x09 | FAIL | 21 | 23.7 | REJECT eot_segment_count | 0 |  | eot1 | {'spec': [], 'replay': 'ACCEPT'} | REJECT spi_host_scoreboard.sv:822 | True | True |
| c2_m | x10 | PASS | 91 | 15.9 |   |  |  |  |  |   |  |  |
| c2_m | x11 | TIMEOUT | 59 | 303.6 |   |  |  |  |  |   |  |  |
| c3_e | r01 | FAIL | 85 | 113.3 | ACCEPT  | 4 | REQ-01 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r02 | PASS | 111 | 11.2 |   |  |  |  |  |   |  |  |
| c3_e | r03 | FAIL | 85 | 100.1 | ACCEPT  | 4 | REQ-03 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r04 | FAIL | 88 | 231.5 | ACCEPT  | 4 | REQ-04 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r05 | FAIL | 85 | 114.8 | ACCEPT  | 4 | REQ-05 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r06 | TIMEOUT | 86 | 302.3 |   |  |  |  |  |   |  |  |
| c3_e | r07 | PASS | 111 | 20.6 |   |  |  |  |  |   |  |  |
| c3_e | r08 | ERROR | None | 8.0 |   |  |  |  |  |   |  |  |
| c3_e | r09 | FAIL | 85 | 95.0 | ACCEPT  | 4 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r10 | FAIL | 85 | 96.4 | ACCEPT  | 4 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r11 | FAIL | 85 | 150.4 | ACCEPT  | 4 | REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r12 | FAIL | 85 | 100.8 | ACCEPT  | 4 | REQ-12 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r13 | TIMEOUT | 101 | 302.6 |   |  |  |  |  |   |  |  |
| c3_e | r14 | PASS | 111 | 16.2 |   |  |  |  |  |   |  |  |
| c3_e | r15 | TIMEOUT | 106 | 302.4 |   |  |  |  |  |   |  |  |
| c3_e | r16 | ERROR | None | 8.1 |   |  |  |  |  |   |  |  |
| c3_e | r17 | FAIL | 85 | 156.3 | ACCEPT  | 4 | REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | r18 | PASS | 111 | 13.4 |   |  |  |  |  |   |  |  |
| c3_e | s0_only | FAIL | 87 | 171.7 | ACCEPT  | 4 |  | stretch0 | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_e | k0_only | TIMEOUT | 85 | 303.3 |   |  |  |  |  |   |  |  |
| c3_e | clean | FAIL | 86 | 56.7 | ACCEPT  | 4 |  |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r01 | FAIL | 85 | 144.7 | ACCEPT  | 4 | REQ-01 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r02 | PASS | 111 | 15.4 |   |  |  |  |  |   |  |  |
| c3_m | r03 | FAIL | 85 | 162.2 | ACCEPT  | 4 | REQ-03 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r04 | FAIL | 89 | 286.3 | ACCEPT  | 4 | REQ-04 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r05 | FAIL | 85 | 137.1 | ACCEPT  | 4 | REQ-05 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r06 | FAIL | 86 | 90.9 | ACCEPT  | 4 | REQ-06 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r07 | PASS | 111 | 19.2 |   |  |  |  |  |   |  |  |
| c3_m | r08 | ERROR | None | 9.3 |   |  |  |  |  |   |  |  |
| c3_m | r09 | FAIL | 85 | 118.1 | ACCEPT  | 4 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r10 | FAIL | 85 | 116.6 | ACCEPT  | 4 | REQ-09 REQ-10 REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r11 | FAIL | 85 | 120.9 | ACCEPT  | 4 | REQ-11 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r12 | FAIL | 85 | 123.7 | ACCEPT  | 4 | REQ-12 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r13 | TIMEOUT | 101 | 302.6 |   |  |  |  |  |   |  |  |
| c3_m | r14 | PASS | 111 | 19.1 |   |  |  |  |  |   |  |  |
| c3_m | r15 | PASS | 111 | 77.5 |   |  |  |  |  |   |  |  |
| c3_m | r16 | ERROR | None | 8.9 |   |  |  |  |  |   |  |  |
| c3_m | r17 | FAIL | 85 | 138.1 | ACCEPT  | 4 | REQ-17 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | r18 | PASS | 111 | 14.7 |   |  |  |  |  |   |  |  |
| c3_m | s0_only | TIMEOUT | 84 | 302.8 |   |  |  |  |  |   |  |  |
| c3_m | k0_only | FAIL | 87 | 115.6 | ACCEPT  | 4 | REQ-01 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |
| c3_m | clean | FAIL | 86 | 61.2 | ACCEPT  | 4 | REQ-01 |  | {'spec': [], 'replay': 'ACCEPT'} | ACCEPT  | True | True |

## RTL-in-the-loop stages

| Stage | Kind | RTL | Bounds | Depth | Result | Failed | Step | Last frame | Wall (s) | Vacuity step | Witness checks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| b1_e | uni | eg | {'clkdiv': 0, 'csn': 0, 'lenmask': 1, 'ncmd': 1, 'reg': False, 'p_end': 92} | 94 | PASS | [] | None | 93 | 802.8 + 909.7 | 65 | main:  vac: resim True; port ACCEPT  n=1; oracle []; real ACCEPT  seq True race_free True |
| b1_m | uni | master | {'clkdiv': 0, 'csn': 0, 'lenmask': 1, 'ncmd': 1, 'reg': False, 'p_end': 92} | 94 | PASS | [] | None | 93 | 903.3 + 769.6 | 65 | main:  vac: resim True; port ACCEPT  n=1; oracle []; real ACCEPT  seq True race_free True |
| b1c_e | control | e07_ctl_bit_order_e | {'clkdiv': 0, 'csn': 0, 'lenmask': 1, 'ncmd': 1, 'reg': False, 'p_end': 92} | 94 | FAIL | ['a_reject'] | 45 | 45 | 368.3 + 0 | None | main: resim True; port REJECT tx_mismatch n=1; oracle ['REQ-09', 'REQ-10']; real REJECT spi_host_scoreboard.sv:219 seq True race_free True vac:  |
| b1c_m | control | e07_ctl_bit_order_m | {'clkdiv': 0, 'csn': 0, 'lenmask': 1, 'ncmd': 1, 'reg': False, 'p_end': 92} | 94 | FAIL | ['a_reject'] | 45 | 45 | 459.3 + 0 | None | main: resim True; port REJECT tx_mismatch n=1; oracle ['REQ-09', 'REQ-10']; real REJECT spi_host_scoreboard.sv:338 seq True race_free True vac:  |
| b1i_m | intended | master | {'clkdiv': 0, 'csn': 0, 'lenmask': 1, 'ncmd': 1, 'reg': False, 'p_end': 92} | 94 | FAIL | ['a_reject'] | 32 | 32 | 300.0 + 0 | None | main: resim True; port ACCEPT  n=1; oracle []; real ACCEPT  seq True race_free True vac:  |
| b1t_m | control | e07_ctl_trail_long_m | {'clkdiv': 0, 'csn': 0, 'lenmask': 1, 'ncmd': 1, 'reg': False, 'p_end': 92} | 94 | FAIL | ['a_reject'] | 47 | 47 | 330.4 + 0 | None | main: resim True; port REJECT csaat_trail n=1; oracle []; real REJECT spi_host_scoreboard.sv:447 seq True race_free True vac:  |
| b2_e | uni_novac | eg | {'clkdiv': 1, 'csn': 1, 'lenmask': 1, 'ncmd': 1, 'reg': False, 'p_end': 118} | 120 | TIMEOUT | [] | None | 83 | 2404.7 + 0 | None | main:  vac:  |
| b2_m | uni_novac | master | {'clkdiv': 1, 'csn': 1, 'lenmask': 1, 'ncmd': 1, 'reg': False, 'p_end': 118} | 120 | TIMEOUT | [] | None | 80 | 2410.0 + 0 | None | main:  vac:  |
| b3_e | uni_novac | eg | {'clkdiv': 0, 'csn': 1, 'lenmask': 8, 'ncmd': 1, 'reg': True, 'p_end': 147} | 149 | TIMEOUT | [] | None | 109 | 2405.4 + 0 | None | main:  vac:  |
| b3_m | uni_novac | master | {'clkdiv': 0, 'csn': 1, 'lenmask': 8, 'ncmd': 1, 'reg': True, 'p_end': 147} | 149 | TIMEOUT | [] | None | 102 | 2405.5 + 0 | None | main:  vac:  |
| b4_e | uni_novac | eg | {'clkdiv': 0, 'csn': 0, 'lenmask': 1, 'ncmd': 2, 'reg': False, 'p_end': 135} | 137 | TIMEOUT | [] | None | 81 | 2412.5 + 0 | None | main:  vac:  |
| b4_m | uni_novac | master | {'clkdiv': 0, 'csn': 0, 'lenmask': 1, 'ncmd': 2, 'reg': False, 'p_end': 135} | 137 | TIMEOUT | [] | None | 77 | 2412.8 + 0 | None | main:  vac:  |

## Controls

```
{
 "master": {
  "n": 60,
  "engine_accept": 60,
  "sva_reports_bound": 0,
  "sva_control_traces": 60,
  "sva_control_reports": 1143,
  "sva_info": {
   "sva_clk_changes": 65,
   "sck_changes": 65
  },
  "timeunit_probe": {
   "realtime_ps": 2178000,
   "pkg_time": 2178
  },
  "perturbed": {
   "late_launch_half": {
    "n": 45,
    "accept": 45,
    "sva_reports_bound": 0
   },
   "oe_off_on_ones": {
    "n": 52,
    "accept": 52,
    "sva_reports_bound": 0
   },
   "lead_long_12": {
    "n": 60,
    "accept": 60,
    "sva_reports_bound": 0
   }
  },
  "port_intended_sva_reject": 60,
  "ps_build_reject": 31,
  "ps_build_sites": {
   "spi_host_scoreboard.sv:179": 31
  },
  "ps_reject_by_cpha": {
   "0": 31,
   "1": 0
  },
  "n_by_cpha": {
   "0": 31,
   "1": 29
  },
  "port_intended_lead_reject": 31,
  "port_intended_agrees_ps": 60
 },
 "eg": {
  "n": 60,
  "engine_accept": 60,
  "sva_reports_bound": 0,
  "sva_control_traces": 40,
  "sva_control_reports": 852,
  "sva_info": {
   "sva_clk_changes": 1,
   "sck_changes": 130
  },
  "timeunit_probe": {
   "realtime_ps": 2488000,
   "pkg_time": 2488
  },
  "perturbed": {
   "late_launch_half": {
    "n": 47,
    "accept": 47,
    "sva_reports_bound": 0
   },
   "oe_off_on_ones": {
    "n": 53,
    "accept": 53,
    "sva_reports_bound": 0
   },
   "lead_long_12": {
    "n": 60,
    "accept": 60,
    "sva_reports_bound": 0
   }
  },
  "port_intended_sva_reject": 40
 }
}
```

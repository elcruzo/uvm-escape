## T1 Calibration (experiments A, B)

| Version | Class | Streams | Completed | Commands | Words | spec_viol | Silent ids (streams) | ERR_TAINT=0 / INST_SEQ_ONLY / FIPS_CONST spec_viol | Real classes ACCEPT / REJECT / TIMEOUT / INVALID | n_compared range | Port (exact) differs, unflagged | arb_idx != 0 lines |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| master | gram | 400 | 400 | 1785 | 4023 | 0 | {'S-01': 400} | 0 / 0 / 0 | 400 / 0 / 0 / 0 | [1, 65] | 0 | 0 |
| master | oog6 | 6 | 4 | 23 | 4 | 0 | {'S-01': 6, 'S-02': 2} | 0 / 0 / 0 | 0 / 6 / 0 / 0 | [1, 5] | 0 | 0 |
| master | oogv | 60 | 43 | 329 | 89 | 0 | {'S-01': 51, 'S-02': 17, 'S-08': 6} | 0 / 0 / 0 | 10 / 44 / 6 / 0 | [0, 12] | 0 | 0 |
| eg | gram | 400 | 400 | 1811 | 4405 | 0 | {'S-01': 400} | 0 / 0 / 0 | 400 / 0 / 0 / 0 | [1, 66] | 0 | 0 |
| eg | oog6 | 6 | 6 | 23 | 6 | 0 | {'S-01': 6, 'S-11': 1} | 0 / 0 / 0 | 1 / 4 / 1 / 0 | [1, 5] | 0 | 0 |
| eg | oogv | 60 | 60 | 329 | 134 | 0 | {'S-01': 60, 'S-08': 6, 'S-11': 6} | 0 / 0 / 0 | 8 / 41 / 11 / 0 | [1, 12] | 0 | 0 |

## T2 The six out-of-grammar streams

| Version | Stream | Acknowledgements (line, status) | Completed | spec ids | silent ids | Real classes | n_compared | Report | L3 errors | scn_oob |
|---|---|---|---|---|---|---|---|---|---|---|
| master | gen_first | [[4, 3], [66, 0], [144, 0], [152, 0]] | True | [] | ['S-01'] | REJECT | 1 | :643 Check failed cs_item[app].status == cmd_sts[app] (3 [0x3] vs 0 [0x0]) | 1 | [1, 0, 0] |
| master | second_ins | [[62, 0], [66, 3]] | False | [] | ['S-01', 'S-02'] | REJECT | 2 | :643 Check failed cs_item[app].status == cmd_sts[app] (3 [0x3] vs 0 [0x0]) | 1 | [1, 0, 0] |
| master | cmd_after_uni | [[62, 0], [70, 0], [74, 3]] | False | [] | ['S-01', 'S-02'] | REJECT | 3 | :643 Check failed cs_item[app].status == cmd_sts[app] (3 [0x3] vs 0 [0x0]) | 1 | [1, 0, 0] |
| master | reseed_interval_1 | [[62, 0], [140, 0], [144, 4], [152, 0]] | True | [] | ['S-01'] | REJECT | 4 | :643 Check failed cs_item[app].status == cmd_sts[app] (4 [0x4] vs 0 [0x0]) | 1 | [0, 0, 1] |
| master | invalid_acmd | [[62, 0], [66, 1], [144, 0], [152, 0]] | True | [] | ['S-01'] | REJECT | 5 | :643 Check failed cs_item[app].status == cmd_sts[app] (0 [0x0] vs 1 [0x1]) | 1 | [1, 0, 0] |
| master | glen_0 | [[62, 0], [66, 2], [144, 0], [152, 0]] | True | [] | ['S-01'] | REJECT | 5 | :643 Check failed cs_item[app].status == cmd_sts[app] (0 [0x0] vs 2 [0x2]) | 1 | [1, 0, 0] |
| eg | gen_first | [[4, 3], [72, 0], [161, 0], [228, 0]] | True | [] | ['S-01'] | REJECT | 1 | :629 Check failed cs_item[app].status == cmd_sts[app] (3 [0x3] vs 0 [0x0]) | 1 | [1, 0, 0] |
| eg | second_ins | [[68, 0], [72, 3], [161, 0]] | True | [] | ['S-01'] | TIMEOUT | 2 | - | 1 | [1, 0, 0] |
| eg | cmd_after_uni | [[68, 0], [134, 0], [138, 3], [206, 0]] | True | [] | ['S-01'] | ACCEPT | 4 | - | 1 | [1, 0, 0] |
| eg | reseed_interval_1 | [[68, 0], [157, 0], [161, 4], [228, 0]] | True | [] | ['S-01'] | REJECT | 4 | :629 Check failed cs_item[app].status == cmd_sts[app] (4 [0x4] vs 0 [0x0]) | 1 | [0, 0, 1] |
| eg | invalid_acmd | [[68, 0], [72, 1], [161, 0], [228, 0]] | True | [] | ['S-01'] | REJECT | 5 | :629 Check failed cs_item[app].status == cmd_sts[app] (0 [0x0] vs 1 [0x1]) | 1 | [1, 0, 0] |
| eg | glen_0 | [[68, 0], [105, 0], [193, 0], [260, 0]] | True | [] | ['S-01', 'S-11'] | REJECT | 4 | :660 Check failed cs_item[app].genbits_q[i] == prd_genbits_q[app][i] (7031166760385838089793657 | 0 | [1, 0, 0] |

## T3 Out-of-grammar variants by kind

| Version | Kind | n | REJECT | REJECT with silent ids within {S-01} | ACCEPT | TIMEOUT | Incomplete runs | Other silent ids |
|---|---|---|---|---|---|---|---|---|
| master | gen_first (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| master | second_ins (six) | 1 | 1 | 0 | 0 | 0 | 1 | {'S-02': 1} |
| master | cmd_after_uni (six) | 1 | 1 | 0 | 0 | 0 | 1 | {'S-02': 1} |
| master | reseed_interval_1 (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| master | invalid_acmd (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| master | glen_0 (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| master | gen_first | 6 | 2 | 2 | 4 | 0 | 4 | {'S-02': 4} |
| master | res_first | 6 | 3 | 0 | 0 | 3 | 3 | {'S-02': 3} |
| master | upd_first | 6 | 6 | 4 | 0 | 0 | 2 | {'S-02': 2} |
| master | uni_first | 6 | 0 | 0 | 6 | 0 | 0 | {'S-08': 6} |
| master | second_ins | 6 | 6 | 0 | 0 | 0 | 6 | {'S-02': 6} |
| master | cmd_after_uni | 6 | 3 | 1 | 0 | 3 | 2 | {'S-02': 2} |
| master | ri_small | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| master | invalid_acmd | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| master | glen_0 | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| master | second_ins_clen0 | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | gen_first (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| eg | second_ins (six) | 1 | 0 | 0 | 0 | 1 | 0 | {} |
| eg | cmd_after_uni (six) | 1 | 0 | 0 | 1 | 0 | 0 | {} |
| eg | reseed_interval_1 (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| eg | invalid_acmd (six) | 1 | 1 | 1 | 0 | 0 | 0 | {} |
| eg | glen_0 (six) | 1 | 1 | 0 | 0 | 0 | 0 | {'S-11': 1} |
| eg | gen_first | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | res_first | 6 | 1 | 1 | 0 | 5 | 0 | {} |
| eg | upd_first | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | uni_first | 6 | 0 | 0 | 6 | 0 | 0 | {'S-08': 6} |
| eg | second_ins | 6 | 3 | 3 | 0 | 3 | 0 | {} |
| eg | cmd_after_uni | 6 | 3 | 3 | 0 | 3 | 0 | {} |
| eg | ri_small | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | invalid_acmd | 6 | 6 | 6 | 0 | 0 | 0 | {} |
| eg | glen_0 | 6 | 4 | 0 | 2 | 0 | 0 | {'S-11': 6} |
| eg | second_ins_clen0 | 6 | 6 | 6 | 0 | 0 | 0 | {} |

## T4 Perturbation classes on real RTL traces (experiment C, simulation)

| Version | Class | n | spec_viol | first REQ ids | ACCEPT | REJECT | INVALID | spec_viol and ACCEPT | ... with a comparison at or after | ... and no report by the Python sequence model and L2/L3 equivalents | Python L3 equivalent flags | Python L2 equivalent flags | would time out: ACCEPT (with spec_viol) | order-dependent (spec_viol and ACCEPT) | spec_viol, ACCEPT, not producible by the Python sequence model | silent-only ACCEPT | FIPS_CONST=1 only, ACCEPT | n_compared (escapes) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| master | bit_flip | 90 | 0 | {} | 0 | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | surplus_word_copy | 90 | 90 | {'REQ-17': 90} | 90 | 0 | 0 | 90 | 82 | 82 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 59] |
| master | surplus_word_other | 90 | 90 | {'REQ-17': 90} | 90 | 0 | 0 | 90 | 82 | 82 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 59] |
| master | word_missing | 88 | 88 | {'REQ-16': 88} | 0 | 88 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | ack_missing_last | 120 | 0 | {} | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 120 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | ack_duplicated | 111 | 111 | {'REQ-05': 111} | 111 | 0 | 0 | 111 | 92 | 30 | 0 | 0 | 0 (0) | 0 (0) | 62 | 0 | 0 | [3, 59] |
| master | ack_widened | 111 | 111 | {'REQ-05': 111} | 111 | 0 | 0 | 111 | 92 | 30 | 0 | 0 | 0 (0) | 0 (0) | 62 | 0 | 0 | [3, 59] |
| master | sts_wrong_at_ack | 111 | 103 | {'REQ-07': 94, 'REQ-19': 64, 'REQ-11': 9} | 111 | 0 | 0 | 103 | 86 | 0 | 111 | 0 | 0 (0) | 0 (0) | 0 | 8 | 0 | [3, 59] |
| master | sts_wrong_held | 92 | 86 | {'REQ-07': 86, 'REQ-19': 58} | 0 | 92 | 0 | 0 | 0 | 0 | 92 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | sts_outside_ack_sampled | 97 | 0 | {} | 0 | 97 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | sts_outside_ack_unsampled | 120 | 0 | {} | 120 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | data_change_late | 90 | 0 | {} | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 90 | 0 (0) | 0 (0) | 0 | 90 | 0 | None |
| master | data_change_early | 90 | 0 | {} | 0 | 90 | 0 | 0 | 0 | 0 | 0 | 90 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | fips_change_late | 90 | 19 | {'REQ-22': 19} | 90 | 0 | 0 | 19 | 19 | 19 | 0 | 0 | 0 (0) | 0 (0) | 0 | 71 | 70 | [5, 39] |
| master | fips_change_early | 90 | 0 | {} | 0 | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | fips_wrong | 90 | 15 | {'REQ-22': 15} | 0 | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | cmd_without_ack | 92 | 92 | {'REQ-03': 92} | 92 | 0 | 0 | 92 | 0 | 0 | 0 | 0 | 92 (92) | 0 (0) | 0 | 0 | 0 | None |
| master | cmds_swapped | 54 | 47 | {'REQ-18': 19, 'REQ-17': 9, 'REQ-16': 13, 'REQ-09': 6} | 12 | 42 | 0 | 6 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 1 | 0 | None |
| master | ack_widened_last | 120 | 120 | {'REQ-05': 120} | 120 | 0 | 0 | 120 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | ack_duplicated_last | 120 | 120 | {'REQ-05': 120} | 120 | 0 | 0 | 120 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| master | sts_wrong_at_last_ack | 120 | 105 | {'REQ-07': 48, 'REQ-11': 57, 'REQ-19': 30} | 120 | 0 | 0 | 105 | 0 | 0 | 120 | 0 | 0 (0) | 0 (0) | 0 | 15 | 0 | None |
| master | ack_early_gen | 45 | 45 | {'REQ-16': 45} | 45 | 0 | 0 | 45 | 40 | 40 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [6, 59] |
| master | surplus_word_after_ack | 77 | 77 | {'REQ-18': 77} | 77 | 0 | 0 | 77 | 64 | 64 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 59] |
| eg | bit_flip | 86 | 0 | {} | 0 | 86 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | surplus_word_copy | 86 | 86 | {'REQ-17': 86} | 86 | 0 | 0 | 86 | 82 | 82 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 66] |
| eg | surplus_word_other | 86 | 86 | {'REQ-17': 86} | 86 | 0 | 0 | 86 | 82 | 82 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 66] |
| eg | word_missing | 80 | 80 | {'REQ-16': 80} | 0 | 80 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | ack_missing_last | 120 | 0 | {} | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 120 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | ack_duplicated | 110 | 110 | {'REQ-05': 110} | 110 | 0 | 0 | 110 | 97 | 44 | 0 | 0 | 0 (0) | 0 (0) | 53 | 0 | 0 | [3, 66] |
| eg | ack_widened | 110 | 110 | {'REQ-05': 110} | 110 | 0 | 0 | 110 | 97 | 44 | 0 | 0 | 0 (0) | 0 (0) | 53 | 0 | 0 | [3, 66] |
| eg | sts_wrong_at_ack | 110 | 97 | {'REQ-11': 7, 'REQ-07': 90, 'REQ-19': 57} | 110 | 0 | 0 | 97 | 85 | 0 | 110 | 0 | 0 (0) | 0 (0) | 0 | 13 | 0 | [3, 66] |
| eg | sts_wrong_held | 97 | 85 | {'REQ-07': 85, 'REQ-19': 56} | 0 | 97 | 0 | 0 | 0 | 0 | 97 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | sts_outside_ack_sampled | 100 | 0 | {} | 0 | 100 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | sts_outside_ack_unsampled | 120 | 0 | {} | 120 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | data_change_late | 86 | 0 | {} | 86 | 0 | 0 | 0 | 0 | 0 | 0 | 86 | 0 (0) | 0 (0) | 0 | 85 | 0 | None |
| eg | data_change_early | 86 | 0 | {} | 0 | 86 | 0 | 0 | 0 | 0 | 0 | 86 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | fips_change_late | 86 | 21 | {'REQ-22': 21} | 86 | 0 | 0 | 21 | 21 | 21 | 0 | 0 | 0 (0) | 0 (0) | 0 | 65 | 55 | [5, 47] |
| eg | fips_change_early | 86 | 0 | {} | 0 | 86 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | fips_wrong | 86 | 20 | {'REQ-22': 20} | 0 | 86 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | cmd_without_ack | 97 | 97 | {'REQ-03': 97} | 97 | 0 | 0 | 97 | 0 | 0 | 0 | 0 | 97 (97) | 0 (0) | 0 | 0 | 0 | None |
| eg | cmds_swapped | 43 | 37 | {'REQ-16': 21, 'REQ-17': 4, 'REQ-09': 12} | 7 | 36 | 0 | 2 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 4 | 0 | None |
| eg | ack_widened_last | 120 | 120 | {'REQ-05': 120} | 120 | 0 | 0 | 120 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | ack_duplicated_last | 120 | 120 | {'REQ-05': 120} | 120 | 0 | 0 | 120 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | None |
| eg | sts_wrong_at_last_ack | 120 | 108 | {'REQ-11': 63, 'REQ-07': 45, 'REQ-19': 23} | 120 | 0 | 0 | 108 | 0 | 0 | 120 | 0 | 0 (0) | 0 (0) | 0 | 12 | 0 | None |
| eg | ack_early_gen | 42 | 42 | {'REQ-16': 42} | 42 | 0 | 0 | 42 | 38 | 38 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 48] |
| eg | surplus_word_after_ack | 67 | 67 | {'REQ-18': 67} | 67 | 0 | 0 | 67 | 56 | 56 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | 0 | [4, 66] |

## T7 RTL mutants (rule 6)

| Mutant | Base | Mechanism | Plausibility | n | activated | completed | spec_viol | first REQ ids | ACCEPT | REJECT | INVALID | spec_viol and ACCEPT | ... with a comparison at or after | ... and no report by the Python sequence model and L2/L3 equivalents | Python L3 equivalent flags | Python L2 equivalent flags | would time out: ACCEPT (with spec_viol) | order-dependent (spec_viol and ACCEPT) | spec_viol, ACCEPT, not producible by the Python sequence model | silent-only ACCEPT (activated) | n_compared (escapes) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e08_ack_wide_m | master | K2 | contrived | 100 | 100 | 100 | 100 | {'REQ-05': 100, 'REQ-16': 26, 'REQ-06': 23, 'REQ-25': 2} | 100 | 0 | 0 | 100 | 94 | 15 | 0 | 0 | 0 (0) | 0 (0) | 79 | 0 | [2, 39] |
| e08_gen_extra_m | master | K1 | plausible | 100 | 80 | 100 | 80 | {'REQ-17': 80} | 42 | 58 | 0 | 22 | 14 | 14 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | [4, 21] |
| e08_gen_extra_e | eg | K1 | plausible | 100 | 74 | 100 | 74 | {'REQ-17': 74} | 51 | 49 | 0 | 25 | 22 | 22 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | [4, 23] |
| e08_ack_early_m | master | K2 | plausible | 100 | 2 | 100 | 2 | {'REQ-16': 2} | 100 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 0 (0) | 0 (0) | 0 | 0 | [32, 37] |
| e08_ack_early_e | eg | K2 | plausible | 100 | 51 | 100 | 37 | {'REQ-16': 37} | 98 | 2 | 0 | 35 | 32 | 32 | 0 | 0 | 0 (0) | 0 (0) | 0 | 4 | [4, 48] |
| e08_ack_twice_m | master | K2 | plausible | 100 | 79 | 100 | 79 | {'REQ-05': 77, 'REQ-16': 13, 'REQ-06': 10, 'REQ-25': 4} | 100 | 0 | 0 | 79 | 70 | 13 | 0 | 0 | 0 (0) | 0 (0) | 57 | 0 | [5, 39] |
| e08_ack_twice_e | eg | K2 | plausible | 100 | 74 | 100 | 72 | {'REQ-16': 46, 'REQ-05': 32, 'REQ-06': 11, 'REQ-25': 1} | 83 | 16 | 0 | 55 | 52 | 14 | 0 | 0 | 1 (1) | 0 (0) | 38 | 2 | [4, 45] |
| e08_ack_wide_e | eg | K2 | contrived | 100 | 100 | 100 | 100 | {'REQ-05': 100, 'REQ-06': 29, 'REQ-16': 25, 'REQ-25': 3} | 100 | 0 | 0 | 100 | 92 | 11 | 0 | 0 | 0 (0) | 0 (0) | 81 | 0 | [2, 51] |
| e08_ack_gated_m | master | K2 | plausible | 100 | 75 | 25 | 0 | {} | 25 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 75 (0) | 0 (0) | 0 | 0 | None |
| e08_ack_gated_e | eg | K2 | plausible | 100 | 70 | 30 | 0 | {} | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 70 (0) | 0 (0) | 0 | 0 | None |
| e08_sts_ack_only_m | master | K3 | contrived | 100 | 100 | 100 | 90 | {'REQ-07': 49, 'REQ-19': 41} | 100 | 0 | 0 | 90 | 84 | 0 | 100 | 0 | 0 (0) | 0 (0) | 0 | 10 | [2, 39] |
| e08_sts_ack_only_e | eg | K3 | contrived | 100 | 100 | 100 | 84 | {'REQ-07': 47, 'REQ-19': 37} | 100 | 0 | 0 | 84 | 79 | 0 | 100 | 0 | 0 (0) | 0 (0) | 0 | 16 | [2, 51] |
| e08_fips_wait_m | master | K4 | contrived | 100 | 27 | 100 | 13 | {'REQ-22': 13} | 100 | 0 | 0 | 13 | 13 | 13 | 0 | 0 | 0 (0) | 0 (0) | 0 | 14 | [6, 37] |
| e08_fips_wait_e | eg | K4 | contrived | 100 | 24 | 100 | 13 | {'REQ-22': 13} | 100 | 0 | 0 | 13 | 13 | 13 | 0 | 0 | 0 (0) | 0 (0) | 0 | 11 | [5, 45] |

## T8 Arbiter index supplied by the trace (experiment E)

| Version | Trace family | n | spec_viol | ACCEPT | REJECT | TIMEOUT | INVALID | n_compared range | n_ignored range |
|---|---|---|---|---|---|---|---|---|---|
| master | rtl | 20 | 0 | 20 | 0 | 0 | 0 | [4, 37] | [0, 0] |
| master | rtl_arb1 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 32] | [0, 7] |
| master | rtl_arb2 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 32] | [0, 7] |
| master | rtl_arb3 | 20 | 0 | 0 | 20 | 0 | 0 | [1, 32] | [0, 0] |
| master | word_missing | 19 | 19 | 0 | 19 | 0 | 0 | [5, 11] | [0, 0] |
| master | word_missing_arb1 | 19 | 19 | 0 | 3 | 16 | 0 | [1, 11] | [0, 7] |
| master | sts_wrong_held | 19 | 19 | 0 | 19 | 0 | 0 | [4, 23] | [0, 0] |
| master | sts_wrong_held_arb1 | 19 | 19 | 0 | 1 | 18 | 0 | [1, 23] | [0, 7] |
| master | fips_wrong | 20 | 2 | 0 | 20 | 0 | 0 | [3, 33] | [0, 0] |
| master | fips_wrong_arb1 | 20 | 2 | 0 | 1 | 19 | 0 | [1, 28] | [0, 7] |
| master | bit_flip | 20 | 0 | 0 | 20 | 0 | 0 | [3, 37] | [0, 0] |
| master | bit_flip_arb1 | 20 | 0 | 0 | 1 | 19 | 0 | [1, 31] | [0, 7] |
| eg | rtl | 20 | 0 | 20 | 0 | 0 | 0 | [4, 47] | [0, 0] |
| eg | rtl_arb1 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |
| eg | rtl_arb2 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |
| eg | rtl_arb3 | 20 | 0 | 0 | 20 | 0 | 0 | [1, 2] | [0, 0] |
| eg | word_missing | 17 | 17 | 0 | 17 | 0 | 0 | [4, 18] | [0, 0] |
| eg | word_missing_arb1 | 17 | 17 | 0 | 0 | 17 | 0 | [1, 2] | [2, 6] |
| eg | sts_wrong_held | 20 | 18 | 0 | 20 | 0 | 0 | [4, 42] | [0, 0] |
| eg | sts_wrong_held_arb1 | 20 | 18 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |
| eg | fips_wrong | 20 | 5 | 0 | 20 | 0 | 0 | [3, 43] | [0, 0] |
| eg | fips_wrong_arb1 | 20 | 5 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |
| eg | bit_flip | 20 | 0 | 0 | 20 | 0 | 0 | [3, 47] | [0, 0] |
| eg | bit_flip_arb1 | 20 | 0 | 0 | 0 | 20 | 0 | [1, 2] | [2, 6] |

## T9 Formal stages (cs_conf_free; SymbiYosys mode bmc; one assertion per run)

| Stage | Version | Query | REQ/id | Assumptions | Values | Depth (lines) | Engine | Status | Wall (s) | Witness lines | Witness kind | First REQ ids | Silent ids | Real classes | n_compared | Baseline RTL spec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `s1_clean_e_g_r01` | eg | Q_CLEAN | 1 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 29.3 | 7 | VACUITY | [] | [] | ACCEPT | 4 |  |
| `s1_clean_e_o_r01` | eg | Q_CLEAN | 1 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 35.2 | 7 | VACUITY | [] | [] | ACCEPT | 4 |  |
| `s1_clean_m_g_r01` | master | Q_CLEAN | 1 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 53.5 | 7 | VACUITY | [] | [] | ACCEPT | 4 |  |
| `s1_clean_m_o_r01` | master | Q_CLEAN | 1 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 55.0 | 7 | VACUITY | [] | [] | ACCEPT | 4 |  |
| `s1_e_g_r03` | eg | Q_REQ | 3 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 22.8 |  |  |  |  |  |  |  |
| `s1_e_g_r04` | eg | Q_REQ | 4 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 28.8 |  |  |  |  |  |  |  |
| `s1_e_g_r05` | eg | Q_REQ | 5 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 42.9 | 4 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-05'] | ['S-01', 'S-20'] | ACCEPT | 2 | [] |
| `s1_e_g_r06` | eg | Q_REQ | 6 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 30.6 |  |  |  |  |  |  |  |
| `s1_e_g_r07` | eg | Q_REQ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 40.2 | 4 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-07'] | [] | TIMEOUT | 2 | [] |
| `s1_e_g_r08` | eg | Q_REQ | 8 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 29.7 |  |  |  |  |  |  |  |
| `s1_e_g_r09` | eg | Q_REQ | 9 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 39.8 |  |  |  |  |  |  |  |
| `s1_e_g_r10` | eg | Q_REQ | 10 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 29.7 |  |  |  |  |  |  |  |
| `s1_e_g_r11` | eg | Q_REQ | 11 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 46.1 | 6 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-05', 'REQ-11'] | ['S-01'] | TIMEOUT | 2 | [] |
| `s1_e_g_r12` | eg | Q_REQ | 12 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 30.8 |  |  |  |  |  |  |  |
| `s1_e_g_r13` | eg | Q_REQ | 13 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 44.1 | 5 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-05', 'REQ-13'] | [] | ACCEPT | 3 | [] |
| `s1_e_g_r14` | eg | Q_REQ | 14 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 70.2 |  |  |  |  |  |  |  |
| `s1_e_g_r16` | eg | Q_REQ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 62.8 | 5 | ACCEPTED WITH VIOLATION; Python L2 equivalent flags | ['REQ-05', 'REQ-16'] | ['S-20'] | ACCEPT | 3 | [] |
| `s1_e_g_r17` | eg | Q_REQ | 17 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 70.4 | 6 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-17'] | ['S-01', 'S-03', 'S-10', 'S-16', 'S-20', 'S-22'] | ACCEPT | 3 | [] |
| `s1_e_g_r18` | eg | Q_REQ | 18 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 42.7 | 3 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-18'] | [] | ACCEPT | 1 | [] |
| `s1_e_g_r19` | eg | Q_REQ | 19 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 43.3 | 6 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-05', 'REQ-19'] | ['S-01', 'S-10', 'S-20'] | ACCEPT | 3 | [] |
| `s1_e_g_r22` | eg | Q_REQ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 41.0 | 6 | ACCEPTED WITH VIOLATION; Python L2 equivalent flags | ['REQ-22'] | ['S-01', 'S-20'] | ACCEPT | 3 | [] |
| `s1_e_g_r23` | eg | Q_REQ | 23 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 35.7 | 6 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-23'] | ['S-12'] | ACCEPT | 3 | [] |
| `s1_e_g_r24` | eg | Q_REQ | 24 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 23.7 |  |  |  |  |  |  |  |
| `s1_e_g_r25` | eg | Q_REQ | 25 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 30.5 | 2 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-25'] | [] | TIMEOUT | 1 | [] |
| `s1_e_o_r07` | eg | Q_REQ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 35.0 | 4 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-05', 'REQ-07'] | ['S-11'] | TIMEOUT | 2 | [] |
| `s1_e_o_r09` | eg | Q_REQ | 9 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 32.9 | 2 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-09'] | [] | ACCEPT | 1 | [] |
| `s1_e_o_r10` | eg | Q_REQ | 10 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 38.4 | 4 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-10'] | [] | TIMEOUT | 2 | [] |
| `s1_e_o_r12` | eg | Q_REQ | 12 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 27.4 |  |  |  |  |  |  |  |
| `s1_e_o_r13` | eg | Q_REQ | 13 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 39.3 | 5 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-05', 'REQ-13'] | [] | ACCEPT | 3 | [] |
| `s1_e_o_r14` | eg | Q_REQ | 14 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 35.6 | 4 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-14'] | [] | ACCEPT | 2 | [] |
| `s1_e_o_r19` | eg | Q_REQ | 19 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 35.7 | 6 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-19'] | ['S-01', 'S-10', 'S-12'] | TIMEOUT | 2 | [] |
| `s1_fa_e_g_r01` | eg | Q_FA | 1 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.2 | 2 | FREE-PIN REJECTION | [] | [] | REJECT | 1 |  |
| `s1_fa_e_g_r02` | eg | Q_FA | 2 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 30.0 | 5 | FREE-PIN REJECTION | [] | [] | REJECT | 3 |  |
| `s1_fa_e_g_r03` | eg | Q_FA | 3 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 362.1 |  |  |  |  |  |  |  |
| `s1_fa_e_g_r04` | eg | Q_FA | 4 | A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 26.0 | 2 | FREE-PIN REJECTION | [] | [] | REJECT | 1 |  |
| `s1_fa_m_g_r01` | master | Q_FA | 1 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 47.7 | 2 | FREE-PIN REJECTION | [] | [] | REJECT | 1 |  |
| `s1_fa_m_g_r02` | master | Q_FA | 2 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 63.5 | 5 | FREE-PIN REJECTION | [] | [] | REJECT | 3 |  |
| `s1_fa_m_g_r03` | master | Q_FA | 3 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 345.9 |  |  |  |  |  |  |  |
| `s1_fa_m_g_r04` | master | Q_FA | 4 | A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 54.9 | 2 | FREE-PIN REJECTION | [] | [] | REJECT | 1 |  |
| `s1_fc_e_g_r22` | eg | Q_REQ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOFORCE A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 FIPS_CONST=1 | 20 (17) | abc bmc3 | FAIL | 31.1 | 8 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-22'] | ['S-04', 'S-07', 'S-14'] | ACCEPT | 5 | [] |
| `s1_fc_m_g_r22` | master | Q_REQ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOFORCE A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 FIPS_CONST=1 | 20 (17) | abc bmc3 | FAIL | 28.1 | 6 | ACCEPTED WITH VIOLATION; Python L2 equivalent flags | ['REQ-05', 'REQ-22'] | ['S-01', 'S-23'] | ACCEPT | 3 | [] |
| `s1_g1_clean_e_g_r16` | eg | Q_CLEAN | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 69.0 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_g1_clean_m_g_r16` | master | Q_CLEAN | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 42.9 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_g1_ctl_e_g_r16` | eg | Q_REQ ctl:nodata | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 71.5 | 4 |  |  |  |  |  |  |
| `s1_g1_ctl_m_g_r16` | master | Q_REQ ctl:nodata | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 58.8 | 4 |  |  |  |  |  |  |
| `s1_g1_ctls_e_g_r16` | eg | Q_REQS ctl:nodata | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 35.9 | 6 |  |  |  |  |  |  |
| `s1_g1_ctls_m_g_r16` | master | Q_REQS ctl:nodata | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 35.4 | 6 |  |  |  |  |  |  |
| `s1_g1_g_e_g_r16` | eg | Q_G | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 149.5 |  |  |  |  |  |  |  |
| `s1_g1_g_m_g_r16` | master | Q_G | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 105.6 |  |  |  |  |  |  |  |
| `s1_g1_rej_e_g_r16` | eg | Q_REJ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 50.9 | 4 | Q_REJ | ['REQ-16'] | [] | REJECT | 3 |  |
| `s1_g1_rej_m_g_r16` | master | Q_REJ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 38.9 | 4 | Q_REJ | ['REQ-16'] | [] | REJECT | 1 |  |
| `s1_g1_req_e_g_r16` | eg | Q_REQ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 126.3 |  |  |  |  |  |  |  |
| `s1_g1_req_m_g_r16` | master | Q_REQ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 115.5 |  |  |  |  |  |  |  |
| `s1_g1_reqs_e_g_r16` | eg | Q_REQS | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 61.4 |  |  |  |  |  |  |  |
| `s1_g1_reqs_m_g_r16` | master | Q_REQS | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 72.0 |  |  |  |  |  |  |  |
| `s1_g2_clean_e_g_r07` | eg | Q_CLEAN | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 64.9 | 7 | Q_CLEAN | [] | [] | TIMEOUT | 4 |  |
| `s1_g2_clean_m_g_r07` | master | Q_CLEAN | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 44.9 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_g2_ctl_e_g_r07` | eg | Q_REQ ctl:nosts | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 68.8 | 4 |  |  |  |  |  |  |
| `s1_g2_ctl_m_g_r07` | master | Q_REQ ctl:nosts | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 69.2 | 4 |  |  |  |  |  |  |
| `s1_g2_ctls_e_g_r07` | eg | Q_REQS ctl:nosts | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 31.8 | 4 |  |  |  |  |  |  |
| `s1_g2_ctls_m_g_r07` | master | Q_REQS ctl:nosts | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 33.1 | 4 |  |  |  |  |  |  |
| `s1_g2_g_e_g_r07` | eg | Q_G | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 52.9 | 2 | ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION | ['REQ-07'] | [] | TIMEOUT | 1 | [] |
| `s1_g2_g_m_g_r07` | master | Q_G | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 39.5 | 2 | ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION | ['REQ-07'] | [] | ACCEPT | 1 | [] |
| `s1_g2_rej_e_g_r07` | eg | Q_REJ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 56.8 | 4 | Q_REJ | ['REQ-07'] | ['S-22'] | REJECT | 2 |  |
| `s1_g2_rej_m_g_r07` | master | Q_REJ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 41.8 | 4 | Q_REJ | ['REQ-07'] | [] | REJECT | 2 |  |
| `s1_g2_req_e_g_r07` | eg | Q_REQ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 63.1 | 4 | ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION | ['REQ-07'] | [] | TIMEOUT | 2 | [] |
| `s1_g2_req_m_g_r07` | master | Q_REQ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 41.1 | 4 | ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION | ['REQ-07'] | ['S-01'] | TIMEOUT | 2 | [] |
| `s1_g2_reqs_e_g_r07` | eg | Q_REQS | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.7 | 5 | INVALID REPLAY (no evidence) | ['REQ-07'] | ['S-01', 'S-10'] | TIMEOUT | 2 | [] |
| `s1_g2_reqs_m_g_r07` | master | Q_REQS | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 34.3 | 5 | INVALID REPLAY (no evidence) | ['REQ-07'] | [] | TIMEOUT | 2 | [] |
| `s1_g3_clean_e_g_r22` | eg | Q_CLEAN | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 59.0 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_g3_clean_m_g_r22` | master | Q_CLEAN | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 45.1 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_g3_ctl_e_g_r22` | eg | Q_REQ ctl:nofips | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 36.2 | 5 |  |  |  |  |  |  |
| `s1_g3_ctl_m_g_r22` | master | Q_REQ ctl:nofips | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 49.2 | 5 |  |  |  |  |  |  |
| `s1_g3_ctls_e_g_r22` | eg | Q_REQS ctl:nofips | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.3 | 7 |  |  |  |  |  |  |
| `s1_g3_ctls_m_g_r22` | master | Q_REQS ctl:nofips | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 32.6 | 7 |  |  |  |  |  |  |
| `s1_g3_g_e_g_r22` | eg | Q_G | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 202.7 |  |  |  |  |  |  |  |
| `s1_g3_g_m_g_r22` | master | Q_G | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 153.8 |  |  |  |  |  |  |  |
| `s1_g3_rej_e_g_r22` | eg | Q_REJ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 57.9 | 5 | Q_REJ | ['REQ-22'] | [] | REJECT | 1 |  |
| `s1_g3_rej_m_g_r22` | master | Q_REJ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 40.8 | 5 | Q_REJ | ['REQ-16', 'REQ-22'] | ['S-21'] | REJECT | 1 |  |
| `s1_g3_req_e_g_r22` | eg | Q_REQ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 188.1 |  |  |  |  |  |  |  |
| `s1_g3_req_m_g_r22` | master | Q_REQ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 167.4 |  |  |  |  |  |  |  |
| `s1_g3_reqs_e_g_r22` | eg | Q_REQS | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 71.7 |  |  |  |  |  |  |  |
| `s1_g3_reqs_m_g_r22` | master | Q_REQS | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 69.1 |  |  |  |  |  |  |  |
| `s1_h1_clean_e_g_r16` | eg | Q_CLEAN | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 26.3 | 7 | Q_CLEAN | [] | [] | TIMEOUT | 4 |  |
| `s1_h1_clean_m_g_r16` | master | Q_CLEAN | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 30.5 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_h1_ctl_e_g_r16` | eg | Q_REQT ctl:nodata | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 23.8 | 6 |  |  |  |  |  |  |
| `s1_h1_ctl_m_g_r16` | master | Q_REQT ctl:nodata | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.4 | 6 |  |  |  |  |  |  |
| `s1_h1_rej_e_g_r16` | eg | Q_REJ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 30.2 | 4 | Q_REJ | ['REQ-16'] | [] | REJECT | 3 |  |
| `s1_h1_rej_m_g_r16` | master | Q_REJ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 26.1 | 4 | Q_REJ | ['REQ-16'] | [] | REJECT | 1 |  |
| `s1_h1_reqt_e_g_r16` | eg | Q_REQT | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 52.4 |  |  |  |  |  |  |  |
| `s1_h1_reqt_m_g_r16` | master | Q_REQT | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 45.9 |  |  |  |  |  |  |  |
| `s1_h2_clean_e_g_r07` | eg | Q_CLEAN | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 43.3 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_h2_clean_m_g_r07` | master | Q_CLEAN | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 23.7 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_h2_ctl_e_g_r07` | eg | Q_REQT ctl:nosts | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.6 | 4 |  |  |  |  |  |  |
| `s1_h2_ctl_m_g_r07` | master | Q_REQT ctl:nosts | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 21.1 | 4 |  |  |  |  |  |  |
| `s1_h2_rej_e_g_r07` | eg | Q_REJ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 28.6 | 4 | Q_REJ | ['REQ-07'] | [] | REJECT | 3 |  |
| `s1_h2_rej_m_g_r07` | master | Q_REJ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 25.1 | 4 | Q_REJ | ['REQ-07'] | [] | REJECT | 2 |  |
| `s1_h2_reqt_e_g_r07` | eg | Q_REQT | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 431.9 |  |  |  |  |  |  |  |
| `s1_h2_reqt_m_g_r07` | master | Q_REQT | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 257.7 |  |  |  |  |  |  |  |
| `s1_h3_clean_e_g_r22` | eg | Q_CLEAN | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 33.6 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_h3_clean_m_g_r22` | master | Q_CLEAN | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 MINCMP=4 | 20 (17) | abc bmc3 | FAIL | 26.3 | 7 | Q_CLEAN | [] | [] | ACCEPT | 4 |  |
| `s1_h3_ctl_e_g_r22` | eg | Q_REQT ctl:nofips | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 107.4 | 7 |  |  |  |  |  |  |
| `s1_h3_ctl_m_g_r22` | master | Q_REQT ctl:nofips | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 26.5 | 7 |  |  |  |  |  |  |
| `s1_h3_rej_e_g_r22` | eg | Q_REJ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 39.4 | 5 | Q_REJ | ['REQ-22'] | ['S-01'] | REJECT | 2 |  |
| `s1_h3_rej_m_g_r22` | master | Q_REJ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 23.9 | 5 | Q_REJ | ['REQ-22'] | ['S-16', 'S-20'] | REJECT | 3 |  |
| `s1_h3_reqt_e_g_r22` | eg | Q_REQT | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 92.6 |  |  |  |  |  |  |  |
| `s1_h3_reqt_m_g_r22` | master | Q_REQT | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 46.3 |  |  |  |  |  |  |  |
| `s1_m_g_r03` | master | Q_REQ | 3 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 27.5 |  |  |  |  |  |  |  |
| `s1_m_g_r04` | master | Q_REQ | 4 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 26.8 |  |  |  |  |  |  |  |
| `s1_m_g_r05` | master | Q_REQ | 5 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 32.8 | 4 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-05'] | [] | ACCEPT | 2 | [] |
| `s1_m_g_r06` | master | Q_REQ | 6 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 19.8 |  |  |  |  |  |  |  |
| `s1_m_g_r07` | master | Q_REQ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 26.8 | 4 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-07'] | [] | ACCEPT | 2 | [] |
| `s1_m_g_r08` | master | Q_REQ | 8 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 21.0 |  |  |  |  |  |  |  |
| `s1_m_g_r09` | master | Q_REQ | 9 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 26.2 |  |  |  |  |  |  |  |
| `s1_m_g_r10` | master | Q_REQ | 10 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 25.4 |  |  |  |  |  |  |  |
| `s1_m_g_r11` | master | Q_REQ | 11 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 32.1 | 6 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-05', 'REQ-11'] | ['S-01', 'S-16'] | TIMEOUT | 2 | [] |
| `s1_m_g_r12` | master | Q_REQ | 12 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 23.4 |  |  |  |  |  |  |  |
| `s1_m_g_r13` | master | Q_REQ | 13 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 32.0 | 5 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-05', 'REQ-13'] | [] | ACCEPT | 3 | [] |
| `s1_m_g_r14` | master | Q_REQ | 14 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 41.0 |  |  |  |  |  |  |  |
| `s1_m_g_r16` | master | Q_REQ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 36.6 | 5 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-05', 'REQ-16'] | ['S-01', 'S-20'] | ACCEPT | 3 | [] |
| `s1_m_g_r17` | master | Q_REQ | 17 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 32.2 | 6 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-17'] | ['S-03', 'S-12', 'S-22'] | ACCEPT | 3 | [] |
| `s1_m_g_r18` | master | Q_REQ | 18 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 25.1 | 2 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-18'] | [] | ACCEPT | 1 | [] |
| `s1_m_g_r19` | master | Q_REQ | 19 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 28.8 | 6 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-05', 'REQ-19'] | ['S-01', 'S-12', 'S-18', 'S-23'] | TIMEOUT | 2 | [] |
| `s1_m_g_r22` | master | Q_REQ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.9 | 6 | ACCEPTED WITH VIOLATION; Python L2 equivalent flags | ['REQ-22'] | ['S-01', 'S-20', 'S-23'] | ACCEPT | 3 | [] |
| `s1_m_g_r23` | master | Q_REQ | 23 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 27.7 | 6 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-23'] | ['S-01', 'S-20'] | ACCEPT | 3 | [] |
| `s1_m_g_r24` | master | Q_REQ | 24 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 25.3 | 4 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-07', 'REQ-24'] | [] | TIMEOUT | 2 | [] |
| `s1_m_g_r25` | master | Q_REQ | 25 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.0 | 2 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-25'] | [] | TIMEOUT | 1 | [] |
| `s1_m_o_r07` | master | Q_REQ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 38.0 | 4 | ACCEPTED WITH VIOLATION; Python L3 equivalent flags | ['REQ-07'] | [] | ACCEPT | 2 | [] |
| `s1_m_o_r09` | master | Q_REQ | 9 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 34.4 | 2 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-09'] | [] | ACCEPT | 1 | [] |
| `s1_m_o_r10` | master | Q_REQ | 10 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 36.3 | 4 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-10'] | [] | TIMEOUT | 2 | [] |
| `s1_m_o_r12` | master | Q_REQ | 12 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 39.9 | 4 | ACCEPTED WITH VIOLATION; Python L2 equivalent flags | ['REQ-05', 'REQ-12'] | ['S-20', 'S-23'] | ACCEPT | 2 | [] |
| `s1_m_o_r13` | master | Q_REQ | 13 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 39.7 | 4 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-13'] | ['S-22', 'S-23'] | TIMEOUT | 2 | [] |
| `s1_m_o_r14` | master | Q_REQ | 14 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 39.3 | 4 | WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait) | ['REQ-14'] | ['S-22'] | TIMEOUT | 2 | [] |
| `s1_m_o_r19` | master | Q_REQ | 19 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_RI_SMALL | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 34.0 | 2 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-19'] | [] | ACCEPT | 1 | [] |
| `s1_sil_e_g_r02` | eg | Q_SILENT_ESC | 2 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 26.2 | 3 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_e_g_r04` | eg | Q_SILENT_ESC | 4 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 26.7 | 3 | SILENT-LAYER OBSERVATION | [] | ['S-10', 'S-23'] | ACCEPT | 1 |  |
| `s1_sil_e_g_r05` | eg | Q_SILENT_ESC | 5 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 23.1 |  |  |  |  |  |  |  |
| `s1_sil_e_g_r06` | eg | Q_SILENT_ESC | 6 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.9 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_e_g_r07` | eg | Q_SILENT_ESC | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 30.7 | 2 | SILENT-LAYER OBSERVATION | [] | ['S-10'] | ACCEPT | 1 |  |
| `s1_sil_e_g_r15` | eg | Q_SILENT_ESC | 15 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 34.4 | 3 | SILENT-LAYER OBSERVATION | [] | ['S-15', 'S-22'] | ACCEPT | 1 |  |
| `s1_sil_e_g_r21` | eg | Q_SILENT_ESC | 21 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 31.8 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_e_g_r22` | eg | Q_SILENT_ESC | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 28.4 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_e_g_r23` | eg | Q_SILENT_ESC | 23 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 25.8 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_e_g_r24` | eg | Q_SILENT_ESC | 24 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 29.7 | 4 | SILENT-LAYER OBSERVATION | [] | ['S-03', 'S-04', 'S-10'] | TIMEOUT | 1 |  |
| `s1_sil_m_g_r02` | master | Q_SILENT_ESC | 2 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 40.5 | 3 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_m_g_r04` | master | Q_SILENT_ESC | 4 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 40.8 | 3 | SILENT-LAYER OBSERVATION | [] | ['S-23'] | ACCEPT | 1 |  |
| `s1_sil_m_g_r05` | master | Q_SILENT_ESC | 5 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | PASS | 24.6 |  |  |  |  |  |  |  |
| `s1_sil_m_g_r06` | master | Q_SILENT_ESC | 6 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 32.2 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_m_g_r07` | master | Q_SILENT_ESC | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 32.8 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_m_g_r15` | master | Q_SILENT_ESC | 15 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 33.5 | 3 | SILENT-LAYER OBSERVATION | [] | ['S-15', 'S-20', 'S-22'] | ACCEPT | 1 |  |
| `s1_sil_m_g_r21` | master | Q_SILENT_ESC | 21 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 30.1 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_m_g_r22` | master | Q_SILENT_ESC | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 30.4 | 2 | SILENT-LAYER OBSERVATION | [] | ['S-20'] | ACCEPT | 1 |  |
| `s1_sil_m_g_r23` | master | Q_SILENT_ESC | 23 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 28.9 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s1_sil_m_g_r24` | master | Q_SILENT_ESC | 24 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_L2 A_L3 | NC=3 GL=1 CLEN=0 NS=2 | 20 (17) | abc bmc3 | FAIL | 26.6 | 2 | SILENT-LAYER OBSERVATION | [] | [] | ACCEPT | 1 |  |
| `s2_g1_req_e_g_r16` | eg | Q_REQ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 81.9 | 8 | ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION | ['REQ-16'] | ['S-01', 'S-12', 'S-18'] | TIMEOUT | 2 | [] |
| `s2_g1_req_m_g_r16` | master | Q_REQ | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 77.2 | 8 | ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION | ['REQ-16'] | ['S-01', 'S-12', 'S-18'] | TIMEOUT | 2 | [] |
| `s2_g1_reqs_e_g_r16` | eg | Q_REQS | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 61.2 | 8 | INVALID REPLAY (no evidence) | ['REQ-16'] | ['S-01', 'S-12', 'S-18'] | TIMEOUT | 2 | [] |
| `s2_g1_reqs_m_g_r16` | master | Q_REQS | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 65.5 | 8 | INVALID REPLAY (no evidence) | ['REQ-16'] | ['S-01'] | TIMEOUT | 2 | [] |
| `s2_g2_req_e_g_r07` | eg | Q_REQ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 58.1 | 4 | ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION | ['REQ-07'] | ['S-01'] | TIMEOUT | 2 | [] |
| `s2_g2_req_m_g_r07` | master | Q_REQ | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 54.5 | 4 | ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION | ['REQ-07'] | ['S-01', 'S-23'] | TIMEOUT | 2 | [] |
| `s2_g2_reqs_e_g_r07` | eg | Q_REQS | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 51.7 | 5 | INVALID REPLAY (no evidence) | ['REQ-07'] | [] | TIMEOUT | 2 | [] |
| `s2_g2_reqs_m_g_r07` | master | Q_REQS | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 50.7 | 5 | INVALID REPLAY (no evidence) | ['REQ-07'] | ['S-01'] | TIMEOUT | 2 | [] |
| `s2_g3_req_e_g_r22` | eg | Q_REQ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 60.3 | 7 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-22'] | ['S-01', 'S-20'] | ACCEPT | 3 | [] |
| `s2_g3_req_m_g_r22` | master | Q_REQ | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 59.8 | 7 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-22'] | ['S-20'] | ACCEPT | 3 | [] |
| `s2_g3_reqs_e_g_r22` | eg | Q_REQS | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 59.1 | 8 | ACCEPTED WITH VIOLATION; Python L2 equivalent flags | ['REQ-22'] | ['S-01', 'S-16', 'S-20', 'S-22'] | ACCEPT | 4 | [] |
| `s2_g3_reqs_m_g_r22` | master | Q_REQS | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 68.8 | 8 | ACCEPTED WITH VIOLATION; Python L2 equivalent flags | ['REQ-22'] | ['S-01', 'S-16', 'S-20'] | ACCEPT | 4 | [] |
| `s2_h1_ctl_e_g_r16` | eg | Q_REQT ctl:nodata | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 39.1 | 6 |  |  |  |  |  |  |
| `s2_h1_ctl_m_g_r16` | master | Q_REQT ctl:nodata | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 101.7 | 6 |  |  |  |  |  |  |
| `s2_h1_reqt_e_g_r16` | eg | Q_REQT | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | TIMEOUT | 702.2 |  |  |  |  |  |  |  |
| `s2_h1_reqt_m_g_r16` | master | Q_REQT | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | STOPPED | 759.0 |  |  |  |  |  |  |  |
| `s2_h2_ctl_e_g_r07` | eg | Q_REQT ctl:nosts | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 32.3 | 4 |  |  |  |  |  |  |
| `s2_h2_ctl_m_g_r07` | master | Q_REQT ctl:nosts | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 106.3 | 4 |  |  |  |  |  |  |
| `s2_h2_reqt_e_g_r07` | eg | Q_REQT | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | TIMEOUT | 702.2 |  |  |  |  |  |  |  |
| `s2_h2_reqt_m_g_r07` | master | Q_REQT | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | STOPPED | 632.9 |  |  |  |  |  |  |  |
| `s2_h3_ctl_e_g_r22` | eg | Q_REQT ctl:nofips | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | FAIL | 39.3 | 7 |  |  |  |  |  |  |
| `s2_h3_reqt_e_g_r22` | eg | Q_REQT | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | TIMEOUT | 701.9 |  |  |  |  |  |  |  |
| `s2_h3_reqt_m_g_r22` | master | Q_REQT | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 A_GBGAP | NC=4 GL=2 CLEN=1 NS=2 | 26 (23) | abc bmc3 | STOPPED | 555.3 |  |  |  |  |  |  |  |
| `s3_g1_reqs_e_g_r16` | eg | Q_REQS | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=5 GL=3 CLEN=1 NS=2 | 34 (31) | abc bmc3 | FAIL | 101.6 | 8 | INVALID REPLAY (no evidence) | ['REQ-16'] | ['S-01'] | TIMEOUT | 2 | [] |
| `s3_g1_reqs_m_g_r16` | master | Q_REQS | 16 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=5 GL=3 CLEN=1 NS=2 | 34 (31) | abc bmc3 | FAIL | 88.4 | 8 | INVALID REPLAY (no evidence) | ['REQ-16'] | ['S-01', 'S-12', 'S-18'] | TIMEOUT | 2 | [] |
| `s3_g2_reqs_e_g_r07` | eg | Q_REQS | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=5 GL=3 CLEN=1 NS=2 | 34 (31) | abc bmc3 | FAIL | 80.2 | 5 | INVALID REPLAY (no evidence) | ['REQ-07'] | ['S-01'] | TIMEOUT | 2 | [] |
| `s3_g2_reqs_m_g_r07` | master | Q_REQS | 7 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_STSREG A_NOSTRAY | NC=5 GL=3 CLEN=1 NS=2 | 34 (31) | abc bmc3 | FAIL | 77.6 | 5 | INVALID REPLAY (no evidence) | ['REQ-07'] | ['S-01'] | TIMEOUT | 2 | [] |
| `s3_g3_reqs_e_g_r22` | eg | Q_REQS | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=5 GL=3 CLEN=1 NS=2 | 34 (31) | abc bmc3 | FAIL | 82.7 | 8 | ACCEPTED WITH VIOLATION; Python L2 equivalent flags | ['REQ-22'] | ['S-01', 'S-20', 'S-22'] | ACCEPT | 4 | [] |
| `s3_g3_reqs_m_g_r22` | master | Q_REQS | 22 | A_ARB A_SEQ A_DONE A_ESLAT A_SEEDWIN A_NORACE A_NOB A_GRAM A_FORCE A_NOWAIT A_NOSTRAY A_GBLATE2 | NC=5 GL=3 CLEN=1 NS=2 | 34 (31) | abc bmc3 | FAIL | 97.1 | 8 | ACCEPTED WITH VIOLATION; Python L2 and L3 equivalents silent | ['REQ-22'] | ['S-01', 'S-20', 'S-22'] | ACCEPT | 4 | [] |

VOID runs: none.  Runs: 183; total wall 13758 s.

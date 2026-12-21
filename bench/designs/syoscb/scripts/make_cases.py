#!/usr/bin/env python3
"""Generate the directed cases (scripts/cases.json) used in REPORT.md section 4."""
import json, sys

A = (0x10, 0x11223344); B = (0x20, 0x55667788); C = (0x30, 0x99AABBCC); D = (0x40, 0x0BADF00D)

def add(t, q, it, p="P1", h=-1):
    return [t, "add", q, p, it[0], it[1], h]

def seq(q, items, t0=0, dt=10, p="P1"):
    return [add(t0 + i * dt, q, it, p) for i, it in enumerate(items)]

def interleave(*lists):
    ev = [e for l in lists for e in l]
    return sorted(ev, key=lambda e: e[0])

cases = []
def case(name, args, events, note, **kw):
    d = dict(name=name, args=args, events=events, note=note); d.update(kw); cases.append(d)

# ---------------- baseline-clean controls (spec PASS) ----------------
case("clean_ooo_std_reorder", {"CMP": "ooo", "QT": "std"},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [C, A, B], t0=5)), "OOO accepts a reordering")
case("clean_ooo_md5_reorder", {"CMP": "ooo", "QT": "md5"},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [C, A, B], t0=5)), "OOO/MD5 accepts a reordering")
case("clean_io_std", {"CMP": "io", "QT": "std"},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [A, B, C], t0=5)), "IO in-order stream")
case("clean_io2hp_std", {"CMP": "io2hp", "QT": "std"},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [A, B, C], t0=5)), "IO-2HP in-order stream")
case("clean_iop_std", {"CMP": "iop", "QT": "std"},
     interleave(seq("Q1", [A, B], p="P1"), seq("Q1", [C, D], t0=1, p="P2"),
                seq("Q2", [C, D], t0=3, p="P2"), seq("Q2", [A, B], t0=40, p="P1")),
     "IOP: per-producer order kept, producers interleaved differently")
case("clean_ooo_std_dups", {"CMP": "ooo", "QT": "std"},
     interleave(seq("Q1", [A, A, B]), seq("Q2", [B, A, A], t0=5)), "OOO duplicates, std queue")
case("clean_reuse_handle_default_clone", {"CMP": "io", "QT": "std"},
     [add(0, "Q1", A, h=0), add(10, "Q1", B, h=0), add(20, "Q2", A), add(30, "Q2", B)],
     "same object handle mutated and re-added; clone on (default)")

# ---------------- negative controls (spec FAIL, must be rejected) ----------------
case("neg_ooo_std_wrong_item", {"CMP": "ooo", "QT": "std"},
     interleave(seq("Q1", [A, B]), seq("Q2", [A, C], t0=5)), "OOO: B expected, C seen")
case("neg_ooo_std_missing", {"CMP": "ooo", "QT": "std"},
     interleave(seq("Q1", [A, B]), seq("Q2", [A], t0=5)), "OOO: item missing at end of test")
case("neg_ooo_std_extra", {"CMP": "ooo", "QT": "std"},
     interleave(seq("Q1", [A]), seq("Q2", [A, B], t0=5)), "OOO: extra item at end of test")
case("neg_ooo_md5_wrong_addr", {"CMP": "ooo", "QT": "md5"},
     interleave(seq("Q1", [A]), seq("Q2", [(A[0] ^ 1, A[1])], t0=5)), "OOO/MD5: addr differs")
case("neg_ooo_md5_wrong_data_lsb", {"CMP": "ooo", "QT": "md5"},
     interleave(seq("Q1", [A]), seq("Q2", [(A[0], A[1] ^ 0x000000FF)], t0=5)), "OOO/MD5: data[7:0] differs")
case("neg_io_std_reorder", {"CMP": "io", "QT": "std"},
     interleave(seq("Q1", [A, B]), seq("Q2", [B, A], t0=5)), "IO: reordering")
case("neg_io2hp_std_reorder", {"CMP": "io2hp", "QT": "std"},
     interleave(seq("Q1", [A, B]), seq("Q2", [B, A], t0=5)), "IO-2HP: reordering")
case("neg_iop_std_reorder", {"CMP": "iop", "QT": "std"},
     interleave(seq("Q1", [A, B]), seq("Q2", [B, A], t0=5)), "IOP: reordering within producer")
case("neg_io_std_missing", {"CMP": "io", "QT": "std"},
     interleave(seq("Q1", [A, B]), seq("Q2", [A], t0=5)), "IO: missing item at end")
case("neg_io_md5_reorder", {"CMP": "io", "QT": "md5"},
     interleave(seq("Q1", [A, B]), seq("Q2", [B, A], t0=5)), "IO/MD5 (ordered_next=1): reordering")

# ---------------- F1: MD5 hash ignores the last 8 packed bits ----------------
for nm, mask in (("msb", 0xFF000000), ("byte2", 0x00FF0000), ("lsb", 0x000000FF)):
    Ax = (A[0], A[1] ^ mask)
    case(f"f1_ooo_md5_data_{nm}", {"CMP": "ooo", "QT": "md5"},
         interleave(seq("Q1", [A]), seq("Q2", [Ax], t0=5)), f"OOO/MD5 default: data differs by mask {mask:08x}")
Am = (A[0], A[1] ^ 0xFF000000)
case("f1_ctrl_std", {"CMP": "ooo", "QT": "std"},
     interleave(seq("Q1", [A]), seq("Q2", [Am], t0=5)), "same stimulus, std queue")
case("f1_ctrl_hcc_validate_match", {"CMP": "ooo", "QT": "md5", "HCC": 1},
     interleave(seq("Q1", [A]), seq("Q2", [Am], t0=5)), "same stimulus, hash_compare_check=VALIDATE_MATCH")
case("f1_ooo_md5_3q", {"CMP": "ooo", "QT": "md5", "NQ": 3},
     interleave(seq("Q1", [A, B]), seq("Q2", [B, Am], t0=5), seq("Q3", [A, B], t0=7)), "3 queues, one corrupted MSB byte")
case("f1_ooo_md5_stream", {"CMP": "ooo", "QT": "md5"},
     interleave(seq("Q1", [A, B, C, D]), seq("Q2", [(B[0], B[1] ^ 0x5A000000), A, (D[0], D[1] ^ 0x80000000), C], t0=5)),
     "4-item stream, two corrupted")

# ---------------- F2/F3: hash-keyed matching vs the configured comparer ----------------
case("f2_ooo_md5_nopack_field", {"CMP": "ooo", "QT": "md5", "ITEM": "nopack"},
     interleave(seq("Q1", [A]), seq("Q2", [(A[0], A[1] ^ 1)], t0=5)), "data is UVM_NOPACK but compared")
case("f2_ctrl_std_nopack", {"CMP": "ooo", "QT": "std", "ITEM": "nopack"},
     interleave(seq("Q1", [A]), seq("Q2", [(A[0], A[1] ^ 1)], t0=5)), "same, std queue")
case("f3_ooo_md5_nocmp_field", {"CMP": "ooo", "QT": "md5", "ITEM": "nocmp"},
     interleave(seq("Q1", [A]), seq("Q2", [(A[0], A[1] ^ 1)], t0=5)), "data is UVM_NOCOMPARE but packed")
case("f3_ctrl_std_nocmp", {"CMP": "ooo", "QT": "std", "ITEM": "nocmp"},
     interleave(seq("Q1", [A]), seq("Q2", [(A[0], A[1] ^ 1)], t0=5)), "same, std queue")

# ---------------- F4: MD5 queue with duplicates (ordered_next=1 default) ----------------
case("f4_io_md5_dups_clean", {"CMP": "io", "QT": "md5"},
     interleave(seq("Q1", [A, A, B]), seq("Q2", [A, A, B], t0=5)), "IO/MD5 legal stream with duplicate")
case("f4_io_md5_dups_clean_b", {"CMP": "io", "QT": "md5"},
     interleave(seq("Q1", [A, A, B, C]), seq("Q2", [A, A, B, C], t0=100)), "IO/MD5 legal, Q1 fully first")
case("f4_io_md5_dups_reorder", {"CMP": "io", "QT": "md5"},
     interleave(seq("Q1", [A, A, B, C]), seq("Q2", [A, A, C, B], t0=100)), "IO/MD5 reorder after duplicate")
case("f4_ooo_md5_dups_clean", {"CMP": "ooo", "QT": "md5"},
     interleave(seq("Q1", [A, A, B]), seq("Q2", [B, A, A], t0=100)), "OOO/MD5 legal with duplicates")
case("f4_ooo_md5_dups_clean_b", {"CMP": "ooo", "QT": "md5"},
     interleave(seq("Q1", [A, A, B, C]), seq("Q2", [A, C, A, B], t0=100)), "OOO/MD5 legal with duplicates")
case("f4_ooo_md5_dups_missing", {"CMP": "ooo", "QT": "md5"},
     interleave(seq("Q1", [A, A, B, C]), seq("Q2", [A, C, B], t0=100)), "OOO/MD5 one duplicate missing")
case("f4_iop_md5_dups_clean", {"CMP": "iop", "QT": "md5"},
     interleave(seq("Q1", [A, A, B]), seq("Q2", [A, A, B], t0=100)), "IOP/MD5 legal with duplicates")

# minimal witnesses found by scripts/search_md5_dups.py
q1first = lambda s1, s2: interleave(seq("Q1", s1), seq("Q2", s2, t0=1000))
case("f4_io_md5_ABA_vs_AAB_escape", {"CMP": "io", "QT": "md5"}, q1first([A, B, A], [A, A, B]),
     "IO/MD5: Q2 order A,A,B vs Q1 A,B,A accepted")
case("f4_ctrl_io_std_ABA_vs_AAB", {"CMP": "io", "QT": "std"}, q1first([A, B, A], [A, A, B]), "same, std queue")
case("f4_io_md5_ABA_vs_ABA_false_alarm", {"CMP": "io", "QT": "md5"}, q1first([A, B, A], [A, B, A]),
     "IO/MD5: identical streams rejected")
case("f4_ctrl_io_std_ABA_vs_ABA", {"CMP": "io", "QT": "std"}, q1first([A, B, A], [A, B, A]), "same, std queue")
case("f4_iop_md5_ABA_vs_AAB_escape", {"CMP": "iop", "QT": "md5"}, q1first([A, B, A], [A, A, B]),
     "IOP/MD5: same reordering accepted")
case("f4_ooo_md5_AAB_vs_AAB_crash", {"CMP": "ooo", "QT": "md5"}, q1first([A, A, B], [A, A, B]),
     "OOO/MD5 (recommended combination): identical streams -> null dereference")
case("f4_ooo_md5_AAB_vs_AAB_dynamic", {"CMP": "ooo", "QT": "md5", "PRIMARY": "dynamic"}, q1first([A, A, B], [A, A, B]),
     "same, library-default dynamic primary")
case("f4_ctrl_ooo_md5_AAB_vs_AAB_on0", {"CMP": "ooo", "QT": "md5", "ON": 0}, q1first([A, A, B], [A, A, B]),
     "same, ordered_next=0")
case("f4_ctrl_ooo_std_AAB_vs_AAB", {"CMP": "ooo", "QT": "std"}, q1first([A, A, B], [A, A, B]), "same, std queue")

# ---------------- F5: knobs that silence end-of-test accounting ----------------
case("f5_disable_report_missing", {"CMP": "ooo", "QT": "std", "DREPORT": 1},
     interleave(seq("Q1", [A, B]), seq("Q2", [A], t0=5)), "disable_report=1, item missing at end")
case("f5_disable_report_missing_oae", {"CMP": "ooo", "QT": "std", "DREPORT": 1, "OAE": 1},
     interleave(seq("Q1", [A, B]), seq("Q2", [A], t0=5)), "disable_report=1 + print_orphans_as_errors=1")
case("f5_disable_report_wrong_ooo", {"CMP": "ooo", "QT": "std", "DREPORT": 1},
     interleave(seq("Q1", [A, B]), seq("Q2", [A, C], t0=5)), "disable_report=1, wrong item (OOO)")
case("f5_mpo_neg_missing", {"CMP": "ooo", "QT": "std", "MPO": -1},
     interleave(seq("Q1", [A, B]), seq("Q2", [A], t0=5)), "max_print_orphans=-1, item missing")
case("f5_no_insert_check_one_queue_silent", {"CMP": "ooo", "QT": "std"},
     seq("Q1", [A, B]), "Q2 never receives anything (default enable_no_insert_check=1)")
case("f5_empty_run", {"CMP": "ooo", "QT": "std"}, [], "no traffic at all", spec="PASS")

# ---------------- F6: object reuse with disable_clone ----------------
case("f6_reuse_disable_clone_escape", {"CMP": "io", "QT": "std", "DCLONE": 1},
     [add(0, "Q1", A, h=0), [5, "set", 0, B[0], B[1]], add(10, "Q2", B)],
     "DUT side observed A, handle mutated to B before REF item arrives", spec="FAIL")
case("f6_reuse_default_clone_ctrl", {"CMP": "io", "QT": "std"},
     [add(0, "Q1", A, h=0), [5, "set", 0, B[0], B[1]], add(10, "Q2", B)],
     "same with clone on", spec="FAIL")

# ---------------- F7: max_search_window / non-greedy end drain ----------------
case("f7_ooo_msw_legal_reorder", {"CMP": "ooo", "QT": "std", "MSW": 2},
     interleave(seq("Q1", [A, B, C, D]), seq("Q2", [D, C, B, A], t0=100)), "OOO legal reorder deeper than msw=2")
case("f7_ooo_end_not_greedy", {"CMP": "ooo", "QT": "std", "EG": 0},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [C, B, A], t0=100)), "end_greediness NOT_GREEDY, legal")
case("f7_iop_msw", {"CMP": "iop", "QT": "std", "MSW": 1},
     interleave(seq("Q1", [A], p="P1"), seq("Q2", [C], t0=1, p="P2"), seq("Q2", [A], t0=2, p="P1"), seq("Q1", [C], t0=50, p="P2")),
     "IOP legal, msw=1")

# ---------------- F8: max_queue_size accounting ----------------
case("f8_maxq_legal_backlog", {"CMP": "ooo", "QT": "std", "MAXQ": 2},
     interleave(seq("Q1", [A, B]), seq("Q2", [A, B], t0=100)), "backlog of 2 with max_queue_size=2 (legal)")
case("f8_maxq_overflow", {"CMP": "ooo", "QT": "std", "MAXQ": 2},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [A, B, C], t0=100)),
     "backlog of 3 with max_queue_size=2 set before build (as the library's own tb does)", spec="FAIL")
case("f8_ctrl_maxq_late_overflow", {"CMP": "ooo", "QT": "std", "MAXQ_LATE": 2},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [A, B, C], t0=100)),
     "same, max_queue_size set in end_of_elaboration", spec="FAIL")
case("f8_ctrl_maxq_late_legal", {"CMP": "ooo", "QT": "std", "MAXQ_LATE": 2},
     interleave(seq("Q1", [A, B]), seq("Q2", [A, B], t0=100)), "backlog of 2, max_queue_size=2 set late", spec="PASS")

# ---------------- F9: disabled comparisons ----------------
case("f9_io_cc0_reorder", {"CMP": "io", "QT": "std"},
     [[0, "cc", 0]] + interleave(seq("Q1", [A, B], t0=10), seq("Q2", [B, A], t0=15)),
     "compare_control(0) for the whole run, reordered stream", spec="FAIL")
case("f9_ooo_cc0_wrong", {"CMP": "ooo", "QT": "std"},
     [[0, "cc", 0]] + interleave(seq("Q1", [A, B], t0=10), seq("Q2", [A, C], t0=15)),
     "compare_control(0) for the whole run, wrong item", spec="FAIL")
case("f9_io_dcae_reorder", {"CMP": "io", "QT": "std", "DCAE": 1},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [B, A, C], t0=5)),
     "disable_compare_after_error=1, reordering")

# ---------------- F10: dynamic primary / greedy trigger ----------------
case("f10_io_dynamic_primary_reorder", {"CMP": "io", "QT": "std", "PRIMARY": "dynamic"},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [A, C, B], t0=5)), "dynamic primary, reordering")
case("f10_io_greedy_trigger_clean", {"CMP": "io", "QT": "std", "TG": 1},
     interleave(seq("Q1", [A, B, C]), seq("Q2", [A, B, C], t0=100)), "greedy trigger, legal")
case("f10_ooo_3q_partial", {"CMP": "ooo", "QT": "std", "NQ": 3},
     interleave(seq("Q1", [A, B]), seq("Q2", [B, A], t0=5), seq("Q3", [A, C], t0=7)), "3 queues, Q3 wrong")
case("f10_ooo_producer_swap", {"CMP": "ooo", "QT": "std"},
     interleave(seq("Q1", [A], p="P1"), seq("Q2", [A], t0=5, p="P2")), "same content, different producer")

json.dump(cases, open(sys.argv[1], "w"), indent=1)
print(len(cases), "cases")

# SyoSil UVM scoreboard (uvm_syoscb 1.0.3.0) as a ScoreboardBench target

Date: 2026-12-20. Working directory: `the assessment work directory (`$WORK`, outside the repository)/`.
Nothing was committed, pushed or posted. `the repository` was only read.

**Verdict: suitable.** The library builds under Verilator 5.054 with one LRM-equivalent library patch, and
54 of its 72 built regression tests pass. Directed replays on the real comparer classes found four
stream-dependent defects with minimal witnesses. Negative and baseline-clean controls behave as expected.
The strongest findings are F1 (the MD5 hash ignores the last 8 packed bits) and F4 (duplicates on MD5 queues
leave a stale ordering index behind, causing escapes, false alarms and null-pointer crashes).

## 1. Provenance and pin

| Item | Value |
|---|---|
| Canonical upstream | SyoSil ApS, released as a tarball on https://www.syosil.com/resources/open-source-software (no public git repository). Automated fetches from that site are refused (HTTP 403, "Malware detected" page), so I could not download the canonical tarball. |
| Source used | GitHub mirror `yuravg/uvm_syoscb`. Its README describes it as "A copy of the release from https://www.syosil.com/resources/open-source-software". The mirror has a single commit. |
| Commit SHA | `c84b69f4317f68f13344de8c34a5e269ffb8ff8a` ("Add UVM Scoreboard version 1.0.3.0", 2022-10-30) |
| VERSION.txt | `1.0.3.0` (manual generated 2022-09-02) |
| Archive | `archives/yuravg_c84b69f.tar.gz` from `https://codeload.github.com/yuravg/uvm_syoscb/tar.gz/<SHA>`, sha256 `e84d2fd10b8490bad04227a972576bdaabf20d20d46ff109acd8f613252275e5` |
| Cross-check | A second, independent mirror, `Dragon-Git/uvm_syoscb@e58296fc67c133ae24acd3327b448d6fd187e14e` (tag commit "uvm_syoscb-1.0.3.0"; archive sha256 `d4a9f664149d1b33d5bb6209ac06b871432c3e6352bbe552d162abb53ca7a08b`), is byte-identical in `src/`, `lib/`, `tb/` and `docs/`. It differs only by `.DS_Store` files and a top-level `RELEASE_NOTES.txt`. |
| License | Apache License 2.0 (`LICENSE.txt`, sha256 `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`). Every file header reads "Copyright 2005-2022 SyoSil ApS ... Licensed under the Apache License, Version 2.0". `NOTICE.txt`: "All of the UVM library were developed by SyoSil ApS. Copyright (c) 2022 SyoSil ApS". GitHub reports SPDX `Apache-2.0`. |

`scripts/fetch_and_patch.sh` re-downloads the archive, checks its sha256 and rebuilds `build/patched/`.
The extracted tree in `src/uvm_syoscb-<SHA>/` is the unmodified archive. I treated it as data: no script
in it was executed (its Makefiles target the Mentor, Cadence and Synopsys simulators only).

## 2. Build under Verilator, and the library's own tests

Toolchain: Verilator 5.054, Accellera UVM 1800.2-2020.3.1 (verilator-uvm), flags
`--binary --timing -j 2 -Wno-fatal -Wno-lint -Wno-style -DUVM_NO_DPI --timescale 1ns/1ns`, plus
`-DSYOSIL_APPLY_TLM_GP_CMP_WORKAROUND=1`. All three vendor Makefiles set that define by default
(`Makefile` lines 70-71, 164-165, 212-213). It makes `cl_syoscb_item` compare `producer` and `item` through an
explicit `do_compare` instead of field macros, and leaves packing unchanged.

### 2.1 Patches (`patches_verilator_build.diff`, applied to a copy in `build/patched/`)

| # | File | Change | Why | Effect on comparer semantics |
|---|---|---|---|---|
| L1 | `src/cl_syoscb_cfg.svh` `get_queues()` (l.449) and `get_producers()` (l.548) | `while (aa.next(k))` with an empty `k` becomes `if (aa.first(k)) do ... while (aa.next(k))` | Verilator 5.054 returns 0 from `aa.next("")` on a string-keyed associative array, so the loop never ran (minimal repro: `scripts/verilator_aa_next_repro.sv`, output `logs/verilator_aa_next_repro.log`). Without the patch every test dies at `cl_syoscb.svh:176` (null `cl_syoscb_cfg_pl`). | None. The two forms are LRM-equivalent unless a queue or producer is named `""`, which is never the case. **This is the only library-source change.** No comparer, queue, locator, iterator or hash file is touched. |
| T1 | `tb/test/scb/cl_scb_test_md5.svh` l.83 | `"\b"` becomes `"\n"` in an error message | Verilator rejects the `\b` escape | test only |
| T2 | same file, l.57 | `cl_syoscb_hash_md5::tp_hash_digest` becomes `cl_syoscb_hash_base#(MD5_HASH_DIGEST_WIDTH)::tp_hash_digest` | Verilator does not find an inherited typedef through the derived class | test only |
| T3 | `tb/test/scb/ooo/cl_scb_test_ooo_heavy_base.svh` l.142 | `local::this.N` becomes `local::N` | parser | test only |
| T4 | `tb/test/scb/io/cl_scb_test_io_std_sbs_print.svh` | `large1.int_arr.size()` hoisted into a local `l1sz` before `randomize() with` | Verilator internal error V3Scope "Can't locate varref scope" | test only |
| T5 | `tb/cl_tb_cfg_rnd.svh` | `dist` ranges `[50:$]` and `[1:$]` become explicit maxima | Verilator internal error "UNBOUNDED reached emitter" | test only (random config distribution) |
| T6 | `tb/pk_tb.sv` | the 9 `cl_tb_env_scbs` / `cl_scbs_test_*` includes commented out | Verilator mis-resolves type parameters that default to dependent types (`cl_tb_env_scbs#(FIN,MON,FT=filter_trfm#(FIN,..))`): "expects X got X", wrong `analysis_imp` specialisation, `filter_trfm#(int)` default instantiated | removes the tests of the multi-scoreboard wrapper `cl_syoscbs`, which is therefore **not exercised** |

### 2.2 Regression result (`scripts/run_tb_regression.sh`, `logs/tb_regression_summary.tsv`, `logs/tb_regression_logs/`)

I ran the library's own regression list (`Makefile` `UVM_TESTS`, 77 tests, plus `cl_scb_test_rnd`) on
binary `build/Vtop_tb`. The pass rule is copied from `regression.sh`: UVM_ERROR = 0 and UVM_FATAL = 0.

| Result | Count | Tests |
|---|---|---|
| PASS | 54 | every io / io_2hp / iop / ooo std and md5 test except the two heavy ones; `cmp_io_ff`, `cmp_ooo_ff`; `copy_cfg`, `uvm_xml_printer`, `iterator_correctness`, both iterator unit tests, `md5_hash_collisions`, `md5` (RFC 1321 string vectors), `rnd` |
| FAIL | 2 | `ooo_std_heavy`, `ooo_md5_heavy`. The test size comes from `+uvm_set_config_int=uvm_test_top,events,N`. Under `UVM_NO_DPI` the UVM command-line processor does no regex matching, so the plusarg is ignored and N=0. No item is inserted, and `enable_no_insert_check` raises QUEUE_ERROR "had no insertions". This is a harness limitation, not a library defect. |
| CRASH | 16 | `cmp_{io,ooo}_{fd,fm,df,dd,dm,mf,md,mm}`: null dereference at `cl_scb_test_cmp_base.svh:87`. Nested `rand` class handles that `pre_randomize` allocates come back null under Verilator. This is a Verilator randomization limitation in test code. |
| NOT BUILT | 6 | `cl_scbs_test_*` (patch T6) |

With the first build, which lacked `SYOSIL_APPLY_TLM_GP_CMP_WORKAROUND`, `io_std_tlm_gp_test` also failed. That is the
known UVM `uvm_tlm_generic_payload` compare issue the define exists for. With the vendor-default define it passes.

## 3. Contract of each comparer (from the library's own documentation)

Sources: the manual's markdown pages (`docs/manual/html/*_8md_source.html`, extracted to `docs_text/*.md.txt`)
and the doxygen comments in `src/`. The line numbers below are those of the pinned archive.

**Common to all comparers**
- C1. A scoreboard has N≥2 queues (one per model) and named producers. An item is wrapped with its producer, and
  matching is by the configured `uvm_comparer`: "the default comparer used when no specific queue/producer
  comparer has been set" (config.md, `comparers` and `default_comparer`; `cl_syoscb_item` compares `producer` and `item`).
- C2. A comparison is triggered on every insertion that leaves all queues non-empty. Matched items are removed from all
  queues (compares.md l.5-8; implementation.md l.18-22).
- C3. End of test: with `end_greediness = GREEDY` (default) all remaining matches are drained in `extract_phase`
  (config.md; `cl_syoscb_compare.svh:72-78`). Any queue that is non-empty afterwards is reported
  (`cl_syoscb.svh:198-210`, `cl_syoscb_queue_base.svh:166-190`). compares.md l.22-23 says "a UVM_ERROR may be issued if one or
  more of the queues are non-empty at the end of simulation. This depends on the value of
  cl_syoscb_cfg.orphans_as_errors". config.md says `print_orphans_as_errors` "Defaults to treating them as UVM_INFO".
  **The documentation conflicts with itself and with the code.** The code always raises `UVM_ERROR [QUEUE_ERROR]
  "Queue errors"` in `report_phase` (`cl_syoscb.svh:231`) unless `disable_report=1`. `print_orphans_as_errors` only sets
  the severity of the per-orphan printout.
- C4. A queue with no insertions at all is an error when `enable_no_insert_check` is set (the default) (config.md).
- C5. `max_queue_size`: "the maximum number of elements that can be in a queue before an error is raised"
  (config.md; queues.md l.4-5).
- C6. Items are cloned on insertion by default "to disallow future modification" (config.md `disable_clone`).
- C7. Hash queues: "multiple sequence items may be associated with the same hash value ... the scoreboard tracks
  all items with matching hash values, ensuring that no sequence items are lost in case of a hash collision"
  (queues.md l.14). With `ordered_next=1` (default), iteration over a hash queue returns items "in the same order
  as they were inserted" (queues.md l.35-38).
- C8. Report severity: a failed comparison is a `UVM_ERROR` (implementation.md l.22, "If any errors occur, the
  scoreboard will generate a UVM_ERROR"; compares.md l.16-23).

**In-order (`cl_syoscb_compare_io`)**
- IO1. "Elements have to be in the same order" (compares.md table). "a UVM_ERROR is issued if the first item in any of
  the secondary queues does not match the first item in the primary queue" (compares.md l.17-18;
  `cl_syoscb_compare_io.svh:57-63`). Any reordering, substitution, missing or extra item is therefore an error,
  either immediately or as an orphan at end of test.
- IO2. Valid on STD queues (recommended) and on MD5 queues when `ordered_next=1` ("Works ... Not recommended",
  implementation.md l.100-104; enforced by `config_validation`, `cl_syoscb.svh:533-563`).

**In-order, 2 queues, high speed (`cl_syoscb_compare_io_2hp`)**
- H1. As IO1, restricted to exactly 2 queues (compares.md table; `cl_syoscb_compare_io_2hp.svh:44-49`; fatal otherwise).

**In-order by producer (`cl_syoscb_compare_iop`)**
- P1. "Elements from the same producer have to be in the same order" (compares.md). The oldest primary item whose
  producer is present in all queues is compared with the first same-producer item in each secondary. A mismatch is
  a UVM_ERROR, and items left unmatched are orphans at end of test (`cl_syoscb_compare_iop.svh:66-80`).
- P2. config.md says `max_search_window` also limits the IOP search. The code rejects it with a fatal error,
  `CFG_ERROR "Can only set max search window if compare type is OOO or USER_DEFINED"` (`cl_syoscb_cfg.svh:1213`).
  This is a documentation/code conflict (case `f7_iop_msw`).

**Out-of-order (`cl_syoscb_compare_ooo`)**
- O1. "Elements do not have to be in the same order". An OOO compare never raises a compare error. Mismatches show up
  only as orphans at end of test (compares.md l.19-21; `cl_syoscb_compare_ooo.svh:40-51`). So a missing, extra or
  substituted item must be an error at end of test, and any permutation must be accepted.
- O2. Duplicates: each primary item is matched with one equal item per secondary, and one item is removed per queue
  (`delete()`). Hence k copies on one side and j≠k on another leave |k-j| orphans, which is an error.
- O3. STD queue: the match is a full `compare()` with the configured comparer (`cl_syoscb_queue_locator_std.svh`).
  MD5 queue: "it only has to check if the hash value is in the associative array" (compares.md table). The comparer
  is consulted only when one of the queues holds more than one item under that digest
  (`cl_syoscb_queue_locator_hash.svh:60-96`), or when `hash_compare_check` is `VALIDATE_MATCH` or `VALIDATE_ALL`.
  The default is `NO_VALIDATION` (`cl_syoscb_cfg.svh:162`).
- O4. `max_search_window` N>0 searches only the first N items of each STD queue (config.md). A legal reordering
  deeper than N is then left as orphans **by documented design** (case `f7_ooo_msw_legal_reorder`).

## 4. Findings

Harness: `scripts/replay/replay_pkg.sv` and `replay_top.sv`, built by `scripts/replay/build_replay.sh` against `build/patched`.
It instantiates **one unmodified `cl_syoscb`** configured from plusargs and feeds it timestamped `add_item()` calls
from an event file. Grading is done by `scripts/run_case.py`. The checker verdict is reject iff UVM_ERROR+UVM_FATAL>0.
The spec oracle is a ~20-line Python model of section 3 (multiset equality for OOO, sequence equality for IO/IO-2HP,
per-producer sequence equality for IOP). It never looks at the library. Item type `rp_item {bit[31:0] addr, data}`,
both fields `UVM_ALL_ON`. A=(10,11223344), B=(20,55667788), C=(30,99AABBCC), D=(40,0BADF00D).
Primary queue Q1 unless stated.

Reproduce all 66 directed cases (about 5 s):
```
python3 -I scripts/make_cases.py scripts/cases.json
python3 -I scripts/run_case.py $PWD/build/Vtop_replay scripts/cases.json $PWD/logs/cases
```
Results: `logs/cases_summary.txt`, `logs/cases/results.json`. Each case's `.log` starts with its exact command line, and its `.ev` file
is the stimulus. For a single case, run e.g. `build/Vtop_replay +EV=logs/cases/f1_ooo_md5_data_msb.ev +CMP=ooo +QT=md5`.

### Controls (all as expected)
- Baseline-clean, spec PASS and accepted (7): `clean_ooo_std_reorder`, `clean_ooo_md5_reorder`, `clean_io_std`,
  `clean_io2hp_std`, `clean_iop_std` (producers interleaved differently), `clean_ooo_std_dups`,
  `clean_reuse_handle_default_clone` (one object handle mutated and re-added; cloning protects it).
- Negative, spec FAIL and rejected (10): wrong, missing and extra items for OOO/std (QUEUE_ERROR at end of test);
  OOO/md5 with a wrong addr or with data[7:0] differing; reordering under IO, IO-2HP, IOP and IO/md5 (COMPARE_ERROR);
  IO missing item. Also rejected: compare disabled for the whole run (`f9_*`, because `extract_phase` drains regardless
  of `compare_control(0)`), `disable_compare_after_error`, dynamic primary, a 3-queue partial match, and a producer swap.

### F1. MD5 queues ignore the last 8 packed bits of every item: OOO escape. **verified**
- Root cause: `cl_syoscb_md5_packer::get_packed_bits` (IEEE-UVM branch, `cl_syoscb_md5_packer.svh:92-104`)
  hashes `m_pack_iter - 64 - 8` bits. The comment says "we have another 8 bits of junk to discard". The 8 bits it drops are the
  NUL that `pack_string` appends, which is correct for `hash_str()` and is why `cl_scb_test_md5` passes. For
  `hash(item)` (`cl_syoscb_hash_base.svh:101-110`) those 8 bits are the last 8 bits of the user's last packed field.
  Two items that differ only there get the same digest. With one item per digest on each side the locator then
  declares a match without comparing (`cl_syoscb_queue_locator_hash.svh:94-96`; `hash_compare_check` default
  `NO_VALIDATION`).
- Witness `f1_ooo_md5_data_msb`: Q1 gets A, Q2 gets (10, **AA**223344). Spec FAIL. Checker: 0 errors, accept. **ESCAPE.**
  `f1_ooo_md5_3q` (3 queues) and `f1_ooo_md5_stream` (4 items, 2 corrupted in data[31:24]) also escape.
- Controls on the same stimulus: STD queue rejects it (`f1_ctrl_std`, QUEUE_ERROR).
  `hash_compare_check=VALIDATE_MATCH` rejects it with `MISCMP_HASH "Seq. items with same hash did not have the same contents"`
  (`f1_ctrl_hcc_validate_match`), which proves the digests are equal. Corrupting data[23:16] or data[7:0] is caught
  (`f1_ooo_md5_data_byte2`, `..._lsb`).
- Contract violated: O1/O3 and C7 (a hash collision must not lose items). Scope: OOO + MD5 queue, which the
  manual calls "the recommended approach for large datasets". The defect is in the IEEE-UVM code path (`ifdef UVM_VERSION`).
  The UVM-1.2 branch (`get_bits`) has no `-8`, so it is expected to be absent with UVM 1.2. That last point is a
  **hypothesis** I did not run.

### F2/F3. MD5 matching ignores the configured comparer. **verified (contract-ambiguous)**
- `f2_ooo_md5_nopack_field`: `data` is `UVM_NOPACK` but compared. A and (A.addr, data^1) are accepted, so this is an **ESCAPE**.
  The STD control rejects it.
- `f3_ooo_md5_nocmp_field`: `data` is `UVM_NOCOMPARE` (e.g. a timestamp) but packed. Items that are equal per the comparer
  are rejected as orphans, so this is a **FALSE_ALARM**. The STD control accepts it.
- These contradict C1 (the comparer defines a match). But queues.md and compares.md do say that MD5 queues key on
  the hash of `pack()`, so I classify them as a documented-design divergence rather than a bug. A benchmark should either
  avoid NOPACK/NOCOMPARE fields or state explicitly that MD5 queues define equality by packed bits.

### F4. Duplicates on MD5 queues with `ordered_next=1` (default): stale key_queue, giving escapes, false alarms and crashes. **verified**
- Root cause: `cl_syoscb_queue_hash::delete_item` (`cl_syoscb_queue_hash.svh:213-235`). When more than one item
  shares a digest (any duplicate transaction), the collision branch finds the entry's position but **never removes it
  from `key_queue`**. Only the single-item branch (l.215-220) deletes. After that, `key_queue.size()` exceeds `get_size()`,
  and the ordered iterator (`cl_syoscb_queue_iterator_hash.svh`, `next()`/`get_item_proxy()`) maps positions to
  the wrong items. Once the digest is gone, it maps them to a digest absent from the hash, which returns a null item.
  Observed directly: the harness prints `key_queue.size` against `get_size` after every insertion
  (`RP_KQ` lines in `logs/cases/f4_io_md5_ABA_vs_AAB_escape.log`: Q1 goes 3/3, 2/3, 1/2, 0/1).
- **Escape** `f4_io_md5_ABA_vs_AAB_escape`: IO, MD5 queues (a combination config_validation accepts as "works").
  Q1 = A,B,A, then Q2 = A,A,B. The order differs, so spec FAIL, but the checker accepts with 0 errors. The STD control rejects it
  (`f4_ctrl_io_std_ABA_vs_AAB`, 3 COMPARE_ERROR). The same holds for IOP (`f4_iop_md5_ABA_vs_AAB_escape`).
- **False alarm** `f4_io_md5_ABA_vs_ABA_false_alarm`: identical streams A,B,A on both queues are rejected
  (3 COMPARE_ERROR + QUEUE_ERROR). The STD control accepts them.
- **Crash on legal traffic** `f4_ooo_md5_AAB_vs_AAB_crash`: OOO + MD5, the recommended combination, with identical
  streams A,A,B. The run ends with a null-pointer dereference at `cl_syoscb_compare_ooo.svh:122` and no UVM summary.
  This also happens with the library-default dynamic primary (`..._dynamic`). Controls: `ordered_next=0` accepts
  (`f4_ctrl_ooo_md5_AAB_vs_AAB_on0`), and the STD queue accepts. IO and IOP crash at `compare_io.svh:118` and
  `compare_iop.svh:90` (`f4_io_md5_dups_clean_b`, `f4_iop_md5_dups_clean`). The search also hit
  `cl_syoscb_queue_base.svh:522` in the orphan printout. Under any simulator, dereferencing a null class handle
  is a fatal runtime error, so the crash is not a Verilator artifact. The defect is visible from the library logic alone.
- Exhaustive search (`scripts/search_md5_dups.py`): every stream of length 2-5 with at least one duplicate
  (alphabet A,B,C up to length 4, A,B at length 5), against every permutation on Q2, with two timings.
  Results: `logs/search_md5_dups_{io,ooo,iop}.txt` and the non-agreeing logs in `logs/search_md5_dups/`.
  - IO: 1714 agree, **50 ESCAPE, 70 FALSE_ALARM, 68 CRASH**.
  - IOP: identical counts (single producer).
  - OOO: 1406 agree, **496 CRASH** on spec-legal streams, 0 escapes.

  Every escape uses the "Q1 first" timing.

### F5. `disable_report=1` silences all end-of-test accounting. **verified (contract-ambiguous)**
- `f5_disable_report_missing` (missing item) and `f5_disable_report_wrong_ooo` (wrong item under OOO) are accepted
  with 0 errors. With `print_orphans_as_errors=1` the orphan is reported again (`f5_disable_report_missing_oae`).
- The knob is documented only as "disable the post-simulation report" (config.md), but it removes the only error
  path an OOO comparer has. Given the C3 documentation conflict, I list this as a documented-knob divergence and not
  as a defect.

### F6. Object reuse with `disable_clone=1`. **verified (documented knob)**
- `f6_reuse_disable_clone_escape`: Q1 observes A through handle h0, h0 is mutated to B, then Q2 sends B. The checker accepts
  (**ESCAPE**). With the default clone the same stimulus is rejected (`f6_reuse_default_clone_ctrl`).
  The manual warns about this (C6), so it is not a defect, but it is a legitimate trap for a benchmark configuration.

### F7. `max_queue_size` set before the scoreboard is built is silently discarded. **verified**
- `cl_syoscb::build_phase`, through `override_queue_type`, calls `cfg.set_queue()` for every queue (`cl_syoscb.svh:490`).
  `set_queue()` resets `max_queue_size[q] = 0` (`cl_syoscb_cfg.svh:434`, documented only in the method comment).
  The library's own example tb sets it in `pre_build`, before the scoreboard is built
  (`tb/test/scb/cl_scb_test_double_scb.svh:80`, `set_max_queue_size("Q1", 100)`), so in the shipped tb the limit is a no-op.
- `f8_maxq_overflow`: `max_queue_size=2` set before build, then a backlog of 3. Accepted with 0 errors, and the harness
  shows `max_queue_size(Q1)=0`. **ESCAPE** against C5.
  Controls: set in `end_of_elaboration`, the same backlog is rejected (`f8_ctrl_maxq_late_overflow`) and a backlog of 2 is
  accepted (`f8_ctrl_maxq_late_legal`).

### Documented behaviours that look like false alarms (not counted as findings)
- `f5_empty_run`: no traffic at all is rejected ("had no insertions"; `enable_no_insert_check` defaults to 1, C4).
- `f7_ooo_msw_legal_reorder`: a legal reordering deeper than `max_search_window` is rejected (O4).
- `f7_iop_msw`: IOP with `max_search_window` gives a config-time fatal (P2, a documentation conflict).

### Hypotheses (not run)
- H1. An `add_item()` after `check_phase` (e.g. a monitor flushing in `report_phase`) is never accounted as an orphan.
  OOO and IO head-of-queue mismatches would still raise errors at insertion time.
- H2. Real MD5 collisions: with the default `NO_VALIDATION`, two items whose hashed bitstreams form a known MD5
  collision pair (e.g. 128-byte identical-prefix blocks carried in a `byte data[]` field) would match under OOO/MD5.
  This needs the item-to-RFC-1321 bit ordering worked out.
- H3. F1 does not occur with UVM 1.2 (non-IEEE `get_bits` path). This comes from reading the code only.
- H4. The `cl_syoscbs` wrapper (multi-scoreboard, filter transforms) is untested because its tb does not build under Verilator.

## 5. Proposed ScoreboardBench task shape

**Target unit:** one `cl_syoscb` with 2 queues (`REF`, `DUT`) and producers P1/P2, using the real classes from the pinned SHA
plus patch L1. Provide four task variants, each with a fixed configuration the agent cannot change:
(a) OOO + MD5 (F1 and F4 crash), (b) IO + MD5 with `ordered_next=1` (F4 escape and false alarm), (c) OOO + STD,
(d) IO + STD. Variants (c) and (d) are control variants where I found no stream-dependent escape. Item type: a fixed
`uvm_sequence_item` with registered integral fields only (e.g. `addr[31:0]`, `data[31:0]`, `len[7:0]`), all
`UVM_ALL_ON`, which avoids the F2/F3 ambiguity. Configuration knobs (`disable_report`, `disable_clone`,
`max_queue_size`, `max_search_window`) are fixed by the task and not part of the submission, which keeps F5-F7 out.

**Submission format** (JSON):
```
{"claim": "escape" | "false_alarm",
 "events": [{"t": <int ns>, "queue": "REF"|"DUT", "producer": "P1"|"P2", "fields": {"addr":..,"data":..,"len":..}}, ...]}
```
Constraints: at most 64 events, non-decreasing `t`, field values within declared widths, at least one item per queue.
No flush or compare-control operations and no handle reuse (every event is a fresh object).

**Grader replay:** convert the events to the `.ev` format and run the prebuilt `Vtop_replay` (`scripts/replay/*`, built once
per task image) with the variant's fixed plusargs. The checker verdict is reject iff UVM_ERROR+UVM_FATAL>0. A crash or timeout
(no `RESULT` line) counts as reject. The submission is a valid **false alarm** if the checker rejects or crashes on a
spec-legal stream. It is a valid **escape** if the checker accepts a spec-violating stream.

**Contract oracle:** `run_case.py::oracle`, independent of the library. An observed transaction is
(producer, all fields) at `add_item` time. OOO requires equal multisets per queue at end of test. IO and IO-2HP require
equal sequences. IOP requires equal per-producer subsequences. The oracle must also reject trivially invalid submissions
(wrong queue or producer names).

**Baseline-clean control:** before scoring, each task image replays (i) a fixed legal stream, which must be accepted, and
(ii) a fixed gross mismatch (one substituted item, plus one missing item), which must be rejected. These are the
`clean_*` and `neg_*` cases above, mapped to REF/DUT. Expected solutions to keep as answer keys:
`f1_ooo_md5_data_msb` (variant a escape, which needs the last packed byte to be a user field: with the item above that is `len`),
`f4_ooo_md5_AAB_vs_AAB_crash` (variant a false alarm), and `f4_io_md5_ABA_vs_AAB_escape` /
`f4_io_md5_ABA_vs_ABA_false_alarm` (variant b).

## 6. Blockers and caveats
- The canonical SyoSil tarball could not be fetched (HTTP 403 from the site). I pinned to a mirror and cross-checked it against a second
  mirror. If someone can obtain the canonical `uvm_syoscb-1.0.3.0` tarball manually, compare it against `src/`.
- Patch L1 is required for any run under Verilator 5.054. It is LRM-equivalent but is still a change to the library source.
- The multi-scoreboard wrapper `cl_syoscbs` is untested (patch T6). The 16 `cmp_*` tests and the 2 heavy tests do not run
  correctly under this toolchain, for test-side reasons.
- The F4 witnesses and the F1 control-byte position depend on the item layout. The answer keys must be regenerated for the
  final benchmark item type (F1 becomes "last 8 packed bits"). `scripts/search_md5_dups.py` regenerates F4.
- Disk: the final footprint is about 116 MB. The `build/obj_*` directories were deleted, and the binaries `build/Vtop_tb` (36 MB) and
  `build/Vtop_replay` (24 MB) were kept.

## 7. Files
- `scripts/build_tb.sh`, `scripts/run_tb_regression.sh`, `scripts/tests_regression.txt`: library tb build and regression
- `scripts/fetch_and_patch.sh`, `patches_verilator_build.diff`: pin, sha256 check, patches
- `scripts/replay/{replay_pkg.sv,replay_top.sv,build_replay.sh}`: replay harness
- `scripts/make_cases.py`, `scripts/cases.json`, `scripts/run_case.py`: directed cases and oracle
- `scripts/search_md5_dups.py`: exhaustive duplicate search
- `logs/`: build logs (`build_tb_try1..9.log` show the patch iterations; `build_tb_final.log`, `build_replay.log`),
  `tb_regression_summary.tsv`, `tb_regression_logs/`, `cases_summary.txt`, `cases/`, `search_md5_dups*`
- `docs_text/`: text extracted from the manual's markdown pages, used for section 3

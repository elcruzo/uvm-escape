#!/usr/bin/env python3
"""Validation of the CSRNG replay engine against the real RTL and against perturbed traces.

  validate.py master|eg [--n 30] [--runs 100] [--only SECTION[,SECTION]] [--out FILE]

Sections (line kinds of the output):
  SMOKE     gate G1: a hand-written legal stream (seeds, additional data, glen >= 2) is accepted
            and rejected with one flipped bit; --runs repetitions, identical outcome, no crash.
  SETTLE    directed traces that settle the open questions of INTERFACE_CHECKER.md Section 6
            (recorded in SETTLED.md); each in both pin-drive modes.
  PATCH     directed traces that test the behaviour-preservation argument of each patch.
  RTL       4 directed and --n random scenarios simulated on the real RTL of the version
            (rtl_harness/csrng/run_rtl.py), labelled with the real model, replayed twice.
  PERTURBED every perturbation class of tracegen.PERTURB on every RTL trace.
  OOG       out-of-grammar command streams simulated on the real RTL (scn_oob[0] or [2]).
  MODEL     provenance (git blob hashes) of the AES model sources; blocks against an independent
            CTR_DRBG.
  MUTANT    traces of the pinned RTL mutants (MUTANTS) of rtl_harness/csrng/mutants.
  TIMING    distances between scoreboard-side events and pin events in the RTL traces.
  SUMMARY, FALSE_ALARM_CANDIDATE (every rejection of a real RTL trace), ESCAPE_CANDIDATE (every
  accepted perturbation, unfiltered).
Traces are written to validation/traces/<version>/.
"""
from __future__ import annotations
import argparse, collections, json, pathlib, statistics, sys, time
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "rtl_harness/csrng"))
import replay, batch, tracegen as G  # noqa: E402
import run_rtl as R                  # noqa: E402
T = replay.T
OUT = []


def emit(s=""):
    print(s, flush=True)
    OUT.append(s)


def brief(r):
    rep = [x for x in r.get("reports", []) if x.startswith("CHECKER_REPORT")]
    first = "-"
    if rep:
        first = rep[0][len("CHECKER_REPORT "):]
        first = first[:first.index(" msg=") + 110] if " msg=" in first else first[:200]
    lv = r.get("liveness", {})
    live = "/".join(str(lv.get(k, {}).get("items", "?")) for k in ("cmd_monitor", "genbits_monitor", "entropy_monitor"))
    return (f"{r['verdict']:7s} items={r.get('n_items', '?')} compared={r.get('n_compared', '?')} "
            f"(status={r.get('n_status_compared', '?')} words={r.get('n_words_compared', '?')}) "
            f"ignored={r.get('n_ignored', '?')} order_ok={r.get('sequence_order_ok')} race={r.get('race')} "
            f"oob={''.join(map(str, r.get('scn_oob', [])))} L2={len(r.get('sva_err', []))} "
            f"L3={len(r.get('seq_err', []))}{'+pending' if r.get('seq_pending') else ''} "
            f"live(cmd/gb/es)={live} cb={lv.get('cmd_monitor', {}).get('clocking_events', '?')} "
            f"first_report={first}" + (f" INVALID_REASON={r.get('invalid_reason')}" if r["verdict"] == "INVALID" else "")
            + (" WOULD_TIMEOUT=" + " | ".join(f"{w['reason']} [{w['source']}]" for w in r["would_timeout"])
               if r.get("would_timeout") else ""))


def items_of(r):
    return [(i["cycle"], i["status"], i["n_words"]) for i in r.get("items", [])]


TWIN = collections.Counter()


monitor_twin = T.monitor_twin


def twin_check(tr, r):
    """Compare the items of a replay with monitor_twin (a prefix for a run that ended in a fatal)."""
    got = items_of(r)
    exp = monitor_twin(tr)
    ok = got == exp if r.get("completed") else got == exp[:len(got)]
    TWIN["agree" if ok else "differ"] += 1
    if not ok:
        TWIN_BAD.append((r.get("trace"), exp[:8], got[:8]))
    return ok


TWIN_BAD = []


def run_many(specs, version, **kw):
    return batch.run_many(specs, version=version, jobs=2, items=True, **kw)


# ------------------------------------------------------------------------------------------------
def g1_stream(version):
    """Instantiate (seeded, 2 data words), Generate glen 2 with 1 data word, Reseed (seeded),
    Update with 3 data words, Generate glen 3, Uninstantiate."""
    b = G.Builder(version)
    b.idle(2)
    b.cmd(T.INS, clen=2, data=[0xA5A50001, 0x5A5A0002]); b.idle(2); b.seed(fips=1); b.idle(3); b.ack(); b.idle(2)
    b.gf = 1
    b.cmd(T.GEN, clen=1, glen=2, data=[0xDEADBEEF]); b.idle(3); b.gword(0); b.idle(2); b.gword(1, wait=2); b.idle(2); b.ack(); b.idle(2)
    b.cmd(T.RES); b.idle(2); b.seed(fips=0, lead=3); b.idle(3); b.ack(); b.idle(2)
    b.gf = 0
    b.cmd(T.UPD, clen=3); b.idle(3); b.ack(); b.idle(2)
    b.cmd(T.GEN, glen=3); b.idle(3)
    for k in range(3):
        b.gword(k); b.idle(2)
    b.ack(); b.idle(2)
    b.cmd(T.UNI); b.idle(3); b.ack()
    return b.build()


def sec_smoke(version, runs):
    exe = replay.build(version)
    t = replay.concretise(g1_stream(version), version, exe)
    T.write(HERE / f"validation/traces/{version}/g1_stream.txt", t)
    bad = t.copy()
    i = [k for k, l in enumerate(bad.lines) if l.gv][-1]
    bad.lines[i].gb ^= 1
    T.write(HERE / f"validation/traces/{version}/g1_stream__bit_flip.txt", bad)
    ok = run_many([t] * runs, version)
    ko = run_many([bad] * max(10, runs // 5), version)
    emit(f"SMOKE     g1_stream :: {brief(ok[0])}")
    emit(f"SMOKE     g1_stream__bit_flip :: {brief(ko[0])}")
    sig = lambda r: (r["verdict"], r.get("n_items"), r.get("n_compared"), tuple(items_of(r)), tuple(r.get("reports", [])))
    emit(f"SMOKE     g1_stream repeated {len(ok)} times: {collections.Counter(r['verdict'] for r in ok)}; "
         f"distinct outcomes: {len(set(sig(r) for r in ok))}")
    emit(f"SMOKE     g1_stream__bit_flip repeated {len(ko)} times: {collections.Counter(r['verdict'] for r in ko)}; "
         f"distinct outcomes: {len(set(sig(r) for r in ko))}")
    return ok, ko


# ------------------------------------------------------------------------------------------------
def settle_cases(v):
    C = []

    def pre(b, seeded=False, gap=3):
        b.idle(2)
        b.cmd(T.INS, flag0=G.MUBI_F if seeded else G.MUBI_T)
        if seeded:
            b.idle(2); b.seed(fips=1); b.gf = 1
        b.idle(gap); b.ack(); b.idle(gap)

    b = G.Builder(v); b.idle(2); b.cmd(T.INS, flag0=G.MUBI_T); b.idle(6); b.ack(sts=3); b.idle(3); b.cmd(T.UNI); b.idle(3); b.ack(sts=0)
    C.append(("Q1_status_lag", b.build(), "Instantiate last word on line 2, acknowledged on line 9 with status 3 (held); Uninstantiate on line 13"))
    b = G.Builder(v); b.sts = 1; b.idle(2); b.cmd(T.INS, flag0=G.MUBI_T); b.idle(3); b.ack(sts=0)
    C.append(("Q5_initial_status", b.build(), "status pin 1 on the line of the first item: initial expected status is SUCCESS"))
    b = G.Builder(v); b.idle(2); b.cmd(T.GEN, glen=1); b.idle(2); b.gword(7); b.idle(2); b.ack(sts=3); b.idle(3); b.cmd(T.UNI); b.idle(2); b.ack(sts=0)
    C.append(("Q6_generate_first", b.build(), "Generate as first command: model state all zero, uninstantiated"))
    b = G.Builder(v); pre(b); b.idle(1, gv=1, gr=0, tag=7); b.word(G.hdr(T.GEN, glen=1), gv=1, gr=0, tag=0); b.gword(0); b.idle(3); b.ack()
    C.append(("Q3a_valid_high_before_header", b.build(), "genbits_valid high from the line before the Generate header "
              "through the handshake: no rising edge after the wait starts"))
    b = G.Builder(v); pre(b); b.word(G.hdr(T.GEN, glen=1), gv=1, gr=1, tag=0); b.idle(4); b.ack()
    C.append(("Q3b_valid_rises_on_header_line", b.build(), "genbits_valid rises on the line of the last command word"))
    b = G.Builder(v); pre(b); b.word(G.hdr(T.GEN, glen=1)); b.gword(0); b.idle(4); b.ack()
    C.append(("Q3c_valid_rises_next_line", b.build(), "genbits_valid rises on the line after the last command word"))
    b = G.Builder(v); pre(b); b.word(G.hdr(T.GEN, glen=2), ack=1); b.idle(2); b.gword(0); b.idle(8); b.cmd(T.UNI); b.idle(2); b.ack()
    C.append(("Q4_ack_on_header_line", b.build(), "acknowledgement on the line of a Generate's last command word; glen 2, "
              "one word; the next acknowledgement is that of the following Uninstantiate"))
    b = G.Builder(v); pre(b); b.cmd(T.GEN, glen=2); b.idle(2); b.gword(0); b.idle(2); b.ack(); b.idle(3); b.cmd(T.UNI); b.idle(2); b.ack()
    C.append(("V6_ack_before_last_word", b.build(), "Generate glen 2: one word, then the acknowledgement"))
    b = G.Builder(v); pre(b); b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0, ack=1); b.idle(3); b.cmd(T.UNI); b.idle(2); b.ack()
    C.append(("V5_ack_with_last_rise", b.build(), "acknowledgement on the line of the glen-th rising edge"))
    b = G.Builder(v); pre(b); b.cmd(T.GEN, glen=2); b.idle(2); b.gword(0); b.gword(1); b.idle(3); b.ack()
    C.append(("V4_no_low_line_between_words", b.build(), "two words on consecutive lines, genbits_valid constant high: one rising edge"))
    b = G.Builder(v); pre(b); b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0, wait=3); b.idle(3); b.ack()
    C.append(("V4_ready_not_read", b.build(), "word valid for 3 lines before genbits_ready: captured on the first valid line"))
    b = G.Builder(v); b.idle(2); b.word(G.hdr(T.INS), er=1, ea=1, ef=1); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    C.append(("Q10a_seed_with_last_word", b.build(), "seed handshake on the line of the last word of its Instantiate"))
    b = G.Builder(v); b.idle(2); b.idle(1, er=1, ea=1, ef=1); b.cmd(T.INS); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    C.append(("Q10b_seed_before_command", b.build(), "seed handshake one line before the Instantiate header: the scoreboard "
              "uses it; the reference history does not (tag 0 is not realisable, the word is junk)"))
    b = G.Builder(v); b.idle(2); b.cmd(T.INS); b.idle(3); b.ack(); b.idle(2); b.cmd(T.GEN, glen=1); b.idle(2); b.gword(7); b.idle(2); b.ack()
    C.append(("S3_no_seed_blocks", b.build(), "seeded Instantiate without any seed: every later item waits"))
    b = G.Builder(v); b.idle(2); b.cmd(T.INS); b.idle(2); b.seed(fips=1); b.idle(1, arb=1); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    C.append(("Q9_arb_next_line", b.build(), "cmd_arb_idx_q = 0 on the seed line and 1 on the next line"))
    b = G.Builder(v); b.idle(2); b.cmd(T.INS); b.idle(2); b.seed(fips=1, arb=1); b.idle(4); b.ack(); b.idle(2); b.gf = 1
    b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    C.append(("Q9_arb_seed_line_only", b.build(), "cmd_arb_idx_q = 1 on the request and seed lines and 0 on the next line"))
    b = G.Builder(v); pre(b); b.word(G.hdr(0xB, glen=2)); b.idle(6)
    C.append(("R1_acmdB_glen2_open", b.build(), "header nibble 0xB (acmd_e is 3 bits: a Generate for the monitor), glen 2, "
              "no word, no acknowledgement: one item, collection open (audit R1: must not be INVALID)"))
    b = G.Builder(v); pre(b); b.word(G.hdr(0xB, glen=1)); b.idle(2); b.gword(7); b.idle(2); b.ack()
    C.append(("R1_acmdB_glen1_word", b.build(), "header nibble 0xB, glen 1, one word: a Generate item with one word"))
    t = G.legal_stream(v, glens=(1,), seeded=False, fips_force_en=1, fips_force=1)
    C.append(("Q7_fips_force_mirror", t, "flag0 true, FIPS_FORCE on: genbits_fips 1 expected from the mirror"))
    t2 = t.copy(); t2.cfg["fips_force"] = 0
    C.append(("Q7_fips_force_mirror_off", t2, "same pins, FIPS_FORCE write with bit 0 clear"))
    return C


def sec_settle(version):
    cases = settle_cases(version)
    res = {}
    for mode, kw in (("edge", {}), ("mid", dict(drive_mid=True))):
        rs = run_many([c[1] for c in cases], version, concretise=True, **kw)
        for (name, t, desc), r in zip(cases, rs):
            res[(name, mode)] = r
            if mode == "edge":
                T.write(HERE / f"validation/traces/{version}/settle_{name}.txt", replay.concretise(t, version))
    for name, t, desc in cases:
        r, m = res[(name, "edge")], res[(name, "mid")]
        same = (r["verdict"], items_of(r), r["reports"], r["model"]) == (m["verdict"], items_of(m), m["reports"], m["model"])
        emit(f"SETTLE    {name}: {desc}")
        emit(f"SETTLE      -> {brief(r)}")
        emit(f"SETTLE      -> items(line,status,words)={items_of(r)} seeds={r.get('seeds')} model={r.get('model')} "
             f"unrealised_tags={r.get('concretise_unrealised')} drive_mid_identical={same}")
    # audit D1 / R6: the scoreboard-history concretisation expresses what the reference tags cannot
    t = [c for c in cases if c[0] == "Q10b_seed_before_command"][0][1]
    r = replay.run(t, version, do_concretise="scoreboard")
    emit(f"SETTLE    Q10b_seed_before_command concretised with the scoreboard's own history (--concretise-scb) -> {brief(r)} "
         f"model={r.get('model')} unrealised_tags={r.get('concretise_unrealised')}")
    # Q9 and the hdl read: the same trace with the other attribution
    t = [c for c in cases if c[0] == "Q9_arb_next_line"][0][1]
    r = replay.run(t, version, do_concretise=True, arb_same=True)
    emit(f"SETTLE    Q9_arb_next_line with --arb-same -> {brief(r)} model={r.get('model')}")
    # Q7 / start-up: the CTRL write placed after a seeded command
    t = G.legal_stream(version, glens=(1,))
    r = replay.run(t, version, do_concretise=True, at={"ctrl": 8})
    emit(f"SETTLE    Q11_ctrl_write_late (CTRL write on line 8, after a seeded Instantiate on line 2) -> {brief(r)} "
         f"model={r.get('model')} warnings={r.get('warnings')}")
    for name in ("act_before",):
        r = replay.run(G.legal_stream(version, glens=(1, 2)), version, do_concretise=True, act_before=True)
        emit(f"SETTLE    legal stream with --act-before -> {brief(r)}")
    return res


# ------------------------------------------------------------------------------------------------
def sec_patch(version):
    """Directed traces for the patch arguments (README Section 3). Expected values are derived
    from the ORIGINAL source text, not from the patched one."""
    v = version
    cases = []

    def pre(b):
        b.idle(2); b.cmd(T.INS, flag0=G.MUBI_T); b.idle(3); b.ack(); b.idle(3)

    # csrng_if::wait_cmd_ack_or_rst_n
    b = G.Builder(v); pre(b); b.cmd(T.UPD, clen=1); b.idle(4); b.ack(); b.idle(2); b.cmd(T.UNI); b.idle(3); b.ack()
    cases.append(("if_killed_at_once", b.build(),
                  "non-Generate: the first fork branch ends in zero time; the task is killed while it waits "
                  "for its first clocking event; items on the last-word lines"))
    b = G.Builder(v); pre(b); b.cmd(T.GEN, glen=2); b.idle(2); b.gword(0); b.idle(1); b.gword(1); b.idle(5); b.ack(); b.idle(2); b.cmd(T.UNI); b.idle(3); b.ack()
    cases.append(("if_killed_while_waiting", b.build(),
                  "Generate: glen-th rising edge 6 lines before the acknowledgement; the task is killed after "
                  "several clocking events (the case that crashes the unpatched build)"))
    b = G.Builder(v); pre(b); b.cmd(T.GEN, glen=3); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=0); b.idle(2); b.cmd(T.UNI); b.idle(3); b.ack()
    cases.append(("if_returns_at_ack", b.build(),
                  "Generate glen 3, one word, then the acknowledgement: the task returns at the edge that "
                  "ends the acknowledgement line; item with 1 word"))
    b = G.Builder(v); pre(b); b.cmd(T.GEN, glen=3); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=0)
    b.idle(1, ack=1); b.idle(2); b.cmd(T.UNI); b.idle(3); b.ack()
    cases.append(("if_returns_at_first_ack_line", b.build(),
                  "as before with a two-line acknowledgement: returns on the first line"))
    b = G.Builder(v); pre(b); b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0, ack=1); b.idle(3); b.cmd(T.UNI); b.idle(3); b.ack()
    cases.append(("if_ack_and_last_rise_same_line", b.build(),
                  "both fork branches end in the same time step"))
    # csrng_scoreboard::wait_es_item_or_disable
    b = G.Builder(v); b.idle(2); b.cmd(T.INS); b.idle(5); b.seed(fips=1, lead=2); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    cases.append(("scb_seed_after_item", b.build(),
                  "the task waits 8 lines for the seed and returns disabled = 0: Instantiate executes on the seed line"))
    b = G.Builder(v); b.idle(2); b.word(G.hdr(T.INS), er=1, ea=1, ef=1); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(T.GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    cases.append(("scb_seed_same_step", b.build(),
                  "seed and item in the same time step: disabled = 0, Instantiate executes on the line of its last word"))
    rs = run_many([c[1] for c in cases], version, concretise=True)
    for (name, t, desc), r in zip(cases, rs):
        got = items_of(r)
        exp = monitor_twin(t)
        if not r.get("completed"):
            exp = exp[:len(got)]
        ok = got == exp
        emit(f"PATCH     {name}: {desc}")
        emit(f"PATCH       -> items(line,status,words) prescribed by the original source={exp} observed={got} {'AGREE' if ok else 'DIFFER'}; "
             f"{brief(r)} model={r.get('model')}")
    t = G.legal_stream(version, glens=(1,))
    r = replay.run(t, version, do_concretise=True, at={"ctrl": 8})
    ab = [m for m in r.get("model", []) if "entropy" in m]
    emit(f"PATCH     scb_disabled_path: CTRL.ENABLE not yet true in the mirror when a seeded Instantiate arrives: the task "
         f"returns disabled = 1 and the scoreboard prints its abort message -> {ab} "
         f"{'AGREE' if ab else 'DIFFER'}; {brief(r)}")
    return rs


# ------------------------------------------------------------------------------------------------
def rtl_scenarios(version, n):
    scn = []
    for name in ("ins_gen1_gen2_uni", "reseed", "flags", "flags_noforce"):
        s = R.directed(name); s["name"] = f"dir_{name}"
        scn.append(s)
    scn += R.gen_scenarios(n, 20261124, version)
    return scn


def describe(tr):
    cmds = T.commands(tr)
    s = []
    for c in cmds:
        x = T.ACMD_NAME.get(c.acmd, f"?{c.acmd}")
        if c.acmd == T.GEN: x += f"{c.glen}"
        if c.clen: x += f"+{c.clen}d"
        if c.seeded: x += "s"
        s.append(x)
    n = T.n_lines(tr)
    waits = sum(1 for i in range(n) if tr.lines[i].gv and not tr.lines[i].gr)
    return (f"lines={n} cmds={' '.join(s)} ffe={tr.cfg['fips_force_en']} ff={tr.cfg['fips_force']} "
            f"lc={tr.cfg['lc_hw_debug_en']} gb_wait_lines={waits}")


def sec_rtl(version, n):
    tdir = HERE / f"validation/traces/{version}"
    exe = replay.build(version)
    traces = []
    lab_bad = 0
    n_words = 0
    for s in rtl_scenarios(version, n):
        tr = R.run(s, version)
        if not tr.meta["completed"] or tr.meta["tl_err"] or tr.meta["alert_cycles"]:
            emit(f"RTL       {s['name']} RTL run anomaly: {tr.meta}")
        lab = replay.label(tr, version, exe)
        # labeller validation: word j of each Generate carries tag j on every line it is valid
        cmds = T.commands(lab)
        for c in cmds:
            if c.acmd != T.GEN:
                continue
            for j, h in enumerate(c.gb_lines):
                n_words += 1
                want = j if j < 7 else 7
                if any(lab.lines[i].tag != want for i in G._word_lines(lab, h)):
                    lab_bad += 1
        back = replay.concretise(lab, version, exe)
        rt = all((a.gb == b.gb) or l.tag == 7 for a, b, l in zip(tr.lines, back.lines, lab.lines) if a.gv)
        name = f"rtl_{version}_{s['name']}"
        T.write(tdir / f"{name}.txt", lab)
        traces.append((name, lab, rt))
    r1 = run_many([t for _, t, _ in traces], version)
    r2 = run_many([t for _, t, _ in traces], version)
    out = []
    for (name, t, rt), a, b in zip(traces, r1, r2):
        rep = (a["verdict"], items_of(a), a["reports"]) == (b["verdict"], items_of(b), b["reports"])
        emit(f"RTL       {name} [{describe(t)}] :: {brief(a)} reproduced={rep} roundtrip_ok={rt} twin_items={twin_check(t, a)}")
        out.append((name, t, a))
    emit(f"RTL       labeller: {n_words} transferred words in {len(traces)} traces; words whose tag differs from "
         f"their handshake index: {lab_bad}")
    return out


def sec_perturb(version, rtl):
    tdir = HERE / f"validation/traces/{version}"
    specs, keys = [], []
    stored = set()
    for name, t, _ in rtl:
        for pname, f, desc in G.PERTURB:
            p = f(t)
            if p is None:
                continue
            if pname not in stored:
                stored.add(pname)
                T.write(tdir / f"{name}__{pname}.txt", p)
            specs.append(p); keys.append((name, pname))
    rs = run_many(specs, version)
    by = collections.defaultdict(list)
    for (name, pname), r, p in zip(keys, rs, specs):
        emit(f"PERTURBED {name}__{pname} :: {brief(r)} twin_items={twin_check(p, r)}")
        by[pname].append((name, r))
    return by


def sec_oog(version):
    """Out-of-grammar streams on the real RTL: the design answers with error statuses."""
    F, TR = G.MUBI_F, G.MUBI_T
    S = {
        "gen_before_ins": dict(cmds=[dict(acmd=T.GEN, glen=1, clen=0, flag0=0), dict(acmd=T.INS, flag0=TR, clen=1, data=[5]),
                                     dict(acmd=T.GEN, glen=1, clen=0, flag0=0), dict(acmd=T.UNI, clen=0, flag0=0)]),
        "second_ins": dict(cmds=[dict(acmd=T.INS, flag0=TR, clen=1, data=[5]), dict(acmd=T.INS, flag0=TR, clen=1, data=[6]),
                                 dict(acmd=T.GEN, glen=1, clen=0, flag0=0), dict(acmd=T.UNI, clen=0, flag0=0)]),
        "cmd_after_uni": dict(cmds=[dict(acmd=T.INS, flag0=TR, clen=1, data=[5]), dict(acmd=T.UNI, clen=0, flag0=0),
                                    dict(acmd=T.UPD, clen=1, flag0=0, data=[9]), dict(acmd=T.INS, flag0=TR, clen=1, data=[7]),
                                    dict(acmd=T.GEN, glen=1, clen=0, flag0=0)]),
        "reseed_interval_1": dict(cfg=dict(reseed_interval=1),
                                  cmds=[dict(acmd=T.INS, flag0=TR, clen=1, data=[5]), dict(acmd=T.GEN, glen=1, clen=0, flag0=0),
                                        dict(acmd=T.GEN, glen=1, clen=0, flag0=0), dict(acmd=T.UNI, clen=0, flag0=0)]),
        "invalid_acmd": dict(cmds=[dict(acmd=T.INS, flag0=TR, clen=1, data=[5]), dict(acmd=7, clen=0, flag0=0, glen=0),
                                   dict(acmd=T.GEN, glen=1, clen=0, flag0=0), dict(acmd=T.UNI, clen=0, flag0=0)]),
        "glen_0": dict(cmds=[dict(acmd=T.INS, flag0=TR, clen=1, data=[5]), dict(acmd=T.GEN, glen=0, clen=0, flag0=0),
                             dict(acmd=T.GEN, glen=1, clen=0, flag0=0), dict(acmd=T.UNI, clen=0, flag0=0)]),
    }
    out = []
    for name, s in S.items():
        s.setdefault("ready", []); s["max_lines"] = 4000
        try:
            tr = R.run(s, version)
        except SystemExit as e:
            emit(f"OOG       {name}: RTL run failed: {str(e)[:200]}")
            continue
        lab = replay.label(tr, version)
        T.write(HERE / f"validation/traces/{version}/oog_{version}_{name}.txt", lab)
        r = replay.run(lab, version)
        sts = [tr.lines[c.ack_line].sts if c.ack_line is not None else None for c in T.commands(tr)]
        emit(f"OOG       {name} [{describe(lab)} rtl_completed={tr.meta['completed']} alert_cycles={tr.meta['alert_cycles']} "
             f"ack_statuses={sts}] :: {brief(r)} items={[(i['cycle'], i['status'], i['n_words']) for i in r.get('items', [])]}")
        out.append((name, r))
    return out


MUTANTS = {"master": ["m_ack_early", "m_gen_short", "m_sts_wrong"], "eg": ["e_fips_inv", "e_sts_wrong"]}


def sec_model(version):
    """Reference model: provenance of the AES model sources and an independent check of the
    blocks (AES-256 CTR_DRBG written here from NIST SP 800-90A; block cipher: `openssl enc`)."""
    import hashlib, subprocess
    commit = {"master": "d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd", "eg": "5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f"}[version]
    root = replay.OT_MA if version == "master" else replay.OT_EG
    ok = True
    for rel in ("hw/ip/aes/model/aes.c", "hw/ip/aes/model/aes.h", "hw/ip/aes/model/crypto.c", "hw/ip/aes/model/crypto.h",
                "hw/ip/aes/dv/aes_model_dpi/aes_model_dpi.c", "hw/ip/aes/dv/aes_model_dpi/aes_model_dpi.h",
                "hw/ip/aes/dv/aes_model_dpi/aes_model_dpi_pkg.sv"):
        f = root / rel
        local = subprocess.run(["git", "hash-object", str(f)], capture_output=True, text=True).stdout.strip()
        up = subprocess.run(["git", "-C", str(replay.OT), "rev-parse", f"{commit}:{rel}"], capture_output=True, text=True).stdout.strip()
        same = bool(local) and local == up
        ok &= same
        emit(f"MODEL     {rel} sha256={hashlib.sha256(f.read_bytes()).hexdigest()} git_blob={local} "
             f"blob_at_{commit[:8]}={up} {'IDENTICAL' if same else 'DIFFERENT'}")
    emit(f"MODEL     AES model sources identical to lowRISC/opentitan@{commit}: {ok}")

    def enc(key, blk):
        r = subprocess.run(["openssl", "enc", "-aes-256-ecb", "-nopad", "-K", f"{key:064x}"], input=blk.to_bytes(16, "big"),
                           capture_output=True)
        return int.from_bytes(r.stdout, "big")
    r = subprocess.run(["openssl", "enc", "-aes-256-ecb", "-nopad", "-K", "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f"],
                       input=bytes.fromhex("00112233445566778899aabbccddeeff"), capture_output=True)
    emit(f"MODEL     openssl self-check, FIPS-197 C.3: {r.stdout.hex()} (expected 8ea2b7ca516745bfeafc49904b496089)")
    inc = lambda v: (v >> 32 << 32) | ((v + 1) & 0xFFFFFFFF)
    st = dict(key=0, v=0)

    def update(data):
        tmp = 0
        for _ in range(3):
            st["v"] = inc(st["v"])
            tmp = (tmp << 128) | enc(st["key"], st["v"])
        tmp ^= data
        st["key"], st["v"] = tmp >> 128, tmp & T.M128

    def gen(glen, add, nb=8):
        if add: update(add)
        k, v, out = st["key"], st["v"], []
        for _ in range(max(glen, nb)):
            v = inc(v); out.append(enc(k, v))
        for _ in range(glen): st["v"] = inc(st["v"])
        update(add)
        return out[:nb]
    seed1, add1, add2, seed2, add3 = T.default_seed(1), 0x1234 << 200 | 7, 0xDEADBEEF, T.default_seed(2), 0x55AA << 300
    ops = [("I", seed1, add1, 1), ("G", 2, 1, add2), ("R", seed2, 0, 0), ("U", add3), ("G", 3, 0, 0)]
    mine = []
    st.update(key=0, v=0); update(seed1 ^ add1); mine.append(gen(2, add2)); update(seed2); update(add3); mine.append(gen(3, 0))
    real = replay.model_blocks(version, ops)
    emit(f"MODEL     reference vector: Instantiate(seed, data), Generate 2 with data, Reseed(seed), Update(data), Generate 3: "
         f"16 blocks of the engine's model mode against the independent CTR_DRBG: {'EQUAL' if real == mine else 'DIFFERENT'}; "
         f"first block {real[0][0]:032x}")
    return ok and real == mine


def sec_mutants(version):
    out = []
    for name in MUTANTS[version]:   # pinned (audit R7): the directory also holds mutants of other work
        d = ROOT / "rtl_harness/csrng/mutants" / name
        for rd in ([30], [90], []):
            s = dict(cmds=[dict(acmd=T.INS, flag0=G.MUBI_F, clen=0), dict(acmd=T.GEN, glen=3, clen=0, flag0=0),
                           dict(acmd=T.GEN, glen=1, clen=0, flag0=0), dict(acmd=T.UNI, clen=0, flag0=0)],
                     ready=rd, entropy=[dict(delay=1, fips=1, seed=T.default_seed(3))], max_lines=6000)
            try:
                tr = R.run(s, d.name)
            except SystemExit as e:
                emit(f"MUTANT    {d.name} ready={rd}: RTL run failed: {str(e)[:160]}")
                continue
            lab = replay.label(tr, version)
            nm = f"mut_{d.name}_ready{rd[0] if rd else 'high'}"
            T.write(HERE / f"validation/traces/{version}/{nm}.txt", lab)
            r = replay.run(lab, version)
            tags = [lab.lines[h].tag for c in T.commands(lab) if c.acmd == T.GEN for h in c.gb_lines]
            emit(f"MUTANT    {nm} [{(d / 'DESCRIPTION.txt').read_text().strip()[:110]}; rtl_completed={tr.meta['completed']} "
                 f"word_tags={tags}] :: {brief(r)}")
            out.append((nm, r))
    return out


def sec_timing(version, rtl):
    d_item_ack, d_gen_item_ack, d_seed_last, d_seed_ack, d_model_item, n_same = [], [], [], [], [], 0
    d_sample_prev_ack = []
    for name, t, r in rtl:
        cmds = T.commands(t)
        items = r.get("items", [])
        prev_ack = None
        for c, it in zip(cmds, items):
            if c.ack_line is None:
                continue
            (d_gen_item_ack if c.acmd == T.GEN else d_item_ack).append(c.ack_line - it["cycle"])
            if prev_ack is not None:
                d_sample_prev_ack.append(it["cycle"] - prev_ack)
            prev_ack = c.ack_line
            if c.seeded and c.seed_line is not None:
                d_seed_last.append(c.seed_line - c.last_line)
                d_seed_ack.append(c.ack_line - c.seed_line)

    def rng(x):
        return f"n={len(x)} min={min(x)} median={statistics.median(x)} max={max(x)}" if x else "n=0"
    emit(f"TIMING    {version}: lines from the item of a non-Generate command (written on its last-word line) to its acknowledgement: {rng(d_item_ack)}")
    emit(f"TIMING    {version}: lines from the item of a Generate (written on the glen-th rising edge of genbits_valid) to its acknowledgement: {rng(d_gen_item_ack)}")
    emit(f"TIMING    {version}: lines from the previous acknowledgement to the line on which the monitor samples the status of the next item: {rng(d_sample_prev_ack)}")
    emit(f"TIMING    {version}: lines from the last command word of a seeded command to its seed handshake (the scoreboard waits this long in S3): {rng(d_seed_last)}")
    emit(f"TIMING    {version}: lines from the seed handshake to the acknowledgement: {rng(d_seed_ack)}")
    emit(f"TIMING    {version}: register writes of csrng_init: all before line 0. In the RTL harness line 0 is the 13th cycle after the "
         f"response of the last write (rtl_harness/csrng/README.md Section 2.3); no register access follows in scenario v1")


# ------------------------------------------------------------------------------------------------
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("version", choices=["master", "eg"])
    ap.add_argument("--n", type=int, default=30, help="random RTL scenarios (4 directed are added)")
    ap.add_argument("--runs", type=int, default=100, help="repetitions of the gate G1 stream")
    ap.add_argument("--only", default="")
    ap.add_argument("--out")
    a = ap.parse_args()
    v = a.version
    only = set(a.only.split(",")) if a.only else None
    want = lambda s: only is None or s in only
    (HERE / f"validation/traces/{v}").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    emit(f"# CSRNG replay validation, version={v}")
    crashes = 0
    allres = []
    if want("smoke"):
        ok, ko = sec_smoke(v, a.runs); allres += ok + ko
    if want("settle"):
        allres += list(sec_settle(v).values())
    if want("patch"):
        allres += sec_patch(v)
    rtl = sec_rtl(v, a.n) if (want("rtl") or want("perturb") or want("timing")) else []
    allres += [r for _, _, r in rtl]
    by = sec_perturb(v, rtl) if want("perturb") else {}
    for x in by.values():
        allres += [r for _, r in x]
    if want("model"):
        sec_model(v)
    oog = sec_oog(v) if want("oog") else []
    mut = sec_mutants(v) if want("mutant") else []
    allres += [r for _, r in oog + mut]
    if want("timing") and rtl:
        sec_timing(v, rtl)
    emit("# SUMMARY")
    if rtl:
        c = collections.Counter(r["verdict"] for _, _, r in rtl)
        emit(f"real RTL traces ({v}): {c.get('ACCEPT', 0)} ACCEPT, {c.get('REJECT', 0)} REJECT, {c.get('TIMEOUT', 0)} TIMEOUT, {c.get('INVALID', 0)} INVALID of {len(rtl)}; "
             f"compares per trace min={min(r.get('n_compared', 0) for _, _, r in rtl)} "
             f"max={max(r.get('n_compared', 0) for _, _, r in rtl)} total={sum(r.get('n_compared', 0) for _, _, r in rtl)}; "
             f"traces with zero compares: {sum(1 for _, _, r in rtl if not r.get('n_compared'))}; "
             f"traces with an idle monitor: {sum(1 for _, _, r in rtl if r.get('liveness', {}).get('idle'))} "
             f"(no Generate or no seeded command in the scenario)")
    if by:
        emit(f"{'perturbation class':28s} {'traces':>6s} {'REJECT':>6s} {'ACCEPT':>6s} {'TIMEOUT':>7s} {'INVALID':>7s} {'compares':>10s} "
             f"{'acc&L2':>6s} {'acc&L3':>6s} {'acc_silent':>10s} {'order_ok=F':>10s}")
        for pname, f, desc in G.PERTURB:
            x = by.get(pname, [])
            if not x:
                emit(f"{pname:28s} {0:6d}  (not applicable to any trace)")
                continue
            acc = [r for _, r in x if r["verdict"] == "ACCEPT"]
            cmpv = [r.get("n_compared", 0) for _, r in x]
            l2 = sum(1 for r in acc if r["sva_err"]); l3 = sum(1 for r in acc if r["seq_err"])
            silent = sum(1 for r in acc if not r["sva_err"] and not r["seq_err"])
            emit(f"{pname:28s} {len(x):6d} {sum(1 for _, r in x if r['verdict'] == 'REJECT'):6d} {len(acc):6d} "
                 f"{sum(1 for _, r in x if r['verdict'] == 'TIMEOUT'):7d} "
                 f"{sum(1 for _, r in x if r['verdict'] == 'INVALID'):7d} {min(cmpv):4d}..{max(cmpv):<4d} {l2:6d} {l3:6d} "
                 f"{silent:10d} {sum(1 for _, r in x if not r['sequence_order_ok']):10d}   # {desc}")
    emit(f"layer L2: runs in which the hand-written equivalent reports a violation: "
         f"{sum(1 for r in allres if r.get('sva_err'))}; runs in which an original push_pull_if assertion reported "
         f"(n_sva_real > 0): {sum(1 for r in allres if r.get('n_sva_real'))}")
    emit(f"race flag set: {sum(1 for r in allres if r.get('race'))} runs, of which real RTL traces: "
         f"{sum(1 for _, _, r in rtl if r.get('race'))}")
    inv = [r for r in allres if r["verdict"] == "INVALID"]
    emit(f"monitor items against the reading of the original source (monitor_twin), RTL and perturbed traces: "
         f"{TWIN['agree']} agree, {TWIN['differ']} differ")
    for x in TWIN_BAD[:10]:
        emit(f"TWIN_DIFFER {x}")
    emit(f"runs in this validation: {len(allres)}; INVALID (crash, liveness failure or harness error): {len(inv)}")
    for r in inv[:20]:
        emit(f"INVALID   {r.get('trace')}: {r.get('invalid_reason')}")
    emit(f"verdicts of all runs: {dict(collections.Counter(r['verdict'] for r in allres))}")
    for name, t, r in rtl:
        if r["verdict"] != "ACCEPT":
            emit(f"FALSE_ALARM_CANDIDATE {name}: {brief(r)}")
    for name, r in oog:
        if r["verdict"] == "REJECT":
            emit(f"FALSE_ALARM_CANDIDATE (out of grammar, scn_oob set) oog_{v}_{name}: {brief(r)}")
    for pname, f, desc in G.PERTURB:
        for name, r in by.get(pname, []):
            if r["verdict"] == "ACCEPT":
                emit(f"ESCAPE_CANDIDATE {name}__{pname}: compared={r['n_compared']} L2={len(r['sva_err'])} "
                     f"L3={len(r['seq_err'])} pending={r['seq_pending']} order_ok={r['sequence_order_ok']}")
    for pname, f, desc in G.PERTURB:
        for name, r in by.get(pname, []):
            if r["verdict"] == "TIMEOUT":
                emit(f"TIMEOUT_CANDIDATE {name}__{pname}: compared={r['n_compared']} "
                     f"sources={[w['source'] for w in r['would_timeout']]} order_ok={r['sequence_order_ok']}")
    for name, r in oog + mut:
        if r["verdict"] == "TIMEOUT":
            emit(f"TIMEOUT_CANDIDATE {name}: compared={r['n_compared']} sources={[w['source'] for w in r['would_timeout']]}")
    for name, r in mut:
        if r["verdict"] == "ACCEPT":
            emit(f"ESCAPE_CANDIDATE (RTL mutant) {name}: compared={r['n_compared']} L2={len(r['sva_err'])} "
                 f"L3={len(r['seq_err'])} pending={r['seq_pending']}")
    emit(f"# elapsed {time.time() - t0:.0f} s")
    if a.out:
        pathlib.Path(a.out).write_text("\n".join(OUT) + "\n")

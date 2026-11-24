"""Stages of experiment E07 other than the calibration (see e07_spi_host.py)."""
from __future__ import annotations
import concurrent.futures as cf, json, pathlib, random, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_spi_host"))
import e07lib as L          # noqa: E402
import e07_classes as K     # noqa: E402
OUT = ROOT / "results/e07"
STRICTER = {"stretch0": {"STRETCH": 0}, "skew0": {"SD_SKEW": 0}, "eot1": {"EOT_CHECK": 1}, "rxamb0": {"RX_AMB": 0}}


def judge_all(tr, version):
    d = {"default": L.judge(tr, version)}
    for k, p in STRICTER.items():
        d[k] = L.judge(tr, version, **p)
    return d


def _mk(job):
    variant, space, i, cfg = job
    tr = L.rtl(cfg, variant)
    base = L.judge(tr, variant)
    out = []
    for name, fn in K.CLASSES.items():
        try:
            p = fn(tr)
        except (IndexError, ValueError):
            p = None
        if p is None:
            continue
        out.append(dict(cls=name, space=space, i=i, cfg=cfg, base_spec=base["spec"], judge=judge_all(p, variant),
                        port=L.port(p, variant), _tr=p))
    return out


def classes(a):
    """Experiment C, directed part: every deviation class on n recordings per version and space."""
    n = min(a.n, 150)
    summary = {}
    for variant in ("master", "eg"):
        recs = []
        for space in ("reg", "rest"):
            rng = random.Random(f"{a.seed}/classes/{variant}/{space}")
            jobs = [(variant, space, i, L.rand_cfg(rng, space)) for i in range(n)]
            with cf.ThreadPoolExecutor(3) as ex:
                for r in ex.map(_mk, jobs):
                    recs += r
        t0 = time.time()
        rep = L.replay_many([r["_tr"] for r in recs], variant, jobs=2)
        ex_dir = OUT / "classes"
        seen = set()
        RES_N = 30      # per class: escapes and race-flagged acceptances replayed under the six pin orders
        pick, cnt = [], {}
        for r, p in zip(recs, rep):
            if p["verdict"] == "ACCEPT" and r["judge"]["default"]["spec"]:
                k = (r["cls"], bool(p.get("race_free")))
                cnt[k] = cnt.get(k, 0) + 1
                if cnt[k] <= RES_N:
                    pick.append(r)
        for r, o in zip(pick, L.resolutions([r["_tr"] for r in pick], variant)):
            r["resolution"] = o
        for r, p in zip(recs, rep):
            r["replay"] = L.slim(p)
            tr = r.pop("_tr")
            esc = bool(r["judge"]["default"]["spec"]) and p["verdict"] == "ACCEPT"
            key = (r["cls"], esc, bool(p.get("race_free")))
            if key not in seen and (esc or p["verdict"] == "REJECT"):
                seen.add(key)
                tag = ("escape" if esc else "reject") + ("" if p.get("race_free") else "_race")
                L.save_trace(ex_dir / f"{variant}_{r['cls']}_{tag}.txt", tr,
                             comment=[f"E07 class {r['cls']} on an RTL recording; cfg index {r['space']}/{r['i']}"])
        s = {}
        for name in K.CLASSES:
            rr = [r for r in recs if r["cls"] == name]
            if not rr:
                continue
            def cnt(f):
                return sum(1 for r in rr if f(r))
            sv = lambda r: bool(r["judge"]["default"]["spec"])                      # noqa: E731
            acc = lambda r: r["replay"]["verdict"] == "ACCEPT"                       # noqa: E731
            ok = lambda r: (bool(r["replay"]["sequence_order_ok"]) and bool(r["replay"]["race_free"])       # noqa: E731
                            and bool(r["replay"]["wiring_ok"]) and not r["judge"]["default"]["cfg_oob"]
                            and not r["port"]["cfg_oob"] and not r["port"]["scn_oob"] and not r["port"]["race_id"])
            escs = [r for r in rr if sv(r) and acc(r) and ok(r) and not r["base_spec"] and r["port"]["n_compared"] >= 1]
            only = {k: cnt(lambda r, k=k: not sv(r) and bool(r["judge"][k]["spec"])) for k in STRICTER}
            only_esc = {k: cnt(lambda r, k=k: not sv(r) and bool(r["judge"][k]["spec"]) and acc(r) and ok(r))
                        for k in STRICTER}
            s[name] = dict(
                n=len(rr), spec_viol=cnt(sv),
                req_ids={x: cnt(lambda r, x=x: x in r["judge"]["default"]["spec"])
                         for x in sorted({x for r in rr for x in r["judge"]["default"]["spec"]})},
                silent_ids=sorted({x for r in rr for x in r["judge"]["default"]["silent"]}),
                no_verdict=cnt(lambda r: not sv(r) and not r["judge"]["default"]["has_verdict"]),
                oracle_oob=cnt(lambda r: r["judge"]["default"]["cfg_oob"]),
                accept=cnt(acc), reject=cnt(lambda r: not acc(r)),
                accept_specviol=cnt(lambda r: sv(r) and acc(r)),
                accept_specviol_racefree_seqok=len(escs),
                accept_specviol_race_only=cnt(lambda r: sv(r) and acc(r) and not r["replay"]["race_free"]),
                escapes_reg_subslice=sum(1 for r in escs if r["replay"]["regression_subslice"]),
                escapes_n_compared_min=min([r["port"]["n_compared"] for r in escs], default=None),
                escapes_two_cmd=sum(1 for r in escs if r["cfg"]["n_cmd"] == 2),
                escapes_two_cmd_all_compared=sum(1 for r in escs if r["cfg"]["n_cmd"] == 2 and r["port"]["n_compared"] >=
                                                 r["cfg"]["len1"] + r["cfg"]["len2"] + 2),
                escapes_n_ignored_max=max([r["replay"]["n_ignored"] for r in escs], default=None),
                reject_specclean=cnt(lambda r: not sv(r) and not acc(r)),
                reject_specclean_silent=sorted({x for r in rr if not sv(r) and not acc(r)
                                                for x in r["judge"]["default"]["silent"]}),
                res_checked_racefree=sum(1 for r in rr if "resolution" in r and r["replay"]["race_free"]),
                res_dependent_racefree=sum(1 for r in rr if "resolution" in r and r["replay"]["race_free"]
                                           and not r["resolution"]["all_accept"]),
                res_checked_raceflag=sum(1 for r in rr if "resolution" in r and not r["replay"]["race_free"]),
                res_dependent_raceflag=sum(1 for r in rr if "resolution" in r and not r["replay"]["race_free"]
                                           and not r["resolution"]["all_accept"]),
                only_under=only, only_under_accepted=only_esc,
                port_disagree=cnt(lambda r: (r["port"]["verdict"] == "ACCEPT") != acc(r)),
                port_oob=cnt(lambda r: bool(r["port"]["cfg_oob"] or r["port"]["scn_oob"])),
                reject_sites=sorted({(x.split("file=")[1].split()[0] if "file=" in x else "?")
                                     for r in rr for x in r["replay"]["reports"][:1]}))
        summary[variant] = dict(n_recordings=2 * n, replay_wall_s=round(time.time() - t0, 1), classes=s)
        (OUT / f"classes_{variant}.json").write_text(json.dumps(dict(summary=summary[variant], records=recs), indent=1))
        for k, v in s.items():
            print(variant, k, json.dumps({x: v[x] for x in ("n", "spec_viol", "req_ids", "accept", "accept_specviol",
                  "accept_specviol_racefree_seqok", "escapes_reg_subslice", "escapes_n_compared_min", "escapes_two_cmd", "reject_specclean",
                  "only_under", "only_under_accepted", "no_verdict", "oracle_oob", "port_disagree", "port_oob", "res_checked_racefree", "res_dependent_racefree", "res_checked_raceflag", "res_dependent_raceflag", "accept_specviol_race_only")}), flush=True)
    (OUT / "classes_summary.json").write_text(json.dumps(summary, indent=1))


# ------------------------------------------------------------------------------------------------
# Mutant campaign (rule 6): each mechanism as an RTL fault, >= 200 random configurations
# ------------------------------------------------------------------------------------------------
def _mut_one(job):
    variant, mutant, space, i, cfg = job
    try:
        tr = L.rtl(cfg, mutant)
    except (SystemExit, Exception) as e:      # no end of test, testbench error
        return dict(mut=mutant, space=space, i=i, cfg=cfg, error=str(e)[:200])
    return dict(mut=mutant, space=space, i=i, cfg=cfg, judge=judge_all(tr, variant), port=L.port(tr, variant), _tr=tr)


def mutants(a):
    import make_mutants as MM
    MM.make()
    n = max(a.n, 200) if a.n != 300 else 200
    summary = {}
    for variant, sfx in (("master", "m"), ("eg", "e")):
        cfgs = []
        for space in ("reg", "rest"):
            rng = random.Random(f"{a.seed}/mutants/{variant}/{space}")
            cfgs += [(space, i, L.rand_cfg(rng, space)) for i in range(n // 2)]
        names = [variant] + [f"e07_{m}_{sfx}" for m in MM.MUTANTS if not a.only or m in a.only]
        for nm in names:
            L.R.build(nm)
        recs = {}
        t0 = time.time()
        for nm in names:
            jobs = [(variant, nm, sp, i, c) for sp, i, c in cfgs]
            with cf.ThreadPoolExecutor(3) as ex:
                rr = list(ex.map(_mut_one, jobs))
            good = [r for r in rr if "_tr" in r]
            rep = L.replay_many([r["_tr"] for r in good], variant, jobs=2)
            for r, p in zip(good, rep):
                r["replay"] = L.slim(p)
            recs[nm] = rr
        base = recs[variant]
        s = {}
        for nm in names:
            rr = recs[nm]
            ex_saved = False
            st = dict(n=len(rr), no_trace=0, activated=0, spec_viol=0, req_ids={}, base_dirty=0, accept=0, reject=0,
                      escape=0, escape_race_dep=0, escape_reg=0, escape_two_cmd=0, escape_n_compared_min=None,
                      escape_all_bytes=0, reject_sites={}, only_under={k: 0 for k in STRICTER},
                      only_under_accept={k: 0 for k in STRICTER}, reject_specclean=0, silent_ids={}, oob=0)
            for r, b in zip(rr, base):
                if "error" in r:
                    st["no_trace"] += 1
                    continue
                act = r["_tr"].lines != b["_tr"].lines
                st["activated"] += act
                j, p, rp = r["judge"], r["port"], r["replay"]
                sv = bool(j["default"]["spec"])
                bclean = not b["judge"]["default"]["spec"] and b["replay"]["verdict"] == "ACCEPT"
                acc = rp["verdict"] == "ACCEPT"
                oob = bool(j["default"]["cfg_oob"] or p["cfg_oob"] or p["scn_oob"] or not rp["sequence_order_ok"]
                           or not rp["wiring_ok"])
                st["oob"] += oob
                st["spec_viol"] += sv
                for x in j["default"]["spec"]:
                    st["req_ids"][x] = st["req_ids"].get(x, 0) + 1
                for x in j["default"]["silent"]:
                    st["silent_ids"][x] = st["silent_ids"].get(x, 0) + 1
                st["base_dirty"] += not bclean
                st["accept"] += acc; st["reject"] += not acc
                if not acc:
                    site = (rp["reports"][0].split("file=")[1].split()[0] if rp["reports"] and "file=" in rp["reports"][0] else "?")
                    st["reject_sites"][site] = st["reject_sites"].get(site, 0) + 1
                    st["reject_specclean"] += not sv
                race = (not rp["race_free"]) or bool(p["race_id"])
                full = p["n_compared"] >= sum(r["cfg"][f"len{k}"] + 1 + (4 if r["cfg"][f"dir{k}"] == 3 else 0)
                                              for k in range(1, r["cfg"]["n_cmd"] + 1))
                if sv and bclean and acc and not oob and p["n_compared"] >= 1:
                    r["_kind"] = "race" if race else "esc"
                    if race:
                        st["escape_race_dep"] += 1
                    else:
                        st["escape"] += 1
                        st["escape_reg"] += bool(rp["regression_subslice"])
                        st["escape_two_cmd"] += r["cfg"]["n_cmd"] == 2
                        st["escape_all_bytes"] += full
                        m0 = st["escape_n_compared_min"]
                        st["escape_n_compared_min"] = p["n_compared"] if m0 is None else min(m0, p["n_compared"])
                        if not ex_saved:
                            ex_saved = True
                            L.save_trace(OUT / "mutants" / f"{nm}_escape.txt", r["_tr"],
                                         comment=[f"E07 mutant {nm}, configuration {r['space']}/{r['i']}: {r['cfg']}"])
                for k in STRICTER:
                    if not sv and j[k]["spec"]:
                        st["only_under"][k] += 1
                        st["only_under_accept"][k] += acc and bclean and not oob and not race
            pick = [(r, kind) for kind in ("esc", "race") for r in [x for x in rr if x.get("_kind") == kind][:30]]
            if pick:
                for (r, kind), o in zip(pick, L.resolutions([r["_tr"] for r, _ in pick], variant)):
                    st[f"res_checked_{kind}"] = st.get(f"res_checked_{kind}", 0) + 1
                    st[f"res_dependent_{kind}"] = st.get(f"res_dependent_{kind}", 0) + (not o["all_accept"])
            s[nm] = st
            print(variant, nm, json.dumps(st), flush=True)
        for nm in names:
            for r in recs[nm]:
                r.pop("_tr", None); r.pop("_kind", None)
        summary[variant] = dict(n=len(cfgs), wall_s=round(time.time() - t0, 1), mutants=s)
        (OUT / f"mutants_{variant}.json").write_text(json.dumps(dict(summary=summary[variant], records=recs), indent=1))
    (OUT / "mutants_summary.json").write_text(json.dumps(summary, indent=1))


# ------------------------------------------------------------------------------------------------
# Formal stages
# ------------------------------------------------------------------------------------------------
import run_sp as _RS   # noqa: E402
FB = ROOT / "build/formal_spi_host"


class RS:
    """run_sp.run with retries: under machine load the counterexample replay (smtbmc yices inside
    the image) has died without a trace; such a run is repeated, up to three times."""
    @staticmethod
    def run(name, *a, **kw):
        for attempt in range(3):
            r = _RS.run(name, *a, **kw)
            lost = r["status"] == "FAIL" and not (FB / name / "engine_0/trace.vcd").exists()
            if not lost and not (r["status"] == "ERROR" and "aigsmt" in r.get("tail", "")):
                break
            time.sleep(30)
        r["attempts"] = attempt + 1
        if r["status"] == "FAIL" and not (FB / name / "engine_0/trace.vcd").exists():
            r["status"] = "ERROR"; r["tail"] = "counterexample replay failed three times"
        return r
PRE = 26              # solver step of trace line 0 (reset step, preamble of the wrapper)


def p_end(clkdiv, csn, maxlen, ncmd, cmdgap=3, rxlag=9, eotgap=17, tx2gap=3):
    """Upper bound of the solver step by which every trace of an sp_conf_rtl stage has ended
    (a_few fails if it is too small)."""
    h = clkdiv + 1
    txn = (csn + 1) * h + (csn + 1) * h + 16 * (maxlen + 1) * h + (csn + 2) * h
    first = 2 + 1 + cmdgap + 1 + 1
    t = PRE + first + txn
    if ncmd == 2:
        t += max(tx2gap + cmdgap + 4, 0) + txn
    return t + 4 + rxlag + 4 + (rxlag + 4 if ncmd == 2 else 0) + eotgap + 4


def bstage(name, ver, rtl, clkdiv, csn, lenmask, ncmd, defines=(), extra=(), kind="uni", **kw):
    maxlen = max(i for i in range(4) if (lenmask >> i) & 1)
    reg = "REG_ONLY" in defines
    rx = (12, 13) if reg else (8, 9)
    pe = p_end(clkdiv, csn, maxlen, ncmd, rxlag=rx[1], **kw)
    params = [f"MAX_CLKDIV={clkdiv}", f"MAX_CSN={csn}", f"LENMASK=4'd{lenmask}", f"MAX_NCMD={ncmd}",
              f"MIN_RXLAG={rx[0]}", f"MAX_RXLAG={rx[1]}", f"END={pe}"] + list(extra)
    d = ["AS_ASSERT"] + list(defines) + (["CHECKER_EG"] if ver == "eg" else [])
    return dict(name=name, top="sp_conf_rtl", ver=ver, rtl=rtl, defines=d, params=params, depth=pe + 2, kind=kind,
                bounds=dict(clkdiv=clkdiv, csn=csn, lenmask=lenmask, ncmd=ncmd, reg=reg, p_end=pe))


def b_stages():
    S = []
    for ver, sfx in (("master", "m"), ("eg", "e")):
        # b2, b3, b4 are run without the solver's vacuity run (kind "uni_novac": the replay of a
        # counterexample of more than 100 steps did not complete under load); their vacuity
        # evidence is the simulated corner configuration (simvac).  First plan, abandoned for
        # run time: b2 with LEN in {0, 1}, b4 with CSN* <= 1.
        S += [bstage(f"b1_{sfx}", ver, ver, 0, 0, 0b0001, 1),
              bstage(f"b2_{sfx}", ver, ver, 1, 1, 0b0001, 1, kind="uni_novac"),
              bstage(f"b3_{sfx}", ver, ver, 0, 1, 0b1000, 1, defines=["REG_ONLY"], kind="uni_novac"),
              bstage(f"b4_{sfx}", ver, ver, 0, 0, 0b0001, 2, kind="uni_novac"),
              # planted-defect control at the bounds and depth of b1: the mutant ctl_bit_order
              bstage(f"b1c_{sfx}", ver, f"e07_ctl_bit_order_{sfx}", 0, 0, 0b0001, 1,
                     defines=["X_SPECVIOL", "X_SILENT", "X_FEW"], kind="control")]
    S += [bstage("b1i_m", "master", "master", 0, 0, 0b0001, 1, defines=["INTENDED_LEAD"], kind="intended"),
          bstage("b1t_m", "master", "e07_ctl_trail_long_m", 0, 0, 0b0001, 1,
                 defines=["X_SPECVIOL", "X_SILENT", "X_FEW"], kind="control")]
    return S


def rtl_cfg_from_samples(s):
    x = s[-1]
    c = {k: x[k] for k in ("cpol", "cpha", "fullcyc", "csnlead", "csntrail", "csnidle", "clkdiv", "n_cmd", "len1",
                             "dir1", "data1", "len2", "dir2", "data2", "tx1_at", "cmd1_gap", "cmd2_gap", "rx_lag",
                             "rx_gap", "eot_gap", "dev_mode", "dev_bits", "txwm", "rxwm", "erren", "evten", "intren")}
    c["tx2_at"] = x.get("c1_line", 0) + x["tx2_gap"]
    return c


def check_rtl_witness(vcd, ver, rtl, fail_step=None):
    """Four checks (docs/RESULTS_E06.md 3.0): re-simulation on the original SystemVerilog under
    Verilator; Python port; Python oracle; real classes.  The VCD of a counterexample holds one
    sample beyond the failing step, with unconstrained values; it is dropped."""
    s = L.parse_vcd(vcd)
    if fail_step is not None:
        s = s[:fail_step + 1]
    tr = L.samples_to_trace(s, ver, valid="line_valid")
    cfg = rtl_cfg_from_samples(s)
    out = dict(cfg=cfg, lines=len(tr.lines), has_eot=tr.eot is not None)
    try:
        sim = L.rtl(dict(cfg, max_lines=max(len(tr.lines) + 40, 200)), rtl)
        n = len(tr.lines)
        out["resim_identical"] = [l[:8] for l in sim.lines[:n]] == [l[:8] for l in tr.lines] and \
            [l[8] for l in sim.lines[:n] if l[8] != ("E",)] == [l[8] for l in tr.lines if l[8] != ("E",)]
        full = sim
    except SystemExit as e:
        out["resim_identical"] = None; out["resim_error"] = str(e)[:200]
        full = tr
    out["port"] = L.port(full, ver)
    out["oracle"] = L.judge(full, ver)
    out["replay"] = L.slim(L.replay_many([full], ver, jobs=1)[0])
    return out, full


def run_b(st, timeout):
    recs = {}
    t0 = time.time()
    if st["kind"] == "uni":
        r = RS.run(st["name"] + "_vac", st["depth"], st["top"], rtl=st["rtl"], defines=st["defines"] + ["VAC"],
                   params=st["params"], mode="bmc", expect="fail", timeout=timeout)
        recs["vac"] = r
        if r["status"] == "FAIL":
            w, full = check_rtl_witness(FB / (st["name"] + "_vac") / "engine_0/trace.vcd", st["ver"], st["rtl"], r["fail_step"])
            r["witness"] = w
            L.save_trace(OUT / "witnesses" / f"{st['name']}_vac.txt", full, comment=[f"E07 {st['name']} vacuity witness"])
    exp = "pass" if st["kind"].startswith("uni") else "fail"
    r = RS.run(st["name"], st["depth"], st["top"], rtl=st["rtl"], defines=st["defines"], params=st["params"],
               mode="bmc", expect=exp, timeout=timeout)
    recs["main"] = r
    if r["status"] == "FAIL":
        w, full = check_rtl_witness(FB / st["name"] / "engine_0/trace.vcd", st["ver"], st["rtl"], r["fail_step"])
        r["witness"] = w
        L.save_trace(OUT / "witnesses" / f"{st['name']}.txt", full, comment=[f"E07 {st['name']}: failed {r['failed']}"])
    rec = dict(stage=st, runs=recs, wall_s=round(time.time() - t0, 1))
    (OUT / "stages").mkdir(parents=True, exist_ok=True)
    (OUT / "stages" / f"{st['name']}.json").write_text(json.dumps(rec, indent=1))
    m = recs["main"]
    print(st["name"], m["status"], "failed", m.get("failed"), "step", m.get("fail_step"), "last", m.get("last_frame"),
          "wall", rec["wall_s"], "vac", recs.get("vac", {}).get("fail_step"), flush=True)
    return rec


CELLS = ["r01", "r02", "r03", "r04", "r05", "r06", "r07", "r08", "r09", "r10", "r11", "r12", "r13", "r14", "r15",
         "r16", "r17", "r18", "s0_only", "k0_only", "clean", "x00", "x01", "x02", "x04", "x06", "x07", "x08", "x09",
         "x10", "x11"]


def c_stages():
    S = []
    for ver, sfx in (("master", "m"), ("eg", "e")):
        eg = ["CHECKER_EG"] if ver == "eg" else []
        S += [dict(name=f"c1_{sfx}", ver=ver, defines=eg, depth=60, cells=CELLS,
                   params=["MAX_CLKDIV=0", "MAX_CSN=0", "LENMASK=4'd1", "MAX_NCMD=1"]),
              dict(name=f"c2_{sfx}", ver=ver, defines=eg, depth=92, cells=CELLS,
                   params=["MAX_CLKDIV=1", "MAX_CSN=1", "LENMASK=4'd3", "MAX_NCMD=2"]),
              dict(name=f"c3_{sfx}", ver=ver, defines=eg + ["REG_ONLY"], depth=112, cells=CELLS[:21],
                   params=["MAX_CLKDIV=0", "MAX_CSN=1", "LENMASK=4'd8", "MAX_NCMD=1", "MINCMP=4"])]
    return S


def check_free_witness(vcd, ver):
    s = L.parse_vcd(vcd)
    tr = L.samples_to_trace(s, ver, valid="rst_n")
    out = dict(lines=len(tr.lines), cfg={k: v for k, v in tr.cfg.items()})
    out["port"] = L.port(tr, ver)
    out["oracle"] = judge_all(tr, ver)
    cmds, tx = [e for _, e in tr.events("C")], [e for _, e in tr.events("T")]
    if cmds and len(tx) >= len(cmds):
        c = {k: tr.cfg[k] for k in ("cpol", "cpha", "fullcyc", "csnlead", "csntrail", "csnidle", "clkdiv")}
        c["n_cmd"] = len(cmds)
        for k, (cm, t) in enumerate(zip(cmds, tx), 1):
            c.update({f"len{k}": cm[1], f"dir{k}": cm[2], f"data{k}": t[1]})
        if len(cmds) == 2:
            c["tx2_at"] = 12
        try:
            b = L.rtl(c, ver)
            out["baseline"] = dict(spec=L.judge(b, ver)["spec"], replay=L.replay_many([b], ver, jobs=1)[0]["verdict"])
        except SystemExit as e:
            out["baseline"] = dict(error=str(e)[:100])
    out["replay"] = L.slim(L.replay_many([tr], ver, jobs=1)[0])
    return out, tr


def run_c_cell(job):
    st, cell, timeout = job
    idx = CELLS.index(cell)
    name = f"{st['name']}_{cell}"
    r = RS.run(name, st["depth"], "sp_conf_free", defines=st["defines"] + ["AS_ASSERT"], params=st["params"] + [f"TGT={idx}"],
               mode="bmc", expect="pass,fail", timeout=timeout)
    if r["status"] == "FAIL":
        try:
            w, tr = check_free_witness(FB / name / "engine_0/trace.vcd", st["ver"])
            r["witness"] = w
            L.save_trace(OUT / "witnesses" / f"{name}.txt", tr, comment=[f"E07 {st['name']} cell {cell} (free pins)"])
        except Exception as e:      # recorded, not hidden
            r["witness_error"] = repr(e)[:300]
    import shutil
    shutil.rmtree(FB / name, ignore_errors=True)
    return cell, r


def formal(a):
    """One pool of three solver processes over all stages.  Order: the small RTL stages and their
    controls, the free-pin cells, the large RTL stages.  A stage whose record exists is skipped
    unless --force."""
    only = set(a.only or [])
    tb, tc = 2400, 300
    (OUT / "stages").mkdir(parents=True, exist_ok=True)
    todo = lambda n: (not only or n in only) and (a.force or not (OUT / "stages" / f"{n}.json").exists())   # noqa: E731
    bs = {s["name"]: s for s in b_stages()}
    cs = {s["name"]: s for s in c_stages()}
    first = [n for n in ("b1_m", "b1_e", "b1c_m", "b1c_e", "b1i_m", "b1t_m") if todo(n)]
    last = [n for n in ("b3_m", "b2_m", "b2_e", "b3_e", "b4_m", "b4_e") if todo(n)]
    corder = [n for n in ("c2_m", "c2_e", "c1_m", "c1_e", "c3_m", "c3_e") if todo(n)]
    import os
    with cf.ThreadPoolExecutor(int(os.environ.get("E07_POOL", "3"))) as ex:   # at most 3 solver processes in total
        fb = [ex.submit(run_b, bs[n], tb) for n in first]
        fc = {n: [ex.submit(run_c_cell, (cs[n], c, tc)) for c in cs[n]["cells"]] for n in corder}
        fb += [ex.submit(run_b, bs[n], tb) for n in last]
        for n in corder:
            t0 = time.time()
            res = dict(f.result() for f in fc[n])
            rec = dict(stage=cs[n], cells=res, timeout_s=tc)
            (OUT / "stages" / f"{n}.json").write_text(json.dumps(rec, indent=1))
            print(n, {c: (r["status"], r.get("fail_step")) for c, r in res.items()}, flush=True)
        for f in fb:
            f.result()


# ------------------------------------------------------------------------------------------------
# Experiment E: dead and vacuous checks, control experiments on recordings of the unmodified RTL
# ------------------------------------------------------------------------------------------------
def controls(a):
    import batch
    n = 60
    out = {}
    for variant in ("master", "eg"):
        rng = random.Random(f"{a.seed}/controls/{variant}")
        cfgs = [L.rand_cfg(rng, "reg") for _ in range(n)]
        trs = [L.rtl(c, variant) for c in cfgs]
        rep = L.replay_many(trs, variant, jobs=2)
        pert = []
        for t in trs:
            for name in ("late_launch_half", "oe_off_on_ones", "lead_long_12"):
                p = K.CLASSES[name](t)
                if p is not None:
                    pert.append((name, p))
        prep = L.replay_many([p for _, p in pert], variant, jobs=2)
        d = dict(n=n,
                 engine_accept=sum(r["verdict"] == "ACCEPT" for r in rep),
                 sva_reports_bound=sum(r.get("component_errors", {}).get("sva", 0) for r in rep),
                 sva_control_traces=sum(r.get("sva_control_reports", 0) > 0 for r in rep),
                 sva_control_reports=sum(r.get("sva_control_reports", 0) for r in rep),
                 sva_info=rep[0].get("sva_info"), timeunit_probe=rep[0].get("timeunit_probe"),
                 perturbed={k: dict(n=sum(1 for x, _ in pert if x == k),
                                    accept=sum(1 for (x, _), r in zip(pert, prep) if x == k and r["verdict"] == "ACCEPT"),
                                    sva_reports_bound=sum(r.get("component_errors", {}).get("sva", 0)
                                                          for (x, _), r in zip(pert, prep) if x == k))
                            for k in ("late_launch_half", "oe_off_on_ones", "lead_long_12")},
                 port_intended_sva_reject=sum(L.port(t, variant, intended=2)["verdict"] != "ACCEPT" for t in trs))
        if variant == "master":
            ps = L.replay_many(trs, "master", jobs=2, build_variant="ps")
            sites = {}
            for r in ps:
                if r["verdict"] != "ACCEPT":
                    s = r["reports"][0].split("file=")[1].split()[0] if r.get("reports") else "?"
                    sites[s] = sites.get(s, 0) + 1
            d.update(ps_build_reject=sum(r["verdict"] != "ACCEPT" for r in ps), ps_build_sites=sites,
                     ps_reject_by_cpha={str(c): sum(1 for cfg, r in zip(cfgs, ps) if cfg["cpha"] == c and r["verdict"] != "ACCEPT")
                                        for c in (0, 1)},
                     n_by_cpha={str(c): sum(1 for cfg in cfgs if cfg["cpha"] == c) for c in (0, 1)},
                     port_intended_lead_reject=sum(L.port(t, "master", intended=1)["verdict"] != "ACCEPT" for t in trs),
                     port_intended_agrees_ps=sum((L.port(t, "master", intended=1)["verdict"] == "ACCEPT") == (r["verdict"] == "ACCEPT")
                                                 for t, r in zip(trs, ps)))
        out[variant] = d
        print(variant, json.dumps(d), flush=True)
    (OUT / "controls.json").write_text(json.dumps(out, indent=1))


# ------------------------------------------------------------------------------------------------
# Tables
# ------------------------------------------------------------------------------------------------
def report(a):
    o = []
    j = lambda p: json.loads((OUT / p).read_text())   # noqa: E731
    if (OUT / "calib_summary.json").exists():
        c = j("calib_summary.json")
        o += ["## Calibration", "", "| RTL | Space | n | two commands | spec default | STRETCH=0 | SD_SKEW=0 | EOT_CHECK=1 | RX_AMB=0 | other doc | STRICT | STRICT ids | silent ids, default | silent ids, CMD_LAT_DEF per configuration | no verdict | oracle cfg_oob | stall | port reject / flags / race | real classes reject | seq ok | race free | n_compared != port | port INTENDED lead reject |", "|" + "---|" * 23]
        for k, v in c.items():
            ver, sp = k.split("_")
            o.append(f"| {ver} | {sp} | {v['n']} | {v['two_cmd']} | {v['default']['spec_viol']} | {v['stretch0']['spec_viol']} | {v['skew0']['spec_viol']} | {v['eot1']['spec_viol']} | {v['rxamb0']['spec_viol']} | {v['other_doc']['spec_viol']} | {v['strict']['spec_viol']} | {v['strict']['spec_ids']} | {v['default']['silent_ids']} | {v['latcfg']['silent_ids']} | {v['no_verdict']} | {v['oracle_cfg_oob']} | {v['stall']} | {v['port_reject']} / {v['port_oob']} / {v['port_race']} | {v['replay_reject']} | {v['replay_seq_ok']} | {v['replay_race_free']} | {v['n_compared_bad']} | {v['port_intended_lead_reject']} |")
    if (OUT / "classes_summary.json").exists():
        c = j("classes_summary.json")
        for ver in c:
            o += ["", f"## Directed classes, {ver} ({c[ver]['n_recordings']} recordings)", "",
                  "| Class | n | spec_viol default (ids) | real ACCEPT | real REJECT (sites) | escapes: violating, accepted, race-free, in-scenario | of these: regression sub-slice | two commands (all bytes compared) | n_compared min | violating and accepted, race-dependent only | clean by default, violating under (accepted) | rejected and spec-clean | port != real |", "|" + "---|" * 13]
            for k, v in c[ver]["classes"].items():
                ou = ", ".join(f"{x} {v['only_under'][x]} ({v['only_under_accepted'][x]})" for x in v["only_under"] if v["only_under"][x])
                o.append(f"| `{k}` | {v['n']} | {v['spec_viol']} ({', '.join(v['req_ids'])}) | {v['accept']} | {v['reject']} ({', '.join(x.replace('spi_host_scoreboard.sv', '') for x in v['reject_sites'])}) | {v['accept_specviol_racefree_seqok']} | {v['escapes_reg_subslice']} | {v.get('escapes_two_cmd')} ({v.get('escapes_two_cmd_all_compared')}) | {v['escapes_n_compared_min']} | {v['accept_specviol_race_only']} | {ou or '-'} | {v['reject_specclean']} | {v['port_disagree']} |")
    if (OUT / "mutants_summary.json").exists():
        c = j("mutants_summary.json")
        for ver in c:
            o += ["", f"## Mutants, {ver} ({c[ver]['n']} configurations)", "",
                  "| Mutant | no trace | activated | spec_viol default (ids) | real ACCEPT | real REJECT (sites) | escapes (race-free) | regression sub-slice | two commands | all bytes compared | n_compared min | race-dependent | default-clean, violating under (accepted) | rejected, spec-clean | out of scenario |", "|" + "---|" * 15]
            for k, v in c[ver]["mutants"].items():
                ou = ", ".join(f"{x} {v['only_under'][x]} ({v['only_under_accept'][x]})" for x in v["only_under"] if v["only_under"][x])
                o.append(f"| `{k}` | {v['no_trace']} | {v['activated']} | {v['spec_viol']} ({', '.join(f'{a} {b}' for a, b in sorted(v['req_ids'].items()))}) | {v['accept']} | {v['reject']} ({', '.join(f'{a} {b}' for a, b in v['reject_sites'].items()).replace('spi_host_scoreboard.sv', '')}) | {v['escape']} | {v['escape_reg']} | {v['escape_two_cmd']} | {v['escape_all_bytes']} | {v['escape_n_compared_min']} | {v['escape_race_dep']} | {ou or '-'} | {v['reject_specclean']} | {v['oob']} |")
    sd = OUT / "stages"
    if sd.is_dir():
        o += ["", "## Free-pin cells", "", "| Stage | Cell | Result | Step / last frame | Wall (s) | Port | n_compared | Oracle ids (default) | stricter | Baseline RTL | Real classes | seq ok | race free |", "|" + "---|" * 13]
        for f in sorted(sd.glob("c*.json")):
            r = json.loads(f.read_text())
            for cell, x in r["cells"].items():
                w = x.get("witness", {})
                orc = w.get("oracle", {})
                o.append(f"| {r['stage']['name']} | {cell} | {x['status']} | {x.get('fail_step') if x['status'] == 'FAIL' else x.get('last_frame')} | {x['wall_s']} | {w.get('port', {}).get('verdict', '')} {','.join(w.get('port', {}).get('errors', []))} | {w.get('port', {}).get('n_compared', '')} | {' '.join(orc.get('default', {}).get('spec', []))} | {' '.join(k for k in STRICTER if orc.get(k, {}).get('spec') and not orc.get('default', {}).get('spec'))} | {w.get('baseline', '')} | {w.get('replay', {}).get('verdict', '')} {' '.join(z.split('file=')[1].split()[0] for z in w.get('replay', {}).get('reports', [])[:1] if 'file=' in z)} | {w.get('replay', {}).get('sequence_order_ok', '')} | {w.get('replay', {}).get('race_free', '')} |")
        o += ["", "## RTL-in-the-loop stages", "", "| Stage | Kind | RTL | Bounds | Depth | Result | Failed | Step | Last frame | Wall (s) | Vacuity step | Witness checks |", "|" + "---|" * 12]
        for f in sorted(sd.glob("b*.json")):
            r = json.loads(f.read_text())
            m, v = r["runs"]["main"], r["runs"].get("vac", {})
            def wsum(w):
                if not w:
                    return ""
                return (f"resim {w.get('resim_identical')}; port {w['port']['verdict']} {','.join(w['port']['errors'])} n={w['port']['n_compared']}; "
                        f"oracle {w['oracle']['spec']}; real {w['replay']['verdict']} "
                        f"{' '.join(z.split('file=')[1].split()[0] for z in w['replay']['reports'][:1] if 'file=' in z)} seq {w['replay']['sequence_order_ok']} race_free {w['replay']['race_free']}")
            o.append(f"| {r['stage']['name']} | {r['stage']['kind']} | {r['stage']['rtl']} | {r['stage']['bounds']} | {r['stage']['depth']} | {m['status']} | {m.get('failed')} | {m.get('fail_step')} | {m.get('last_frame')} | {m['wall_s']} + {v.get('wall_s', 0)} | {v.get('fail_step')} | main: {wsum(m.get('witness'))} vac: {wsum(v.get('witness'))} |")
    if (OUT / "controls.json").exists():
        o += ["", "## Controls", "", "```", json.dumps(j("controls.json"), indent=1), "```"]
    (OUT / "tables.md").write_text("\n".join(o) + "\n")
    print(f"wrote {OUT / 'tables.md'}")


def fixup(a):
    """Recompute the witness checks of the counterexample runs from their stored VCD (records
    written before check_rtl_witness dropped the sample beyond the failing step)."""
    for f in sorted((OUT / "stages").glob("b*.json")):
        rec = json.loads(f.read_text())
        ch = False
        for key, r in rec["runs"].items():
            name = rec["stage"]["name"] + ("_vac" if key == "vac" else "")
            vcd = FB / name / "engine_0/trace.vcd"
            if r["status"] == "FAIL" and vcd.exists():
                try:
                    w, full = check_rtl_witness(vcd, rec["stage"]["ver"], rec["stage"]["rtl"], r["fail_step"])
                except AttributeError:      # truncated VCD: the replay of the counterexample did not complete
                    r["witness_error"] = "counterexample VCD incomplete"; ch = True
                    print(name, "VCD incomplete")
                    continue
                if rec["stage"]["kind"] == "intended":
                    pi = L.port(full, "master", intended=1)
                    w["port_intended"] = dict(verdict=pi["verdict"], errors=pi["errors"], first_err_line=pi["first_err_line"])
                r["witness"] = w; ch = True
                L.save_trace(OUT / "witnesses" / f"{name}.txt", full, comment=[f"E07 {name}: failed {r['failed']}"])
                print(name, w["resim_identical"], w["port"]["verdict"], w["port"]["errors"], w["oracle"]["spec"],
                      w["replay"]["verdict"])
        if ch:
            f.write_text(json.dumps(rec, indent=1))


def simvac(a):
    """Vacuity evidence by simulation for the sp_conf_rtl stages whose counterexample replay did
    not complete: the corner configuration of the stage's bounds on the unmodified RTL under
    Verilator, through the port, the oracle and the real classes."""
    for f in sorted((OUT / "stages").glob("b*.json")):
        rec = json.loads(f.read_text())
        st = rec["stage"]
        if not st["kind"].startswith("uni"):
            continue
        b = st["bounds"]
        maxlen = max(i for i in range(4) if (b["lenmask"] >> i) & 1)
        cfg = dict(cpol=1, cpha=1, fullcyc=0, csnlead=b["csn"], csntrail=b["csn"], csnidle=b["csn"], clkdiv=b["clkdiv"],
                   n_cmd=b["ncmd"], len1=maxlen, dir1=3, data1=0xa5c33c5a, len2=maxlen, dir2=3, data2=0x12345678,
                   tx1_at=2, cmd1_gap=3, cmd2_gap=3, tx2_at=2 + 3 + 3, rx_lag=13 if b["reg"] else 9, rx_gap=4, eot_gap=17,
                   dev_mode=0 if b["reg"] else 1, dev_bits=0x5a3cc3a596f00f69)
        tr = L.rtl(cfg, st["rtl"])
        p, j = L.port(tr, st["ver"], reg_only=int(b["reg"])), L.judge(tr, st["ver"])
        r = L.slim(L.replay_many([tr], st["ver"], jobs=1)[0])
        rec["sim_vac"] = dict(cfg=cfg, lines=len(tr.lines), last_step=PRE + len(tr.lines), port=p, oracle=j, replay=r)
        f.write_text(json.dumps(rec, indent=1))
        L.save_trace(OUT / "witnesses" / f"{st['name']}_simvac.txt", tr, comment=[f"E07 {st['name']}: corner configuration, Verilator"])
        print(st["name"], "lines", len(tr.lines), "last step", PRE + len(tr.lines), "p_end", b["p_end"], p["verdict"], p["n_compared"],
              p["oob"], j["spec"], j["has_verdict"], r["verdict"], r["sequence_order_ok"], r["race_free"])


def races(a):
    """Every race-flagged trace that is accepted and violates the default reading (directed
    classes and mutants) replayed under the six pin orders of the replay engine's race control.
    Traces are regenerated from the stored configurations (deterministic)."""
    out = {}
    for variant, sfx in (("master", "m"), ("eg", "e")):
        res = {}
        d = json.loads((OUT / f"classes_{variant}.json").read_text())["records"]
        sel = [r for r in d if r["replay"]["verdict"] == "ACCEPT" and r["judge"]["default"]["spec"] and not r["replay"]["race_free"]]
        trs, keys, cache = [], [], {}
        for r in sel:
            k = (r["space"], r["i"])
            if k not in cache:
                cache[k] = L.rtl(r["cfg"], variant)
            p = K.CLASSES[r["cls"]](cache[k])
            trs.append(p); keys.append("class " + r["cls"])
        m = json.loads((OUT / f"mutants_{variant}.json").read_text())["records"]
        for nm, rr in m.items():
            for r in rr:
                if "replay" in r and r["replay"]["verdict"] == "ACCEPT" and r["judge"]["default"]["spec"] and \
                   (not r["replay"]["race_free"] or r["port"]["race_id"]):
                    trs.append(L.rtl(r["cfg"], nm)); keys.append("mutant " + nm)
        for k, o in zip(keys, L.resolutions(trs, variant)):
            s = res.setdefault(k, dict(n=0, dependent=0, all_accept=0, all_reject=0))
            s["n"] += 1; s["dependent"] += o["dependent"]; s["all_accept"] += o["all_accept"]
            s["all_reject"] += set(o["orders"].values()) == {"REJECT"}
        out[variant] = res
        print(variant, json.dumps(res), flush=True)
    (OUT / "races.json").write_text(json.dumps(out, indent=1))


def _sweep_one(job):
    variant, cfg = job
    tr = L.rtl(cfg, variant)
    j = L.judge(tr, variant)
    jt = {k: L.judge(tr, variant, **p)["spec"] for k, p in STRICTER.items()}
    return dict(cfg=cfg, spec=j["spec"], strict=[k for k, v in jt.items() if v], has_verdict=j["has_verdict"], oob=j["cfg_oob"],
                port=L.port(tr, variant, reg_only=1), _tr=tr)


def sweep(a):
    """Experiment B, exhaustive part: every CONFIGOPTS value of the slice (CPOL, CPHA, FULLCYC,
    CSNLEAD, CSNTRAIL, CSNIDLE in 0..3, CLKDIV in 0..1: 1024 values) in the regression-exact
    sub-slice (LEN = 3, device silent, read lag 12), with one TX-only command, one bidirectional
    command, and two back-to-back commands; random TXDATA words."""
    import itertools
    out = {}
    for variant in ("master", "eg"):
        rng = random.Random(f"{a.seed}/sweep/{variant}")
        jobs = []
        for cpol, cpha, fc, cl, ct, ci, cd in itertools.product((0, 1), (0, 1), (0, 1), range(4), range(4), range(4), (0, 1)):
            base = dict(cpol=cpol, cpha=cpha, fullcyc=fc, csnlead=cl, csntrail=ct, csnidle=ci, clkdiv=cd, len1=3, len2=3,
                        dev_mode=0, rx_lag=12, eot_gap=16, tx1_at=2, cmd1_gap=2, cmd2_gap=2, max_lines=900)
            for kind in ("tx", "bidir", "two"):
                c = dict(base, data1=rng.getrandbits(32), data2=rng.getrandbits(32))
                if kind == "two":
                    c.update(n_cmd=2, dir1=rng.choice([2, 3]), dir2=rng.choice([2, 3]), tx2_at=2 + 2 + rng.choice([2, 8, 30]))
                else:
                    c.update(n_cmd=1, dir1=2 if kind == "tx" else 3)
                jobs.append((variant, c))
        t0 = time.time()
        with cf.ThreadPoolExecutor(3) as ex:
            recs = list(ex.map(_sweep_one, jobs))
        rep = L.replay_many([r["_tr"] for r in recs], variant, jobs=2)
        bad = []
        for r, p in zip(recs, rep):
            exp = sum(4 + (4 if r["cfg"][f"dir{k}"] == 3 else 0) for k in range(1, r["cfg"]["n_cmd"] + 1))
            ok = (p["verdict"] == "ACCEPT" and r["port"]["verdict"] == "ACCEPT" and not r["spec"] and not r["strict"]
                  and r["has_verdict"] and not r["oob"] and not r["port"]["cfg_oob"] and not r["port"]["scn_oob"]
                  and not r["port"]["race_id"] and p["sequence_order_ok"] and p["race_free"] and p["regression_subslice"]
                  and r["port"]["n_compared"] == exp and p["n_compared"] == exp and p["n_ignored"] == 0)
            if not ok:
                bad.append(dict(cfg=r["cfg"], spec=r["spec"], strict=r["strict"], port=r["port"], replay=L.slim(p)))
        # per-recording records (docs/AUDIT_E07.md, I2 / R12): written by every run from now on
        (OUT / f"sweep_{variant}.json").write_text(json.dumps([dict(
            cfg=r["cfg"], spec=r["spec"], strict=r["strict"], has_verdict=r["has_verdict"], oob=r["oob"],
            port=dict(verdict=r["port"]["verdict"], n_compared=r["port"]["n_compared"], oob=r["port"]["oob"]),
            replay=L.slim(p)) for r, p in zip(recs, rep)]))
        out[variant] = dict(n=len(recs), configopts=1024, not_ok=len(bad), examples=bad[:5], wall_s=round(time.time() - t0, 1),
                            real_accept=sum(p["verdict"] == "ACCEPT" for p in rep),
                            spec_clean=sum(not r["spec"] and not r["strict"] for r in recs))
        print(variant, json.dumps({k: v for k, v in out[variant].items() if k != "examples"}), flush=True)
    (OUT / "sweep.json").write_text(json.dumps(out, indent=1))


def followup(a):
    """Measurements requested by docs/AUDIT_E07.md (R4, R14).
    later:  for every escape of the directed classes and of the mutant campaign, whether a byte
            sampled by the monitor is compared on or after the first violating line (the compare
            of an RXDATA word at its read is not counted: lower bound).  Traces are regenerated
            from the stored configurations (deterministic).
    status: the two ACTIVE classes with a STATUS read delivered to the scoreboard (replay option
            status_read): active_early with ACTIVE = 1 on lines 0..1 and the read response on
            line 1; active0 with the read response four lines after the first fall of csb."""
    out = dict(later={}, status={})
    for variant, sfx in (("master", "m"), ("eg", "e")):
        res = {}
        def tally(key, tr, viol):
            pr = L.C.run(L.to_ref(tr), variant)
            s = res.setdefault(key, dict(escapes=0, later=0))
            s["escapes"] += 1
            s["later"] += any(b[0] >= viol for b in pr.bytes)
        d = json.loads((OUT / f"classes_{variant}.json").read_text())["records"]
        cache = {}
        for r in d:
            j, rp, pt = r["judge"]["default"], r["replay"], r["port"]
            if not (j["spec"] and rp["verdict"] == "ACCEPT" and rp["sequence_order_ok"] and rp["race_free"] and rp["wiring_ok"]
                    and not j["cfg_oob"] and not pt["cfg_oob"] and not pt["scn_oob"] and pt["n_compared"] >= 1):
                continue
            k = (r["space"], r["i"])
            if k not in cache:
                cache[k] = L.rtl(r["cfg"], variant)
            tally("class " + r["cls"], K.CLASSES[r["cls"]](cache[k]), j["viol_line"])
        m = json.loads((OUT / f"mutants_{variant}.json").read_text())["records"]
        for nm, rr in m.items():
            for r in rr:
                if "replay" not in r:
                    continue
                j, rp, pt = r["judge"]["default"], r["replay"], r["port"]
                if (j["spec"] and rp["verdict"] == "ACCEPT" and rp["sequence_order_ok"] and rp["race_free"] and rp["wiring_ok"]
                        and not j["cfg_oob"] and not pt["cfg_oob"] and not pt["scn_oob"] and not pt["race_id"] and pt["n_compared"] >= 1):
                    tally("mutant " + nm, L.rtl(r["cfg"], nm), j["viol_line"])
        out["later"][variant] = res
        print(variant, "later", json.dumps(res), flush=True)
        rng = random.Random(f"{a.seed}/status/{variant}")
        st = {}
        for cls in ("active_early", "active0"):
            trs, specs = [], []
            for _ in range(30):
                cfg = L.rand_cfg(rng, "reg")
                if cls == "active0":
                    cfg["n_cmd"] = 2
                t = L.rtl(cfg, variant)
                if cls == "active_early":
                    p = t.copy()
                    for i in (0, 1):
                        p.lines[i] = K.P._set(p.lines[i], active=1)
                    rd = 0
                else:
                    p = K.active0(t)
                    rd = L.falls_rises(t)[0][0] + 3
                trs.append(p); specs.append(dict(trace=p, status_read=[rd]))
            import batch
            rep = batch.run_many(specs, version=variant, jobs=2)
            st[cls] = dict(n=len(trs), spec_viol=sum(bool(L.judge(t, variant)["spec"]) for t in trs),
                           accept=sum(r["verdict"] == "ACCEPT" for r in rep),
                           seq_ok=sum(bool(r.get("sequence_order_ok")) for r in rep),
                           harness_error=sum(r["verdict"] not in ("ACCEPT", "REJECT") for r in rep),
                           status_read_in_writes=sum("STATUS" in json.dumps(r.get("writes", "")) for r in rep))
        out["status"][variant] = st
        print(variant, "status", json.dumps(st), flush=True)
    (OUT / "followup.json").write_text(json.dumps(out, indent=1))

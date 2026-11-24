#!/usr/bin/env python3
"""Experiment E08: control conformance of the OpenTitan CSRNG UVM checker (monitor + scoreboard)
with the documentation, scenario v1 (one hardware application interface), both pinned versions.

  e08_csrng.py calib   [--n 400] [--seed 8] [--noog 60] [--versions master eg]   # experiments A, B
  e08_csrng.py perturb [--n 120] [--seed 8]                                       # experiment C (simulation)
  e08_csrng.py formal  [--stage NAME ...]                                         # experiment C (formal)
  e08_csrng.py mutants [--n 100] [--seed 8]                                       # rule 6
  e08_csrng.py arb     [--n 40]                                                   # experiment E
  e08_csrng.py tables                                                             # results/e08/tables.md

Outputs under results/e08/.  Components are read unchanged (harness/formal_csrng/e08lib.py).
Run with .venv/bin/python from the repository root.
"""
from __future__ import annotations
import argparse, collections, json, pathlib, random, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_csrng"))
import e08lib as L   # noqa: E402
T = L.T

ALT = {"default": {}, "ERR_TAINT0": dict(ERR_TAINT=0), "INST_SEQ_ONLY": dict(INST_SEQ_ONLY=1),
       "FIPS_CONST": dict(FIPS_CONST=1), "STRICT": dict(STRICT=1)}


def judge_all(lt, version):
    return {k: L.judge(lt, version, **p) for k, p in ALT.items()}


def stream_desc(scn):
    return [dict(acmd=c["acmd"], clen=c.get("clen", 0), flag0=c.get("flag0", 9), glen=c.get("glen", 0)) for c in scn["cmds"]]


def acks(tr):
    return [(i, l.sts) for i, l in enumerate(tr.lines) if l.ack]


# ================================================================================================
# A + B: calibration and completeness direction by simulation
# ================================================================================================
def cmd_calib(a):
    for v in a.versions:
        t0 = time.time()
        rows, traces = [], []
        scns = [("gram", s["name"], s) for s in L.R.gen_scenarios(a.n, a.seed, v)]
        scns += [("oog6", k, s) for k, s in L.oog_streams().items()]
        scns += [("oogv", k, s) for k, s in L.oog_variants(a.noog, a.seed).items()]
        for cls, name, s in scns:
            tr = L.R.run(s, v)
            lt = L.label(tr, v)
            j = judge_all(lt, v)
            # oracle of the OTHER documentation version on the same trace (DOC_VERSION triage)
            other = "eg" if v == "master" else "master"
            jo = L.judge(lt, other)
            p = L.port(lt, v)
            ws = [(i, l.tag) for i, l in enumerate(lt.lines) if l.gv and l.gr]
            rows.append(dict(cls=cls, name=name, lines=len(tr.lines), meta=tr.meta, stream=stream_desc(s),
                             cfg={k: lt.cfg[k] for k in ("fips_force_en", "fips_force", "reseed_interval")},
                             oracle=j, oracle_other_doc=jo, port_rejected=p["rejected"], port=p, acks=acks(tr),
                             n_words=len(ws), arb_nonzero=sum(1 for l in tr.lines if l.arb)))
            traces.append(tr)
            if cls != "gram":
                L.wtrace(L.RES / f"oog/{v}_{name}.txt", lt)
        rep = L.replay_many(traces, v, jobs=2)
        for r, x in zip(rows, rep):
            r["replay"] = L.slim(x)
        # keep the trace of every in-grammar disagreement
        for r, tr in zip(rows, traces):
            if r["cls"] == "gram" and (r["oracle"]["default"]["spec"] or r["replay"]["verdict"] != "ACCEPT"):
                L.wtrace(L.RES / f"calib_traces/{v}_{r['name']}.txt", L.label(tr, v))
        L.dump(L.RES / f"calib_{v}.json", dict(version=v, n=a.n, seed=a.seed, noog=a.noog, wall_s=round(time.time() - t0, 1), rows=rows))
        summarise_calib(v)


def summarise_calib(v):
    d = json.loads((L.RES / f"calib_{v}.json").read_text())
    out = {}
    for cls in ("gram", "oog6", "oogv"):
        rs = [r for r in d["rows"] if r["cls"] == cls]
        sil = collections.Counter(s for r in rs for s in r["oracle"]["default"]["silent"])
        spec = collections.Counter(s for r in rs for s in r["oracle"]["default"]["spec"])
        out[cls] = dict(n=len(rs), completed=sum(r["meta"]["completed"] for r in rs),
                        spec_viol=sum(bool(r["oracle"]["default"]["spec"]) for r in rs), spec_ids=dict(spec),
                        silent_any=sum(bool(r["oracle"]["default"]["silent"]) for r in rs), silent_ids=dict(sorted(sil.items())),
                        strict_ids=dict(collections.Counter(s for r in rs for s in r["oracle"]["STRICT"]["spec"])),
                        alt_spec={k: sum(bool(r["oracle"][k]["spec"]) for r in rs) for k in ALT},
                        replay=dict(collections.Counter(r["replay"]["verdict"] for r in rs)),
                        port_vs_replay_differ=sum((r["replay"]["verdict"] == "REJECT") != r["port_rejected"]
                                                  for r in rs if r["replay"]["verdict"] != "INVALID" and not r["port"]["cfg_oob"]),
                        port_flagged=sum(bool(r["port"]["cfg_oob"]) for r in rs),
                        n_compared=[min((r["replay"].get("n_compared") or 0) for r in rs), max((r["replay"].get("n_compared") or 0) for r in rs)] if rs else None,
                        cmds=sum(len(r["stream"]) for r in rs), words=sum(r["n_words"] for r in rs),
                        arb_nonzero=sum(r["arb_nonzero"] for r in rs), alerts=sum(r["meta"]["alert_cycles"] > 0 for r in rs))
    L.dump(L.RES / f"calib_{v}_summary.json", out)
    print(v, json.dumps(out, indent=1))


# ================================================================================================
# C (formal): oracle x port, free pins
# ================================================================================================
BOUNDS = {"s1": dict(depth=20, V=["NC=3", "GL=1", "CLEN=0", "NS=2"]),
          "s2": dict(depth=26, V=["NC=4", "GL=2", "CLEN=1", "NS=2"]),
          "s3": dict(depth=34, V=["NC=5", "GL=3", "CLEN=1", "NS=2"])}
SPEC_REQS = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 22, 23, 24, 25]
BASE_D = ["A_ARB", "A_SEQ", "A_DONE", "A_ESLAT", "A_SEEDWIN", "A_NORACE", "A_NOB"]


def stage_list(stages, versions, grams, reqs, query="Q_REQ", extra_d=(), extra_v=(), tag=""):
    out = []
    for st in stages:
        for v in versions:
            for g in grams:
                for k in reqs:
                    d = [query] + [x for x in BASE_D] + (["A_GRAM"] if g == "g" else ["A_RI_SMALL"]) + list(extra_d)
                    out.append(dict(name=f"{st}{tag}_{v[0]}_{g}_r{k:02d}", stage=st, version=v, gram=g, req=k, query=query,
                                    depth=BOUNDS[st]["depth"], defines=d, values=BOUNDS[st]["V"] + [f"REQ={k}"] + list(extra_v)))
    return out


def classify(val, gram):
    rp = val["replay"]
    if rp["verdict"] == "TIMEOUT":
        return "WOULD TIME OUT (replay verdict TIMEOUT: sequence pending or seed wait)"
    if rp["verdict"] not in ("ACCEPT", "REJECT"):
        return "INVALID REPLAY (no evidence)"
    if not val["oracle"]["spec"]:
        return "NO VIOLATION IN THE PYTHON ORACLE"
    if rp["verdict"] == "REJECT":
        return "REJECTED BY THE REAL CLASSES"
    b = val.get("rtl_baseline", {})
    if b.get("spec") != [] or not b.get("completed"):
        return "ACCEPTED; BASELINE RTL NOT CLEAN OR INCOMPLETE"
    sq = val["seq"]
    if sq["pending"]:
        return "WOULD TIME OUT (command pending at the end)"
    if val.get("order_dependent"):
        return "ACCEPTED; ORDER-DEPENDENT (ack on the glen-th rising edge)"
    if not val["cmp_after"]:
        return "ACCEPTED; NO COMPARISON AT OR AFTER THE VIOLATION"
    if not sq["producible"]:
        return "ACCEPTED; NOT SEQUENCE-PRODUCIBLE"
    if sq["l3"]:
        return "SCOREBOARD ESCAPE; L3 FLAGS"
    if rp.get("sva_err"):
        return "SCOREBOARD ESCAPE; L2 FLAGS"
    return "ESCAPE; L2 AND L3 SILENT"


def run_stage(job, params=None, checker_dir=None, query_kind="esc"):
    import run_cs, validate_cs as V
    r = run_cs.run(job["name"], job["depth"], job["version"], job["defines"], job["values"], checker_dir=checker_dir)
    rec = dict(job, status=r["status"], sha256_16=r.get("sha256_16"), wall_s=r["wall_s"], engine=r["engine"], max_lines=r["max_lines"], checker_dir=r["checker_dir"])
    if r["status"] == "VOID":
        rec["void_reason"] = r.get("void_reason")
    if r["status"] == "FAIL" and r.get("vcd"):
        tr = V.witness_trace(r["vcd"], job["version"], gram=job["gram"] == "g")
        L.wtrace(L.RES / f"witnesses/{job['name']}.txt", tr)
        if checker_dir is None:
            val = V.validate(tr, job["version"], True, params=params, baseline=query_kind == "esc")
            val["kind"] = classify(val, job["gram"]) if query_kind == "esc" else query_kind
            rec["witness"] = val
        rec["lines"] = len(tr.lines)
    L.dump(L.RES / f"stages/{job['name']}.json", rec)
    return rec


def run_jobs(jobs, par=3, **kw):
    import concurrent.futures as cf
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=par) as ex:
        res = list(ex.map(lambda j: run_stage(j, **kw), jobs))
    for r in res:
        w = r.get("witness", {})
        print(f"{r['name']:28s} {r['status']:6s} {r['wall_s']:7.1f}s  {w.get('kind', '')}  {w.get('first_req', '')}", flush=True)
    print(f"{len(jobs)} runs in {time.time() - t0:.0f} s", flush=True)
    return res


def cmd_formal(a):
    jobs = []
    for fam in a.fams:
        xd = {"f1": [], "f2": ["A_L2", "A_L3"]}[fam]
        for g in a.grams:
            jobs += stage_list(a.stages, a.versions, [g], a.reqs or SPEC_REQS,
                               extra_d=[d for d in xd if not (d == "A_L3" and g == "o")], tag="" if fam == "f1" else "b")
    if a.only:
        jobs = [j for j in jobs if any(x in j["name"] for x in a.only)]
    run_jobs(jobs, par=a.par)


# ================================================================================================
# Rule 6: RTL mutants, real data, real classes
# ================================================================================================
def pins(tr):
    return [(l.rv, l.rr, l.bus, l.ack, l.sts, l.gv, l.gr, l.gf, l.er, l.ea, l.ef, l.gb if l.gv else None) for l in tr.lines]


def judge_run(tr, v, scn_name, base_tr=None):
    """One real-data trace: oracle, sequence model, activation against the baseline trace."""
    import validate_cs as V
    lt = L.label(tr, v)
    j = L.judge(lt, v)
    jf = L.judge(lt, v, FIPS_CONST=1)
    reqs = [k for k in j["first"] if k.startswith("REQ")]
    vline = min((j["first"][k] for k in reqs), default=None)
    return dict(name=scn_name, lines=len(tr.lines), completed=tr.meta.get("completed") if hasattr(tr, "meta") else None,
                alert=tr.meta.get("alert_cycles") if hasattr(tr, "meta") else None,
                spec=j["spec"], silent=j["silent"], first_req=sorted(k for k in reqs if j["first"][k] == vline), viol_line=vline,
                spec_fips_const=jf["spec"], seq=V.seq_model(lt), order_dependent=V.order_dependent(lt),
                activated=(pins(tr) != pins(base_tr)) if base_tr is not None else None)


def add_replay(rows, traces, v):
    import validate_cs as V
    reps = L.BT.run_many(traces, v, jobs=2, items=True)
    for r, x in zip(rows, reps):
        r["replay"] = L.slim(x)
        r["cmp_after"] = V.cmp_after(r["viol_line"], x) if r["viol_line"] is not None else None
        acc = x["verdict"] == "ACCEPT"
        r["n_ignored"] = x.get("n_ignored")
        r["time_out"] = bool(r["seq"]["pending"]) or not r["completed"]   # the real test ends in the 200 ms test timeout
        r["escape"] = bool(r["spec"]) and acc and bool(r["cmp_after"]) and not r["time_out"] and not r["order_dependent"]
        r["escape_bench"] = r["escape"] and r["seq"]["producible"] and not r["seq"]["l3"] and not x.get("sva_err")


def tally(rows):
    n = len(rows)
    c = collections.Counter()
    for r in rows:
        v = r["replay"]["verdict"]
        c["n"] += 1
        c["activated"] += bool(r["activated"])
        c["completed"] += bool(r["completed"])
        c["spec_viol"] += bool(r["spec"])
        c["accept"] += v == "ACCEPT" and not r["time_out"]
        c["reject"] += v == "REJECT"
        c["invalid"] += v == "INVALID"
        c["spec_viol_accept"] += bool(r["spec"]) and v == "ACCEPT" and not r["time_out"]
        c["escape"] += r["escape"]
        c["escape_bench"] += r["escape_bench"]
        c["l3"] += bool(r["seq"]["l3"])
        c["l2"] += bool(r["replay"].get("sva_err"))
        to = v == "TIMEOUT" or (r["time_out"] and v == "ACCEPT")   # no checker report; the real test cannot end
        c["pending"] += r["time_out"]
        c["timeout_accept"] += to
        c["timeout_spec_accept"] += to and bool(r["spec"])
        c["order_dep"] += bool(r["order_dependent"])
        c["order_dep_spec_accept"] += bool(r["order_dependent"]) and v == "ACCEPT" and bool(r["spec"])
        c["not_producible_spec_accept"] += bool(r["spec"]) and v == "ACCEPT" and not r["seq"]["producible"] and not r["time_out"]
        c["ignored_gt0_escape"] += r["escape"] and bool(r["n_ignored"])
        c["silent_only_accept"] += (not r["spec"]) and bool(set(r["silent"]) - {"S-01"}) and v == "ACCEPT" and bool(r["activated"])
        c["fips_const_viol_accept"] += bool(r["spec_fips_const"]) and not r["spec"] and v == "ACCEPT"
    out = dict(c)
    out["first_req"] = dict(collections.Counter(k for r in rows for k in r["first_req"]))
    out["silent_ids"] = dict(collections.Counter(k for r in rows for k in r["silent"] if k != "S-01"))
    esc = [r["replay"]["n_compared"] for r in rows if r["escape"]]
    out["n_compared_escapes"] = [min(esc), max(esc)] if esc else None
    return out


def cmd_mutants(a):
    import make_mutants as MM
    MM.make()
    res = json.loads((L.RES / "mutants.json").read_text()) if (L.RES / "mutants.json").exists() else {}
    for name in (a.only or MM.names()):
        v = L.R.base_of(name)
        t0 = time.time()
        try:
            L.R.build(name)
        except SystemExit as e:
            res[name] = dict(error=str(e)[-400:]); continue
        scns = L.R.gen_scenarios(a.n, a.seed, v)
        rows, traces = [], []
        for s in scns:
            s = dict(s, max_lines=30000)
            bt = L.R.run(s, v)
            try:
                tr = L.R.run(s, name)
            except SystemExit as e:
                rows.append(dict(name=s["name"], sim_error=str(e)[-200:])); continue
            rows.append(judge_run(tr, v, s["name"], bt)); traces.append(tr)
        good = [r for r in rows if "sim_error" not in r]
        add_replay(good, traces, v)
        ex = next((i for i, r in enumerate(good) if r["escape_bench"]), next((i for i, r in enumerate(good) if r["escape"]), None))
        if ex is not None:
            L.wtrace(L.RES / f"mutants/{name}_ex.txt", L.label(traces[ex], v))
        info = MM.M[name[4:-2]]
        res[name] = dict(base=v, mech=info["mech"], plaus=info["plaus"], what=info["what"], n=a.n, seed=a.seed,
                         sim_errors=len(rows) - len(good), tally=tally(good), example=good[ex]["name"] if ex is not None else None,
                         wall_s=round(time.time() - t0, 1), rows=good)
        L.dump(L.RES / "mutants.json", res)
        print(name, json.dumps(res[name]["tally"]), flush=True)


# ================================================================================================
# C (simulation): perturbation classes on real RTL traces
# ================================================================================================
def _acked(tr):
    return [c for c in T.commands(tr) if c.ack_line is not None]


def x_ack_widened_last(tr):
    c = _acked(tr)
    if not c or c[-1].hdr_line != T.commands(tr)[-1].hdr_line: return None
    a = c[-1].ack_line
    return L.TG._insert(tr, a + 1, [tr.lines[a].copy()])


def x_ack_duplicated_last(tr):
    c = _acked(tr)
    if not c or c[-1].hdr_line != T.commands(tr)[-1].hdr_line: return None
    a = c[-1].ack_line
    base = L.TG._idle_like(tr.lines[a + 1]) if a + 1 < len(tr.lines) else L.TG._idle_like(tr.lines[a])
    return L.TG._insert(tr, a + 1, [base, tr.lines[a].copy()])


def x_sts_wrong_at_last_ack(tr):
    c = _acked(tr)
    if not c or c[-1].hdr_line != T.commands(tr)[-1].hdr_line: return None
    out = tr.copy(); out.lines[c[-1].ack_line].sts = 1
    return out


def x_ack_early_gen(tr):
    """The acknowledgement of a Generate is moved to the line after the first line on which its
    last word is offered, when that word waits for genbits_ready for at least two more lines."""
    for c in _acked(tr):
        if c.acmd != T.GEN or not c.gb_lines or len(c.gb_lines) != c.glen: continue
        h = c.gb_lines[-1]
        f = h
        while f > 0 and tr.lines[f - 1].gv and not tr.lines[f - 1].gr: f -= 1
        if h - f < 3: continue
        out = tr.copy()
        out.lines[c.ack_line].ack = 0
        out.lines[f + 1].ack = 1; out.lines[f + 1].sts = tr.lines[c.ack_line].sts
        return out
    return None


def x_surplus_word_after_ack(tr):
    """One additional word (valid and ready, one line) two lines after the acknowledgement of a
    Generate and before the next header."""
    cs = T.commands(tr)
    for k, c in enumerate(cs):
        if c.acmd != T.GEN or c.ack_line is None or not c.gb_lines: continue
        nxt = cs[k + 1].hdr_line if k + 1 < len(cs) else len(tr.lines)
        a = c.ack_line
        if a + 1 >= len(tr.lines) or any(tr.lines[i].rv for i in range(a, min(a + 2, len(tr.lines)))): continue
        src = tr.lines[c.gb_lines[-1]]
        base = L.TG._idle_like(tr.lines[a + 1])
        w = base.copy(); w.gv, w.gr, w.gb, w.gf = 1, 1, src.gb, src.gf
        return L.TG._insert(tr, a + 1, [base.copy(), w, base.copy()])
    return None


XPERTURB = [("ack_widened_last", x_ack_widened_last, "acknowledgement of the last command two cycles wide"),
            ("ack_duplicated_last", x_ack_duplicated_last, "acknowledgement of the last command duplicated"),
            ("sts_wrong_at_last_ack", x_sts_wrong_at_last_ack, "status 1 on the acknowledgement line of the last command only"),
            ("ack_early_gen", x_ack_early_gen, "acknowledgement of a Generate before the handshake of its last word"),
            ("surplus_word_after_ack", x_surplus_word_after_ack, "one surplus word after the acknowledgement of a Generate")]


def cmd_perturb(a):
    classes = list(L.TG.PERTURB) + XPERTURB
    for v in a.versions:
        t0 = time.time()
        scns = L.R.gen_scenarios(a.n, a.seed, v)
        base = [L.R.run(s, v) for s in scns]
        res = {}
        for cname, fn, desc in classes:
            rows, traces = [], []
            for s, bt in zip(scns, base):
                try:
                    pt = fn(bt)
                except Exception as e:      # a perturbation that does not apply to this trace
                    pt = None
                if pt is None:
                    continue
                pt.meta = dict(completed=True, alert_cycles=0)
                r = judge_run(pt, v, s["name"]); r["activated"] = True
                rows.append(r); traces.append(pt)
            add_replay(rows, traces, v)
            ex = next((i for i, r in enumerate(rows) if r["escape_bench"]), next((i for i, r in enumerate(rows) if r["escape"]), None))
            if ex is not None:
                L.wtrace(L.RES / f"perturb/{v}_{cname}_ex.txt", L.label(traces[ex], v))
            res[cname] = dict(desc=desc, tally=tally(rows), example=rows[ex]["name"] if ex is not None else None,
                              rows=[{k: r[k] for k in ("name", "spec", "silent", "first_req", "viol_line", "cmp_after", "escape", "escape_bench", "replay", "seq", "time_out", "order_dependent")} for r in rows])
            print(v, cname, json.dumps(res[cname]["tally"]), flush=True)
        L.dump(L.RES / f"perturb_{v}.json", dict(version=v, n=a.n, seed=a.seed, wall_s=round(time.time() - t0, 1), classes=res))


# ================================================================================================
# E: the DUT-internal arbiter index (trace column c1, supplied to uvm_hdl_read by the replay stub)
# ================================================================================================
def with_arb(tr, val):
    out = tr.copy()
    for l in out.lines:
        l.arb = val
    return out


def cmd_arb(a):
    P = dict(L.TG.PERTURB_BY_NAME) if hasattr(L.TG, "PERTURB_BY_NAME") else {n: f for n, f, _ in L.TG.PERTURB}
    res = {}
    for v in a.versions:
        scns = [s for s in L.R.gen_scenarios(400, a.seed, v)
                if any(c["acmd"] in (1, 2) and c["flag0"] != 6 for c in s["cmds"]) and
                any(c["acmd"] == 3 and c["glen"] <= 7 for c in s["cmds"])][:a.n]
        variants = collections.OrderedDict()
        rows = []
        for s in scns:
            bt = L.R.run(s, v)
            fam = {"rtl": bt, "rtl_arb1": with_arb(bt, 1), "rtl_arb2": with_arb(bt, 2), "rtl_arb3": with_arb(bt, 3)}
            for pn in ("word_missing", "sts_wrong_held", "fips_wrong", "bit_flip"):
                pt = P[pn](bt)
                if pt is not None:
                    fam[pn] = pt
                    fam[pn + "_arb1"] = with_arb(pt, 1)
            names = list(fam)
            reps = L.BT.run_many([fam[k] for k in names], v, jobs=2, items=True)
            row = dict(name=s["name"], arb_nonzero_in_rtl=sum(1 for l in bt.lines if l.arb))
            for k, x in zip(names, reps):
                j = L.judge(L.label(fam[k], v), v)
                row[k] = dict(verdict=x["verdict"], n_compared=x.get("n_compared"), n_ignored=x.get("n_ignored"),
                              n_items=x.get("n_items"), spec=j["spec"], report=(x.get("reports") or [""])[0][60:200])
            rows.append(row)
        agg = collections.OrderedDict()
        for k in ("rtl", "rtl_arb1", "rtl_arb2", "rtl_arb3", "word_missing", "word_missing_arb1", "sts_wrong_held", "sts_wrong_held_arb1",
                  "fips_wrong", "fips_wrong_arb1", "bit_flip", "bit_flip_arb1"):
            xs = [r[k] for r in rows if k in r]
            agg[k] = dict(n=len(xs), accept=sum(x["verdict"] == "ACCEPT" for x in xs), reject=sum(x["verdict"] == "REJECT" for x in xs),
                          timeout=sum(x["verdict"] == "TIMEOUT" for x in xs), invalid=sum(x["verdict"] == "INVALID" for x in xs), spec_viol=sum(bool(x["spec"]) for x in xs),
                          n_compared=[min(x["n_compared"] or 0 for x in xs), max(x["n_compared"] or 0 for x in xs)] if xs else None,
                          n_ignored=[min(x["n_ignored"] or 0 for x in xs), max(x["n_ignored"] or 0 for x in xs)] if xs else None)
        res[v] = dict(n=len(rows), agg=agg, rows=rows)
        print(v, json.dumps(agg, indent=1), flush=True)
    L.dump(L.RES / "arb.json", res)


# ================================================================================================
# Bounded statements: guarantee queries, non-vacuity, planted-defect controls
# ================================================================================================
GUAR = {  # name: (REQ id, extra assumptions, planted control)
    "g1": (16, ["A_NOWAIT", "A_NOSTRAY", "A_GBLATE"], "nodata"),
    "g2": (7, ["A_STSREG", "A_NOSTRAY"], "nosts"),
    "g3": (22, ["A_FORCE", "A_NOWAIT", "A_NOSTRAY", "A_GBLATE"], "nofips"),
}
CTL = {"nosts": "err_n = 1'b1; err_kind_n = E_STATUS; err_line_n = stamp;",
       "nodata": "err_n = 1'b1; err_kind_n = E_DATA; err_line_n = stamp;",
       "nofips": "err_n = 1'b1; err_kind_n = E_FIPS; err_line_n = stamp;"}


def make_ctl():
    """Modified COPIES of the ports with one check removed (planted checker defect)."""
    out = {}
    for name, stmt in CTL.items():
        d = L.B / "ctl_models" / name
        d.mkdir(parents=True, exist_ok=True)
        for f in ("csrng_checker_master.sv", "csrng_checker_eg.sv"):
            src = (L.ROOT / "checker_models/csrng" / f).read_text()
            if src.count(stmt) != 1:
                raise SystemExit(f"control {name}: statement occurs {src.count(stmt)} times in {f}")
            (d / f).write_text(src.replace(stmt, "/* PLANTED DEFECT: check removed */"))
        out[name] = d
    return out


GUAR_F = {  # final form (query Q_REQT): name: (REQ id, assumptions, planted control)
    "h1": (16, ["A_NOWAIT", "A_NOSTRAY", "A_GBLATE2", "A_GBGAP"], "nodata"),
    "h2": (7, ["A_STSREG", "A_NOSTRAY"], "nosts"),
    "h3": (22, ["A_FORCE", "A_NOWAIT", "A_NOSTRAY", "A_GBLATE2", "A_GBGAP"], "nofips"),
}


def cmd_guar(a):
    """--final: queries Q_REQT with GUAR_F (the form reported); otherwise the first form (Q_REQ, Q_G
    with GUAR; --strict: Q_REQS), kept as the record of how the statements were narrowed."""
    ctl = make_ctl()
    jobs = []
    table = GUAR_F if a.final else GUAR
    for st in a.stages:
        for v in a.versions:
            for g, (req, xd, cname) in table.items():
                if a.only and g not in a.only:
                    continue
                if a.strict:
                    xd = ["A_GBLATE2" if d == "A_GBLATE" else d for d in xd]
                if a.final:
                    qs = ("Q_REQT", "Q_REJ", "Q_CLEAN") if st == "s1" else ("Q_REQT",)
                elif a.strict:
                    qs = ("Q_REQS",)
                else:
                    qs = ("Q_REQ", "Q_G", "Q_REJ", "Q_CLEAN") if st == "s1" else ("Q_REQ",)
                for q in qs:
                    j = stage_list([st], [v], ["g"], [req], query=q, extra_d=xd, extra_v=["MINCMP=4"] if q == "Q_CLEAN" else [], tag=f"_{g}_{q[2:].lower()}")[0]
                    j["guar"] = g
                    jobs.append(j)
                if st == "s1" or a.final:
                    j = stage_list([st], [v], ["g"], [req], query=qs[0], extra_d=xd, tag=f"_{g}_ctl{'s' if a.strict else ''}")[0]
                    j["guar"] = g; j["control"] = cname
                    jobs.append(j)
    import concurrent.futures as cf
    def one(j):
        if "control" in j:
            return run_stage(j, checker_dir=ctl[j["control"]])
        return run_stage(j, query_kind="esc" if j["query"] in ("Q_REQ", "Q_G", "Q_REQS", "Q_REQT") else j["query"])
    with cf.ThreadPoolExecutor(max_workers=a.par) as ex:
        res = list(ex.map(one, jobs))
    for r in res:
        print(f"{r['name']:30s} {r['status']:6s} {r['wall_s']:7.1f}s {r.get('control', '')} {r.get('witness', {}).get('kind', '')}", flush=True)


# ================================================================================================
# Further queries: vacuity, free-pin rejections, silent-layer observations, stricter readings
# ================================================================================================
SIL_IDS = [2, 4, 5, 6, 7, 15, 21, 22, 23, 24]


def extra_jobs(stages, versions):
    jobs = []
    for st in stages:
        for v in versions:
            def J(tag, q, req, gram="g", xd=(), xv=(), kind=None, params=None, drop=()):
                j = stage_list([st], [v], [gram], [req], query=q, extra_d=xd, extra_v=xv, tag=f"_{tag}")[0]
                j["defines"] = [d for d in j["defines"] if d not in drop]
                j["kind"] = kind or q; j["params"] = params
                jobs.append(j)
            for g in ("g", "o"):
                J("clean", "Q_CLEAN", 1, g, xv=["MINCMP=4"], kind="VACUITY")
            for k in (1, 2, 3):
                J("fa", "Q_FA", k, kind="FREE-PIN REJECTION")
            J("fa", "Q_FA", 4, kind="FREE-PIN REJECTION", drop=("A_ARB",))
            for k in SIL_IDS:
                J("sil", "Q_SILENT_ESC", k, xd=["A_L2", "A_L3"], kind="SILENT-LAYER OBSERVATION")
            # stricter readings (separate table)
            J("fc", "Q_REQ", 22, xd=["A_NOFORCE", "A_L2", "A_L3"], xv=["FIPS_CONST=1"], kind="esc", params=dict(FIPS_CONST=1))
            J("et0", "Q_REQ", 7, "o", xv=["ERR_TAINT=0"], kind="esc", params=dict(ERR_TAINT=0))
            J("et0", "Q_REQ", 9, "o", xv=["ERR_TAINT=0"], kind="esc", params=dict(ERR_TAINT=0))
            J("iso", "Q_REQ", 14, "o", xv=["INST_SEQ_ONLY=1"], kind="esc", params=dict(INST_SEQ_ONLY=1))
            # the arbiter index free (experiment E): the same cells without A_ARB
            for k in (16, 22):
                J("arb", "Q_REQ_ANYCMP", k, xd=["A_NOWAIT", "A_NOSTRAY", "A_GBLATE"] + (["A_FORCE"] if k == 22 else []), kind="ARB", drop=("A_ARB",))
    return jobs


def cmd_extra(a):
    jobs = extra_jobs(a.stages, a.versions)
    if a.only:
        jobs = [j for j in jobs if any(x in j["name"] for x in a.only)]
    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(max_workers=a.par) as ex:
        res = list(ex.map(lambda j: run_stage(j, params=j["params"], query_kind=j["kind"]), jobs))
    for r in res:
        w = r.get("witness", {})
        print(f"{r['name']:30s} {r['status']:6s} {r['wall_s']:7.1f}s {w.get('kind', '')} {w.get('replay', {}).get('verdict', '')} spec={w.get('oracle', {}).get('spec')} sil={w.get('oracle', {}).get('silent')}", flush=True)


# ================================================================================================
# Tables
# ================================================================================================
def _ld(name):
    f = L.RES / name
    return json.loads(f.read_text()) if f.exists() else None


def _to(rows):
    """(runs without checker report in which the real test cannot end, of these with spec_viol)."""
    x = [r for r in rows if r["replay"]["verdict"] == "TIMEOUT" or (r.get("time_out") and r["replay"]["verdict"] == "ACCEPT")]
    return f"{len(x)} ({sum(bool(r['spec']) for r in x)})"


def cmd_tables(a):
    import glob
    o = []
    W = o.append
    # ---- calibration
    W("## T1 Calibration (experiments A, B)\n")
    W("| Version | Class | Streams | Completed | Commands | Words | spec_viol | Silent ids (streams) | ERR_TAINT=0 / INST_SEQ_ONLY / FIPS_CONST spec_viol | Real classes ACCEPT / REJECT / TIMEOUT / INVALID | n_compared range | Port (exact) differs, unflagged | arb_idx != 0 lines |")
    W("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for v in L.VERSIONS:
        d = _ld(f"calib_{v}_summary.json")
        if not d: continue
        for cls in ("gram", "oog6", "oogv"):
            x = d[cls]
            W(f"| {v} | {cls} | {x['n']} | {x['completed']} | {x['cmds']} | {x['words']} | {x['spec_viol']} | {x['silent_ids']} | {x['alt_spec']['ERR_TAINT0']} / {x['alt_spec']['INST_SEQ_ONLY']} / {x['alt_spec']['FIPS_CONST']} | "
              f"{x['replay'].get('ACCEPT', 0)} / {x['replay'].get('REJECT', 0)} / {x['replay'].get('TIMEOUT', 0)} / {x['replay'].get('INVALID', 0)} | {x['n_compared']} | {x['port_vs_replay_differ']} | {x['arb_nonzero']} |")
    # ---- OOG six
    W("\n## T2 The six out-of-grammar streams\n")
    W("| Version | Stream | Acknowledgements (line, status) | Completed | spec ids | silent ids | Real classes | n_compared | Report | L3 errors | scn_oob |")
    W("|---|---|---|---|---|---|---|---|---|---|---|")
    for v in L.VERSIONS:
        d = _ld(f"calib_{v}.json")
        if not d: continue
        for r in d["rows"]:
            if r["cls"] != "oog6": continue
            rp = r["replay"]
            import re as _re
            m = _re.search(r"orig_line=(\d+) msg=(.{0,90})", (rp["reports"] or [""])[0])
            W(f"| {v} | {r['name']} | {r['acks']} | {r['meta']['completed']} | {r['oracle']['default']['spec']} | {r['oracle']['default']['silent']} | {rp['verdict']} | {rp['n_compared']} | "
              f"{(':' + m.group(1) + ' ' + m.group(2).strip()) if m else '-'} | {len(rp['seq_err'])} | {rp['scn_oob']} |")
    W("\n## T3 Out-of-grammar variants by kind\n")
    W("| Version | Kind | n | REJECT | REJECT with silent ids within {S-01} | ACCEPT | TIMEOUT | Incomplete runs | Other silent ids |")
    W("|---|---|---|---|---|---|---|---|---|")
    for v in L.VERSIONS:
        d = _ld(f"calib_{v}.json")
        if not d: continue
        agg = collections.OrderedDict()
        for r in d["rows"]:
            if r["cls"] == "gram": continue
            k = r["name"].rsplit("_", 1)[0] if r["cls"] == "oogv" else r["name"] + " (six)"
            x = agg.setdefault(k, collections.Counter()); x["n"] += 1
            rej = r["replay"]["verdict"] == "REJECT"
            sil = set(r["oracle"]["default"]["silent"]) - {"S-01"}
            x["rej"] += rej; x["acc"] += r["replay"]["verdict"] == "ACCEPT"; x["to"] += r["replay"]["verdict"] == "TIMEOUT"; x["rej_clean"] += rej and not sil and not r["oracle"]["default"]["spec"]
            x["inc"] += not r["meta"]["completed"]
            for q in sil: x["sil:" + q] += 1
        for k, x in agg.items():
            W(f"| {v} | {k} | {x['n']} | {x['rej']} | {x['rej_clean']} | {x['acc']} | {x['to']} | {x['inc']} | {dict((a[4:], b) for a, b in x.items() if a.startswith('sil:'))} |")
    # ---- perturbation
    W("\n## T4 Perturbation classes on real RTL traces (experiment C, simulation)\n")
    hdr = "| Version | Class | n | spec_viol | first REQ ids | ACCEPT | REJECT | INVALID | spec_viol and ACCEPT | ... with a comparison at or after | ... and producible, not pending, L2 and L3 silent | L3 flags | L2 flags | would time out: ACCEPT (with spec_viol) | order-dependent (spec_viol and ACCEPT) | spec_viol, ACCEPT, not producible | silent-only ACCEPT | FIPS_CONST=1 only, ACCEPT | n_compared (escapes) |"
    W(hdr); W("|" + "---|" * (hdr.count("|") - 1))
    for v in L.VERSIONS:
        d = _ld(f"perturb_{v}.json")
        if not d: continue
        for c, x in d["classes"].items():
            t = x["tally"]
            if not t.get("n"):
                W(f"| {v} | {c} | 0 | | | | | | | | | | | | | | | | |"); continue
            W(f"| {v} | {c} | {t['n']} | {t['spec_viol']} | {t['first_req']} | {t['accept']} | {t['reject']} | {t['invalid']} | {t['spec_viol_accept']} | {t['escape']} | {t['escape_bench']} | {t['l3']} | {t['l2']} | {_to(x['rows'])} | {t.get('order_dep', 0)} ({t.get('order_dep_spec_accept', 0)}) | {t.get('not_producible_spec_accept', 0)} | {t['silent_only_accept']} | {t['fips_const_viol_accept']} | {t['n_compared_escapes']} |")
    # ---- mutants
    W("\n## T7 RTL mutants (rule 6)\n")
    hdr = "| Mutant | Base | Mechanism | Plausibility | n | activated | completed | spec_viol | first REQ ids | ACCEPT | REJECT | INVALID | spec_viol and ACCEPT | ... with a comparison at or after | ... producible, not pending, L2 and L3 silent | L3 | L2 | would time out: ACCEPT (with spec_viol) | order-dependent (spec_viol and ACCEPT) | spec_viol, ACCEPT, not producible | silent-only ACCEPT (activated) | n_compared (escapes) |"
    W(hdr); W("|" + "---|" * (hdr.count("|") - 1))
    d = _ld("mutants.json") or {}
    for m, x in d.items():
        if "tally" not in x:
            W(f"| {m} | | | | build error | | | | | | | | | | | | | | | | | |"); continue
        t = x["tally"]
        W(f"| {m} | {x['base']} | {x['mech']} | {x['plaus']} | {t['n']} | {t['activated']} | {t['completed']} | {t['spec_viol']} | {t['first_req']} | {t['accept']} | {t['reject']} | {t['invalid']} | {t['spec_viol_accept']} | {t['escape']} | {t['escape_bench']} | {t['l3']} | {t['l2']} | {_to(x['rows'])} | {t.get('order_dep', 0)} ({t.get('order_dep_spec_accept', 0)}) | {t.get('not_producible_spec_accept', 0)} | {t['silent_only_accept']} | {t['n_compared_escapes']} |")
    # ---- arb
    d = _ld("arb.json")
    if d:
        W("\n## T8 Arbiter index supplied by the trace (experiment E)\n")
        W("| Version | Trace family | n | spec_viol | ACCEPT | REJECT | TIMEOUT | INVALID | n_compared range | n_ignored range |")
        W("|---|---|---|---|---|---|---|---|---|---|")
        for v, x in d.items():
            for k, t in x["agg"].items():
                W(f"| {v} | {k} | {t['n']} | {t['spec_viol']} | {t['accept']} | {t['reject']} | {t.get('timeout', 0)} | {t['invalid']} | {t['n_compared']} | {t['n_ignored']} |")
    # ---- formal stages
    W("\n## T9 Formal stages (cs_conf_free; SymbiYosys mode bmc; one assertion per run)\n")
    hdr = "| Stage | Version | Query | REQ/id | Assumptions | Values | Depth (lines) | Engine | Status | Wall (s) | Witness lines | Witness kind | First REQ ids | Silent ids | Real classes | n_compared | Baseline RTL spec |"
    W(hdr); W("|" + "---|" * (hdr.count("|") - 1))
    recs = [json.loads(pathlib.Path(f).read_text()) for f in sorted(glob.glob(str(L.RES / "stages/*.json")))]
    for r in recs:
        w = r.get("witness", {})
        ass = " ".join(d for d in r["defines"] if d.startswith("A_"))
        W(f"| `{r['name']}` | {r['version']} | {r['query']}{' ctl:' + r['control'] if r.get('control') else ''} | {r['req']} | {ass} | {' '.join(v for v in r['values'] if not v.startswith('REQ='))} | {r['depth']} ({r['max_lines']}) | {r['engine']} | {r['status']} | {r['wall_s']} | {r.get('lines', '')} | {w.get('kind', '')} | {w.get('first_req', '')} | {w.get('oracle', {}).get('silent', '')} | {w.get('replay', {}).get('verdict', '')} | {w.get('replay', {}).get('n_compared', '')} | {w.get('rtl_baseline', {}).get('spec', '')} |")
    void = [r["name"] for r in recs if r["status"] == "VOID"]
    W(f"\nVOID runs: {void or 'none'}.  Runs: {len(recs)}; total wall {sum(r['wall_s'] for r in recs):.0f} s.")
    (L.RES / "tables.md").write_text("\n".join(o) + "\n")
    print(f"wrote {L.RES / 'tables.md'} ({len(o)} lines)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("calib"); p.add_argument("--n", type=int, default=400); p.add_argument("--seed", type=int, default=8)
    p.add_argument("--noog", type=int, default=60); p.add_argument("--versions", nargs="+", default=list(L.VERSIONS))
    p = sub.add_parser("formal"); p.add_argument("--stages", nargs="+", default=["s1"]); p.add_argument("--versions", nargs="+", default=list(L.VERSIONS))
    p.add_argument("--grams", nargs="+", default=["g", "o"]); p.add_argument("--reqs", nargs="+", type=int); p.add_argument("--only", nargs="+")
    p.add_argument("--par", type=int, default=3); p.add_argument("--fams", nargs="+", default=["f1", "f2"])
    p = sub.add_parser("mutants"); p.add_argument("--n", type=int, default=100); p.add_argument("--seed", type=int, default=8); p.add_argument("--only", nargs="+")
    p = sub.add_parser("perturb"); p.add_argument("--n", type=int, default=120); p.add_argument("--seed", type=int, default=8)
    p.add_argument("--versions", nargs="+", default=list(L.VERSIONS))
    p = sub.add_parser("arb"); p.add_argument("--n", type=int, default=40); p.add_argument("--seed", type=int, default=8)
    p.add_argument("--versions", nargs="+", default=list(L.VERSIONS))
    p = sub.add_parser("guar"); p.add_argument("--stages", nargs="+", default=["s1"]); p.add_argument("--versions", nargs="+", default=list(L.VERSIONS))
    p.add_argument("--only", nargs="+"); p.add_argument("--par", type=int, default=3); p.add_argument("--strict", action="store_true"); p.add_argument("--final", action="store_true")
    p = sub.add_parser("extra"); p.add_argument("--stages", nargs="+", default=["s1"]); p.add_argument("--versions", nargs="+", default=list(L.VERSIONS))
    p.add_argument("--only", nargs="+"); p.add_argument("--par", type=int, default=3)
    p = sub.add_parser("tables")
    a = ap.parse_args()
    {"tables": cmd_tables, "calib": cmd_calib, "formal": cmd_formal, "mutants": cmd_mutants, "perturb": cmd_perturb, "arb": cmd_arb, "guar": cmd_guar, "extra": cmd_extra}[a.cmd](a)

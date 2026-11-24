"""Witness handling for experiment E08: VCD -> canonical tag-level trace; the sequence model
(producibility, L3); the command stream of a trace as an RTL scenario; the validation chain
(Python oracle, Python port, unmodified RTL on the same command stream, real UVM classes).
"""
from __future__ import annotations
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e08lib as L   # noqa: E402
import run_cs        # noqa: E402
T = L.T
RI = {0: 0xFFFFFFFF, 1: 1, 2: 2}


def witness_trace(vcd, version, gram=True) -> T.Trace:
    """Solver step k >= 1 is trace line k - 1; the trace ends on the eot line."""
    st = run_cs.vcd_steps(vcd)[1:]
    lines = []
    for s in st:
        lines.append(T.Line(s["req_valid"], s["req_ready"], s["req_bus"], s["rsp_ack"], s["rsp_sts"],
                            s["gb_valid"], s["gb_ready"], s["gb_fips"], s["gb_tag"], s["es_req"], s["es_ack"],
                            s["es_fips"], s["arb_idx"], s["eot"]))
        if s["eot"]:
            break
    else:
        raise ValueError("witness without eot")
    cfg = dict(T.CFG_DEFAULT)
    s0 = st[0]
    cfg.update(version=version, enable=1, fips_force_en=s0["fips_force_en"], fips_force=s0["fips_force"],
               reseed_interval=0xFFFFFFFF if gram else RI[s0["ri_sel"]], lc_hw_debug_en=0, inst=0)
    return T.Trace(cfg, lines, ["# E08 formal witness (tag level)"], True)


def seq_model(tr: T.Trace):
    """The regression sequence on one hardware port, from the original source:
    csrng_cmds_vseq.sv:127-139 (master; earlgrey :123-136) pops the next item and calls send_cmd_req in
    the time step in which the previous call returns; send_cmd_req (csrng_base_vseq.sv master :116-131,
    earlgrey :110-125) forks the command words and waits for the next sampled csrng_rsp_ack, then checks
    csrng_rsp_sts == SUCCESS in that cycle.  Hence the acknowledgement the sequence takes for command
    k is the first acknowledgement on a line after the one it took for command k - 1.

    producible: for every command that has a successor, that acknowledgement lies after the line of the
    command's last word, and the successor's header is first presented on a later line.  A trace in
    which the taken acknowledgement precedes the completion of a command with a successor is not what
    the sequence would produce (it would start the push sequence again while it runs).
    pending: the last command has no acknowledgement (the real test does not end normally).
    l3: lines on which the DV_CHECK of send_cmd_req fails."""
    n = T.n_lines(tr)
    Ls = tr.lines
    cmds = T.commands(tr)
    prev, taken, why = -1, [], []
    for k, c in enumerate(cmds):
        a = next((i for i in range(prev + 1, n) if Ls[i].ack), None)
        taken.append(a)
        if a is None:
            break
        last = k == len(cmds) - 1
        start = c.hdr_line
        while start > 0 and Ls[start - 1].rv and not Ls[start - 1].rr:
            start -= 1
        if start <= prev:
            why.append(f"command {k} presented on line {start}, not after the acknowledgement taken on line {prev}")
        if not last and (c.last_line is None or a <= c.last_line):
            why.append(f"command {k}: acknowledgement taken on line {a}, last word on line {c.last_line}")
        prev = a
    pending = len(taken) < len(cmds) or (bool(taken) and taken[-1] is None) or any(c.last_line is None for c in cmds)
    l3 = [a for a in taken if a is not None and Ls[a].sts != 0]
    extra = [i for i in range(n) if Ls[i].ack and i not in taken]
    return dict(producible=not why, why=why, pending=bool(pending), l3=l3, taken=taken, stray_acks=extra,
                last_is_uni=bool(cmds) and cmds[-1].acmd == 5)


def scenario_of(tr: T.Trace):
    """The command stream, configuration and seed FIPS bits of a trace as a run_rtl scenario."""
    cmds = T.commands(tr)
    sc = [dict(hdr=None, acmd=c.acmd, clen=c.clen, flag0=c.flag0, glen=c.glen, data=list(c.data) + [0] * (c.clen - len(c.data)),
               delay=1) for c in cmds]
    seeds = [dict(delay=1, fips=l.ef, seed=(l.es if l.es is not None else T.default_seed(i)))
             for i, l in enumerate(tr.lines[:T.n_lines(tr)]) if l.er and l.ea]
    s = dict(cfg=dict(fips_force_en=tr.cfg["fips_force_en"], fips_force=tr.cfg["fips_force"],
                      lc_hw_debug_en=tr.cfg.get("lc_hw_debug_en", 0)),
             cmds=[{k: v for k, v in c.items() if v is not None} for c in sc], ready=[],
             entropy=seeds or [dict(delay=1, fips=1, seed=T.default_seed(0))], tail=6, max_lines=8000)
    if tr.cfg["reseed_interval"] != 0xFFFFFFFF:
        s["cfg"]["reseed_interval"] = tr.cfg["reseed_interval"]
    return s


def rtl_baseline(tr: T.Trace, version, **params):
    """Unmodified RTL on the command stream of `tr`: oracle verdict and replay-free facts."""
    rt = L.R.run(scenario_of(tr), version)
    lt = L.label(rt, version)
    j = L.judge(lt, version, **params)
    return dict(spec=j["spec"], silent=j["silent"], completed=rt.meta["completed"], lines=len(rt.lines)), rt


def order_dependent(tr: T.Trace):
    """Lines on which an acknowledgement coincides with the glen-th rising edge of genbits_valid of
    the Generate being collected (checker_models/csrng/AUDIT_01.md 6.2: the verdict then depends on
    the simulator's process order), computed as the monitor collects: edges on lines after the
    last-word line."""
    n = T.n_lines(tr)
    out = []
    for c in T.commands(tr):
        if (c.acmd & 7) != 3 or c.glen == 0 or c.last_line is None:
            continue
        k = 0
        for i in range(c.last_line + 1, n):
            l = tr.lines[i]
            rise = l.gv and not tr.lines[i - 1].gv
            if rise:
                k += 1
            if l.ack:
                if rise and k == c.glen:
                    out.append(i)
                break
            if k == c.glen:
                break
    return out


def seed_outside_window(tr: T.Trace):
    """Seed handshakes that the reference history attributes to no command (port audit C1): lines."""
    n = T.n_lines(tr)
    own = set()
    for c in T.commands(tr):
        if c.acmd in (1, 2) and c.seed_line is not None:
            own.add(c.seed_line)
    return [i for i in range(n) if tr.lines[i].er and tr.lines[i].ea and i not in own]


def cmp_after(viol_line, rep):
    """True if the real scoreboard compared an item written on a line >= viol_line (items are taken in
    order; the first n_status_compared items were compared, each at or after the line it was written)."""
    items = rep.get("items") or []
    k = rep.get("n_status_compared") or 0
    return any(it["cycle"] >= viol_line for it in items[:k])


def validate(tr: T.Trace, version, concretise, params=None, baseline=True):
    """Full chain for one candidate.  `tr` is tag-level (concretise=True) or carries real data."""
    params = params or {}
    lt = tr if concretise else L.label(tr, version)
    j = L.judge(lt, version, **params)
    jd = L.judge(lt, version) if params else j
    p = L.port(lt, version)
    sq = seq_model(lt)
    rep = L.BT.run_many([tr], version, jobs=1, items=True, concretise=concretise)[0]
    reqs = [k for k in j["first"] if k.startswith("REQ")]
    vline = min((j["first"][k] for k in reqs), default=None)
    first = sorted(k for k in reqs if j["first"][k] == vline)
    od = order_dependent(lt)
    out = dict(oracle=j, oracle_default=jd, viol_line=vline, first_req=first, port=p, seq=sq, replay=L.slim(rep),
               order_dependent=od, seed_outside_window=seed_outside_window(lt), n_ignored=rep.get("n_ignored"),
               cmp_after=(cmp_after(vline, rep) if vline is not None else None),
               items=[(it["cycle"], it["acmd"], it["status"], it["n_words"]) for it in (rep.get("items") or [])])
    if baseline:
        try:
            out["rtl_baseline"], _ = rtl_baseline(lt, version, **params)
        except SystemExit as e:
            out["rtl_baseline"] = dict(error=str(e)[:200])
    b = out.get("rtl_baseline", {})
    out["would_time_out"] = bool(sq["pending"])
    out["escape"] = bool(j["spec"]) and rep["verdict"] == "ACCEPT" and bool(out["cmp_after"]) and not sq["pending"] \
        and not od and (not baseline or (b.get("spec") == [] and b.get("completed")))
    out["bench_silent"] = out["escape"] and sq["producible"] and not sq["pending"] and not sq["l3"] and not rep.get("sva_err")
    return out

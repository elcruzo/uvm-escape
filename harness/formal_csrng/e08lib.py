"""Shared helpers of experiment E08 (CSRNG control conformance): imports, RTL simulation, oracle
judgement, checker-port and replay invocation, out-of-grammar streams.

Every function reads the delivered components unchanged: rtl_harness/csrng/run_rtl.py,
spec_csrng/csrng_spec_model.py (judge_trace), checker_models/csrng/csrng_checker_model.py,
harness/replay_csrng/{replay,batch,ctrace,tracegen}.py.  Nothing here edits them.
"""
from __future__ import annotations
import json, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in ("spec_csrng", "tools", "checker_models/csrng", "rtl_harness/csrng", "harness/replay_csrng"):
    sys.path.insert(0, str(ROOT / p))
import ctrace as T                    # noqa: E402
import csrng_spec_model as S          # noqa: E402
import csrng_checker_model as C       # noqa: E402
import run_rtl as R                   # noqa: E402
import replay as RP                   # noqa: E402
import batch as BT                    # noqa: E402
import tracegen as TG                 # noqa: E402

RES = ROOT / "results/e08"
B = ROOT / "build/formal_csrng"
VERSIONS = ("master", "eg")
MUBI_T, MUBI_F = 0x6, 0x9
INS, RES_, GEN, UPD, UNI = 1, 2, 3, 4, 5


def cycles_of(tr: T.Trace):
    return [(l.rv, l.rr, l.bus, l.ack, l.sts, l.gv, l.gr, l.gf, l.tag, l.er, l.ea, l.ef) for l in tr.lines]


def judge(tr: T.Trace, version: str, **params):
    """Oracle verdict (documentation of `version`) on a LABELLED trace (tags present)."""
    cfg = {k: tr.cfg[k] for k in ("enable", "fips_force_en", "fips_force", "reseed_interval")}
    reqs, sils, first = S.judge_trace((cfg, cycles_of(tr)), version, **params)
    return dict(spec=reqs, silent=sils, first=first)


def label(tr: T.Trace, version: str) -> T.Trace:
    """Tags from real data with the real reference model (replay.label)."""
    return RP.label(tr, version)


def port(tr: T.Trace, version: str, **kw):
    """Python checker port in exact mode on a labelled trace: dict(rejected, n_items, flags...)."""
    rej, items, log = C.check(tr, version, exact=True, **kw)
    return dict(rejected=bool(rej), n_items=len(items), n_compared=log["n_compared"], cfg_oob=log["cfg_oob"],
                bound_oob=log["bound_oob"], hist_oob=log["hist_oob"], scn_oob=log["scn_oob_bits"],
                err_line=log["first_err_line"], err=log["err"])


def replay_many(traces, version, jobs=2, concretise=False, **kw):
    """Real UVM classes on a list of ctrace.Trace objects.  Returns the JSON dicts of batch.py."""
    return BT.run_many(list(traces), version, jobs=jobs, concretise=concretise, **kw)


def slim(r: dict) -> dict:
    keys = ("verdict", "n_items", "n_compared", "n_status_compared", "n_words_compared", "n_ignored",
            "scn_oob", "sva_err", "seq_err", "seq_pending", "sequence_order_ok", "race", "invalid_reason",
            "concretise_unrealised")
    d = {k: r.get(k) for k in keys if k in r}
    d["reports"] = [str(x)[:260] for x in r.get("reports", [])][:2]
    return d


# ------------------------------------------------------------------------------------------------
# Out-of-grammar streams (the six of the replay validation, plus parametrised variants)
# ------------------------------------------------------------------------------------------------
def _c(acmd, **kw):
    d = dict(acmd=acmd, clen=0, flag0=MUBI_F, glen=0, delay=1)
    d.update(kw)
    if acmd == GEN and "glen" not in kw:
        d["glen"] = 1
    return d


def oog_streams(rng: random.Random | None = None):
    """name -> scenario.  The first six are the streams of harness/replay_csrng/README.md 9.4."""
    def scn(cmds, ri=None, ready=(), ent=None):
        s = dict(cfg=dict(fips_force_en=0, fips_force=0, lc_hw_debug_en=0), cmds=cmds, ready=list(ready),
                 entropy=ent or [dict(delay=1, fips=1, seed=(0x1234 << 300) | 0xABCDEF)], tail=8, max_lines=4000)
        if ri is not None:
            s["cfg"]["reseed_interval"] = ri
        return s
    o = {
        "gen_first": scn([_c(GEN), _c(INS), _c(GEN), _c(UNI)]),
        "second_ins": scn([_c(INS), _c(INS, clen=1), _c(GEN)]),
        "cmd_after_uni": scn([_c(INS), _c(UNI), _c(UPD, clen=1), _c(INS)]),
        "reseed_interval_1": scn([_c(INS), _c(GEN), _c(GEN), _c(UNI)], ri=1),
        "invalid_acmd": scn([_c(INS), _c(7), _c(GEN), _c(UNI)]),
        "glen_0": scn([_c(INS), _c(GEN, glen=0), _c(GEN), _c(UNI)]),
    }
    return o


def oog_variants(n, seed):
    """Random out-of-grammar streams: one erroneous element inserted into an in-grammar stream."""
    out = {}
    kinds = ["gen_first", "res_first", "upd_first", "uni_first", "second_ins", "cmd_after_uni", "ri_small",
             "invalid_acmd", "glen_0", "second_ins_clen0"]
    for i in range(n):
        r = random.Random(f"oog-{seed}-{i}")
        k = kinds[i % len(kinds)]
        body = [_c(r.choice([GEN, GEN, RES_, UPD]), glen=r.randint(1, 3), clen=r.choice([0, 0, 1]),
                   flag0=r.choice([MUBI_T, MUBI_F])) for _ in range(r.randint(1, 3))]
        ins = _c(INS, flag0=r.choice([MUBI_T, MUBI_F]), clen=r.choice([0, 1]))
        ri = None
        if k in ("gen_first", "res_first", "upd_first", "uni_first"):
            a = dict(gen_first=GEN, res_first=RES_, upd_first=UPD, uni_first=UNI)[k]
            cmds = [_c(a, clen=0 if a == UNI else r.choice([0, 1]))] + [ins] + body + [_c(UNI)]
        elif k == "second_ins":
            cmds = [ins, _c(INS, clen=1, flag0=r.choice([MUBI_T, MUBI_F]))] + body + [_c(UNI)]
        elif k == "second_ins_clen0":
            cmds = [ins] + body[:1] + [_c(INS, clen=0, flag0=MUBI_T)] + body + [_c(UNI)]
        elif k == "cmd_after_uni":
            cmds = [ins] + body[:1] + [_c(UNI)] + [_c(r.choice([GEN, RES_, UPD]), clen=r.choice([0, 1]))] + [ins] + body + [_c(UNI)]
        elif k == "ri_small":
            ri = r.randint(1, 2)
            cmds = [ins] + [_c(GEN, glen=r.randint(1, 2)) for _ in range(ri + 2)] + [_c(UNI)]
        elif k == "invalid_acmd":
            cmds = [ins, _c(r.choice([0, 6, 7]))] + body + [_c(UNI)]
        else:
            cmds = [ins, _c(GEN, glen=0)] + body + [_c(UNI)]
        for kk, c in enumerate(cmds):
            c["delay"] = r.choice([1, 2, 5])
            c["data"] = [r.getrandbits(32) for _ in range(c["clen"])]
        s = dict(cfg=dict(fips_force_en=r.getrandbits(1), fips_force=r.getrandbits(1), lc_hw_debug_en=0),
                 cmds=cmds, ready=r.choice([[], [1, 0, 3], [20, 5]]),
                 entropy=[dict(delay=r.choice([0, 2, 7]), fips=r.getrandbits(1), seed=r.getrandbits(384))],
                 tail=8, max_lines=6000)
        if ri is not None:
            s["cfg"]["reseed_interval"] = ri
        out[f"{k}_{i}"] = s
    return out


def wtrace(path, tr):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    T.write(path, tr)


def dump(path, obj):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=str))

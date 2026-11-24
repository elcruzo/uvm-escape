"""Shared helpers of experiment E07 (SPI Host conformance): paths, random configurations, RTL
simulation, oracle judgement, checker-port and replay invocation.

Every function reads the delivered components unchanged: rtl_harness/spi_host/run_rtl.py,
spec_spi_host/spi_host_spec_model.py, checker_models/spi_host/spi_host_checker_model.py,
harness/replay_spi_host/{replay,batch}.py.  All scratch files are private to the calling process
(build/formal_spi_host/scratch/<pid>_*): three earlier experiments hit file races on shared
scratch names.
"""
from __future__ import annotations
import itertools, os, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in ("spec_spi_host", "tools", "checker_models/spi_host", "rtl_harness/spi_host", "harness/replay_spi_host"):
    sys.path.insert(0, str(ROOT / p))
import spi_host_trace as RT             # noqa: E402  reference trace format (oracle side)
import strace as ST                     # noqa: E402  tuple traces (RTL harness, replay)
import spi_host_spec_model as S         # noqa: E402
import spi_host_checker_model as C      # noqa: E402
import run_rtl as R                     # noqa: E402

B = ROOT / "build/formal_spi_host"
SCRATCH = B / "scratch"
DOC = {"master": 0, "eg": 1}
_ctr = itertools.count()


def scratch(tag="t", suffix=".txt") -> pathlib.Path:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    return SCRATCH / f"{os.getpid()}_{next(_ctr)}_{tag}{suffix}"


# ------------------------------------------------------------------------------------------------
# Configuration spaces (harness/spi_host/SCENARIO.md Section 5.1)
#   reg   the sub-slice the regression produces exactly: LEN = 3, byte enables 1111, sd_i[1] = 1
#         (dev_mode 0), TXDATA->COMMAND gap 2..24, RXDATA read >= 12 lines after the word, eot
#         16..100 lines after the last activity; one or two commands.
#   rest  the rest of slice v1: LEN in {0, 1, 3} with at least one command of LEN != 3 or device
#         data on sd_i[1] (dev_mode 1), read lag from 8, minimum gaps included.
# ------------------------------------------------------------------------------------------------
def rand_cfg(rng: random.Random, space: str) -> dict:
    n_cmd = rng.choice([1, 1, 2])
    c = dict(cpol=rng.randrange(2), cpha=rng.randrange(2), fullcyc=rng.randrange(2),
             csnlead=rng.randrange(4), csntrail=rng.randrange(4), csnidle=rng.randrange(4),
             clkdiv=rng.randrange(2), n_cmd=n_cmd,
             txwm=rng.randrange(256), rxwm=rng.randrange(256), erren=rng.randrange(32),
             evten=rng.randrange(64), intren=rng.randrange(4),
             tx1_at=rng.randrange(1, 8), rx_gap=rng.choice([3, 4, 9]), max_lines=900)
    for k in (1, 2):
        c[f"dir{k}"] = rng.choice([2, 3, 3])
        c[f"data{k}"] = rng.choice([0, 0xffffffff, 0xa5a5a5a5, rng.getrandbits(32), rng.getrandbits(32)])
    if space == "reg":
        c.update(len1=3, len2=3, dev_mode=0, cmd1_gap=rng.choice([2, 3, 5, rng.randrange(2, 25)]),
                 cmd2_gap=rng.choice([2, 3, rng.randrange(2, 25)]), rx_lag=rng.choice([12, 20, rng.randrange(12, 60)]),
                 eot_gap=rng.choice([16, 20, 100]))
        c["tx2_at"] = c["tx1_at"] + c["cmd1_gap"] + rng.choice([8, 9, 12, 40, rng.randrange(8, 200)])
    else:
        while True:
            c.update(len1=rng.choice([0, 1, 3]), len2=rng.choice([0, 1, 3]), dev_mode=rng.choice([0, 1, 1]))
            if c["len1"] != 3 or (n_cmd == 2 and c["len2"] != 3) or c["dev_mode"] == 1:
                break
        c.update(dev_bits=rng.getrandbits(64), cmd1_gap=rng.choice([2, 2, 3, rng.randrange(2, 25)]),
                 cmd2_gap=rng.choice([2, 2, 3, rng.randrange(2, 25)]), rx_lag=rng.choice([8, 8, 12, 20]),
                 eot_gap=rng.choice([16, 16, 20, 40]))
        c["tx2_at"] = c["tx1_at"] + c["cmd1_gap"] + rng.choice([2, 3, 8, 40, rng.randrange(2, 200)])
    return c


def rtl(cfg: dict, variant="master") -> ST.Trace:
    """Trace of the (unmodified or mutant) RTL; private scratch file, removed afterwards."""
    out = scratch("rtl")
    try:
        return R.run(cfg, variant, out)
    finally:
        out.unlink(missing_ok=True)


def to_ref(tr) -> RT.Trace:
    return tr if isinstance(tr, RT.Trace) else ST._to_ref(tr)


def to_st(tr) -> ST.Trace:
    return tr if isinstance(tr, ST.Trace) else ST._from_ref(tr)


def judge(tr, version: str, **params) -> dict:
    """Oracle verdict against the documentation of `version` ('master' | 'eg'), default parameters
    unless given.  has_verdict False = the oracle produced NO verdict (not 'clean')."""
    p = dict(params)
    p.setdefault("DOC_VERSION", DOC[version])
    v = S.judge_trace(to_ref(tr), **p)
    return dict(spec=list(v[0]), silent=list(v[1]), first=dict(v[2]), has_verdict=v.has_verdict,
                cfg_oob=v.cfg_oob, oob=v.oob_ids, viol_line=v.viol_line, open=v.open_ids, eot=v.eot_line)


def port(tr, version: str, **opt) -> dict:
    r = C.run(to_ref(tr), version, **opt)
    d = r.as_dict()
    d["err_id"] = r.err_id
    return d


def replay_many(traces, version: str, jobs=2, **opt):
    """Replay on the real classes.  A HARNESS_ERROR (for example while the replay binary is being
    rebuilt by its owner) is retried up to four times; one that persists is raised, never counted
    as a verdict."""
    import batch, time
    trs = [to_st(t) for t in traces]
    res = batch.run_many(trs, version=version, jobs=jobs, **opt)
    for attempt in range(4):
        bad = [i for i, r in enumerate(res) if r.get("verdict") not in ("ACCEPT", "REJECT")]
        if not bad:
            return res
        time.sleep(20 * (attempt + 1))
        again = batch.run_many([trs[i] for i in bad], version=version, jobs=jobs, **opt)
        for i, r in zip(bad, again):
            res[i] = r
    bad = [r for r in res if r.get("verdict") not in ("ACCEPT", "REJECT")]
    if bad:
        raise RuntimeError(f"replay harness error on {len(bad)} traces: {str(bad[0].get('log_tail'))[-300:]}")
    return res


def slim(r: dict) -> dict:
    """The fields of a replay result that a record keeps."""
    k = ("verdict", "components", "n_items", "n_compared", "n_ignored", "sequence_order_ok", "race_free",
         "wiring_ok", "regression_subslice", "off_regression", "warnings", "race")
    d = {x: r.get(x) for x in k}
    d["reports"] = [x[:260] for x in r.get("reports", [])][:4]
    return d


def save_trace(path, tr, comment=None):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    ST.write(path, to_st(tr), comment=comment)


def falls_rises(tr):
    L = to_st(tr).lines
    f = [i for i in range(1, len(L)) if L[i][1] == 0 and L[i - 1][1] == 1]
    r = [i for i in range(1, len(L)) if L[i][1] == 1 and L[i - 1][1] == 0]
    return f, r


# ------------------------------------------------------------------------------------------------
# Witness VCD -> samples (one dict of top-level signal values per solver step)
# ------------------------------------------------------------------------------------------------
def parse_vcd(path, top_only=True):
    """One sample per solver step.  yosys-smtbmc writes '#<10k>' for step k (and '#<10k+5>' for the
    falling clock edge); the sample of step k holds the values after the changes listed at 10k."""
    import re
    ids, scope, vals, samples = {}, [], {}, []
    lines = pathlib.Path(path).read_text().splitlines()
    i = 0
    while i < len(lines) and "$enddefinitions" not in lines[i]:
        m = re.match(r"\s*\$scope\s+\S+\s+(\S+)", lines[i])
        if m:
            scope.append(m.group(1))
        if "$upscope" in lines[i]:
            scope.pop()
        m = re.match(r"\s*\$var\s+\S+\s+\d+\s+(\S+)\s+(\S+)", lines[i])
        if m and (len(scope) == 1 or not top_only):
            ids.setdefault(m.group(1), []).append(m.group(2) if len(scope) == 1 else ".".join(scope[1:] + [m.group(2)]))
        i += 1
    tcur = None
    for ln in lines[i:]:
        ln = ln.strip()
        if not ln:
            continue
        if ln[0] == "#":
            if tcur is not None and tcur % 10 == 0:
                samples.append(dict(vals))
            tcur = int(ln[1:])
        elif ln[0] == "b":
            v, k = ln[1:].split()
            for n in ids.get(k, ()):
                vals[n] = int(v.replace("x", "0").replace("z", "0"), 2)
        elif ln[0] in "01xz":
            for n in ids.get(ln[1:], ()):
                vals[n] = int(ln[0] == "1")
    if tcur is not None and tcur % 10 == 0:
        samples.append(dict(vals))
    return samples


def samples_to_trace(samples, version, valid="rst_n"):
    """Canonical trace from product-machine samples; line 0 = first sample with `valid` = 1.
    Lines after the eot line are dropped."""
    S0 = [x for x in samples if x.get(valid)]
    if not S0:
        return None
    cfg = dict(version=version, **{k: S0[0][k] for k in ("cpol", "cpha", "fullcyc", "csnlead", "csntrail", "csnidle", "clkdiv")})
    out = []
    for x in S0:
        ev = None
        if x.get("tx_wr"):
            ev = ("T", x.get("tx_wdata", x.get("f_txd", 0)), x.get("tx_be", x.get("f_be", 0)))
        elif x.get("cmd_wr"):
            ev = ("C", x.get("cmd_len", 0), x.get("cmd_dir", x.get("f_dir", 0)), 0, 0)
        elif x.get("rx_rd"):
            ev = ("R", x.get("rx_rdata", x.get("f_rxd", 0)))
        elif x.get("eot"):
            ev = ("E",)
        out.append((x["sck"], x["csb"], x["sd_o"], x["sd_en"], x["sd_i"], x.get("st_txstall", 0),
                    x.get("st_rxstall", 0), x["st_active"], ev))
        if ev == ("E",):
            break
    return ST.Trace(cfg, out)


def resolutions(traces, version: str, jobs=2):
    """Race control of the replay engine (harness/replay_spi_host/SETTLED.md Section 6.2): each
    trace under the six strict pin orders.  Returns one dict per trace: verdicts per order and
    `dependent` (the six orders and the engine do not all agree with `engine_verdict`)."""
    import replay
    out = [dict(orders={}) for _ in traces]
    for name in replay.PIN_ORDERS:
        for o, r in zip(out, replay_many(traces, version, jobs=jobs, pin_order=name)):
            o["orders"][name] = r["verdict"]
    for o in out:
        o["dependent"] = len(set(o["orders"].values())) > 1
        o["all_accept"] = set(o["orders"].values()) == {"ACCEPT"}
    return out

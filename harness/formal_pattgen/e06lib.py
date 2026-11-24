"""Shared helpers of experiment E06 (PATTGEN conformance): paths, imports, random configurations,
RTL simulation, oracle judgement, checker-port and replay invocation.

Every function reads the audited components unchanged: rtl_harness/pattgen/run_rtl.py,
spec_pattgen/pattgen_spec_model.py, checker_models/pattgen/pattgen_checker_model.py,
harness/replay_pattgen/{replay,batch}.py.
"""
from __future__ import annotations
import pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in ("spec_pattgen", "tools", "checker_models/pattgen", "rtl_harness/pattgen", "harness/replay_pattgen"):
    sys.path.insert(0, str(ROOT / p))
import pattgen_trace as PT            # noqa: E402
import pattgen_spec_model as S        # noqa: E402
import pattgen_checker_model as C     # noqa: E402
import run_rtl as R                   # noqa: E402

DOC = {"master": "master", "eg": "earlgrey"}
# Regression ranges with the scoreboard enabled (pattgen_env_pkg.sv:42-47, both versions;
# pattgen_channel_cfg.sv:22-25: inactive levels 0).
REG = dict(prediv=(0, 20), len=(0, 10), reps=(0, 30))


def rand_cfg(rng: random.Random, space: str) -> dict:
    """space = 'reg' (regression range, inactive levels 0) or 'off' (off-regression: full LEN,
    non-zero inactive level in every configuration, PREDIV up to 31)."""
    data = rng.choice([0, (1 << 64) - 1, 0xAAAAAAAAAAAAAAAA, rng.getrandbits(64), rng.getrandbits(64)])
    if space == "reg":
        return dict(prediv=rng.choice([0, 0, 1, 2, 20, rng.randrange(21)]),
                    len=rng.choice([0, 10, rng.randrange(11), rng.randrange(11)]),
                    reps=rng.choice([0, 0, 1, 2, rng.randrange(8), rng.randrange(31)]),
                    data=data, polarity=rng.randrange(2), inact_pcl=0, inact_pda=0)
    lv = rng.choice([(1, 0), (0, 1), (1, 1), (1, 1), (0, 0)])
    while True:   # trace length bounded: 2 (prediv+1)(len+1)(reps+1) <= 6000 lines
        c = dict(prediv=rng.choice([0, 1, 3, 7, rng.randrange(32)]),
                 len=rng.choice([0, 31, 32, 63, rng.randrange(64)]),
                 reps=rng.choice([0, 1, 3, rng.randrange(40)]),
                 data=data, polarity=rng.randrange(2), inact_pcl=lv[0], inact_pda=lv[1])
        if 2 * (c["prediv"] + 1) * (c["len"] + 1) * (c["reps"] + 1) <= 6000:
            return c


EN_AT_BUS_MIN = 13   # CTRL configuration write in cycle 10; next A handshake in cycle 12 at the earliest


def rand_sched(rng: random.Random, en_min=EN_AT_BUS_MIN) -> dict:
    """Schedule of the wrapper: enable line, clear and disable lags (0 = never)."""
    clr = rng.choice([0, 3, rng.randrange(3, 12)])
    dis = 0 if clr == 0 and rng.random() < 0.7 else (clr or 3) + rng.randrange(2, 10)
    return dict(en_at=rng.randrange(en_min, 40), clr_lag=clr, dis_lag=dis)


def judge(tr, version: str, **params):
    """Oracle verdict against the documentation of `version` ('master' | 'eg')."""
    r = S.judge(tr.cfg, tr.enable, tr.intr_done, tr.pcl, tr.pda, DOC[version], **params)
    return dict(spec=r.req_ids, silent=r.silent_ids, first=r.first_viol, oob=r.cfg_oob,
                late=r.late, done_missing=r.done_missing)


def base4(tr):
    return PT.Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles])


# ------------------------------------------------------------------------------------------------
# Witness VCD -> samples (one dict of top-level signal values per solver step)
# ------------------------------------------------------------------------------------------------
def parse_vcd(path):
    """One sample per solver step (values during the clk = 1 block), top-level signals only.
    Same sampling as tools/vcd2trace.py (smtbmc writes '#<10k>' for step k)."""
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
        if m and len(scope) == 1:
            ids.setdefault(m.group(1), []).append(m.group(2))
        i += 1

    def flush():
        if vals.get("clk") == 1:
            samples.append(dict(vals))
            vals["clk"] = None
    started = False
    for ln in lines[i:]:
        ln = ln.strip()
        if not ln:
            continue
        if ln[0] == "#":
            if started:
                flush()
            started = True
        elif ln[0] == "b":
            v, k = ln[1:].split()
            for n in ids.get(k, ()):
                vals[n] = int(v.replace("x", "0").replace("z", "0"), 2)
        elif ln[0] in "01xz":
            for n in ids.get(ln[1:], ()):
                vals[n] = int(ln[0] == "1")
    flush()
    if len(samples) >= 2 and samples[-1].get("t") == samples[-2].get("t"):
        samples.pop()
    return samples


def replay_spec(tr6, version, agent=None, cd0=None, poll=(), extra_at=None):
    """Spec for harness/replay_pattgen/batch.run_many: six-column trace (done_seen, eot) plus the
    individually placed sequence-side actions."""
    at = dict(extra_at or {})
    if agent is not None:
        at["agent"] = [agent]
    if cd0 is not None:
        at["cd0"] = [cd0]
    spec = dict(trace=tr6, version=version, at=at)
    if poll:
        spec["poll_at"] = list(poll)
    return spec


def port_rows(samples):
    """Checker-port input rows (FIDELITY.md 3.4, twelve columns) from product-machine samples."""
    rows = []
    for x in samples:
        rows.append((x["enable"], x["intr_done"], x["pcl"], x["pda"], x.get("done_seen", 0), x.get("eot", 0),
                     x.get("en_tl", 0), x.get("dis_tl", 0), x.get("cfg_upd", 0), x.get("done_clr", 0), 0,
                     x.get("rd0_seen", 0)))
    return rows

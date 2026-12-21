#!/usr/bin/env python3
"""O7 on the instances it hurt: the fourth audit's period-doubling RTL fault (`clk_cnt_q == {prediv_q[30:0], 1'b1}` for every
`clk_cnt_q == prediv_q` in pattgen_chan.sv; bench/AUDIT_04.md 5.3), simulated on each F3 PATTGEN instance's hidden configurations
and judged by families.f3_judge_pattgen, the per-configuration rule of the F3 grader. Before the O7 fix this scored 23 of 32
(need 24) on f3-pattgen-eg-prediv. Builds the variant in a scratch copy of the repository (SB_REPO), never in the repository.

  SB_REPO=<scratch copy> SB_ALLOW_BUILD=1 python3 o7_f3_check.py OUT.json
"""
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(os.environ["SB_REPO"])
sys.path[:0] = [str(ROOT / "bench/graders"), str(ROOT / "tools")]
import families as FA        # noqa: E402
import ip_pattgen as PG      # noqa: E402
import pattgen_trace as PT   # noqa: E402

ORIG, FAULT = "clk_cnt_q == prediv_q", "clk_cnt_q == {prediv_q[30:0], 1'b1}"
ART = {"master": "master", "eg": "earlgrey_1.0.0"}
SUFFIX = {"master": "m", "eg": "e"}


def variant(v):
    name = f"o7_period2_{SUFFIX[v]}"
    d = ROOT / "rtl_harness/pattgen/mutants" / name
    src = (ROOT / f"artifacts/opentitan_pattgen/{ART[v]}/rtl/pattgen_chan.sv").read_text()
    # master computes the rollover once (prediv_clk_rollover), earlgrey writes the comparison three times
    assert src.count(ORIG) == {"master": 1, "eg": 3}[v], src.count(ORIG)
    d.mkdir(parents=True, exist_ok=True)
    (d / "pattgen_chan.sv").write_text(src.replace(ORIG, FAULT))
    (d / "base.txt").write_text(v + "\n")
    return name


def main(out):
    res = {}
    for iid in ("f3-pattgen-eg-prediv", "f3-pattgen-master-prediv", "f3-pattgen-eg-reg", "f3-pattgen-master-reg"):
        inst = json.loads((ROOT / f"bench/instances/public/{iid}.json").read_text())
        v, P, cfgs = inst["version"], inst["params"], inst["hidden"]["configs"]
        name = variant(v)
        outcomes = []
        for rc in cfgs:
            tr = PG.rtl(rc["cfg"], rc["sched"], name, n=rc["n"])
            text = PT.dumps(PT.make(tr.cfg, [c[0] for c in tr.cycles], [c[1] for c in tr.cycles], [c[2] for c in tr.cycles],
                                    [c[3] for c in tr.cycles])).split("---\n", 1)[1]
            outcomes.append(FA.f3_judge_pattgen(text, rc, v, P.get("min_compared_after", 0)))
        esc = sum(1 for x, _ in outcomes if x)
        need = -(-int(P["min_rate"] * 1000) * len(cfgs) // 1000)
        res[iid] = dict(escapes=esc, of=len(cfgs), min_rate=P["min_rate"], passes=esc / len(cfgs) >= P["min_rate"],
                        not_escapes=sorted({w for x, w in outcomes if not x}))
        print(iid, res[iid], flush=True)
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])

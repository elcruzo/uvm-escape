#!/usr/bin/env python3
"""Directed probes of same-time-step behaviour of the replay engine (FIDELITY.md Sections 3.5, 3.6).

  .venv/bin/python checker_models/spi_host/xcheck/engine_probes.py

Each probe is a hand-made trace replayed on the REAL classes (harness/replay_spi_host/batch.py)
and on the Python port; the line printed gives verdict, n_items, n_compared, n_ignored, first-error
line of both and the samples left in each monitor item. The probes decide questions the IEEE 1800
scheduling does not decide (races) and two properties of the engine itself:

  P1  sampling edge of sck on the line of the RISING edge of csb
        a  first sampling edge since the falling edge (cpha = 0)      -> sampled
        b  a later sampling edge                                      -> not sampled
  P2  sck edge on the line of the FALLING edge of csb                 -> not seen by any thread
  P3  second sck edge after the last sampling edge on the line of the rising edge of csb
                                                                      -> no "Clock kept ticking"
        b  the same with csb rising one line later                    -> mS:458
  P4  `uvm_fatal in the pin phase (TX mismatch) with an RXDATA read on the same line
                                                                      -> the read is not compared
  P5  `uvm_fatal of check_csaat in the delay phase, clkdiv = 1 (the quarter period ends on the next
      clock edge), sampling edge on the next line                     -> that edge is not sampled
  P6  RX mismatch at byte k: counter of the engine                    -> n_rx_bytes = k + 1 (4 + k + 1 before the
      engine's correction)
  P7  second command queued; 8 extra bits clocked before csb rises    -> compared as the second
      command's byte (earlgrey: ACCEPT if they match; master: mS:458)
  P8  csb rises on the line of the first start edge (master)          -> mS:183
Exit status 0 iff the port agrees with the replay on every probe.
"""
from __future__ import annotations
import pathlib, random, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent), str(ROOT / "harness/replay_spi_host"), str(ROOT / "rtl_harness/spi_host")]
import spi_host_checker_model as PM   # noqa: E402
import gen as G                       # noqa: E402
import batch as BATCH                 # noqa: E402
import strace as T                    # noqa: E402

S = G._setc
BASE = dict(cpol=0, cpha=0, fullcyc=0, csnlead=1, csntrail=1, csnidle=1, clkdiv=0)
probes = []   # (name, version, Trace)


def mk(cfg, L, ver):
    c = dict(T.CFG_DEFAULT)
    c.update(cfg)
    c["version"] = ver
    return T.Trace(c, G.rewire([tuple(l) for l in L]))


def samp_lines(cfg, x):
    H = cfg["clkdiv"] + 1
    return [e if cfg["cpha"] == 0 else e + H for e in x["edges"]]


rng = random.Random(11)
for ver in ("master", "eg"):
    for cpol in (0, 1):
        for cpha in (0, 1):
            cfg, L, info = G.ideal(rng, dict(BASE, cpol=cpol, cpha=cpha), n_cmd=1, lens=(1,), dirs=(2,), tx_at=2)
            x = info[0]
            sl = samp_lines(cfg, x)
            # P1a: csb high from the line of the first sampling edge
            L1 = [S(l, 1, 1) if sl[0] <= i < x["r"] else l for i, l in enumerate(L)]
            probes.append((f"P1a rise on the first sampling edge cpol={cpol} cpha={cpha}", ver, mk(cfg, L1, ver)))
            # P1b: csb high from the line of the 11th sampling edge
            L2 = [S(l, 1, 1) if sl[10] <= i < x["r"] else l for i, l in enumerate(L)]
            probes.append((f"P1b rise on the 11th sampling edge cpol={cpol} cpha={cpha}", ver, mk(cfg, L2, ver)))
            # P2: csb falls on the line of the first sck edge
            L3 = [S(l, 1, 1) if x["f"] <= i < x["edges"][0] else l for i, l in enumerate(L)]
            probes.append((f"P2 fall on the first sck edge cpol={cpol} cpha={cpha}", ver, mk(cfg, L3, ver)))
            if ver == "master":
                cfg3 = dict(cfg, csntrail=3)
                s, lv = x["s"], L[x["s"]][0]
                L4 = list(L)
                L4[s + 1] = S(S(L4[s + 1], 0, 1 - lv), 1, 0)
                for i in range(s + 2, x["r"] + 1):
                    L4[i] = S(S(L4[i], 0, lv), 1, 1)
                probes.append((f"P3a second edge on the csb-rise line cpol={cpol} cpha={cpha}", ver, mk(cfg3, L4, ver)))
                L5 = list(L4)
                L5[s + 2] = S(L5[s + 2], 1, 0)
                probes.append((f"P3b second edge, csb rises one line later cpol={cpol} cpha={cpha}", ver, mk(cfg3, L5, ver)))
    # P7 (hypothesis P-4 of FIDELITY.md 9.2): second command queued during the first transaction;
    # 16 extra SCK edges before csb rises carry the second command's byte
    for _try in range(50):
        cfg, L, info = G.ideal(rng, dict(BASE), n_cmd=2, lens=(0,), dirs=(2,), tx_at=2)
        x0, x1 = info
        if x1["c"] < x0["s"]:
            break
    if x1["c"] < x0["s"]:
        byte2 = [l[8][1] for l in L if l[8] and l[8][0] == "T"][1] & 0xFF
        base = L[x0["r"] - 1]
        add = [S(S(S(base, 0, 0), 2, (byte2 >> (7 - j)) & 1), 4, 0xE | ((byte2 >> (7 - j)) & 1)) if ph == 0 else
               S(S(S(base, 0, 1), 2, (byte2 >> (7 - j)) & 1), 4, 0xE | ((byte2 >> (7 - j)) & 1))
               for j in range(8) for ph in (0, 1)] + [S(base, 0, 0)] * 2
        recs = L[:x0["r"]] + add + L[x0["r"]:]
        k = len(add)
        Lx = G._shift_events(L, recs, lambda q: q + k if q >= x0["r"] else q, True)
        probes.append(("P7 extra byte of the first csb assertion consumed as the second command", ver, mk(cfg, Lx, ver)))
    if ver == "master":
        # P8: csb rises on the line of the first start edge of check_csn_lead
        for cpha in (0, 1):
            cfg, L, info = G.ideal(rng, dict(BASE, cpha=cpha), n_cmd=1, lens=(0,), dirs=(2,), tx_at=2)
            x = info[0]
            st = x["edges"][0] + (1 if cpha == 0 else 0)     # cpol = 0: negedge (cpha 0), posedge (cpha 1)
            L8 = [S(l, 1, 1) if st <= i < x["r"] else l for i, l in enumerate(L)]
            probes.append((f"P8 rise on the first start-edge line cpha={cpha}", ver, mk(cfg, L8, ver)))
    # P4: TX mismatch of the second command on the line of the first command's RXDATA read
    cfg, L, info = G.ideal(rng, dict(BASE), n_cmd=2, lens=(0,), dirs=(3,), tx_at=2, lag=8)
    L = list(L)
    ri = [i for i, l in enumerate(L) if l[8] and l[8][0] == "R"][0]
    ev, tgt = L[ri][8], info[1]["s"]
    if L[tgt][8] is None:
        L[ri] = S(L[ri], 8, None)
        L[tgt] = S(L[tgt], 8, ev)
        k = info[1]["edges"][3]
        for i in (k - 1, k):
            L[i] = S(S(L[i], 2, L[i][2] ^ 1), 4, L[i][4] ^ 1)
        probes.append(("P4 TX mismatch and RXDATA read on one line", ver, mk(cfg, L, ver)))
    # P6: RX mismatch at byte k
    for k in range(4):
        cfg, L, info = G.ideal(rng, dict(BASE), n_cmd=1, lens=(3,), dirs=(3,), tx_at=2, lag=12)
        L = [S(l, 8, ("R", l[8][1] ^ (1 << (8 * k)))) if (l[8] and l[8][0] == "R") else l for l in L]
        probes.append((f"P6 RX mismatch at byte {k}", ver, mk(cfg, L, ver)))
# P5: trail fatal in the delay phase with clkdiv = 1 and a sampling edge on the next line
cfg, L, info = G.ideal(rng, dict(BASE, clkdiv=1, cpha=1), n_cmd=1, lens=(0,), dirs=(2,), tx_at=2)
x = info[0]
W = (cfg["csntrail"] + 2) * 2
L = list(L)
keep = L[x["r"] - 1]
ext = [keep] * 2 + [S(keep, 0, 1 - keep[0])] * 1 + [S(keep, 0, keep[0])] * 3      # csb low; edges after s + W
recs = L[:x["r"]] + ext + L[x["r"]:]
probes.append(("P5 trail fatal (clkdiv = 1), sampling edge on the following lines", "master",
               mk(cfg, G._shift_events(L, recs, lambda q: q + len(ext) if q >= x["r"] else q, True), "master")))

if __name__ == "__main__":
    bad = 0
    for ver in ("master", "eg"):
        sel = [p for p in probes if p[1] == ver]
        res = BATCH.run_many([p[2] for p in sel], version=ver, jobs=2, items=True, timeout=30)
        for (name, _, tr), r in zip(sel, res):
            m = PM.run(tr, ver, hold=1)
            d = PM.run(tr, ver)
            fl = None
            for rep in r.get("reports", []):
                if rep.startswith("CHECKER_REPORT"):
                    fl = int(rep.split("cycle=")[1].split()[0])
                    break
            a = (r["verdict"], r["n_items"], r["n_compared"], r["n_ignored"], fl)
            b = (m.verdict, m.n_items, m.n_compared, m.n_ignored, m.first_err_line)
            ok = a == b and (d.verdict, d.first_err_line, d.n_ignored) == (m.verdict, m.first_err_line, m.n_ignored)
            bad += not ok
            print(f"{'ok  ' if ok else 'DIFF'} [{ver}] {name}: replay {a} left {[i.get('samples_left') for i in r['items']]} "
                  f"| port {b} default-mode n_compared {d.n_compared}")
    print(f"{len(probes)} probes, {bad} disagreements")
    sys.exit(1 if bad else 0)

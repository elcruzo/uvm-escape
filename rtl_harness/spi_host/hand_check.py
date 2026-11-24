#!/usr/bin/env python3
"""Sanity check of three configurations of the RTL harness against the documentation
(artifacts/opentitan_spi_host/<v>/doc/theory_of_operation.md, master line numbers "D:<n>").

For each configuration the script prints the waveform and the measured quantities next to the
documented ones. The comparison column was also read by hand from the printed waveform
(README.md Section 7). Usage: hand_check.py [master|eg]
"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_rtl as R, strace as T  # noqa: E402

CONFIGS = [
    ("H1", dict(cpol=0, cpha=0, clkdiv=0, csnlead=0, csntrail=0, csnidle=0, len1=0, dir1=2, data1=0xa5)),
    ("H2", dict(cpol=1, cpha=1, clkdiv=1, csnlead=2, csntrail=1, csnidle=3, len1=1, dir1=3, data1=0x3c96,
                dev_mode=1, dev_bits=0xd2b4000000000000)),
    ("H3", dict(cpol=0, cpha=1, clkdiv=1, csnlead=3, csntrail=3, csnidle=1, n_cmd=2, len1=0, dir1=2, data1=0x81,
                len2=0, dir2=2, data2=0x7e, tx2_at=8)),
]


def measure(tr):
    L, c = tr.lines, tr.cfg
    out = []
    falls = [i for i in range(1, len(L)) if L[i][T.CSB] == 0 and L[i - 1][T.CSB] == 1]
    rises = [i for i in range(1, len(L)) if L[i][T.CSB] == 1 and L[i - 1][T.CSB] == 0]
    for k, (f, r) in enumerate(zip(falls, rises)):
        e = [i for i in range(f, r + 1) if L[i][T.SCK] != L[i - 1][T.SCK]]
        lead = [i for i in e if L[i][T.SCK] != c["cpol"]]     # leading: away from the idle level
        trail = [i for i in e if L[i][T.SCK] == c["cpol"]]
        samp = lead if c["cpha"] == 0 else trail              # D:39-42
        asrt = trail if c["cpha"] == 0 else lead
        tx = "".join(str(L[i][T.SD_O] & 1) for i in samp)
        rx = "".join(str((L[i][T.SD_I] >> 1) & 1) for i in samp)
        chg = [i for i in range(f + 1, r) if (L[i][T.SD_O] & 1) != (L[i - 1][T.SD_O] & 1)]
        out.append(dict(k=k, fall=f, rise=r, n_edges=len(e), periods=sorted({b - a for a, b in zip(lead, lead[1:])}),
                        half=sorted({b - a for a, b in zip(e, e[1:])}), lead_lines=lead[0] - f,
                        trail_lines=r - trail[-1], tx_bits=tx, rx_bits=rx,
                        sd_o_changes_only_on_asserting_edges=all(i in asrt for i in chg),
                        sck_idle_ok=all(L[i][T.SCK] == c["cpol"] for i in list(range(r, min(r + 3, len(L))))),
                        sd_en=sorted({L[i][T.SD_EN] for i in range(f, r)})))
    idle = [f2 - r1 for r1, f2 in zip(rises, falls[1:])]
    return out, idle


if __name__ == "__main__":
    variant = sys.argv[1] if len(sys.argv) > 1 else "master"
    ok = True
    for name, cfg in CONFIGS:
        tr = R.run(cfg, variant, out=R.ROOT / f"build/spi_host_scratch/hand_{variant}_{name}.txt")
        full = R.full_cfg(cfg)
        m, idle = measure(tr)
        print(f"== {name} [{variant}] " + " ".join(f"{k}={v:#x}" if "data" in k or "bits" in k else f"{k}={v}" for k, v in cfg.items()))
        print(T.show(tr, 0, min(len(tr.lines), 190)))
        H = full["clkdiv"] + 1
        for x in m:
            k = x["k"] + 1
            nbytes = full[f"len{k}"] + 1
            data = full[f"data{k}"]
            exp_tx = "".join(f"{(data >> (8 * b)) & 0xff:08b}" for b in range(nbytes))   # ByteOrder=1: D:413; MSB first
            exp = dict(periods=[2 * H], half=[H], n_edges=16 * nbytes, lead_min=(full["csnlead"] + 1) * H,
                       trail_min=(full["csntrail"] + 1) * H, tx=exp_tx)
            chk = (x["periods"] == exp["periods"] and x["half"] == exp["half"] and x["n_edges"] == exp["n_edges"] and
                   x["lead_lines"] >= exp["lead_min"] and x["trail_lines"] >= exp["trail_min"] and x["tx_bits"] == exp_tx and
                   x["sd_o_changes_only_on_asserting_edges"] and x["sck_idle_ok"] and x["sd_en"] == [1])
            ok &= chk
            print(f"  command {k}: csb fall line {x['fall']}, rise line {x['rise']}")
            print(f"    SCK period (lines)        measured {x['periods']}  documented 2(CLKDIV+1) = {2 * H}   (D:232, hjson CLKDIV)")
            print(f"    SCK half periods (lines)  measured {x['half']}  documented {H}")
            print(f"    SCK edges                 measured {x['n_edges']}  documented 16 per byte = {16 * nbytes}")
            print(f"    lead: csb fall -> first leading edge   measured {x['lead_lines']} lines  documented minimum (CSNLEAD+1) half periods = {exp['lead_min']}   (D:256, 266)")
            print(f"    trail: last trailing edge -> csb rise  measured {x['trail_lines']} lines  documented minimum (CSNTRAIL+1) half periods = {exp['trail_min']}   (D:258, 266)")
            print(f"    SCK idle level after csb rise equals CPOL: {x['sck_idle_ok']}   (D:35-36)")
            print(f"    sd_o[0] at the sampling edges ({'leading' if full['cpha'] == 0 else 'trailing'}; D:39-42)  {x['tx_bits']}")
            print(f"    documented: TXDATA byte 0 first (ByteOrder=1, D:413), MSB first        {exp_tx}")
            print(f"    sd_o[0] changes only on asserting edges (after the first bit): {x['sd_o_changes_only_on_asserting_edges']}")
            print(f"    sd_en values while csb low: {x['sd_en']}  documented: SD[0] output, SD[1] input (D:29)")
            print(f"    sd_i[1] at the sampling edges {x['rx_bits']}")
            print(f"    => {'agrees' if chk else 'DISAGREES'}")
        for i in idle:
            mi = (full["csnidle"] + 1) * H
            ok &= i >= mi
            print(f"  idle: csb rise -> next fall  measured {i} lines  documented minimum (CSNIDLE+1) half periods = {mi}   (D:254, 266)")
        rd = [e for _, e in tr.events("R")]
        if rd:
            print("  RXDATA words read:", " ".join(f"{e[1]:08x}" for e in rd))
    print("HAND_CHECK", "all agree" if ok else "DISAGREEMENT")
    sys.exit(0 if ok else 1)

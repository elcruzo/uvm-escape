#!/usr/bin/env python3
"""Run the directed and N random scenarios on the unmodified RTL of one version and measure the
facts recorded in README.md Section 6 (arbiter index at seed handshakes, gap between genbits
words, status register between acknowledgements, latencies).

  .venv/bin/python rtl_harness/csrng/survey.py master|eg [N] [--keep DIR]
"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_rtl as R
T = R.T


def rng(xs):
    return f"{min(xs)}..{max(xs)} (n={len(xs)})" if xs else "none"


def main():
    version = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 30
    keep = pathlib.Path(sys.argv[sys.argv.index("--keep") + 1]) if "--keep" in sys.argv else None
    scns = [dict(R.directed(k), name=k) for k in sorted(R.DIRECTED)] + R.gen_scenarios(n, 1, version)
    st = dict(runs=0, incomplete=0, alert=0, tl_err=0, lines=0, cmds=0, seeds=0, arb_nz_seed=0, arb_nz_any=0,
              words=0, gv_back_to_back=0, sts_nz=0, ack_wide=0, ack_n=0, es_req_no_seeded=0,
              gv_outside_gen=0, rr_during_cmd=0, gf_change_while_wait=0, gb_change_while_wait=0)
    lat = dict(last_to_esreq=[], esack_to_ack=[], last_to_ack_unseeded=[], hdr_to_first_gv=[],
               gv_to_gv=[], last_hs_to_ack=[], last_gv_rise_to_ack=[], uni_to_ack=[], es_req_len=[])
    for s in scns:
        tr = R.run(s, version, out=(keep / f"{s['name']}.txt") if keep else None)
        st["runs"] += 1
        st["incomplete"] += not tr.meta["completed"]
        st["alert"] += tr.meta["alert_cycles"] > 0
        st["tl_err"] += tr.meta["tl_err"]
        L = tr.lines
        st["lines"] += len(L)
        cmds = T.commands(tr)
        st["cmds"] += len(cmds)
        st["arb_nz_any"] += sum(1 for l in L if l.arb)
        for i, l in enumerate(L):
            if l.er and l.ea:
                st["seeds"] += 1
                nxt = L[i + 1].arb if i + 1 < len(L) else l.arb
                st["arb_nz_seed"] += (l.arb != 0) or (nxt != 0)
            if l.sts:
                st["sts_nz"] += 1
            if l.ack:
                st["ack_n"] += 1
                if i and L[i - 1].ack:
                    st["ack_wide"] += 1
            if i and L[i - 1].gv and not L[i - 1].gr and l.gv:
                st["gf_change_while_wait"] += l.gf != L[i - 1].gf
                st["gb_change_while_wait"] += l.gb != L[i - 1].gb
            if i and L[i - 1].gv and L[i - 1].gr and l.gv:
                st["gv_back_to_back"] += 1
        for k, c in enumerate(cmds):
            if c.last_line is None or c.ack_line is None:
                continue
            end = c.ack_line
            st["rr_during_cmd"] += sum(1 for i in range(c.last_line + 1, end + 1) if L[i].rr)
            req = [i for i in range(c.hdr_line, end + 1) if L[i].er]
            if c.seeded:
                if req:
                    lat["last_to_esreq"].append(req[0] - c.last_line)
                    lat["es_req_len"].append(len(req))
                if c.seed_line is not None:
                    lat["esack_to_ack"].append(end - c.seed_line)
            else:
                st["es_req_no_seeded"] += bool(req)
                if c.acmd == T.UNI:
                    lat["uni_to_ack"].append(end - c.last_line)
                elif c.acmd != T.GEN:
                    lat["last_to_ack_unseeded"].append(end - c.last_line)
            if c.acmd == T.GEN:
                rises = [i for i in range(c.hdr_line, end + 1) if L[i].gv and not L[i - 1].gv]
                st["words"] += len(c.gb_lines)
                if rises:
                    lat["hdr_to_first_gv"].append(rises[0] - c.last_line)
                    lat["gv_to_gv"] += [b - a for a, b in zip(rises, rises[1:])]
                    lat["last_gv_rise_to_ack"].append(end - rises[-1])
                if c.gb_lines:
                    lat["last_hs_to_ack"].append(end - c.gb_lines[-1])
            else:
                st["gv_outside_gen"] += sum(1 for i in range(c.hdr_line, end + 1) if L[i].gv)
    print(f"SURVEY {version}: " + " ".join(f"{k}={v}" for k, v in st.items()))
    for k, v in lat.items():
        print(f"  LAT {version} {k}: {rng(v)}")


if __name__ == "__main__":
    main()

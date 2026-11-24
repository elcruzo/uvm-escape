#!/usr/bin/env python3
"""Print the event lines of a canonical CSRNG trace: lines on which a pin other than genbits_ready
differs from the previous line, or a genbits handshake occurs. Usage: show.py <trace>"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "harness/replay_csrng"))
import ctrace as T
tr = T.read(sys.argv[1])
prev = None
print("line rv rr bus      ack sts gv gr gf er ea ef arb  gb_bus")
for i, l in enumerate(tr.lines):
    key = (l.rv, l.rr, l.bus, l.ack, l.sts, l.gv, l.gf, l.er, l.ea, l.ef, l.arb)
    if key != prev or (l.gv and l.gr):
        print(f"{i:4d} {l.rv}  {l.rr}  {l.bus:08x} {l.ack}   {l.sts}   {l.gv}  {l.gr}  {l.gf}  {l.er}  {l.ea}  {l.ef}  {l.arb}   "
              + ("" if l.gb is None else f"{l.gb:032x}"))
    prev = key

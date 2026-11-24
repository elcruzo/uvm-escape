"""Trace text helpers shared by the generator and the reference builder."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "graders"))
import ip_pwm as PW, ip_pattgen as PG


def pw_text(tr, ncols=4):
    T = PW.tools()[0]
    return "\n".join([f"{k}={tr.cfg[k]}" for k in T.CFG_KEYS] + ["---"] + [" ".join(str(x) for x in c[:ncols]) for c in tr.cycles]) + "\n"


def pg_body(tr):
    """Cycle lines only, as the PATTGEN testbench writes them."""
    return "\n".join(" ".join(str(x) for x in c[:4]) for c in tr.cycles) + "\n"

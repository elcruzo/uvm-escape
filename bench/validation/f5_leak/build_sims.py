"""Build every simulator the F5 templates can evaluate, before parallel draws that may not build (SB_ALLOW_BUILD=1 needed).
A draw builds only the variants it happens to use, so one draw per template is not enough (bench/AUDIT_05d.md, correction 1).
SB_TEMPLATES: a templates.py to read instead of the repository's (the mutant generators). Prints one line per variant."""
import importlib.util
import os

import ip_pattgen as PG
import ip_pwm as PW

if os.environ.get("SB_TEMPLATES"):
    _s = importlib.util.spec_from_file_location("templates", os.environ["SB_TEMPLATES"]); TP = importlib.util.module_from_spec(_s); _s.loader.exec_module(TP)
else:
    import templates as TP


def f5_kinds(make):
    """The kinds list an F5 template draws from. It lives only in `make`'s closure, also in the historical templates.py files
    of the mutant generators, which cannot be changed."""
    lists = [c.cell_contents for c in make.__closure__ or () if isinstance(c.cell_contents, list) and c.cell_contents and isinstance(c.cell_contents[0], tuple)]
    if len(lists) != 1:
        raise SystemExit(f"cannot find the kinds list of {make}: {len(lists)} candidates")
    return lists[0]


def variants():
    for fam, ip, v, slug, make in TP.templates():
        if fam != "F5":
            continue
        for k in f5_kinds(make):
            if ip == "pattgen":
                yield ip, (v if k[0] is None else f"e06_{k[0]}_{TP.V[v]}")
            else:
                yield ip, k[0]


build = {"pattgen": PG.tools()[3].build, "pwm": PW.tools()[3].build}
for ip, name in sorted(set(variants())):
    build[ip](name)
    print("built", ip, name, flush=True)

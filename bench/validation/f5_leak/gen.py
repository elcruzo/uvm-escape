"""Fresh F5 draws for the setup-leak oracle (written by the fifth auditor for bench/AUDIT_05c.md; seeds
'f5leak|<generator>|<template>|<draw>', never the hidden seed). One json line per item: template, draw, position, verdict, kind, class, requirements, features, outputs.
Usage: python3 c_gen.py <first template index> <last> <end draw> [start draw]   (indices into the F5 templates, 0..7)"""
import hashlib, json, os, pathlib, random, sys, time
import importlib.util
import feats as CF
# SB_TEMPLATES: a templates.py to draw from instead of the repository's (the mutants: earlier generators that leaked)
if os.environ.get("SB_TEMPLATES"):
    _s = importlib.util.spec_from_file_location("templates", os.environ["SB_TEMPLATES"]); TP = importlib.util.module_from_spec(_s); _s.loader.exec_module(TP)
else:
    import templates as TP

SCR = pathlib.Path(os.environ.get("SB_SCR", pathlib.Path.home() / "agent-work/sbb-f5leak"))
GEN = os.environ.get("SB_GENERATOR", "repo")
lo, hi, draws = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
F5 = [t for t in TP.templates() if t[0] == "F5"]
ITEMS = 10  # items per F5 instance
for ti in range(lo, hi + 1):
    _, ip, v, slug, make = F5[ti]
    name = f"{ip}-{v}-{slug}"
    out = SCR / f"c_draws_{name}_{start}.jsonl"
    have = sum(1 for _ in out.open()) if out.exists() else 0
    if have % ITEMS:
        raise SystemExit(f"{out}: {have} lines is not whole draws of {ITEMS}; truncate the partial draw first")
    done = start + have // ITEMS
    with out.open("a") as fh:
        t0 = time.time()
        for d in range(done, draws):
            inst = make(random.Random(int(hashlib.sha256(f"f5leak|{GEN}|{name}|{d}".encode()).hexdigest(), 16)), d + 1)
            H, lines = inst["hidden"], []
            for pos, iid in enumerate(inst["params"]["items"]):
                rc, tr = H["recipes"][iid], H["truth"][iid]
                f, o = CF.features(ip, rc, H["verdicts"][iid], pos)
                lines.append(json.dumps(dict(t=name, draw=d, pos=pos, verdict=H["verdicts"][iid], kind=CF.kind_of(rc, tr),
                                             cls=f"{tr['design']}/{tr['checker']}", reqs=tr["requirements"], f=f, o=o)) + "\n")
            if len(lines) != ITEMS:
                raise SystemExit(f"{name} draw {d}: {len(lines)} items, resume counts {ITEMS} per draw")
            fh.write("".join(lines))  # whole draws only, so the resume count above stays aligned after a crash
            fh.flush()
            if d % 25 == 0:
                print(name, d, round(time.time() - t0, 1), flush=True)
    print(name, "done", draws, flush=True)

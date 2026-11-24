#!/usr/bin/env python3
"""Test T6: regenerate the model from CHANGED checker sources and compare it with the changed
real classes.  No hand-written part is touched between the variants.

  .venv/bin/python tools/extract/t6.py build  M1 [M2 ...]     # private replay builds (about 5 min each)
  .venv/bin/python tools/extract/t6.py run    M1 [M2 ...] [--seed S] [--scale K] [--sv]

Variants (the six modifications of docs/AUDIT_E10.md Section 3.3, master version; each is one
exact single-occurrence string replacement in a private copy of one source file):
  M1  expectation built in reversed bit order                 pattgen_scoreboard.sv:277
  M2  end-of-test check of the item FIFO removed              pattgen_scoreboard.sv:77
  M3  one-bit items discarded before the comparison           pattgen_scoreboard.sv:254
  M4  behaviour-preserving rewrite through the register field API   pattgen_scoreboard.sv:119
  M5  new check: an odd pre-divider is a uvm_error            pattgen_scoreboard.sv:128
  M6  item field registered with UVM_NOCOMPARE                pattgen_item.sv:9

For a variant Mx: the private file lies in build/extract_t6/Mx/src and is placed first in the
include path of (1) a private build of the replay bench (ground truth: the real modified
classes; the dependency file of the build must name the private file) and (2) the tree dump,
from which sv2py.py and lower.py regenerate both models under the name master@Mx.
Compared on the stimulus of tools/extract/stimulus.py: the real modified classes against the
regenerated executable model (all runs) and, with --sv, the regenerated SystemVerilog model
(unflagged runs); "changed" = runs on which the real modified classes differ from the real
unmodified classes, which shows that the stimulus separates the variant.
Output: results/extraction/t6_<variant>.json.  A generation-time error is a loud failure and is
recorded as such.
"""
import argparse, collections, json, pathlib, subprocess, sys, tempfile, time
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
ART = ROOT / "artifacts/opentitan_pattgen/master"
VARIANTS = {
    "M1": ("dv/env/pattgen_scoreboard.sv", "exp_item.data_q.push_back(channel_cfg[channel].data[l]);",
           "exp_item.data_q.push_back(channel_cfg[channel].data[channel_cfg[channel].len - l]);"),
    "M2": ("dv/env/pattgen_scoreboard.sv", "    `DV_EOT_PRINT_TLM_FIFO_CONTENTS(pattgen_item, item_fifo[i])\n", ""),
    "M3": ("dv/env/pattgen_scoreboard.sv", "    item_fifo[channel].get(dut_item);\n",
           "    item_fifo[channel].get(dut_item);\n    if (dut_item.data_q.size() == 1) continue;\n"),
    "M4": ("dv/env/pattgen_scoreboard.sv", "channel_cfg[0].len  = get_field_val(ral.size.len_ch0,  reg_value);",
           "channel_cfg[0].len  = ral.size.len_ch0.get_mirrored_value();"),
    "M5": ("dv/env/pattgen_scoreboard.sv", "        channel_cfg[0].prediv = ral.prediv_ch0.get_mirrored_value();\n",
           "        channel_cfg[0].prediv = ral.prediv_ch0.get_mirrored_value();\n"
           "        if (channel_cfg[0].prediv[0]) `uvm_error(`gfn, \"odd prediv\")\n"),
    "M6": ("pattgen_agent/pattgen_item.sv", "`uvm_field_queue_int(data_q, UVM_DEFAULT)",
           "`uvm_field_queue_int(data_q, UVM_DEFAULT | UVM_NOCOMPARE)"),
}
# Control of the loudness criterion: a register-field method without a stub.
VARIANTS["X1"] = ("dv/env/pattgen_scoreboard.sv", "channel_cfg[0].len  = get_field_val(ral.size.len_ch0,  reg_value);",
                  "channel_cfg[0].len  = (ral.size.len_ch0.get_access() == \"RW\") ? get_field_val(ral.size.len_ch0, reg_value) : 0;")
KEYS = ("verdict", "n_items", "n_compared", "n_ignored", "first_err", "items")


def long_trace(n):
    """n consecutive one-bit patterns in one test (4 lines each): counters beyond 8 bits."""
    import stimulus as ST
    T = ST.T
    cfg = dict(T.CFG_DEFAULT, len=0, reps=0, data=1)
    cyc, en, rd = [], [], []
    for k in range(n):
        en.append(len(cyc)); cyc.append((0, 0, 0, 0)); cyc.append((0, 0, 1, 1)); cyc.append((0, 0, 0, 1))
        rd.append(len(cyc)); cyc.append((0, 0, 0, 0))
    return T.Trace(cfg, cyc), dict(cfg_at=-1, clear=False, disable=False, at=dict(en=en, rd1=rd))


def counters(n, models):
    import stimulus as ST, svsim, derived_pattgen as DP
    RP, RD = ST.RD.RP, ST.RD
    t, kw = long_trace(n)
    real = RD.digest(RP.simulate(RP.build("master"), *RP.prepare(t, "master", False, **kw)))
    out = dict(patterns=n, real={k: real[k] for k in KEYS[:4]}, executable={k: DP.run("master", t, kw)[k] for k in KEYS[:4]})
    for m in models:
        d = svsim.run_many("master", [("long", "S3", t, kw, False)], model=m)[0]
        out[m] = dict({k: d[k] for k in KEYS[:4]}, flags=d["flags"])
    return out


def src_dir(v):
    rel, old, new = VARIANTS[v]
    d = ROOT / f"build/extract_t6/{v}/src"
    d.mkdir(parents=True, exist_ok=True)
    text = (ART / rel).read_text()
    assert text.count(old) == 1, f"{v}: the replaced text occurs {text.count(old)} times"
    (d / pathlib.Path(rel).name).write_text(text.replace(old, new))
    return d


def build_replay(v):
    sys.path.insert(0, str(ROOT / "harness/replay_pattgen"))
    import replay
    mdir = ROOT / f"build/extract_t6/{v}/replay"
    exe = mdir / "replay_tb"
    if exe.exists():
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    defines, incdirs, files = replay.version_sources("master")
    incdirs = [src_dir(v), replay.patched_monitor("master", mdir)] + incdirs
    cmd = ["verilator", "--binary", "--timing", "-j", "2", "--timescale", "1ns/1ps", "-Wno-fatal", "-Wno-lint", "-Wno-style",
           "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb", "-DUVM", "-DUVM_NO_DPI", "-CFLAGS", "-O1"]
    cmd += [f"+incdir+{d}" for d in incdirs] + [str(f) for f in files]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        raise SystemExit(f"{v}: build of the modified replay bench failed, see {mdir / 'build.log'}")
    read = (mdir / "Vreplay_tb__ver.d").read_text()
    name = pathlib.Path(VARIANTS[v][0]).name
    assert str(src_dir(v) / name) in read and str(ART / VARIANTS[v][0]) not in read, f"{v}: the private file was not the one read"
    for f in mdir.iterdir():
        if f.is_file() and f.suffix in (".cpp", ".h", ".o", ".d", ".a", ".gch", ".mk") and f.name != "Vreplay_tb__ver.d":
            f.unlink()
    print(f"{v}: replay bench of the modified classes built in {time.time() - t0:.0f} s")
    return exe


def regenerate(v, sv):
    """Tree dump, first back end, and (sv) second back end for master@<v>.  Returns error text or None."""
    tag = f"master@{v}"
    for cmd in ([sys.executable, str(HERE / "dump_ast.py"), tag], [sys.executable, str(HERE / "sv2py.py"), tag]) + \
            (([sys.executable, str(HERE / "lower.py"), tag],) if sv else ()):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            return f"{pathlib.Path(cmd[1]).name}: " + (r.stdout + r.stderr).strip().splitlines()[-1][:300]
    return None


def run(v, seed, scale, sv):
    import stimulus as ST, diff_models as DM
    RD = ST.RD
    RP = RD.RP
    tag = f"master@{v}"
    exe_mod, exe_ref = build_replay(v), RP.build("master")
    res = dict(variant=v, change=VARIANTS[v][0], seed=seed, scale=scale)
    t0 = time.time()
    err = regenerate(v, sv)
    res["generation_seconds"] = round(time.time() - t0, 1)
    if err:
        res.update(outcome="generation-time error (loud)", error=err)
        return res
    ST.CFG_CAP = (3, 3)
    work = pathlib.Path(tempfile.mkdtemp(prefix="extract_t6_", dir=ROOT / "build"))
    jobs = ST.gen_jobs("master", seed, work, scale)
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    real, ref = [], []
    for _c, _g, t, kw, chkp in jobs:
        text, meta = RP.prepare(t, "master", chkp, **kw)
        a, b = RD.digest(RP.simulate(exe_mod, text, dict(meta))), RD.digest(RP.simulate(exe_ref, text, dict(meta)))
        for d in (a, b):
            d["items"] = [tuple(x) for x in d.get("items", [])]
        real.append(a)
        ref.append(b)
    c = collections.Counter(runs=len(jobs))
    svres = None
    if sv:
        import svsim
        svres = svsim.run_many(tag, jobs)
    bad = []
    for i, ((cls, _g, t, kw, chkp), rr, r0) in enumerate(zip(jobs, real, ref)):
        if rr["verdict"] not in ("ACCEPT", "REJECT"):
            c["harness_error"] += 1
            continue
        changed = any(rr[k] != r0.get(k) for k in KEYS)
        c["changed"] += changed
        c["changed_verdict"] += rr["verdict"] != r0["verdict"]
        py = DM.py_model(tag, t, kw, chkp)
        ok = all(py.get(k) == rr[k] for k in KEYS)
        c["py_agree"] += ok
        c["py_agree_changed"] += ok and changed
        if not ok and len(bad) < 5:
            bad.append(dict(i=i, cls=cls, model="py", real={k: rr[k] for k in KEYS[:5]}, got={k: py.get(k) for k in KEYS[:5]},
                            error=py.get("error")))
        if svres is not None:
            d = svres[i]
            fl = bool(d["flags"])
            oks = all(d.get(k) == rr[k] for k in KEYS)
            c["sv_unflagged"] += not fl
            c["sv_unflagged_agree"] += oks and not fl
            c["sv_unflagged_changed"] += changed and not fl
            c["sv_unflagged_changed_agree"] += changed and oks and not fl
            if not oks and not fl and len(bad) < 10:
                bad.append(dict(i=i, cls=cls, model="sv", real={k: rr[k] for k in KEYS[:5]}, got={k: d.get(k) for k in KEYS[:5]}))
    res.update(dict(c), examples=bad)
    followed = c["py_agree"] == c["runs"] - c["harness_error"] and (not sv or c["sv_unflagged_agree"] == c["sv_unflagged"])
    res["outcome"] = "followed" if followed else "NOT followed (silent)"
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "run", "gen", "counters"])
    ap.add_argument("variants", nargs="+")
    ap.add_argument("--seed", type=int, default=6600001)
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--sv", action="store_true")
    a = ap.parse_args()
    if a.cmd == "counters":      # variants = pattern counts
        r = [counters(int(n), ["derived", "phase"]) for n in a.variants]
        (ROOT / "results/extraction/s3_counters.json").write_text(json.dumps(r, indent=1) + "\n")
        print(json.dumps(r))
        sys.exit(0)
    for v in a.variants:
        if a.cmd == "gen":       # generation only (loudness control)
            src_dir(v)
            print(v, "generation:", regenerate(v, a.sv) or "no error")
            continue
        if a.cmd == "build":
            build_replay(v)
        else:
            r = run(v, a.seed, a.scale, a.sv)
            (ROOT / f"results/extraction/t6_{v}.json").write_text(json.dumps(r, indent=1) + "\n")
            print(json.dumps({k: x for k, x in r.items() if k != "examples"}))
            for b in r.get("examples", [])[:3]:
                print("   ", json.dumps(b)[:400])

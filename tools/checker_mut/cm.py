#!/usr/bin/env python3
"""Checker mutation (CM) for the PWM checker: mutate the REAL scoreboard / item source one site at a
time, rebuild the real-class replay, and run a fixed trace corpus. A mutant is KILLED when some
trace's verdict differs from the unmutated checker's verdict on the same build recipe; a SURVIVOR
marks checker logic on which no trace of the corpus depends ("pseudo-checked" logic, after the
extreme-mutation idea of software testing). The design is mutated nowhere; artifacts/ is only read.

  cm.py list    --version eg                     enumerate mutants (no build)
  cm.py run     --version eg --corpus DIR --out OUT [--only ID,..] [--max N] [--jobs 8]
  cm.py cov     --version eg --corpus DIR --out OUT   line coverage of the unmutated classes per mutant line

Corpus: the scale-pilot record directories (`<ip>_<ver>_{src,planted,yosys}`: configs.json,
traces.jsonl.gz, runs.jsonl.gz), deduplicated by trace sha256. Output: OUT/cm_<version>.jsonl,
one record per mutant, and OUT/baseline_<version>.json. Builds go to build/cm/ (private, L13).
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, gzip, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "harness/replay"))
import replay as R  # noqa: E402  (read-only use: version_sources, plan_writes)

VERDIR = {"eg": "earlgrey_1.0.0", "master": "master"}
SB = "dv/env/pwm_scoreboard.sv"
ITEM = "pwm_monitor/pwm_item.sv"
BUILD = ROOT / "build/cm"


# ------------------------------------------------------------------ mutant enumeration
def region(lines, version):
    """Line range of compare_trans .. end of generate_exp_item (the decision and prediction logic)."""
    start = next(i for i, l in enumerate(lines) if re.search(r"task\s+(pwm_scoreboard::)?compare_trans", l) and "extern" not in l)
    return start, len(lines)


def enumerate_mutants(version):
    art = ROOT / "artifacts/opentitan_pwm" / VERDIR[version]
    muts = []
    item = (art / ITEM).read_text().splitlines()
    for i, l in enumerate(item):
        m = re.search(r"`uvm_field_int\((\w+),\s*UVM_DEFAULT\)", l)
        if m:
            muts.append(dict(id=f"FIELD-{m.group(1)}", file=ITEM, line=i + 1, op="FIELD",
                             old=l, new=l.replace("UVM_DEFAULT", "UVM_DEFAULT | UVM_NOCOMPARE")))
    sb = (art / SB).read_text().splitlines()
    # planted controls: each must be KILLED, or the harness is not measuring the checker
    fe = [dict(file=m["file"], line=m["line"], old=m["old"], new=m["new"]) for m in muts if m["op"] == "FIELD"]
    grp = [e for e, m in zip(fe, [m for m in muts if m["op"] == "FIELD"]) if m["id"] in ("FIELD-duty_cycle", "FIELD-active_cnt", "FIELD-inactive_cnt")]
    if grp:
        muts.append(dict(id="FIELD-dutygroup", file=ITEM, line=grp[0]["line"], op="FIELD", old=grp[0]["old"], new=grp[0]["new"], edits=grp))
    ctrl = [dict(id="CTRL-allfields", file=ITEM, line=fe[0]["line"], op="CTRL", old=fe[0]["old"], new=fe[0]["new"], edits=fe)]
    for i, l in enumerate(sb):
        if re.search(r"`uvm_(error|fatal)\(.*did not MATCH", l):
            ctrl.append(dict(id=f"CTRL-noerror-{i+1}", file=SB, line=i + 1, op="CTRL", old=l, new=re.sub(r"\S.*", ";  // CM: deleted", l)))
    muts = ctrl + muts
    a, b = region(sb, version)
    ror = [("==", "!="), ("!=", "=="), ("<=", "<"), (">=", ">"), (" < ", " <= "), (" > ", " >= ")]
    for i in range(a, b):
        l = sb[i]; s = l.strip()
        if s.startswith("//") or "uvm_info" in l or "sformatf" in l:
            continue
        if re.search(r"\bif\s*\(|\?", l):
            for o, n in ror:
                if o in l and "<=" not in (o if o != "<=" else "") :
                    if o in (" < ", " > ") and ("<=" in l or ">=" in l or "<<" in l):
                        continue
                    muts.append(dict(id=f"ROR-{i+1}-{o.strip()}", file=SB, line=i + 1, op="ROR", old=l, new=l.replace(o, n, 1)))
                    break
        elif re.match(r"^\s*[\w\[\]\.]+\s*(=|\+=|-=|\+\+|--)[^=]", l) and s.endswith(";") and "new(" not in l:
            muts.append(dict(id=f"SDL-{i+1}", file=SB, line=i + 1, op="SDL", old=l, new=re.sub(r"\S.*", ";  // CM: deleted", l)))
    return muts


# ------------------------------------------------------------------ build
def build(version, tag, mut=None, jobs=8, extra=()):
    """Build the replay with ART pointing at a (possibly mutated) copy. Returns exe path or None."""
    d = BUILD / version / tag
    exe = d / "replay_tb"
    if exe.exists():
        return exe
    shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    # One fixed work path per version: identical paths across mutants let ccache reuse every
    # translation unit the mutation does not touch (precompiled headers record absolute paths).
    # Correction 13 of docs/AUDIT_E12.md: one work directory per caller process (ccache still matches
    # across mutants of one process); two callers never share a work path.
    w = BUILD / version / f"work_{os.getpid()}"
    shutil.rmtree(w, ignore_errors=True); w.mkdir(parents=True)
    art_root = w / "art"
    shutil.copytree(ROOT / "artifacts/opentitan_pwm" / VERDIR[version], art_root / VERDIR[version])
    if mut:
        for e in mut.get("edits") or [dict(file=mut["file"], line=mut["line"], old=mut["old"], new=mut["new"])]:
            p = art_root / VERDIR[version] / e["file"]
            lines = p.read_text().splitlines()
            assert lines[e["line"] - 1] == e["old"], mut["id"]
            lines[e["line"] - 1] = e["new"]
            p.write_text("\n".join(lines) + "\n")
    old = R.ART
    R.ART = art_root
    try:
        defines, incdirs, files = R.version_sources(version)
    finally:
        R.ART = old
    mdir = w / "obj"
    cmd = ["verilator", "--binary", "--timing", "-j", str(jobs), "--timescale", "1ns/1ps", "-Wno-fatal",
           "-Wno-lint", "-Wno-style", "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb",
           "-DUVM", "-DUVM_NO_DPI", "-CFLAGS", "-O1", *extra]
    cmd += [f"+define+{x}" for x in defines] + [f"+incdir+{x}" for x in incdirs] + [str(f) for f in files]
    env = dict(os.environ, OBJCACHE="ccache", CCACHE_SLOPPINESS="pch_defines,time_macros,include_file_mtime,include_file_ctime")
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    (d / "build.log").write_text(r.stdout + r.stderr)
    built = mdir / "replay_tb"
    if r.returncode != 0 or not built.exists():
        shutil.rmtree(w, ignore_errors=True)
        return None
    shutil.move(str(built), exe)
    shutil.rmtree(w, ignore_errors=True)
    return exe


# ------------------------------------------------------------------ corpus
def unpack(body):
    return [((v >> 3) & 1, (v >> 2) & 1, (v >> 1) & 1, v & 1) for v in (int(ch, 16) for ch in body)]


def load_corpus(corpus_dir, version):
    vname = {"eg": "eg", "master": "master"}[version]
    traces = {}
    for g in ("src", "planted", "yosys"):
        p = pathlib.Path(corpus_dir) / f"pwm_{vname}_{g}"
        if not p.exists():
            continue
        cfgs = {c["id"]: c for c in json.load(open(p / "configs.json"))}
        bodies = {}
        for l in gzip.open(p / "traces.jsonl.gz", "rt"):
            t = json.loads(l); bodies[t["sha256"]] = (t["cfg_id"], t["body"])
        for sha, (cid, body) in bodies.items():
            traces.setdefault(sha, dict(sha=sha, cfg=cfgs[cid], body=body, gen=g))
    return list(traces.values())


def write_rtr(tr, path):
    c, s = tr["cfg"], tr["cfg"]["sched"]
    cycles = unpack(tr["body"])
    cfg = dict(R.CFG_DEFAULT); cfg.update(c["cfg"])
    pre, masks = R.plan_writes(cfg, cycles, s["en_wr_at"] - s["lead"], s["cntr_en_at"] - s["lead"])
    with open(path, "w") as f:
        f.write(" ".join(str(cfg[k]) for k in R.CFG_KEYS) + f" {len(cycles)} {pre}\n")
        f.writelines(f"{x[0]} {x[1]} {x[2]} {m}\n" for x, m in zip(cycles, masks))


def run_one(exe, rtr, timeout=120, cov=None):
    try:
        r = subprocess.run([str(exe), f"+trace={rtr}", "+UVM_VERBOSITY=UVM_LOW", "+UVM_NO_RELNOTES"]
                           + ([f"+verilator+coverage+file+{cov}"] if cov else []),
                           capture_output=True, text=True, timeout=timeout, cwd=exe.parent)
    except subprocess.TimeoutExpired:
        return ("TIMEOUT", -1, -1)
    m = re.search(r"VERDICT (\w+) (.*)", r.stdout + r.stderr)
    if not m:
        return ("HARNESS_ERROR", -1, -1)
    kv = dict(x.split("=") for x in m.group(2).split())
    return (m.group(1), int(kv["n_items"]), int(kv["n_compared"]))


def run_corpus(exe, rtrs, jobs, order=None, stop_on=None):
    """Run traces; if stop_on (dict sha->verdict) is given, stop at the first differing verdict."""
    res = {}
    keys = order or list(rtrs)
    with cf.ThreadPoolExecutor(jobs) as ex:
        it = iter(keys); futs = {}
        for _ in range(jobs * 2):
            k = next(it, None)
            if k is None: break
            futs[ex.submit(run_one, exe, rtrs[k])] = k
        while futs:
            done, _ = cf.wait(futs, return_when=cf.FIRST_COMPLETED)
            for f in done:
                k = futs.pop(f); res[k] = f.result()
                if stop_on is not None and res[k][0] != stop_on[k][0]:
                    for g in futs: g.cancel()
                    return res, k
                n = next(it, None)
                if n is not None:
                    futs[ex.submit(run_one, exe, rtrs[n])] = n
    return res, None


def coverage(a, muts, out):
    """Line coverage of the unmutated scoreboard over the corpus: for each surviving mutant, how many
    traces execute its line. Writes OUT/cov_<v>.json."""
    exe = build(a.version, "cov", jobs=a.jobs, extra=("--coverage-line",))
    if exe is None:
        sys.exit("coverage build failed")
    corpus = load_corpus(a.corpus, a.version)
    work = (out / f"cov_{a.version}").resolve(); shutil.rmtree(work, ignore_errors=True); work.mkdir()
    hits = {}                                     # (file basename, line) -> number of traces executing it
    def one(i, tr):
        rtr = work / f"{i}.rtr"; dat = work / f"{i}.dat"
        write_rtr(tr, rtr); run_one(exe, rtr, cov=dat)
        lines = set()
        if dat.exists():
            for m in re.finditer(r"\x01f\x02([^\x01]*)\x01l\x02(\d+)([^']*)' (\d+)", dat.read_text(errors="replace")):
                if int(m.group(4)) > 0:
                    name = pathlib.Path(m.group(1)).name
                    span = re.search(r"\x01S\x02([0-9,\-]+)", m.group(3))
                    for part in (span.group(1) if span else m.group(2)).split(","):
                        lo, _, hi = part.partition("-")
                        for ln in range(int(lo), int(hi or lo) + 1):
                            lines.add((name, ln))
            dat.unlink()
        rtr.unlink()
        return lines
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for s in ex.map(lambda it: one(*it), enumerate(corpus)):
            for k in s:
                hits[k] = hits.get(k, 0) + 1
    res = {}
    for m in muts:
        res[m["id"]] = hits.get((pathlib.Path(m["file"]).name, m["line"]), 0)
    json.dump(dict(n_traces=len(corpus), traces_executing_line=res), open(out / f"cov_{a.version}.json", "w"), indent=1)
    shutil.rmtree(work, ignore_errors=True)
    print(f"{len(corpus)} traces; coverage written to {out / f'cov_{a.version}.json'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "run", "cov"])
    ap.add_argument("--version", default="eg", choices=["eg", "master"])
    ap.add_argument("--corpus"); ap.add_argument("--out")
    ap.add_argument("--only"); ap.add_argument("--max", type=int); ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    muts = enumerate_mutants(a.version)
    if a.only:
        keep = set(a.only.split(",")); muts = [m for m in muts if m["id"] in keep]
    if a.max:
        muts = muts[: a.max]
    if a.cmd == "list":
        for m in muts:
            print(f'{m["id"]:24s} {m["file"]}:{m["line"]}  {m["new"].strip()[:90]}')
        print(len(muts), "mutants"); return
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.cmd == "cov":
        return coverage(a, muts, out)
    corpus = load_corpus(a.corpus, a.version)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix=f"cm_{a.version}_", dir=BUILD.parent if BUILD.parent.exists() else None))
    rtrs = {}
    for t in corpus:
        p = tmp / f"{t['sha'][:16]}.rtr"; write_rtr(t, p); rtrs[t["sha"]] = p
    t0 = time.time()
    base_exe = build(a.version, "base", jobs=a.jobs)
    base, _ = run_corpus(base_exe, rtrs, a.jobs)
    json.dump(dict(version=a.version, n_traces=len(rtrs), build_s=round(time.time() - t0),
                   verdicts={k: v for k, v in base.items()},
                   counts={v: sum(1 for x in base.values() if x[0] == v) for v in {x[0] for x in base.values()}}),
              open(out / f"baseline_{a.version}.json", "w"))
    print("baseline", {v: sum(1 for x in base.values() if x[0] == v) for v in {x[0] for x in base.values()}}, flush=True)
    # rejected traces first: a weakening mutant is usually killed by one of them
    order = sorted(rtrs, key=lambda k: (base[k][0] != "REJECT", base[k][2] == 0))
    done_ids = set()
    jf = out / f"cm_{a.version}.jsonl"
    if jf.exists():
        done_ids = {json.loads(l)["id"] for l in open(jf)}
    for m in muts:
        if m["id"] in done_ids:
            continue
        t1 = time.time()
        exe = build(a.version, m["id"], m, jobs=a.jobs)
        rec = dict(m, status=None)
        if exe is None:
            rec["status"] = "STILLBORN"
        else:
            res, killer = run_corpus(exe, rtrs, a.jobs, order, stop_on=base)
            if killer:
                rec.update(status="KILLED", killer=killer, base=base[killer], mut=res[killer],
                           direction="weaker" if base[killer][0] == "REJECT" else "stronger")
            else:
                rec.update(status="SURVIVED", n_traces=len(res))
            shutil.rmtree(exe.parent, ignore_errors=True)
        rec["seconds"] = round(time.time() - t1)
        with open(jf, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f'{m["id"]:24s} {rec["status"]:9s} {rec.get("direction","")} {rec["seconds"]}s', flush=True)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()

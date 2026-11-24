#!/usr/bin/env python3
"""Evaluate the suggested one-line scoreboard change on the E02 dataset and the E03 witnesses.

Builds two replay binaries under upstream/fix_eval/build/ (nothing outside upstream/ is written):
  base : unmodified artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv
  fix  : upstream/fix_eval/patched/pwm_scoreboard.sv (one added line), selected by putting its
         directory first on the include path; everything else is identical.
harness/replay/replay.py is imported read-only for its source list, trace reader and runner.

  eval_fix.py            -> writes fix_eval_results.json and prints the summary
"""
import concurrent.futures as cf, json, os, pathlib, subprocess, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "harness/replay"))
import replay as RP  # noqa: E402

E = 12  # CNTR_EN cycle of experiments/e02_late_enable.py


def build(variant):
    mdir = HERE / "build" / variant
    exe = mdir / "replay_tb"
    if exe.exists():
        return exe
    defines, incdirs, files = RP.version_sources("master")
    if variant == "fix":
        incdirs = [HERE / "patched"] + incdirs
    mdir.mkdir(parents=True, exist_ok=True)
    cmd = ["verilator", "--binary", "--timing", "-j", str(os.cpu_count() or 4), "--timescale", "1ns/1ps",
           "-Wno-fatal", "-Wno-lint", "-Wno-style", "--top-module", "replay_tb", "-Mdir", str(mdir),
           "-o", "replay_tb", "-DUVM", "-DUVM_NO_DPI", "-CFLAGS", "-O1"]
    cmd += [f"+incdir+{d}" for d in incdirs] + [str(f) for f in files]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        raise SystemExit(f"build of {variant} failed, see {mdir}/build.log")
    # Record which scoreboard file Verilator actually read, then drop the intermediates.
    dep = (mdir / "Vreplay_tb__ver.d").read_text().split()
    sb = sorted({d for d in dep if d.endswith("pwm_scoreboard.sv")})
    (mdir / "scoreboard_source.txt").write_text("\n".join(sb) + "\n")
    for pat in ("*.o", "*.a", "*.cpp", "*.h", "*.d", "*.gch"):
        for f in mdir.glob(pat):
            f.unlink()
    return exe


def run(exe, trace, pwm_en_at, cfg_at):
    RP.build = lambda version="master", force=False: exe
    j = RP.run(str(trace), "master", pwm_en_at, cfg_at)
    return {k: j.get(k) for k in ("verdict", "n_items", "n_compared", "n_matched", "n_ignored")} | \
           {"report": (j.get("reports") or [None])[0]}


def main():
    exes = {v: build(v) for v in ("base", "fix")}
    for v in exes:
        print(v, "scoreboard:", (HERE / "build" / v / "scoreboard_source.txt").read_text().strip())
    jobs = []
    for i, r in enumerate(json.loads((ROOT / "results/e02_late_enable.json").read_text())):
        jobs.append(dict(set="e02", idx=i, stored=r, trace=ROOT / r["trace"],
                         pwm_en_at=r["en_at"] - r["skew"], cfg_at=E - r["skew"]))
    for name in ("rtl_m", "rtl_m_real"):
        for i, w in enumerate(json.loads((ROOT / f"results/e03/{name}_witnesses.json").read_text())):
            t = ROOT / f"results/e03/{name}_trace{i}.txt"
            if t.exists():
                jobs.append(dict(set="e03", idx=f"{name}/{i}", stored=dict(uvm_verdict=w["uvm_verdict"], n_compared=w["uvm_compared"],
                                 n_items=w["uvm_items"], false_alarm=w["kind"] == "CONFIRMED FALSE ALARM", oracle=w["oracle_spec"],
                                 oracle_silent=w["oracle_silent"]),
                                 trace=t, pwm_en_at=w["en_wr_at"] - w["skew_en"], cfg_at=w["cntr_at"] - w["skew_cfg"]))

    def one(job):
        return {v: run(exes[v], job["trace"], job["pwm_en_at"], job["cfg_at"]) for v in exes}
    with cf.ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
        res = list(ex.map(one, jobs))
    out = []
    for job, r in zip(jobs, res):
        s = job["stored"]
        out.append(dict(set=job["set"], idx=job["idx"], trace=str(job["trace"].relative_to(ROOT)), pwm_en_at=job["pwm_en_at"],
                        cfg_at=job["cfg_at"], config=s.get("config"), period=s.get("period"), skew=s.get("skew"),
                        en_at=s.get("en_at"), stored_verdict=s["uvm_verdict"], stored_n_compared=s["n_compared"],
                        false_alarm=s["false_alarm"], oracle_spec=bool(s["oracle"]), oracle_silent=bool(s["oracle_silent"]),
                        base=r["base"], fix=r["fix"]))
    (HERE / "fix_eval_results.json").write_text(json.dumps(out, indent=1))
    summarize(out)


def summarize(out):
    for name in ("e02", "e03"):
        rows = [r for r in out if r["set"] == name]
        print(f"\n== {name}: {len(rows)} runs")
        print("base reproduces stored verdict and n_compared:",
              sum(r["base"]["verdict"] == r["stored_verdict"] and r["base"]["n_compared"] == r["stored_n_compared"] for r in rows), "/", len(rows))
        cats = {"false alarms (base REJECT, oracle clean)": lambda r: r["false_alarm"],
                "base REJECT with silent-default deviation": lambda r: r["base"]["verdict"] == "REJECT" and not r["false_alarm"],
                "base ACCEPT": lambda r: r["base"]["verdict"] == "ACCEPT"}
        for label, f in cats.items():
            rr = [r for r in rows if f(r)]
            if not rr:
                continue
            acc = sum(r["fix"]["verdict"] == "ACCEPT" for r in rr)
            rej = sum(r["fix"]["verdict"] == "REJECT" for r in rr)
            oth = len(rr) - acc - rej
            d = [r["fix"]["n_compared"] - r["base"]["n_compared"] for r in rr]
            print(f"  {label}: {len(rr)} -> fix ACCEPT {acc}, REJECT {rej}, other {oth}; "
                  f"n_compared fix-base: min {min(d)}, max {max(d)}, runs with fewer {sum(x < 0 for x in d)}, equal {sum(x == 0 for x in d)}, more {sum(x > 0 for x in d)}; "
                  f"sum base {sum(r['base']['n_compared'] for r in rr)}, sum fix {sum(r['fix']['n_compared'] for r in rr)}; "
                  f"fix runs with n_compared=0: {sum(r['fix']['n_compared'] == 0 for r in rr)} (base: {sum(r['base']['n_compared'] == 0 for r in rr)})")
        real = [r for r in rows if r["false_alarm"] and r.get("skew") in (3, 4)]
        if real:
            print(f"  false alarms at skew 3-4: {len(real)} -> fix ACCEPT {sum(r['fix']['verdict'] == 'ACCEPT' for r in real)}")
        if name != "e02":
            continue
        # Trigger condition of the report: G >= 5P + 3 + skew (G = core cycles from CNTR_EN to PWM_EN update).
        met = lambda r: (r["en_at"] - E) >= 5 * r["period"] + 3 + r["skew"]
        print("  per configuration: [condition not met] runs, compared base/fix | [met, base ACCEPT] runs, compared base/fix, per-run delta | [met, base REJECT] runs, fix ACCEPT")
        for c in sorted({r["config"] for r in rows}):
            rr = [r for r in rows if r["config"] == c]
            a = [r for r in rr if not met(r)]
            b = [r for r in rr if met(r) and r["base"]["verdict"] == "ACCEPT"]
            d = [r for r in rr if met(r) and r["base"]["verdict"] == "REJECT"]
            cs = lambda x, v: sum(r[v]["n_compared"] for r in x)
            print(f"    {c:32s} [{len(a)}, {cs(a, 'base')}/{cs(a, 'fix')}] | [{len(b)}, {cs(b, 'base')}/{cs(b, 'fix')}, "
                  f"{sorted({r['fix']['n_compared'] - r['base']['n_compared'] for r in b})}] | [{len(d)}, {sum(r['fix']['verdict'] == 'ACCEPT' for r in d)}]")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--summary":
        summarize(json.loads((HERE / "fix_eval_results.json").read_text()))
    else:
        main()

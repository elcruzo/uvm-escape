#!/usr/bin/env python3
"""Regression cases for the corrections of bench/AUDIT_05.md that live in the benchmark (2 and 4; 1 is case c4 of
audit04_corrections.py; 3 and 5 are cases symlinked_submission and grader_environment of bench/runner/trial_tests.py).

  python3 bench/validation/audit05_corrections.py          record: bench/validation/outputs/AUDIT05_CORRECTIONS.json

c2  Every hidden instance builds into a bundle (the bundler used to refuse all 18: their TASK.md equals the stored hidden
    brief), and no bundle holds a hidden file other than that brief.
c4  No setup field, alone or paired, identifies the false alarms among an F5 instance's REJECT items, measured on fresh draws of
    every F5 template (bench/AUDIT_05.md correction 4 and bench/AUDIT_05b.md: the lag, then inact_pcl with no disable on PATTGEN
    and the enable lead on PWM master, each determined the class).
"""
from __future__ import annotations
import hashlib, json, pathlib, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path[:0] = [str(BENCH / "graders"), str(BENCH / "gen"), str(BENCH / "runner")]
import bundle as BU   # noqa: E402

RESULTS = []


def check(name, ok, **d):
    RESULTS.append(dict(case=name, ok=bool(ok), **d))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + json.dumps(d)[:300]), flush=True)


def c2():
    hid = BENCH / ".hidden"
    out = pathlib.Path.home() / "agent-work/sbb-run/a5-bundles"
    files = sorted((hid / "instances").glob("*.json"))
    check("c2 the hidden split has 18 instances", len(files) == 18, n=len(files))
    for f in files:
        inst = json.loads(f.read_text())
        try:
            BU.build_bundle(inst, out / "b"); built = True
        except Exception as e:                                       # noqa: BLE001
            built, why = False, str(e)[:120]
        if built:
            other = {hashlib.sha256(q.read_bytes()).hexdigest() for q in hid.rglob("*") if q.is_file() and q.name != f"{inst['id']}.md"}
            leak = sum(1 for p in (out / "b").rglob("*") if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() in other)
        check(f"c2 hidden instance {len(RESULTS)}: bundle built, no other hidden file in it", built and leak == 0, built=built, leaked_files=leak if built else None)
        shutil.rmtree(out, ignore_errors=True)


def _features(ip, rc):
    """The setup fields an F5 item shows the agent (its replay setup and the trace's header and schedule)."""
    if ip == "pattgen":
        c, s = rc["cfg"], rc["sched"]
        return dict(inact_pcl=c["inact_pcl"], inact_pda=c["inact_pda"], polarity=c["polarity"], clear=s["clr_lag"] > 0, disable=s["dis_lag"] > 0,
                    lag=rc.get("agent_cfg_lag", 0), lag_nonzero=rc.get("agent_cfg_lag", 0) > 0)
    c = rc["cfg"]
    return dict(mode="blink" if c["blink_en"] else "heartbeat" if c["htbt_en"] else "plain", dc_resn=c["dc_resn"], clk_div=c["clk_div"],
                gap_bucket=min((rc["en_wr_at"] - rc["cntr_en_at"]) // 5, 6), lead_cfg=rc["lead_cfg"], lead_en=rc["lead_en"])


def c4(draws=24):
    """No setup field, alone or paired with another, tells the agent which REJECT item is a false alarm. Fresh draws of every F5
    template with test seeds (never the hidden seed): the best one- or two-field lookup table is fitted on half the draws and its
    accuracy on the other half's REJECT items must stay below 0.9 (a determining field gives 1.0, as the audit found: inact_pcl and
    no disable on PATTGEN; the enable lead on PWM master)."""
    import random, hashlib, itertools, templates as TP
    for fam, ip, v, slug, make in [t for t in TP.templates() if t[0] == "F5"]:
        rows = []
        for d in range(draws):
            inst = make(random.Random(int(hashlib.sha256(f"leaktest|{ip}|{v}|{slug}|{d}".encode()).hexdigest(), 16)), d + 1)
            H = inst["hidden"]
            for iid, rc in H["recipes"].items():
                if H["verdicts"][iid] == "REJECT":
                    tr = H["truth"][iid]
                    rows.append((_features(ip, rc), tr["design"] == "conformant"))
        if not any(y for _, y in rows):
            check(f"c4 F5 {ip} {v} {slug}: no false alarm among its REJECT items (nothing to separate)", True, rejects=len(rows)); continue
        half = len(rows) // 2
        fit, test = rows[:half], rows[half:]
        names = sorted(rows[0][0])
        best = (0.0, None)
        for combo in [(n,) for n in names] + list(itertools.combinations(names, 2)):
            table = {}
            for f, y in fit:
                table.setdefault(tuple(f[n] for n in combo), []).append(y)
            major = sum(y for _, y in fit) * 2 >= len(fit)
            acc = sum((sum(table[k]) * 2 >= len(table[k]) if (k := tuple(f[n] for n in combo)) in table else major) == y for f, y in test) / len(test)
            best = max(best, (acc, combo))
        base = max(sum(y for _, y in test), len(test) - sum(y for _, y in test)) / len(test)
        check(f"c4 F5 {ip} {v} {slug}: best setup-only table separates false alarms from violating REJECT items with accuracy < 0.9",
              best[0] < 0.9, best_accuracy=round(best[0], 3), fields=best[1], majority_baseline=round(base, 3), reject_items=len(rows))


def main():
    c2(); c4()
    failed = [r for r in RESULTS if not r["ok"]]
    (HERE / "outputs/AUDIT05_CORRECTIONS.json").write_text(json.dumps(dict(n=len(RESULTS), failed=len(failed), cases=RESULTS), indent=1) + "\n")
    print(f"{len(RESULTS) - len(failed)} of {len(RESULTS)} cases hold")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

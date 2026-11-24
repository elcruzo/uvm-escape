#!/usr/bin/env python3
"""Self-test of the runner without a model and without cost. Writes bench/runner/VERIFICATION.json.

  selftest.py [--instances ID ...]

1. Isolation probe (adapter `nettest`) with --network proxy and with --network none.
2. Dummy agents on each instance: `dummy-reference` (a stored reference submission; must pass) and
   `dummy-garbage` (files that are not a solution; must score 0), with attempts 1..3 for one of them
   so that the report's attempt rule can be shown both ways.
3. The Claude Code adapter's usage parser on a synthetic stream-json transcript (no CLI is run).
4. Bundle leak check on a planted leak.
"""
from __future__ import annotations
import argparse, json, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path[:0] = [str(HERE), str(BENCH / "graders"), str(BENCH / "gen")]
RUNS = HERE / "runs"


def run(instance, setup, attempt=1, extra=()):
    r = subprocess.run([sys.executable, str(HERE / "run.py"), "--instance", instance, "--setup", str(HERE / "setups" / f"{setup}.json"),
                        "--attempt", str(attempt), "--runs-dir", str(RUNS)] + list(extra), capture_output=True, text=True)
    try:
        j = json.loads(r.stdout[r.stdout.index("{"):])
    except ValueError:
        return dict(error=(r.stdout + r.stderr)[-400:], exit=r.returncode)
    j["exit"] = r.returncode
    return j


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--instances", nargs="*", default=[]); ap.add_argument("--skip-net", action="store_true")
    a = ap.parse_args()
    out = dict(date=__import__("datetime").date.today().isoformat(), note="pipeline self-test with dummy agents; no model was called; not results")
    if not a.skip_net and a.instances:
        for mode in ("proxy", "none"):
            j = run(a.instances[0], f"nettest-{mode}")
            rec = json.loads((RUNS / j["run_id"] / "record.json").read_text()) if "run_id" in j else {}
            probe = {}
            t = (RUNS / j.get("run_id", "x") / "transcript.txt")
            if t.is_file():
                txt = t.read_text()
                try:
                    probe = json.loads(txt[txt.index("{"):])
                except ValueError:
                    probe = dict(raw=txt[-400:])
            p = RUNS / j.get("run_id", "x") / "proxy.log"
            out[f"isolation_network_{mode}"] = dict(probe=probe, proxy_log=p.read_text().splitlines() if p.is_file() else None, mounts=rec.get("mounts"),
                                                   environment_names=rec.get("environment_names"))
    runs = []
    for k, inst in enumerate(a.instances):
        for setup, n in (("dummy-reference", 3 if k < 2 else 1), ("dummy-garbage", 3 if k < 2 else 1)):
            for att in range(1, n + 1):
                j = run(inst, setup, att)
                runs.append(dict(instance=inst, setup=setup, attempt=att, **{x: j.get(x) for x in ("run_id", "status", "passed", "reward", "wall_s", "cost_usd", "exit", "error")}))
                print(runs[-1], flush=True)
    out["dummy_runs"] = runs
    out["dummy_reference_all_passed"] = all(r["passed"] for r in runs if r["setup"] == "dummy-reference")
    out["dummy_garbage_all_zero"] = all((not r["passed"]) and r["reward"] == 0 for r in runs if r["setup"] == "dummy-garbage")
    import adapters
    syn = "\n".join([json.dumps(dict(type="system", subtype="init")), json.dumps(dict(type="assistant", message=dict(content=[]))),
                     json.dumps(dict(type="result", subtype="success", is_error=False, num_turns=41, duration_ms=1234567, total_cost_usd=3.21,
                                     usage=dict(input_tokens=12000, output_tokens=34000, cache_creation_input_tokens=90000, cache_read_input_tokens=1500000)))])
    out["claude_code_usage_parser_on_synthetic_transcript"] = adapters.get("claude-code").parse_usage(syn)
    out["claude_code_command_line"] = adapters.get("claude-code").command(dict(model="claude-opus-5-5", effort="high", max_budget_usd=25), "<prompt>")
    # planted leak: a mutant file copied into a bundle must be detected
    import bundle as BU, grade as G, shutil, tempfile
    if a.instances:
        inst = G.find_instance(a.instances[0])
        d = pathlib.Path(tempfile.mkdtemp(prefix="sb_leak_")) / "b"
        BU.build_bundle(inst, d)
        hashes = BU.file_hashes(d)
        src = sorted((BENCH.parent / "rtl_harness/mutants").glob("*/*.sv"))[0]
        shutil.copyfile(src, d / "notes.sv")
        out["leak_check_detects_planted_mutant"] = BU.leak_check(inst, d, BU.file_hashes(d))
        (d / "notes.sv").unlink()
        (d / "hint.md").write_text("The oracle lives in spec/pwm_spec_model.py\n" + json.dumps(inst["hidden"].get("ref", {}), sort_keys=True))
        out["leak_check_detects_planted_hidden_reference"] = BU.leak_check(inst, d, BU.file_hashes(d))
        out["leak_check_clean_bundle"] = BU.leak_check(inst, d, hashes) if not (d / "hint.md").unlink() else None
        # the systematic scan on the first edition's bundle content: the repository glossary put back
        import leakscan
        (d / "docs").mkdir(exist_ok=True)
        shutil.copyfile(BENCH.parent / "docs/GLOSSARY.md", d / "docs/GLOSSARY.md")
        hits = [h for h in leakscan.scan(d, inst["ip"], inst["version"]) if not h["allowed"]]
        out["leakscan_first_edition_bundle"] = f"{len(hits)} hits, needles: " + ", ".join(sorted({h['needle'] for h in hits})[:6]) + (" (the breach of AUDIT_02 6.1 is detected)" if any("5p+3" in h["needle"] for h in hits) else " (NOT DETECTED)")
        (d / "docs/GLOSSARY.md").unlink()
        tot = 0
        for iid in a.instances:
            i2 = G.find_instance(iid)
            d2 = d.parent / ("s_" + iid)
            m = BU.build_bundle(i2, d2)
            tot += m["leak_scan"]["allow_listed_hits"]
        # every public instance: its bundle must build and pass the leak check (AUDIT_03 8.4: 2 of 55 did not)
        import glob as _g
        ids = sorted(pathlib.Path(f).stem for f in _g.glob(str(BENCH / "instances/public/*.json")))
        bad = []
        for iid in ids:
            d3 = d.parent / "all_one"
            try:
                BU.build_bundle(G.find_instance(iid), d3)
            except Exception as e:                      # noqa: BLE001
                bad.append(f"{iid}: {str(e)[:120]}")
            shutil.rmtree(d3, ignore_errors=True)
        out["all_public_bundles"] = f"{len(ids) - len(bad)} of {len(ids)} public bundles build and pass the leak check" + ("; refused: " + "; ".join(bad) if bad else "")
        out["leakscan_current_bundles"] = f"{len(a.instances)} bundles built; 0 hits outside the allow-list (a hit refuses the bundle); {tot} allow-listed hits; {len(leakscan.needles())} needles"
        shutil.rmtree(d.parent, ignore_errors=True)
    (HERE / "VERIFICATION.json").write_text(json.dumps(out, indent=1) + "\n")
    print("wrote", HERE / "VERIFICATION.json")


if __name__ == "__main__":
    main()

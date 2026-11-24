#!/usr/bin/env python3
"""ESCAPE corpus control: the stored baseline traces against the audited RTL runners.

  check_baseline.py NAME CAMPAIGN [CAMPAIGN ...]

For every configuration of each campaign the unmodified RTL is simulated again with
rtl_harness/run_rtl.py or rtl_harness/pattgen/run_rtl.py (Verilator, original SystemVerilog,
private --out file) and the sha256 of the canonical trace text is compared with the baseline
record of the corpus (pipeline: sv2v translation, Icarus Verilog). Also compares the source
hashes recorded in campaign.json with the files now on disk. Prints one JSON line per campaign.
"""
import gzip, hashlib, json, os, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv/bin/python")
data = pathlib.Path(os.environ.get("UVM_ESCAPE_DATA", ROOT.parent / "uvm-escape-data")).resolve() / sys.argv[1]
scratch = ROOT / f"build/scale_rederive_{sys.argv[1]}"; scratch.mkdir(parents=True, exist_ok=True)
for camp in sys.argv[2:]:
    d = data / camp
    meta = json.loads((d / "campaign.json").read_text())
    ip, ver = meta["ip"], meta["version"]
    base = {r["cfg_id"]: r["trace_sha256"] for r in map(json.loads, gzip.open(d / "runs.jsonl.gz", "rt")) if r["design"] == "base"}
    same = 0
    for c in json.loads((d / "configs.json").read_text()):
        out = scratch / f"chk_{camp}_{c['id']}.txt"
        s = c["sched"]
        if ip == "pwm":
            cmd = [PY, "rtl_harness/run_rtl.py", "--out", out, "--variant", ver, "--n-cycles", c["n_cycles"], "--cntr-en-at", s["cntr_en_at"],
                   "--en-wr-at", s["en_wr_at"]] + [f"{k}={v}" for k, v in c["cfg"].items()]
        else:
            cmd = [PY, "rtl_harness/pattgen/run_rtl.py", "--out", out, "--variant", ver, "--n-cycles", c["n_cycles"], "--en-at", s["en_at"],
                   "--clr-lag", s["clr_lag"], "--dis-lag", s["dis_lag"]] + [f"{k}={v}" for k, v in c["cfg"].items()]
        r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, cwd=ROOT)
        same += r.returncode == 0 and hashlib.sha256(out.read_bytes()).hexdigest() == base[c["id"]]
        out.unlink(missing_ok=True)
    rtl = ROOT / "build/ipgen/pwm/rtl" if (ip, ver) == ("pwm", "master") else ROOT / f"artifacts/opentitan_{ip}/{'master' if ver == 'master' else 'earlgrey_1.0.0'}/rtl"
    src = {n: (hashlib.sha256((rtl / n).read_bytes()).hexdigest() == h) for n, h in meta["source_sha256"].items() if (rtl / n).exists()}
    print(json.dumps(dict(campaign=camp, configurations=len(base), baseline_trace_sha256_equal=same,
                          recorded_source_hash_equals_disk=sum(src.values()), source_files_compared=len(src))))

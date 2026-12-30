"""Check and summarize the three demo runs; fail if evidence is missing."""
from pathlib import Path

from simpleadder_trace import decode_pins

expected = {
    "baseline": {"test_passes": 1, "spec_violation": 0, "spec_value_mismatch": 0},
    "escape": {"test_passes": 1, "spec_violation": 1, "spec_value_mismatch": 16},
    "severity_control": {"test_passes": 0, "spec_violation": 1, "spec_value_mismatch": 16},
}
for name, checks in expected.items():
    text = (Path("build/demo") / f"{name}.log").read_text()
    pins = decode_pins(text)
    if pins is None:
        raise SystemExit(f"{name}: no PIN samples")
    lines = text.splitlines()
    results = [line for line in lines if line.startswith("RESULT ")]
    if len(results) != 1:
        raise SystemExit(f"{name}: expected one RESULT line")
    fields = dict(item.split("=", 1) for item in results[0].split()[1:])
    checks = {**checks, "compares": 16, "spec_ops": 16, "spec_frames": 16}
    if any(fields.get(key) != str(value) for key, value in checks.items()):
        raise SystemExit(f"{name}: unexpected result: {results[0]}")
    if any(fields.get(key) != str(value) for key, value in pins.items()):
        raise SystemExit(f"{name}: PIN reconstruction disagrees with RESULT")
    if name != "severity_control" and any(fields.get(k) != "0" for k in ("uvm_error", "uvm_fatal")):
        raise SystemExit(f"{name}: unexpected UVM error")
    if name == "severity_control" and int(fields["uvm_error"]) < 1:
        raise SystemExit("severity_control: no UVM error")
    print(f"{name}: {results[0]}")
    print(f"  PIN reconstruction agrees on {pins['spec_ops']} operations.")
print("Logs: build/demo/")

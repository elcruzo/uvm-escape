#!/usr/bin/env python3
"""Summarize one UVM simulation log and its optional uvm-escape RESULT."""
import argparse
import re
from pathlib import Path


def analyze(text):
    summaries = re.findall(
        r"(?m)^UVM_ERROR\s*:\s*(\d+)\s*\nUVM_FATAL\s*:\s*(\d+)", text
    )
    results = re.findall(r"(?m)^RESULT (.+)$", text)
    info_failures = len(re.findall(r"(?m)^UVM_INFO\b[^\n]*\[compare\]\s*Test: Fail!", text))
    report = [f"INFO comparison failures: {info_failures}"]
    if len(summaries) != 1 or len(results) > 1:
        report.append("Verdict: inconclusive (missing or multiple run summaries)")
        return report
    error, fatal = map(int, summaries[0])
    report.append(f"UVM errors: {error}, fatals: {fatal}")
    if not results:
        report.append("Verdict: no oracle result; specification conformance is unknown")
        return report
    fields = dict(re.findall(r"(\w+)=(\d+)", results[0]))
    required = {"uvm_error", "uvm_fatal", "test_passes", "compares", "spec_ops",
                "spec_frames", "spec_violation", "spec_value_mismatch"}
    if not required.issubset(fields):
        report.append("Verdict: inconclusive (incomplete RESULT)")
        return report
    values = {k: int(fields[k]) for k in required}
    if (error != values["uvm_error"] or fatal != values["uvm_fatal"]
            or values["test_passes"] != int(error + fatal == 0)):
        report.append("Verdict: inconclusive (inconsistent UVM counts)")
    elif not values["compares"] or not values["spec_ops"] or not values["spec_frames"]:
        report.append("Verdict: inconclusive (no comparisons or oracle activity)")
    elif values["spec_violation"] == 1 and values["test_passes"] == 1:
        report.append("Verdict: candidate escape in this replay")
    elif values["spec_violation"] == 1:
        report.append("Verdict: oracle violation and UVM failure")
    elif values["spec_violation"] == 0:
        report.append("Verdict: no oracle violation reported")
    else:
        report.append("Verdict: inconclusive (unknown oracle verdict)")
    report.append(f"Comparisons: {values['compares']}, oracle value mismatches: {values['spec_value_mismatch']}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    try:
        print("\n".join(analyze(args.log.read_text(errors="replace"))))
    except OSError as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Summarize one UVM simulation log and its optional uvm-escape RESULT."""
import argparse
import re
from pathlib import Path

from simpleadder_trace import decode_oracle_events, decode_pins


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
    try:
        pins = decode_pins(text)
        events = decode_oracle_events(text)
    except ValueError as exc:
        report.append(f"Verdict: inconclusive (tutorial trace: {exc})")
        return report
    if pins is not None:
        report.append(
            f"PIN reconstruction: {pins['spec_ops']} operations, "
            f"{pins['spec_frames']} frames, {pins['spec_value_mismatch']} value mismatches"
        )
    if pins is not None and events is not None and pins != events:
        report.append("Verdict: inconclusive (PIN and operation records disagree)")
        return report
    evidence = pins if pins is not None else events
    if pins is None and events is not None:
        report.append(
            f"Operation records: {events['spec_ops']} operations, "
            f"{events['spec_frames']} frames, {events['spec_value_mismatch']} value mismatches"
        )
    if not results:
        if evidence is None:
            report.append("Verdict: no oracle result; specification conformance is unknown")
        else:
            comparisons = len(re.findall(r"(?m)^CMP n=\d+ ", text))
            if not comparisons:
                comparisons = len(re.findall(
                    r"(?m)^UVM_(?:INFO|ERROR|FATAL)\b[^\n]*\[compare\]\s*Test: (?:OK|Fail)!", text
                ))
            if not comparisons:
                report.append("Verdict: inconclusive (no observed checker comparisons)")
            elif evidence["spec_violation"] and error + fatal == 0:
                report.append("Verdict: candidate escape in this tutorial trace")
            elif evidence["spec_violation"]:
                report.append("Verdict: tutorial violation and UVM failure")
            else:
                report.append("Verdict: no tutorial violation reconstructed")
        return report
    fields = dict(re.findall(r"(\w+)=(\d+)", results[0]))
    required = {"uvm_error", "uvm_fatal", "test_passes", "compares", "spec_ops",
                "spec_frames", "spec_violation", "spec_value_mismatch"}
    if not required.issubset(fields):
        report.append("Verdict: inconclusive (incomplete RESULT)")
        return report
    values = {k: int(fields[k]) for k in required}
    if evidence is not None:
        for key, value in evidence.items():
            if key not in fields or int(fields[key]) != value:
                report.append(f"Verdict: inconclusive (trace reconstruction disagrees on {key})")
                return report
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

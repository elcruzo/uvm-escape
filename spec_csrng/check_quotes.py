#!/usr/bin/env python3
"""Mechanical check of the quotations in requirements.md, ambiguities.md and silent_defaults.md.

Every text between *" and "* must be a whitespace-normalised substring of a documentation file
(link markup [text](target) reduced to text). Prints the quotations found in one version only.
Usage: python3 spec_csrng/check_quotes.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "artifacts", "opentitan_csrng")
FILES = ("doc/theory_of_operation.md", "doc/programmers_guide.md", "doc/registers.md",
         "doc/interfaces.md", "README.md")


def main():
    src = {}
    for v in ("master", "earlgrey_1.0.0"):
        text = ""
        for f in FILES:
            t = open(os.path.join(ART, v, f)).read()
            text += " " + re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
        src[v] = " ".join(text.split())
    total = bad = 0
    for d in ("requirements.md", "ambiguities.md", "silent_defaults.md"):
        t = open(os.path.join(HERE, d)).read()
        for q in re.findall(r'\*"(.+?)"\*', t, flags=re.S):
            qn = " ".join(q.split())
            total += 1
            hit = [v for v in src if qn in src[v]]
            if not hit:
                bad += 1
                print(f"NOT FOUND {d}: {qn[:100]}")
            elif len(hit) == 1:
                print(f"{hit[0]:15s} only  {d}: {qn[:90]}")
    print(f"quotations {total}, not found {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

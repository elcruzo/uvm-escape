#!/usr/bin/env python3
"""Mechanical check of the quotations in requirements.md, ambiguities.md and silent_defaults.md.

Every *"..."* quotation is matched, as a white-space-normalised substring with link markup
removed, against the permitted documentation of each version and against INTERFACE.md. The
script prints, per quotation, where it was found: M (master), E (earlgrey_1.0.0), I
(INTERFACE.md). A quotation found nowhere is an error.

Usage: python3 spec_spi_host/check_quotes.py [-v]
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOCS = ["README.md", "doc/theory_of_operation.md", "doc/programmers_guide.md", "doc/registers.md",
        "doc/interfaces.md", "data/spi_host.hjson"]


def norm(s):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)     # [text](target) -> text
    s = s.replace("\\", "")
    return re.sub(r"\s+", " ", s).strip()


def corpus(ver):
    return norm(" ".join(open(os.path.join(ROOT, "artifacts/opentitan_spi_host", ver, d)).read()
                         for d in DOCS))


def main():
    verbose = "-v" in sys.argv
    cm, ce = corpus("master"), corpus("earlgrey_1.0.0")
    ci = norm(open(os.path.join(ROOT, "harness/spi_host/INTERFACE.md")).read())
    bad = total = 0
    stat = {}
    for f in ("requirements.md", "ambiguities.md", "silent_defaults.md"):
        text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f)).read()
        for q in re.findall(r'\*"(.+?)"\*(?!\w)', text, flags=re.S):
            qn = norm(q)
            where = "".join(t for t, c in (("M", cm), ("E", ce), ("I", ci)) if qn in c)
            total += 1
            stat[where] = stat.get(where, 0) + 1
            if not where:
                bad += 1
                print("NOT FOUND in %s: %s" % (f, qn))
            elif verbose or where not in ("ME",):
                print("%-3s %s: %s" % (where, f, qn[:100]))
    print("quotations: %d; by location: %s; not found: %d" % (total, stat, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

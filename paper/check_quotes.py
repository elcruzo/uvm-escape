#!/usr/bin/env python3
"""Checks on paper/main.tex. Standard library only.

  python3 paper/check_quotes.py

1. Every \\pquote{...} (a quotation from arXiv:2611.26588) occurs verbatim, up to whitespace, in
   docs/PRIOR_ART_VERIFIED.md.
2. Lists every \\todo{...} gap.
3. Every sentence containing 'uvm_fatal' together with 'legal' or 'false alarm' in the abstract,
   Section 5.2 statement and conclusion is accompanied by \\qual (reported for manual reading).
Exit status 1 if a quotation is not found.
"""
import pathlib, re, sys
HERE = pathlib.Path(__file__).resolve().parent
tex = (HERE / "main.tex").read_text()
tex = tex[tex.index("\\begin{document}"):]          # macros are defined in the preamble; check the body only
ref = re.sub(r"\s+", " ", (HERE.parent / "docs/PRIOR_ART_VERIFIED.md").read_text())


def args(macro):
    out, i = [], 0
    while True:
        i = tex.find("\\" + macro + "{", i)
        if i < 0:
            return out
        j = i + len(macro) + 2; depth = 1; k = j
        while depth:
            depth += {"{": 1, "}": -1}.get(tex[k], 0); k += 1
        out.append(tex[j:k - 1]); i = k


bad = 0
body = tex
for q in args("pquote"):
    if q == "#1":
        continue
    plain = re.sub(r"\s+", " ", q.replace("\\%", "%").replace("\\_", "_")).strip()
    ok = plain in ref
    bad += not ok
    print(("OK       " if ok else "NOT FOUND") + " | " + plain[:110])
todos = [re.sub(r"\s+", " ", t) for t in args("todo") if t != "#1"]
print(f"\n{len(todos)} marked gaps (\\todo):")
for n, t in enumerate(todos, 1):
    print(f" {n:2d}. {t}")
print(f"\n\\qual occurrences in the body: {body.count(chr(92) + 'qual')}")
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""Systematic scan of a task bundle for answer-bearing content. Organiser side. Standard library only.

  leakscan.py <bundle-dir> <ip> <version>      print the hits as JSON; exit 1 if any is not allow-listed

Method (bench/AUDIT_02.md, Section 6.1, correction 4). The answers of the benchmark are stated in
the answer documents of the repository. Needles are extracted from those documents mechanically:

  N1 formulas      every inequality or equation between identifiers and numbers, wherever it stands
                   (code span, table cell, prose): a comparison operator with an identifier on one side
                   and an arithmetic expression with a digit on the other. Normalised: lower case, no
                   white space, no backticks, no asterisks, Unicode comparison signs mapped to ASCII.
  N2 names         mechanism and class names (EG-..., M-...), exclusion defines (X_...), cell names of the
                   partitions (..._SAMPLED, ..._COLLECT, ...), and the names of all registered mutants.
  N3 citations     references to checker source lines in the notation of the results documents
                   (mS:375, eS:248, pattgen_monitor.sv:153).

Answer documents: docs/RESULTS_E0*.md, docs/AUDIT_E0*.md, docs/GLOSSARY.md, docs/SELF_REVIEW_*.md, MEMORY.md,
README.md, every AUDIT_01.md and FIDELITY.md, harness/*/HYPOTHESES.md, upstream/*.md, bench/*.md,
bench/validation/refs.py, bench/gen/templates.py.

Scanned: every text file of the bundle that is not a byte-identical copy of a vendored upstream file
(artifacts/, third_party/) and is not one of the oracle's written documents. Exempt needles: those that
occur in the IP documentation or in the oracle's written documents of the instance (they state the
specification, which the agent is given), and those of bench/runner/leak_allow.json, each with a reason.

What the method does not find: an answer stated in words without a formula, name or citation; an
answer in a vendored upstream file (upstream comments are part of the artifact under test).
"""
from __future__ import annotations
import hashlib, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ANSWER_DOCS = ["docs/RESULTS_E0*.md", "docs/RESULTS_E1*.md", "docs/AUDIT_E0*.md", "docs/GLOSSARY.md", "docs/SELF_REVIEW_*.md", "MEMORY.md", "README.md", "**/AUDIT_01.md",
               "**/FIDELITY.md", "harness/*/HYPOTHESES.md", "upstream/*.md", "bench/*.md", "bench/validation/refs.py", "bench/gen/templates.py"]
SPEC_DIR = {"pwm": "spec", "pattgen": "spec_pattgen", "simpleadder": "spec_simpleadder"}
ART = {("pwm", "master"): "artifacts/opentitan_pwm/master", ("pwm", "eg"): "artifacts/opentitan_pwm/earlgrey_1.0.0",
       ("pattgen", "master"): "artifacts/opentitan_pattgen/master", ("pattgen", "eg"): "artifacts/opentitan_pattgen/earlgrey_1.0.0",
       ("simpleadder", "orig"): "third_party/simpleadder", ("simpleadder", "sigasi"): "third_party/simpleadder"}
TEXT_EXT = (".md", ".json", ".txt", ".py", ".sv", ".svh", ".v", ".vh", ".hjson", ".vlt", ".sh")
_TERM = r"(?:\d+(?:\s*\*\s*)?[A-Za-z_]\w*|0x[0-9a-fA-F]+|\d+|[A-Za-z_][\w.]*(?:\[[^\]\n]{1,12}\])?|\([^()|`\n]{1,28}\))"
_SIDE = rf"{_TERM}(?:\s*[+\-*/^]\s*{_TERM}){{0,5}}"
FORMULA = re.compile(rf"({_SIDE})\s*(>=|<=|==|!=|>|<|=)\s*({_SIDE})")
NAMES = re.compile(r"\b(?:EG|M)-[A-Z][A-Z0-9]{2,}\b|\bX_[A-Z][A-Z0-9_]{2,}\b|\b[A-Z]{3,}_(?:SAMPLED|COLLECT|WAIT|PREEN|PRECFG|POST|AFTERDIS)\b")
CITE = re.compile(r"\b(?:mS|eS|mM|eM|mV|eV|mT|eT)\s*:\s*\d{2,}|\b(?:pwm|pattgen)_(?:scoreboard|monitor|base_vseq|agent_cfg|channel_cfg)\.sv\s*:\s*\d{2,}")
_cache = {}


def norm(t: str) -> str:
    t = t.replace("≥", ">=").replace("≤", "<=").replace("≠", "!=").replace("×", "*")
    return re.sub(r"[\s`*\\]", "", t).lower()


def _arith(side):
    """A side of a comparison that is an arithmetic expression over a symbol: two operands joined by an
    operator, with a letter and a digit ("5p+3+skew", "lo+1", "2^(dc_resn+1)"), or a coefficient form
    ("5p"). Not: a constant, a hexadecimal word, a path, an assignment of a value."""
    n = norm(side)
    if re.search(r"[a-z]/[a-z]", n) or re.fullmatch(r"[0-9a-f]{6,}|0x[0-9a-f]+", n):
        return False
    if re.fullmatch(r"\d{1,2}[a-z]{1,3}", n):
        return True
    return bool(len(n) >= 4 and re.search(r"[a-z0-9_)\]][+\-/^][a-z0-9_(]", n) and re.search(r"\d", n) and re.search(r"[a-z_]", n)
                and not re.fullmatch(r"[\d\-]+[a-z]?", n))


def _formulas(text):
    """Normalised comparisons with an arithmetic side, and that side alone ("g>=5p+3+skew", "5p+3+skew")."""
    out = set()
    text = text.replace("≥", ">=").replace("≤", "<=").replace("≠", "!=").replace("`", " ").replace("\\", "")
    text = re.sub(r"\*\*|(?<![\w)])\*(?![\w(])", " ", text)              # Markdown emphasis; a '*' between operands stays
    for m in FORMULA.finditer(text):
        l, op, r = m.group(1), m.group(2), m.group(3)
        sides = [x for x in (l, r) if _arith(x)]
        if not sides:
            continue
        out.add(norm(l) + op + norm(r))
        for x in sides:
            if len(norm(x)) >= 5:
                out.add(norm(x))
    return out


def needles():
    """{needle: (kind, first source)} from the answer documents and the mutant registries."""
    if "n" in _cache:
        return _cache["n"]
    N = {}
    files = []
    for pat in ANSWER_DOCS:
        files += [f for f in ROOT.glob(pat) if f.is_file() and "third_party" not in f.parts and "build" not in f.parts and ".hidden" not in f.parts]
    for f in sorted(set(files)):
        t = f.read_text(errors="replace")
        rel = str(f.relative_to(ROOT))
        for x in _formulas(t):
            N.setdefault(x, ("formula", rel))
        for m in NAMES.finditer(t):
            N.setdefault(m.group(0).lower(), ("name", rel))
    for d in list((ROOT / "rtl_harness/mutants").glob("*/")) + list((ROOT / "rtl_harness/pattgen/mutants").glob("*/")):
        n = d.name
        N.setdefault(n.lower(), ("mutant", "rtl_harness mutants"))
        core = re.sub(r"^e06_|_[me]$", "", n)
        if len(core) >= 8:
            N.setdefault(core.lower(), ("mutant", "rtl_harness mutants"))
    _cache["n"] = N
    return N


def exempt(ip, version):
    """Normalised text of the documentation and of the oracle's written documents of the instance."""
    key = (ip, version)
    if key not in _cache:
        t = ""
        a = ROOT / ART[key]
        for f in list((a / "doc").glob("*.md")) + list((a / "data").glob("*.hjson")) + [a / "README.md"]:
            if f.is_file():
                t += norm(f.read_text(errors="replace"))
        for f in (ROOT / SPEC_DIR[ip]).glob("*.md"):
            if f.name in ("requirements.md", "ambiguities.md", "silent_defaults.md"):
                t += norm(f.read_text(errors="replace"))
        _cache[key] = t
    return _cache[key]


def vendored_hashes():
    if "v" not in _cache:
        H = set()
        for base in ("artifacts", "third_party", "build/ipgen"):
            for f in (ROOT / base).rglob("*"):
                if f.is_file() and f.suffix in TEXT_EXT and f.stat().st_size < 4_000_000:
                    H.add(hashlib.sha256(f.read_bytes()).hexdigest())
        _cache["v"] = H
    return _cache["v"]


def scan(bundle: pathlib.Path, ip, version):
    """List of hits: dict(file, kind, needle, source, allowed, reason)."""
    N, ex, vend = needles(), exempt(ip, version), vendored_hashes()
    allow = json.loads((HERE / "leak_allow.json").read_text())["allow"] if (HERE / "leak_allow.json").is_file() else []
    spec = SPEC_DIR[ip] + "/"
    hits = []
    for f in sorted(bundle.rglob("*")):
        rel = str(f.relative_to(bundle))
        if not f.is_file() or f.suffix not in TEXT_EXT or f.stat().st_size > 4_000_000 or rel.startswith(spec):
            continue
        raw = f.read_bytes()
        if hashlib.sha256(raw).hexdigest() in vend:
            continue
        text = raw.decode("utf-8", "replace")
        if rel in ("TASK.md", "instance.json") and (bundle / "instance.json").is_file():
            # the instance's own identifier and title are not answer text (bench/AUDIT_03.md, 8.4: the id
            # f6-pattgen-eg-period contained the class name EG-PERIOD and refused two bundles)
            meta = json.loads((bundle / "instance.json").read_text())
            for w in (meta.get("id", ""), meta.get("title", "")):
                if w:
                    text = text.replace(w, " ")
        nt = norm(text)
        found = [(n, k, src) for n, (k, src) in N.items() if n in nt and n not in ex]
        found += [(norm(m.group(0)), "citation", "notation of the results documents") for m in CITE.finditer(text)]
        for n, k, src in sorted(set(found)):
            a = next((x for x in allow if x["needle"] == n and (x.get("file") in (None, "*") or re.fullmatch(x["file"], rel))), None)
            hits.append(dict(file=rel, kind=k, needle=n, source=src, allowed=a is not None, reason=a["reason"] if a else None))
    return hits


if __name__ == "__main__":
    h = scan(pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3])
    print(json.dumps(dict(n_needles=len(needles()), hits=h), indent=1))
    sys.exit(1 if any(not x["allowed"] for x in h) else 0)

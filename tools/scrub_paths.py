#!/usr/bin/env python3
"""Remove machine-specific paths from the tracked files of this repository.

  python3 tools/scrub_paths.py                 dry run: per-file counts, nothing written
  python3 tools/scrub_paths.py --apply         rewrite the files that are neither protected nor pending
  python3 tools/scrub_paths.py --list          dry run that also prints every occurrence (file:line)
  python3 tools/scrub_paths.py --apply --include-pending
                                               also rewrite the pending paths (before a release,
                                               when no other work is writing them)
  python3 tools/scrub_paths.py --check         exit 1 if any replaceable occurrence remains
  python3 tools/scrub_paths.py --untracked     also read untracked files that are not ignored

1. Replacements (applied in this order; the result of each no longer matches any rule, so a
   second run changes nothing):
   a. an absolute path into a checkout of this repository under a home directory
      (/Users/<name>/.../<repository directory>/x, /home/<name>/.../<repository directory>/x)
      becomes the repository-relative path x; the checkout directory itself becomes ".";
   b. any other path under a home directory becomes <HOME>/...;
   c. a per-user or per-session temporary directory (/var/folders/xx/<id>/T,
      /private/var/folders/..., /tmp/claude-..., /private/tmp/claude-...) becomes <TMP>.
   A plain /tmp/<name> path carries no user or session name and is left as it is.
2. Reported, never replaced: e-mail addresses, the strings given with --word (default: none; the
   host name of the machine is added automatically), and strings shaped like access tokens or
   private keys. These need a decision by a person.
3. Classes of files:
   protected  vendored upstream files and records of text already published (PROTECTED below):
              counted and listed, never modified;
   pending    paths that other work is writing (PENDING below; state of 2026-11-24): counted and
              listed, modified only with --include-pending;
   other      modified with --apply.
4. A JSON file is parsed before and after. The file is written only if the parsed content after
   the change equals the parsed content before it with the same replacements applied to every
   string (keys included); every number, boolean and null is therefore unchanged.
5. Only tracked files are read (git ls-files) unless --untracked is given. Binary files are skipped. File names are checked
   against the same patterns and reported.

This file contains no machine-specific path: the patterns are generic.
"""
from __future__ import annotations
import argparse, json, pathlib, re, socket, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SELF = "tools/scrub_paths.py"

# Directory names under which a checkout of this repository has existed or may exist.
REPO_DIRS = sorted({ROOT.name, "tapeout-invention", "uvm-escape"}, key=len, reverse=True)

PROTECTED = (
    "artifacts/",
    "upstream/ISSUE_FILED.md",
    "upstream/COMMENT_01_FILED.md",
)

# Paths written by other work on 2026-11-24. Revise this list before each run.
PENDING = (
    "results/e07/", "results/e09/", "results/extraction/",
    "harness/formal_spi_host/", "harness/formal_matrix/", "tools/extract/", "tools/scale/",
    "docs/RESULTS_E07.md", "docs/RESULTS_E09.md", "docs/EXTRACTION_STUDY.md",
    "docs/AUDIT_E08.md", "docs/patent/", "docs/PRODUCT_OPTIONS.md",
    "docs/SELF_REVIEW_02.md", "docs/FACT_CHECK_LEDGER.md", "docs/SCALE_",
    "bench/", "paper/",
)

_SEG = r"[^/\s\"'`<>()\[\]{},;:\\]+"          # one path segment
_HOME = rf"(?<![\w.~-])(?:/Users|/home)/{_SEG}"      # not inside a URL or a longer path
_REPO = "(?:" + "|".join(re.escape(d) for d in REPO_DIRS) + ")"
RULES = [
    ("repo-path", re.compile(rf"{_HOME}/(?:{_SEG}/)*?{_REPO}/"), ""),
    ("repo-root", re.compile(rf"{_HOME}/(?:{_SEG}/)*?{_REPO}(?![\w.-])"), "."),
    ("home", re.compile(_HOME), "<HOME>"),
    ("tmp", re.compile(r"(?:/private)?/var/folders/\w+/\w+(?:/[A-Z](?![\w.-]))?"), "<TMP>"),
    ("tmp", re.compile(rf"(?:/private)?/tmp/claude{_SEG}"), "<TMP>"),
]
REPORT_ONLY = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")),
    ("token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}"
                         r"|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,}"
                         r"|hf_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY")),
]
# Addresses that are not personal: placeholders of the SSH syntax and the like.
EMAIL_IGNORE = re.compile(r"^(git@|noreply@|.*@example\.(com|org)$)")
# A line that matches none of these literals cannot match any rule; it is skipped.
QUICK = re.compile(r"/Users/|/home/|/var/folders/|/tmp/claude|\w@\w|PRIVATE KEY|gh[pousr]_|github_pat_|sk-|AKIA|xox[baprs]-|AIza|hf_")


def scrub(text: str) -> tuple[str, int]:
    n = 0
    for _, rx, rep in RULES:
        text, k = rx.subn(rep, text)
        n += k
    return text, n


def scrub_json(o):
    if isinstance(o, str):
        return scrub(o)[0]
    if isinstance(o, list):
        return [scrub_json(x) for x in o]
    if isinstance(o, dict):
        return {scrub(k)[0]: scrub_json(v) for k, v in o.items()}
    return o


def klass(path: str) -> str:
    if any(path == p or path.startswith(p) for p in PROTECTED):
        return "protected"
    if any(path == p or path.startswith(p) for p in PENDING):
        return "pending"
    return "other"


def occurrences(text: str, words) -> list[tuple[int, str, str]]:
    out = []
    low = [w.lower() for w in words]
    if not QUICK.search(text) and not any(w in text.lower() for w in low):
        return out
    for i, line in enumerate(text.splitlines(), 1):
        if not QUICK.search(line) and not any(w in line.lower() for w in low):
            continue
        rest = line
        for kind, rx, rep in RULES:
            for m in rx.finditer(rest):
                out.append((i, kind, m.group(0)))
            rest = rx.sub(rep, rest)
        for kind, rx in REPORT_ONLY:
            for m in rx.finditer(line):
                if kind == "email" and EMAIL_IGNORE.match(m.group(0)):
                    continue
                out.append((i, kind + " (report only)", m.group(0)))
        for w in words:
            if w.lower() in line.lower():
                out.append((i, "word (report only)", w))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="write the changes (default: dry run)")
    ap.add_argument("--dry-run", action="store_true", help="the default; overrides --apply")
    ap.add_argument("--include-pending", action="store_true", help="also rewrite the PENDING paths")
    ap.add_argument("--list", action="store_true", help="print every occurrence as file:line")
    ap.add_argument("--check", action="store_true", help="exit 1 if a replaceable occurrence remains")
    ap.add_argument("--untracked", action="store_true", help="also read untracked files that are not ignored")
    ap.add_argument("--word", action="append", default=[], help="string to report (repeatable)")
    ap.add_argument("--no-hostname", action="store_true", help="do not report the host name of this machine")
    a = ap.parse_args()
    write = a.apply and not a.dry_run
    words = list(a.word)
    if not a.no_hostname:
        h = socket.gethostname().split(".")[0]
        if len(h) >= 4:
            words.append(h)

    cmd = ["git", "ls-files", "-z"] + (["-c", "-o", "--exclude-standard"] if a.untracked else [])
    files = subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True).stdout
    files = [f for f in files.decode().split("\0") if f]
    tot = {k: [0, 0] for k in ("other", "pending", "protected")}       # files, occurrences
    rep_only, changed, errors, names = 0, 0, [], []
    for f in files:
        if f == SELF:
            continue                                   # the patterns of this file match themselves
        probe = f + "\n"
        if scrub(probe)[1] or any(w.lower() in f.lower() for w in words):
            names.append(f)
        p = ROOT / f
        try:
            raw = p.read_bytes()
        except OSError:
            continue
        if b"\0" in raw[:8192]:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        occ = occurrences(text, words)
        if not occ:
            continue
        k = klass(f)
        n_rep = sum(1 for _, kind, _ in occ if "report only" not in kind)
        n_rpt = len(occ) - n_rep
        rep_only += n_rpt
        if n_rep:
            tot[k][0] += 1
            tot[k][1] += n_rep
        do = write and n_rep and (k == "other" or (k == "pending" and a.include_pending))
        state = "replaced" if do else {"other": "replaceable", "pending": "PENDING", "protected": "PROTECTED"}[k]
        if do:
            new, _ = scrub(text)
            if f.endswith(".json"):
                try:
                    before = json.loads(text)
                except ValueError:
                    before = None                      # not valid JSON before: treated as text
                if before is not None:
                    try:
                        after = json.loads(new)
                    except ValueError:
                        errors.append(f"{f}: no longer parses as JSON; not written"); continue
                    if after != scrub_json(before):
                        errors.append(f"{f}: parsed content differs beyond the replaced strings; not written"); continue
            p.write_bytes(new.encode("utf-8"))
            changed += 1
        print(f"{n_rep:5d} {state:11s} {n_rpt:3d} report-only  {f}")
        if a.list:
            for i, kind, s in occ:
                print(f"        {f}:{i}: [{kind}] {s}")
    print()
    for k, label in (("other", "replaceable or replaced"), ("pending", "pending (other work)"),
                     ("protected", "protected (vendored or published)")):
        print(f"{label:36s} files {tot[k][0]:4d}  occurrences {tot[k][1]:5d}")
    print(f"{'report-only matches':36s} {rep_only}")
    print(f"{'files written':36s} {changed}" + ("" if write else "  (dry run)"))
    print(f"{'file names matching a pattern':36s} {len(names)}" + "".join("\n    " + n for n in names))
    for e in errors:
        print("ERROR " + e)
    if errors:
        return 2
    remaining = tot["other"][1] if not write else 0
    if a.include_pending and not write:
        remaining += tot["pending"][1]
    return 1 if a.check and remaining else 0


if __name__ == "__main__":
    sys.exit(main())

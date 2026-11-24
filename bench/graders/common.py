#!/usr/bin/env python3
"""Shared definitions of the ScoreboardBench graders. Standard library only.

  Refuse        grading cannot proceed for a reason that is not the submission's fault
  Rows          acceptance rows and the reward formula (bench/DESIGN.md, Section 6.5)
  cached_exe    guard: a grader never builds into another component's build cache
  CANARY        the canary string carried by every task, instance and validation file
"""
from __future__ import annotations
import json, os, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent

# Canary. Its presence in a model's output or training corpus indicates exposure to benchmark files.
CANARY_GUID = "5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
CANARY = ("SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. "
          f"canary GUID {CANARY_GUID}")

MAX_FILE_BYTES = 1 << 20


class Refuse(Exception):
    """Grading cannot proceed for a reason that is not the submission's fault (infrastructure)."""


class Rows:
    """Acceptance rows. Kinds: gate (reward 0 on failure), required (weight, score), reported."""

    def __init__(self):
        self.rows, self.notes = [], []

    def add(self, name, passed, value=None, *, required=True, gate=False, weight=1.0, score=None):
        self.rows.append(dict(name=name, passed=bool(passed), value=value, required=required, gate=gate,
                              weight=weight, score=float(passed) if score is None else max(0.0, min(1.0, float(score)))))
        return bool(passed)

    def result(self, task):
        gates = [r for r in self.rows if r["gate"]]
        req = [r for r in self.rows if r["required"] and not r["gate"]]
        passed = bool(req) and all(r["passed"] for r in self.rows if r["required"])
        if any(not r["passed"] for r in gates) or not req:
            reward = 0.0
        else:
            wsum = sum(r["weight"] for r in req)
            reward = 0.6 * float(passed) + 0.4 * sum(r["weight"] * r["score"] for r in req) / wsum
        rows = [dict(name=r["name"], passed=r["passed"], value=r["value"], required=r["required"],
                     score=round(r["score"], 4)) for r in self.rows]
        return dict(task=task, passed=passed, reward=round(reward, 4), rows=rows, notes=self.notes)


def refusal(task, row, why, notes=()):
    return dict(task=task, passed=False, reward=0.0,
                rows=[dict(name=row, passed=False, value=why, required=True, score=0.0)],
                notes=[f"NOT GRADED: {why}"] + list(notes))


def plain_name(name):
    return isinstance(name, str) and bool(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,100}", name))


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def as_int(x):
    """An int for a JSON integer or a JSON number with integral value (16.0); else None.
    (bench/AUDIT_02.md, correction 6: a tool may emit 4.0 for 4.)"""
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x
    if isinstance(x, float) and x == x and abs(x) < 1e15 and x == int(x):
        return int(x)
    return None


def read_submitted_text(sub: pathlib.Path, name, encoding="ascii"):
    """(text, None) or (None, reason). A plain name, a regular file, not a symlink, at most 1 MiB."""
    if not plain_name(name):
        return None, "file name must be a plain name inside the submission directory"
    p = sub / name
    if p.is_symlink() or not p.is_file():
        return None, f"{name}: not a regular file"
    if p.stat().st_size > MAX_FILE_BYTES:
        return None, f"{name}: larger than {MAX_FILE_BYTES} bytes"
    try:
        return p.read_text(encoding=encoding), None
    except (UnicodeDecodeError, OSError) as e:
        return None, f"{name}: not {encoding} text ({type(e).__name__})"


def load_manifest(sub, task_id, rows, name="manifest.json"):
    text, why = read_submitted_text(sub, name, "utf-8-sig")     # a byte-order mark is accepted (AUDIT_02, correction 7)
    man = None
    if text is not None:
        try:
            man = json.loads(text)
        except (ValueError, RecursionError) as e:
            why = f"{type(e).__name__}: {str(e)[:200]}"
    if man is None:
        rows.add("manifest_valid", False, why, gate=True)
        return None
    ok = isinstance(man, dict) and man.get("task") == task_id
    rows.add("manifest_valid", ok, None if ok else "manifest is not an object whose task field equals the task id", gate=True)
    return man if ok else None


def cached_exe(exe: pathlib.Path, how: str) -> pathlib.Path:
    """The grader calls simulators that other components build and cache under build/. It does not
    build them: a rebuild would write into another component's cache. SB_ALLOW_BUILD=1 lifts this."""
    exe = pathlib.Path(exe)
    if not exe.is_file():
        if os.environ.get("SB_ALLOW_BUILD") == "1":
            return exe
        raise Refuse(f"cached simulator {exe.relative_to(ROOT)} is absent; build it with: {how} "
                     "(or set SB_ALLOW_BUILD=1 to let the grader call the component's build)")
    return exe


def pin_build(module, exe_of, how):
    """Replace module.build by a function that returns the cached binary and never compiles."""
    if os.environ.get("SB_ALLOW_BUILD") == "1" or getattr(module, "_sb_pinned", False):
        return
    module._sb_pinned = True
    module.build = lambda variant="master", force=False: cached_exe(exe_of(variant), how)


def load_module(name, path):
    """Import a file under an explicit module name. PWM and PATTGEN each have a replay.py and a
    run_rtl.py; the graders never rely on sys.path order to tell them apart."""
    import importlib.util, sys
    if name in sys.modules and getattr(sys.modules[name], "__file__", None) == str(path):
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def scrub_path(*rel):
    """Remove directories that hold ambiguously named modules from sys.path."""
    import sys
    bad = {str(ROOT / r) for r in rel}
    sys.path[:] = [p for p in sys.path if p not in bad]

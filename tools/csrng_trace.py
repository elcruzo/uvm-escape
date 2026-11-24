"""Canonical CSRNG trace format (harness/csrng/INTERFACE.md section 6).

Header: key=value lines (version, enable, fips_force_en, fips_force, reseed_interval,
lc_hw_debug_en, inst), then a line '---'. Body: one line per clock cycle,

    <req_valid> <req_ready> <req_bus> <rsp_ack> <rsp_sts> <gb_valid> <gb_ready> <gb_fips>
    <gb_tag> <es_req> <es_ack> <es_fips> [<c1> <c2>] [| <gb_bus> <es_bits>]

req_bus is 8 hex digits; every other formal column is one decimal digit. The optional columns
c1, c2 (checker side) and the optional data columns after '|' are stored and written back
unchanged, as strings; this module assigns them no meaning. Lines starting with '#' are
comments; comments that follow the '---' line are kept and written back after the body.

The writer applies the qualifier conventions of INTERFACE.md section 6 (canonical_row). Unknown
header keys are an error; a missing key takes its CFG_DEFAULT value.

This module is a reader and writer only. It contains no model of CSRNG and no data labeller.
It was written by the author of the documentation-only oracle (spec_csrng/INDEPENDENCE_LOG.md).
"""
from __future__ import annotations

import dataclasses
import pathlib

CFG_KEYS = ["version", "enable", "fips_force_en", "fips_force", "reseed_interval",
            "lc_hw_debug_en", "inst"]
CFG_DEFAULT = dict(version="master", enable=1, fips_force_en=0, fips_force=0,
                   reseed_interval=0xFFFFFFFF, lc_hw_debug_en=0, inst=0)
COLS = ("req_valid", "req_ready", "req_bus", "rsp_ack", "rsp_sts", "gb_valid", "gb_ready",
        "gb_fips", "gb_tag", "es_req", "es_ack", "es_fips")
NCOL = len(COLS)
_MAX = dict(req_valid=1, req_ready=1, req_bus=0xFFFFFFFF, rsp_ack=1, rsp_sts=7, gb_valid=1,
            gb_ready=1, gb_fips=1, gb_tag=7, es_req=1, es_ack=1, es_fips=1)
VERSIONS = ("master", "eg")


@dataclasses.dataclass
class Trace:
    cfg: dict
    cycles: list                      # list of 12-tuples of int, order COLS
    extra: list | None = None         # per cycle: tuple of strings (c1, c2) or ()
    data: list | None = None          # per cycle: tuple of strings (gb_bus, es_bits) or None
    comments: list = dataclasses.field(default_factory=list)   # comment lines after '---'

    def col(self, name):
        i = COLS.index(name)
        return [c[i] for c in self.cycles]

    def __len__(self):
        return len(self.cycles)

    def copy(self):
        return Trace(dict(self.cfg), [tuple(c) for c in self.cycles],
                     None if self.extra is None else [tuple(e) for e in self.extra],
                     None if self.data is None else list(self.data), list(self.comments))


def make(cfg: dict, cycles, extra=None, data=None) -> Trace:
    full = dict(CFG_DEFAULT)
    for k, v in cfg.items():
        if k not in CFG_DEFAULT:
            raise ValueError(f"unknown configuration key: {k!r}")
        full[k] = v
    rows = []
    for c in cycles:
        row = tuple(int(x) for x in c)
        _check_row(row)
        rows.append(row)
    return Trace(full, rows, extra, data)


def _check_row(row):
    if len(row) != NCOL:
        raise ValueError(f"a cycle has {NCOL} formal columns, got {len(row)}")
    for name, v in zip(COLS, row):
        if not 0 <= v <= _MAX[name]:
            raise ValueError(f"column {name} out of range: {v}")


def _cfg_value(key, text):
    text = text.strip()
    if key == "version":
        if text not in VERSIONS:
            raise ValueError(f"version must be one of {VERSIONS}: {text!r}")
        return text
    v = int(text, 0)
    lim = 0xFFFFFFFF if key == "reseed_interval" else (1 if key != "inst" else 15)
    if not 0 <= v <= lim:
        raise ValueError(f"configuration value out of range: {key}={text}")
    return v


def parse(text: str) -> Trace:
    cfg, cycles, extra, data, comments = dict(CFG_DEFAULT), [], [], [], []
    body = any_extra = any_data = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if body:
                comments.append(line)
            continue
        if line == "---":
            body = True
            continue
        if not body:
            k, sep, v = line.partition("=")
            k = k.strip()
            if not sep or k not in CFG_DEFAULT:
                raise ValueError(f"unknown configuration line: {line!r}")
            cfg[k] = _cfg_value(k, v)
            continue
        left, sep, right = line.partition("|")
        f = left.split()
        if len(f) not in (NCOL, NCOL + 2):
            raise ValueError(f"trace line must have {NCOL} or {NCOL + 2} columns before '|': "
                             f"{line!r}")
        row = tuple(int(x, 16) if i == 2 else int(x) for i, x in enumerate(f[:NCOL]))
        _check_row(row)
        cycles.append(row)
        extra.append(tuple(f[NCOL:]))
        any_extra |= len(f) > NCOL
        if sep:
            d = tuple(right.split())
            if len(d) != 2:
                raise ValueError(f"two data columns are required after '|': {line!r}")
            data.append(d)
            any_data = True
        else:
            data.append(None)
    return Trace(cfg, cycles, extra if any_extra else None, data if any_data else None, comments)


def read(path) -> Trace:
    return parse(pathlib.Path(path).read_text())


def canonical_row(row) -> tuple:
    """INTERFACE.md section 6, 'Convention when its qualifier is 0': req_bus is 00000000 when
    req_valid = 0, gb_tag is 0 when gb_valid = 0, es_fips is 0 when es_ack = 0."""
    r = list(row)
    if not r[0]:
        r[2] = 0
    if not r[5]:
        r[8] = 0
    if not r[10]:
        r[11] = 0
    return tuple(r)


def format_row(row) -> str:
    return " ".join(f"{v:08x}" if i == 2 else str(v) for i, v in enumerate(canonical_row(row)))


def dumps(tr: Trace) -> str:
    out = []
    for k in CFG_KEYS:
        v = tr.cfg.get(k, CFG_DEFAULT[k])
        out.append(f"{k}={v:#x}" if k == "reseed_interval" else f"{k}={v}")
    out.append("---")
    for i, c in enumerate(tr.cycles):
        s = format_row(c)
        if tr.extra is not None and tr.extra[i]:
            s += " " + " ".join(str(x) for x in tr.extra[i])
        if tr.data is not None and tr.data[i] is not None:
            s += " | " + " ".join(tr.data[i])
        out.append(s)
    out += tr.comments
    return "\n".join(out) + "\n"


def write(path, tr: Trace):
    pathlib.Path(path).write_text(dumps(tr))


def show(tr: Trace, start=0, end=None) -> str:
    """Compact text rendering, one row per formal column (req_bus as the header nibble acmd)."""
    cyc = tr.cycles[start:end]
    rows = []
    for i, name in enumerate(COLS):
        if name == "req_bus":
            rows.append(f"{'acmd':<10}" + "".join(f"{c[i] & 0xF:x}" if c[0] else "." for c in cyc))
        else:
            rows.append(f"{name:<10}" + "".join(str(c[i]) for c in cyc))
    return "\n".join(rows)

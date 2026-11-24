#!/usr/bin/env python3
"""Layer B supplement of the scoreboard sandbox: DPI imports and exports.

sandbox.py counts a fixed list of syntax-tree node types. A DPI import is a function node with an
attribute and is in none of them (bench/AUDIT_02.md, 5.2, finding 1; confirmed by execution on
2026-11-24: with layer A off, a scoreboard that imports and calls the C function `system` showed no
node-count difference). This module parses the design a second time in the same locked-down container
and counts the DPI attributes of the tree; the count must equal that of the original scoreboard.

It is a separate file so that sandbox.py stays byte-identical: its digest keys the cached UVM builds
of family F4 (one build takes 8 to 25 minutes on the reference workstation).
"""
from __future__ import annotations
import pathlib, shutil, uuid

import sandbox as SB

PATTERN = r'"dpi(Import|Export|Context|OpenChild|Traditional|Pure)[A-Za-z]*"[ ]*:[ ]*true'


def dpi_count(work: pathlib.Path, scoreboard: pathlib.Path):
    """Number of DPI attributes in the parsed design, or None when the parse did not complete."""
    work = pathlib.Path(work).resolve()
    stage, scratch = work / "src", work / "scratch"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    vargs = SB.stage_sources(stage, scoreboard)
    q = lambda xs: " ".join("'" + x.replace("'", "'\\''") + "'" for x in xs)
    script = ("set -u; mkdir -p /scratch/ast; "
              f"verilator --json-only --json-only-output /scratch/ast/tree.json --json-only-meta-output /scratch/ast/meta.json -Mdir /scratch/ast {q(SB.VL_COMMON + vargs)} > /tmp/ast.log 2>&1; "
              f"rc=$?; if [ $rc -eq 0 ] && [ -f /scratch/ast/tree.json ]; then grep -o -E '{PATTERN}' /scratch/ast/tree.json | wc -l > /scratch/dpi_count.txt; echo DPI_RC=0; else echo DPI_RC=1; fi; rm -rf /scratch/ast")
    rc, out = SB._docker(["-v", f"{stage}:/src:ro", "-v", f"{scratch}:/scratch", "--tmpfs", f"/tmp:rw,exec,size={SB.BUILD_TMPFS},mode=1777"],
                         script, "eb-dpi-" + uuid.uuid4().hex[:12], SB.BUILD_TIMEOUT_S, SB.BUILD_MEM, SB.BUILD_CPUS, SB.BUILD_PIDS)
    n = None
    if rc is not None and b"DPI_RC=0" in out:
        try:
            n = int((scratch / "dpi_count.txt").read_text().strip() or 0)
        except (OSError, ValueError):
            n = None
    shutil.rmtree(scratch, ignore_errors=True); shutil.rmtree(stage, ignore_errors=True)
    return n

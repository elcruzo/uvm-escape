#!/usr/bin/env python3
"""Provenance record of every OpenTitan file outside artifacts/ that the SPI Host replay engine or
the SPI Host RTL harness compiles (AUDIT_01.md Section 2 and correction R7).

  provenance.py            verify against the git objects and write PROVENANCE.txt
  provenance.py --check    verify the files on disk against PROVENANCE.txt WITHOUT git

For each file: the commit it is claimed to come from, its path in that commit, the git blob id
and the SHA-256 of the content. The blob id is sha1("blob <size>\\0" + content); anyone can
recompute it from the file and compare it with the tree of the commit on any copy of
lowRISC/opentitan (for example `git rev-parse <commit>:<path>` or the GitHub tree API). Writing
the record runs `git rev-parse <commit>:<path>` in third_party/opentitan (objects only; the
working tree is not touched) and aborts on any difference.
"""
import hashlib, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OT = ROOT / "third_party/opentitan"
COMMIT = {"master": "d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd", "eg": "5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f"}
TREES = [("eg", ROOT / "third_party/opentitan_eg_spi_host"), ("master", ROOT / "third_party/opentitan_master_spi_host"),
         ("master", OT)]
DEPS = {"replay master": ROOT / "build/spi_host_replay_master/Vreplay_tb__ver.d",
        "replay eg": ROOT / "build/spi_host_replay_eg/Vreplay_tb__ver.d",
        "rtl master": ROOT / "build/spi_host_rtl_master/Vtrace_tb__ver.d",
        "rtl eg": ROOT / "build/spi_host_rtl_eg/Vtrace_tb__ver.d"}
OUT = HERE / "PROVENANCE.txt"


def ids(path):
    b = pathlib.Path(path).read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest(), hashlib.sha256(b).hexdigest()


def compiled():
    used = {}
    for user, dep in DEPS.items():
        if not dep.exists():
            sys.exit(f"missing {dep}: build first (replay.py / run_rtl.py)")
        for f in dep.read_text().split():
            for ver, tree in TREES:
                if f.startswith(str(tree) + "/"):
                    used.setdefault((ver, tree, f[len(str(tree)) + 1:]), []).append(user)
                    break
    return used


def write():
    rows, bad = [], 0
    for (ver, tree, rel), users in sorted(compiled().items(), key=lambda x: (x[0][0], str(x[0][1]), x[0][2])):
        blob, sha = ids(tree / rel)
        r = subprocess.run(["git", "-C", str(OT), "-c", "http.curloptResolve=github.com:443:140.82.114.3", "rev-parse",
                            f"{COMMIT[ver]}:{rel}"], capture_output=True, text=True)
        ok = r.stdout.strip() == blob
        bad += not ok
        rows.append(f"{'OK ' if ok else 'BAD'} {COMMIT[ver][:8]} {blob} {sha} {tree.relative_to(ROOT)}/{rel}  [{', '.join(sorted(set(users)))}]")
    hdr = ["# OpenTitan files outside artifacts/ compiled by harness/replay_spi_host and rtl_harness/spi_host.",
           "# Written by harness/replay_spi_host/provenance.py; each blob id was compared with",
           "# `git rev-parse <commit>:<path>` (lowRISC/opentitan). Verify without git: provenance.py --check.",
           f"# commits: master {COMMIT['master']}, eg (earlgrey_1.0.0 branch) {COMMIT['eg']}",
           "# columns: status commit git-blob-id sha256 path [users]", f"# files: {len(rows)}, differing from the commit: {bad}"]
    OUT.write_text("\n".join(hdr + rows) + "\n")
    print("\n".join(hdr[-2:]))
    sys.exit(1 if bad else 0)


def check():
    n = bad = 0
    for l in OUT.read_text().splitlines():
        if l.startswith("#") or not l.strip():
            continue
        st, commit, blob, sha, path = l.split()[:5]
        n += 1
        if st != "OK" or ids(ROOT / path) != (blob, sha):
            bad += 1; print("DIFFERS", path)
    print(f"{n} files checked against PROVENANCE.txt, {bad} differ")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    check() if "--check" in sys.argv else write()

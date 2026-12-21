#!/usr/bin/env python3
"""Build an instance's agent bundle on the organiser's machine, for trials that run elsewhere (trial.py --bundle).

  bundle_for.py INSTANCE OUT_DIR
Prints the bundle's sha256 over its files (sorted relative paths and contents), which trial.py records with the run."""
import pathlib
import shutil
import sys

import trial


if __name__ == "__main__":
    iid, out = sys.argv[1], pathlib.Path(sys.argv[2])
    inst = trial.G.find_instance(iid)
    if inst is None or inst.get("split") != "public":
        sys.exit(f"{iid}: not a public instance; only public bundles leave the organiser's machine")
    shutil.rmtree(out, ignore_errors=True)
    trial.BU.build_bundle(inst, out)
    print(trial.bundle_sha(out))

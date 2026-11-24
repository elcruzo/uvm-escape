#!/usr/bin/env python3
"""Deterministic instance generator of ScoreboardBench. Organiser side.

  generate.py --init-secret                    create bench/.secret_seed (never committed); print its commitment
  generate.py --split public  [--only SUBSTR]  write bench/instances/public/<id>.json and <id>.md
  generate.py --split hidden  [--draws N]      write <SB_HIDDEN_DIR or bench/.hidden>/instances/<id>.json and .md
  generate.py --split provisional              write bench/instances/provisional/<id>.json and .md (not graded)
  generate.py --list                           list the templates

Determinism. Instance (template t, draw d) of a split is produced by random.Random(sha256(seed | t | d)).
The public split uses the published constant PUBLIC_SEED and draw 0, which fixes the documented
parameters of each template. The hidden split uses the bytes of bench/.secret_seed and draws 1..N;
the sub-region, thresholds, hidden configurations, acceptance sets, ground truth and samples of a
hidden instance, and its identifier, cannot be derived from the public repository. The file
bench/.secret_seed is listed in bench/.gitignore. Its sha256 commitment is written into every
hidden instance and is published with a release; the seed is disclosed when the split is retired.

Every instance file and every brief carries the canary string of bench/graders/common.py.
"""
from __future__ import annotations
import argparse, hashlib, json, os, pathlib, random, secrets, sys, time

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path[:0] = [str(HERE), str(BENCH / "graders")]
from common import CANARY, CANARY_GUID     # noqa: E402
import templates as TP                      # noqa: E402
import briefs as BR                         # noqa: E402

PUBLIC_SEED = b"scoreboardbench-public-v0.1"
SECRET = BENCH / ".secret_seed"
GENERATOR_VERSION = "0.1.0-rc3"


def hidden_dir():
    return pathlib.Path(os.environ.get("SB_HIDDEN_DIR") or (BENCH / ".hidden"))


def secret_seed():
    if not SECRET.is_file():
        sys.exit("bench/.secret_seed is absent. Create it with: python3 bench/gen/generate.py --init-secret")
    b = SECRET.read_bytes().strip()
    if len(b) < 32:
        sys.exit("bench/.secret_seed is shorter than 32 bytes; recreate it")
    return b


def init_secret(force=False):
    if SECRET.exists() and not force:
        sys.exit("bench/.secret_seed exists; it is not overwritten (a new seed invalidates every hidden instance). Use --force-new-secret to replace it.")
    gi = (BENCH / ".gitignore").read_text()
    if ".secret_seed" not in gi or ".hidden/" not in gi:
        sys.exit("bench/.gitignore does not list .secret_seed and .hidden/; refusing to create the seed")
    SECRET.write_text(secrets.token_hex(32) + "\n")
    os.chmod(SECRET, 0o600)
    print("created bench/.secret_seed (mode 600; not versioned)")
    print("commitment (publish with the release):", hashlib.sha256(secret_seed()).hexdigest())


def rng_for(seed: bytes, key: str, draw: int):
    return random.Random(int.from_bytes(hashlib.sha256(seed + b"|" + key.encode() + b"|" + str(draw).encode()).digest(), "big"))


def build(split, tpl, seed, draw):
    fam, ip, version, slug, make = tpl
    key = f"{fam}-{ip}-{version}-{slug}".lower()
    out = make(rng_for(seed, key, draw), draw)
    if split == "public":
        iid = key
    else:
        tag = hashlib.sha256(seed + b"|id|" + key.encode() + str(draw).encode()).hexdigest()[:8]
        iid = f"{fam.lower()}-{ip}-{version}-h{tag}"
    inst = dict(id=iid, family=fam, ip=ip, version=version, split=split, status="unvalidated", title=out["title"],
                open_book=(split == "public"),
                open_book_reason=("public example instance: its parameters, hidden material and reference mechanisms are in the public repository"
                                  if split == "public" else
                                  "hidden instance: parameters and hidden material are drawn from the secret seed; the MECHANISM CLASS is described in the audited results documents of the repository (bench/DESIGN.md, Section 9)"),
                checker=(TP.PW.CHECKER if ip == "pwm" else TP.PG.CHECKER)[version],
                params=out["params"], hidden=out["hidden"], canary=CANARY,
                generator=dict(version=GENERATOR_VERSION, template=key, draw=draw,
                               seed_commitment=hashlib.sha256(seed).hexdigest() if split == "hidden" else "public seed: " + PUBLIC_SEED.decode()))
    if key in TP.OPEN_BOOK_ONLY:
        inst["open_book_only"] = True
        inst["open_book_reason"] = "open-book in every split, never a closed-book measurement: " + TP.OPEN_BOOK_ONLY[key]
    inst["inputs"], inst["withheld"] = BR.inputs_for(inst)
    inst["grader"] = f"python3 bench/graders/grade.py {iid} <submission-dir>"
    return inst


def write(inst, d: pathlib.Path):
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{inst['id']}.json").write_text(json.dumps(inst, indent=1, sort_keys=True) + "\n")
    (d / f"{inst['id']}.md").write_text(BR.render(inst))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--init-secret", action="store_true"); ap.add_argument("--force-new-secret", action="store_true")
    ap.add_argument("--split", choices=["public", "hidden", "provisional"])
    ap.add_argument("--draws", type=int, default=1, help="hidden instances per template")
    ap.add_argument("--only", help="substring of the template key"); ap.add_argument("--list", action="store_true")
    ap.add_argument("--families", help="comma-separated list, e.g. F1,F2")
    a = ap.parse_args()
    if a.init_secret or a.force_new_secret:
        return init_secret(a.force_new_secret)
    tpls = TP.templates()
    if a.list:
        for fam, ip, v, slug, _ in tpls:
            print(f"{fam}-{ip}-{v}-{slug}".lower())
        return
    if a.split == "provisional":
        import provisional as PV
        d = BENCH / "instances/provisional"
        for inst in PV.instances():
            inst.update(canary=CANARY, split="provisional", status="provisional")
            write(inst, d)
            print("provisional", inst["id"])
        return
    if not a.split:
        ap.error("--split is required")
    seed = PUBLIC_SEED if a.split == "public" else secret_seed()
    d = BENCH / "instances/public" if a.split == "public" else hidden_dir() / "instances"
    fams = set(a.families.split(",")) if a.families else None
    for tpl in tpls:
        key = f"{tpl[0]}-{tpl[1]}-{tpl[2]}-{tpl[3]}".lower()
        if (a.only and a.only not in key) or (fams and tpl[0] not in fams):
            continue
        if (tpl[0], tpl[1]) in TP.SUSPENDED:
            if a.split == "public":
                inst = dict(id=key, family=tpl[0], ip=tpl[1], version=tpl[2], split="public", status="suspended", title=f"{tpl[0]} on {tpl[1]} {tpl[2]} ({tpl[3]})",
                            suspended_reason=TP.SUSPENDED[(tpl[0], tpl[1])], suspended_on="2026-11-24", params={}, hidden={}, canary=CANARY, open_book=True,
                            inputs=[], withheld="", grader="none: suspended instances are refused by bench/graders/grade.py",
                            generator=dict(version=GENERATOR_VERSION, template=key, draw=None, seed_commitment="none"))
                (BENCH / "instances/suspended").mkdir(parents=True, exist_ok=True)
                (BENCH / "instances/suspended" / f"{key}.json").write_text(json.dumps(inst, indent=1, sort_keys=True) + "\n")
                print(f"suspended {key}", flush=True)
            continue
        if a.split == "hidden" and key in TP.OPEN_BOOK_ONLY:
            print(f"not drawn into the hidden split: {key} ({TP.OPEN_BOOK_ONLY[key][:70]}...)", flush=True)
            continue
        for draw in ([0] if a.split == "public" else range(1, a.draws + 1)):
            t0 = time.time()
            try:
                inst = build(a.split, tpl, seed, draw)
            except RuntimeError as e:
                print(f"NOT GENERATED {key} draw {draw}: {e}", flush=True)
                continue
            write(inst, d)
            print(f"{a.split} {inst['id']}  ({key}, draw {draw}, {time.time() - t0:.1f} s)", flush=True)


if __name__ == "__main__":
    main()

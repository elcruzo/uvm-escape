#!/usr/bin/env python3
"""Build (cached) and run the real, unmodified OpenTitan CSRNG RTL under Verilator; emit a
canonical trace (harness/csrng/INTERFACE.md Section 6) with real genbits and seed data.

  run_rtl.py --out t.txt [--variant master|eg|<mutant>] (--scenario NAME | --json FILE |
             --random SEED) [--version-of-random master|eg]
  run_rtl.py --list

Variants: "master", "eg" (earlgrey_1.0.0), or a mutant directory rtl_harness/csrng/mutants/<name>/
holding replacement RTL files and base.txt ("master" or "eg").
Directed scenarios: ins_gen1_gen2_uni, reseed, flags (see DIRECTED).

Python API:
  run(scenario: dict, variant="master", out=None) -> ctrace.Trace
  gen_scenarios(n, seed, version="master") -> list[dict]
  directed(name) -> dict
  build(variant, force=False) -> pathlib.Path

Scenario dict (every key optional except "cmds"):
  cfg      {"fips_force_en": 0|1, "fips_force": 0|1, "lc_hw_debug_en": 0|1,
            "reseed_interval": int}   RESEED_INTERVAL is written only if it differs from 0xffffffff
  cmds     [{"acmd": 1..5, "clen": n, "flag0": 4 bits, "glen": n, "data": [clen words],
             "delay": host_delay of the header, "wdelay": host_delay of each data word}]
           "data" defaults to a fixed function of the command index; "hdr" overrides the header.
  ready    [device_delay, ...] of the genbits_ready pulse train, cyclic; [] = constant high
  entropy  [{"delay": d, "fips": 0|1, "seed": int(384 bits)}], consumed per request, cyclic
  tail     lines recorded after the last acknowledgement (default 8)
  max_lines  hard limit (default 60000); a run that hits it has "completed": False in tr.meta

Written trace: gb_tag is 0 on every line (the tags are assigned by the replay engine's labeller
with the real reference model); c1 = u_csrng_core.cmd_arb_idx_q during the cycle; c2 = eot on the
last line; gb_bus is present on lines with gb_valid = 1, es_bits on lines with es_ack = 1.
"""
from __future__ import annotations
import argparse, fcntl, json, os, pathlib, random, shutil, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "harness/replay_csrng"))
import ctrace as T  # noqa: E402

OT = ROOT / "third_party/opentitan"                 # master checkout d19cc6e4 (read only)
OT_MA = ROOT / "third_party/opentitan_master_csrng"  # fetch_rtl.sh, files at d19cc6e4
OT_EG = ROOT / "third_party/opentitan_eg_csrng"      # fetch_rtl.sh, files at 5f6c2406
ART = ROOT / "artifacts/opentitan_csrng"
RTL = {"master": ART / "master/rtl", "eg": ART / "earlgrey_1.0.0/rtl"}
LOCK = ROOT / "build/csrng_build.lock"               # one Verilator build at a time (shared)
MUBI_T, MUBI_F = 0x6, 0x9


def base_of(variant):
    if variant in ("master", "eg"):
        return variant
    return (HERE / "mutants" / variant / "base.txt").read_text().strip()


def sources(variant):
    """Return (explicit files, library dirs, include dirs, defines)."""
    base = base_of(variant)
    if base == "master":
        ip, extra = OT / "hw/ip", OT_MA / "hw/ip"
        top = OT_MA / "hw/top_earlgrey/rtl/top_pkg.sv"
        prim, primg, tlul = ip / "prim/rtl", ip / "prim_generic/rtl", ip / "tlul/rtl"
        shims, defines = [], []
    else:
        ip = extra = OT_EG / "hw/ip"
        top = OT_EG / "hw/top_earlgrey/rtl/top_pkg.sv"
        prim, primg, tlul = ip / "prim/rtl", ip / "prim_generic/rtl", ip / "tlul/rtl"
        shims, defines = [HERE / "eg_prim_shims.sv"], ["CSRNG_EG"]
    aes, rtl = extra / "aes/rtl", RTL[base]
    pk = [top, prim / "prim_util_pkg.sv", prim / "prim_mubi_pkg.sv", prim / "prim_secded_pkg.sv",
          prim / "prim_subreg_pkg.sv", prim / "prim_alert_pkg.sv", prim / "prim_cipher_pkg.sv",
          prim / "prim_count_pkg.sv", prim / "prim_trivium_pkg.sv", tlul / "tlul_pkg.sv",
          extra / "lc_ctrl/rtl/lc_ctrl_state_pkg.sv", extra / "lc_ctrl/rtl/lc_ctrl_reg_pkg.sv",
          extra / "lc_ctrl/rtl/lc_ctrl_pkg.sv", extra / "entropy_src/rtl/entropy_src_pkg.sv",
          aes / "aes_reg_pkg.sv", aes / "aes_sbox_canright_pkg.sv", aes / "aes_pkg.sv",
          rtl / "csrng_reg_pkg.sv", rtl / "csrng_pkg.sv", extra / "edn/rtl/edn_pkg.sv"]
    # packages that exist only at one of the two commits
    pk = [p for p in pk if p.exists() or p.name not in ("prim_count_pkg.sv", "prim_trivium_pkg.sv")]
    files = {p.name: p for p in pk}
    for f in sorted(rtl.glob("*.sv")):
        files.setdefault(f.name, f)
    if variant not in ("master", "eg"):
        for f in sorted((HERE / "mutants" / variant).glob("*.sv")):
            if f.name not in files:
                raise SystemExit(f"mutant file {f.name} replaces nothing")
            files[f.name] = f
    return list(files.values()) + shims + [HERE / "trace_tb.sv"], [prim, primg, tlul, aes], [prim, aes], defines


def build(variant="master", force=False) -> pathlib.Path:
    mdir = ROOT / f"build/csrng_rtl_{variant}"
    exe = mdir / "trace_tb"
    files, libs, incs, defines = sources(variant)
    missing = [f for f in files if not f.exists()]
    if missing:
        raise SystemExit("missing sources (run rtl_harness/csrng/fetch_rtl.sh):\n" + "\n".join(map(str, missing)))

    def fresh():
        return exe.exists() and all(exe.stat().st_mtime > f.stat().st_mtime for f in files)
    if fresh() and not force:
        return exe
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            if fresh() and not force:
                return exe
            shutil.rmtree(mdir, ignore_errors=True)
            mdir.mkdir(parents=True)
            cmd = ["verilator", "--binary", "--timing", "-j", "2", "--timescale", "1ns/1ps",
                   "-Wno-fatal", "-Wno-lint", "-Wno-style", "-Wno-UNOPTFLAT", "--x-assign", "0",
                   "--x-initial", "0", "-CFLAGS", "-O1", "--top-module", "trace_tb",
                   "-Mdir", str(mdir), "-o", "trace_tb", "+libext+.sv"]
            for d in libs:
                cmd += ["-y", str(d)]
            cmd += [f"+incdir+{d}" for d in incs]
            cmd += [f"+define+{d}" for d in defines] + [str(f) for f in files]
            t0 = time.time()
            r = subprocess.run(cmd, capture_output=True, text=True)
            (mdir / "build.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr +
                                            f"\nbuild_seconds={time.time() - t0:.0f}\n")
            if r.returncode != 0 or not exe.exists():
                errs = [l for l in (r.stdout + r.stderr).splitlines() if "%Error" in l or "error:" in l]
                raise SystemExit(f"verilator build failed (see {mdir / 'build.log'}):\n" + "\n".join(errs[:40]))
            for f in mdir.iterdir():   # keep the binary, the list of files read and the log
                if f.is_file() and f.name not in ("trace_tb", "Vtrace_tb__ver.d", "build.log"):
                    f.unlink()
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
    return exe


# ------------------------------------------------------------------------------------------------
def header(c) -> int:
    if "hdr" in c:
        return c["hdr"]
    return ((c.get("glen", 0) & 0xFFF) << 12) | ((c.get("flag0", MUBI_F) & 0xF) << 8) | \
           ((c.get("clen", 0) & 0xF) << 4) | (c["acmd"] & 0xF)


def cmd_data(k, c):
    if "data" in c:
        return list(c["data"])
    r = random.Random(0xC5 * 1000 + k)
    return [r.getrandbits(32) for _ in range(c.get("clen", 0))]


def scenario_text(scn, base):
    cfg = dict(fips_force_en=0, fips_force=0, lc_hw_debug_en=0, reseed_interval=0xFFFFFFFF)
    cfg.update(scn.get("cfg", {}))
    ffe = MUBI_T if cfg["fips_force_en"] else MUBI_F
    swe = MUBI_T if scn.get("sw_app_enable", 1) else MUBI_F
    ris = MUBI_T if scn.get("read_int_state", 1) else MUBI_F
    # CTRL field positions: csrng_reg_top.sv master :2673-2681, earlgrey :2272-2278.
    if base == "master":
        ctrl = MUBI_T | (swe << 4) | (ris << 8) | (MUBI_F << 12) | (ffe << 16)
    else:
        ctrl = MUBI_T | (swe << 4) | (ris << 8) | (ffe << 12)
    words = []
    for k, c in enumerate(scn["cmds"]):
        data = cmd_data(k, c)
        ws = [header(c)] + data
        for j, w in enumerate(ws):
            d = c.get("delay", 0) if j == 0 else c.get("wdelay", 0)
            words.append((d, int(j == len(ws) - 1), w))
    ready = list(scn.get("ready", []))
    ent = list(scn.get("entropy", [])) or [dict(delay=1, fips=0, seed=T.default_seed(0))]
    rsd_wr = int(cfg["reseed_interval"] != 0xFFFFFFFF)
    out = [f"{len(words)} {len(ready)} {len(ent)} {scn.get('tail', 8)} {scn.get('max_lines', 60000)} "
           f"{ctrl:x} {cfg['fips_force'] & 1:x} {cfg['lc_hw_debug_en']} 7 {rsd_wr} {cfg['reseed_interval']:x}"]
    out += [f"{d} {l} {w:x}" for d, l, w in words]
    out += [str(d) for d in ready]
    out += [f"{e.get('delay', 0)} {e.get('fips', 0)} {e['seed']:x}" for e in ent]
    return "\n".join(out) + "\n", cfg


def run(scenario: dict, variant="master", out=None) -> T.Trace:
    exe = build(variant)
    base = base_of(variant)
    text, cfg = scenario_text(scenario, base)
    wd = ROOT / f"build/csrng_rtl_{variant}"
    tag = f"{os.getpid()}_{time.time_ns()}"
    scn_p, raw_p = wd / f"scn_{tag}.txt", wd / f"raw_{tag}.txt"
    scn_p.write_text(text)
    try:
        r = subprocess.run([str(exe), f"+scn={scn_p}", f"+out={raw_p}"], capture_output=True, text=True,
                           timeout=1200)
        log = r.stdout + r.stderr
        if "TB_DONE" not in log or "TB_ERROR" in log:
            raise SystemExit("RTL simulation failed:\n" + log[-2000:])
        done = dict(kv.split("=") for kv in log[log.index("TB_DONE"):].split()[1:] if "=" in kv)
        lines, n_alert = [], 0
        for s in raw_p.read_text().splitlines():
            f = s.split()
            l = T.Line(int(f[0]), int(f[1]), int(f[2], 16), int(f[3]), int(f[4]), int(f[5]), int(f[6]),
                       int(f[7]), 0, int(f[8]), int(f[9]), int(f[10]), int(f[11]), 0)
            if not l.rv:
                l.bus = 0
            if not l.ea:
                l.ef = 0
            l.gb = int(f[12], 16) if l.gv else None
            l.es = int(f[13], 16) if l.ea else None
            n_alert += int(f[14])
            lines.append(l)
    finally:
        scn_p.unlink(missing_ok=True)
        raw_p.unlink(missing_ok=True)
    lines[-1].eot = 1
    tcfg = dict(T.CFG_DEFAULT)
    tcfg.update(version=base, enable=1, fips_force_en=cfg["fips_force_en"], fips_force=cfg["fips_force"] & 1,
                reseed_interval=cfg["reseed_interval"], lc_hw_debug_en=cfg["lc_hw_debug_en"], inst=0)
    # Verilator is a 2-state simulator (--x-assign 0 --x-initial 0): no pin carries X.
    tr = T.Trace(tcfg, lines, ["# x_subst=0 (all columns; 2-state simulation, rtl_harness/csrng/README.md Section 4)"], True)
    tr.meta = dict(variant=variant, completed=done.get("completed") == "1", tl_err=int(done.get("tl_err", 0)),
                   alert_cycles=n_alert, words_sent=int(done.get("words_sent", 0)))
    if out:
        pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
        T.write(out, tr)
    return tr


# ------------------------------------------------------------------------------------------------
def _seed(r):
    return r.getrandbits(384)


DIRECTED = {
    # Instantiate (seeded) -> Generate glen 1 -> Generate glen 2 -> Uninstantiate
    "ins_gen1_gen2_uni": dict(
        cmds=[dict(acmd=T.INS, flag0=MUBI_F, clen=0, delay=3),
              dict(acmd=T.GEN, glen=1, flag0=0, clen=0, delay=2),
              dict(acmd=T.GEN, glen=2, flag0=0, clen=0, delay=2),
              dict(acmd=T.UNI, flag0=0, clen=0, delay=2)],
        ready=[], entropy=[dict(delay=2, fips=1, seed=0x0123456789ABCDEF << 320 | 0xA5)]),
    # Instantiate (seeded, FIPS 0) -> Generate -> Reseed (seeded, FIPS 1, 2 words) -> Generate 2
    "reseed": dict(
        cmds=[dict(acmd=T.INS, flag0=MUBI_F, clen=0, delay=3),
              dict(acmd=T.GEN, glen=1, flag0=0, clen=0, delay=1),
              dict(acmd=T.RES, flag0=MUBI_F, clen=2, data=[0x11111111, 0x22222222], delay=1),
              dict(acmd=T.GEN, glen=2, flag0=0, clen=1, data=[0xDEADBEEF], delay=1)],
        ready=[2, 0, 3], entropy=[dict(delay=0, fips=0, seed=(1 << 383) | 0x1234),
                                  dict(delay=4, fips=1, seed=(0xFEED << 200) | 0x77)]),
    # flag0 true (no entropy, FIPS 0) with FIPS_FORCE on; then reseed with a FIPS-0 seed; then
    # uninstantiate and instantiate with a FIPS-1 seed
    "flags": dict(
        cfg=dict(fips_force_en=1, fips_force=1),
        cmds=[dict(acmd=T.INS, flag0=MUBI_T, clen=3, data=[1, 2, 3], delay=3),
              dict(acmd=T.GEN, glen=1, flag0=0, clen=0, delay=1),
              dict(acmd=T.RES, flag0=MUBI_F, clen=0, delay=1),
              dict(acmd=T.GEN, glen=1, flag0=0, clen=0, delay=1),
              dict(acmd=T.UNI, flag0=0, clen=0, delay=1),
              dict(acmd=T.INS, flag0=MUBI_F, clen=0, delay=1),
              dict(acmd=T.GEN, glen=1, flag0=0, clen=0, delay=1)],
        ready=[1], entropy=[dict(delay=1, fips=0, seed=0x5EED0), dict(delay=1, fips=1, seed=0x5EED1)]),
    # as "flags" without FIPS_FORCE: flag0 true and a FIPS-0 seed give genbits_fips 0
    "flags_noforce": dict(
        cmds=[dict(acmd=T.INS, flag0=MUBI_T, clen=3, data=[1, 2, 3], delay=3),
              dict(acmd=T.GEN, glen=1, flag0=0, clen=0, delay=1),
              dict(acmd=T.RES, flag0=MUBI_F, clen=0, delay=1),
              dict(acmd=T.GEN, glen=1, flag0=0, clen=0, delay=1),
              dict(acmd=T.UNI, flag0=0, clen=0, delay=1),
              dict(acmd=T.INS, flag0=MUBI_F, clen=0, delay=1),
              dict(acmd=T.GEN, glen=1, flag0=0, clen=0, delay=1)],
        ready=[1], entropy=[dict(delay=1, fips=0, seed=0x5EED0), dict(delay=1, fips=1, seed=0x5EED1)]),
}


def directed(name) -> dict:
    return json.loads(json.dumps(DIRECTED[name]))


def gen_scenarios(n, seed, version="master"):
    """n scenarios inside the grammar of csrng_cmds_vseq (:22-65) on one hardware instance:
    Instantiate; 0..6 commands from {Generate, Reseed, Update}; Uninstantiate with probability
    1/2. clen 0..12; flag0 MuBi4True or MuBi4False for Instantiate/Reseed, random 4 bits otherwise
    (csrng_base_vseq :104-110); glen 1..8, one in eight 9..24. `version` only seeds the stream."""
    out = []
    for i in range(n):
        r = random.Random(f"{version}-{seed}-{i}")
        def clen():
            return r.choice([0, 0, 0, 1, 2, 3, 12, r.randint(0, 12)])
        def hd():
            return r.choice([0, 0, 1, 2, r.randint(0, 9)])
        cmds = [dict(acmd=T.INS, flag0=r.choice([MUBI_T, MUBI_F]), clen=clen(), delay=hd(), wdelay=r.choice([0, 0, 1, 3]))]
        for _ in range(r.randint(0, 6)):
            a = r.choice([T.GEN, T.GEN, T.GEN, T.RES, T.UPD])
            c = dict(acmd=a, clen=clen(), delay=hd(), wdelay=r.choice([0, 0, 1, 3]))
            if a == T.GEN:
                c["glen"] = r.randint(9, 24) if r.random() < 0.125 else r.randint(1, 8)
                c["flag0"] = r.getrandbits(4)
            elif a == T.RES:
                c["flag0"] = r.choice([MUBI_T, MUBI_F])
            else:
                c["flag0"] = r.getrandbits(4)
            cmds.append(c)
        if r.random() < 0.5:
            cmds.append(dict(acmd=T.UNI, clen=0, flag0=r.getrandbits(4), delay=hd()))
        for k, c in enumerate(cmds):
            c["data"] = [r.getrandbits(32) for _ in range(c["clen"])]
        mode = r.choice(["high", "short", "long", "mixed"])
        ready = {"high": [], "short": [r.randint(0, 3) for _ in range(7)],
                 "long": [r.randint(0, 70) for _ in range(11)],
                 "mixed": [r.choice([0, 0, 0, 1, 5, 20]) for _ in range(13)]}[mode]
        ent = [dict(delay=r.choice([0, 0, 1, 2, 5, r.randint(0, 30)]), fips=r.getrandbits(1), seed=_seed(r))
               for _ in range(len(cmds))]
        out.append(dict(name=f"rand_{version}_{seed}_{i}",
                        cfg=dict(fips_force_en=r.getrandbits(1), fips_force=r.getrandbits(1),
                                 lc_hw_debug_en=r.getrandbits(1)),
                        cmds=cmds, ready=ready, entropy=ent, tail=r.randint(2, 12)))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out"); ap.add_argument("--variant", default="master")
    ap.add_argument("--scenario", choices=sorted(DIRECTED)); ap.add_argument("--json")
    ap.add_argument("--random", type=int, help="seed; scenario 0 of gen_scenarios(1, seed, base)")
    ap.add_argument("--list", action="store_true"); ap.add_argument("--rebuild", action="store_true")
    a = ap.parse_args()
    if a.list:
        print("\n".join(sorted(DIRECTED))); sys.exit(0)
    if a.rebuild:
        build(a.variant, force=True)
    if a.scenario:
        scn = directed(a.scenario)
    elif a.json:
        scn = json.load(open(a.json))
    elif a.random is not None:
        scn = gen_scenarios(1, a.random, base_of(a.variant))[0]
    else:
        ap.error("one of --scenario, --json, --random")
    tr = run(scn, a.variant, a.out)
    print(json.dumps(dict(tr.meta, lines=len(tr.lines), out=a.out)))
    if not a.out:
        sys.stdout.write(T.dumps(tr))

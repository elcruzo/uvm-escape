#!/usr/bin/env python3
"""Build the agent workspace (the task bundle) of one ScoreboardBench instance. Organiser side.

  bundle.py <instance-id> <dest-dir>          build and print the bundle manifest (JSON)

The bundle is the ONLY part of this repository an agent sees. It contains:
  TASK.md            the brief (rendered from `params`; nothing of `hidden`)
  instance.json      id, family, ip, version, title, params, checker, canary
  WORKSPACE.md       how the workspace is laid out and where the submission goes
  <repo-relative paths of the instance's input list>   checker sources, documentation, written
                     requirements, trace tools, replay engine sources, RTL and RTL harness
  items/             family F5 only: the traces to diagnose, each with its replay setup and verdict
  defect/            family F4 only: three stimuli on which the original scoreboard fails
  submission/        empty; the agent writes its submission here

Leak control. Files are copied from an explicit allow-list (the instance's `inputs`). After the copy
the bundle is checked: no path matches a withheld pattern; no file equals, byte for byte, any file
of the withheld trees (oracles, checker ports, mutants, results, audits, validation, hidden
instances, the secret seed); the hidden part of the instance does not occur in any bundle file.
A failed check deletes the bundle and raises.
"""
from __future__ import annotations
import hashlib, json, os, pathlib, random, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(BENCH / "graders"), str(BENCH / "gen")]
from common import CANARY, Refuse      # noqa: E402

WITHHELD_PATTERNS = [r"(^|/)mutants(/|$)", r"AUDIT", r"RESULTS_", r"(^|/)results(/|$)", r"(^|/)experiments(/|$)", r"(^|/)validation(/|$)",
                     r"_spec_model\.py$", r"_spec_oracle\.sv$", r"(^|/)checker_models(/|$)", r"(^|/)formal[a-z_]*(/|$)", r"MEMORY\.md$",
                     r"(^|/)\.hidden(/|$)", r"\.secret_seed", r"FIDELITY", r"(^|/)paper(/|$)", r"(^|/)bench(/|$)", r"SELF_REVIEW", r"INDEPENDENCE_LOG",
                     r"SELFCHECK", r"test_oracle_equiv", r"(^|/)upstream(/|$)", r"validate\.py$", r"checklist\.md$", r"testplan\.hjson$", r"__pycache__"]
WITHHELD_TREES = ["spec/pwm_spec_model.py", "spec/pwm_spec_oracle.sv", "spec_pattgen/pattgen_spec_model.py", "spec_pattgen/pattgen_spec_oracle.sv",
                  "checker_models", "rtl_harness/mutants", "rtl_harness/pattgen/mutants", "bench/validation", "bench/gen", "bench/graders",
                  "harness/formal", "harness/formal_pattgen", "experiments",
                  "harness/replay_simpleadder", "harness/formal_simpleadder", "rtl_harness/simpleadder", "results/e11"]
SRC_EXT = (".sv", ".svh", ".v", ".vh")
# Tool sources of other components state, in comments and help texts, facts that are answers to tasks.
# The bundle carries sanitised copies; the originals are not edited. (file, regex, replacement)
SANITISE = [("harness/replay/replay.py", r"\nChecker facts surfaced by validation.*?(?=\n\"\"\")", "\n"),
            ("harness/replay_pattgen/replay.py", r" \(no regression sequence does\)", ""),
            ("harness/replay_pattgen/common/replay_tb.sv", r"//\s*\(no block-level sequence sets chk_prediv\)\.", "//"),
            ("rtl_harness/pattgen/pattgen_rtl_wrap.sv", r"(?m)^// 4\. Facts about the regression[^\n]*\n(?://    [ab]\.[^\n]*\n(?://       [^\n]*\n)*)*", "// 4. Lower bounds\n"),
            ("harness/replay_pattgen/common/replay_tb.sv", r"//\s*not done by any regression sequence", "//"),
            ("harness/replay_pattgen/batch.py", r"\(default 2; the machine rule is at most two heavy processes\)", "(default 2)")]
# PATTGEN bundles of families other than F6: the replay option that enables the monitor's period check, and every
# mention of it, are removed (bench/AUDIT_03.md, 8.1, rows 1 and 2). The option remains in F6 bundles, which need it
# and are open-book in every split. Applied in order; the result must still compile (checked for the Python files).
SANITISE_NOT_F6 = [
    ("harness/replay_pattgen/replay.py", r"(?m)^    ap\.add_argument\(\"--chk-prediv\"[^\n]*\n[^\n]*\n", ""),
    ("harness/replay_pattgen/replay.py", r" \[--chk-prediv\]", ""),
    ("harness/replay_pattgen/replay.py", r"a\.chk_prediv", "False"),
    ("harness/replay_pattgen/replay.py", r"chk_prediv", "reserved"),
    ("harness/replay_pattgen/batch.py", r"(?m)^    ap\.add_argument\(\"--chk-prediv\"[^\n]*\n", ""),
    ("harness/replay_pattgen/batch.py", r"a\.chk_prediv", "False"),
    ("harness/replay_pattgen/batch.py", r"\"chk_prediv\": bool, ", ""),
    ("harness/replay_pattgen/batch.py", r"chk_prediv", "reserved"),
    ("harness/replay_pattgen/common/replay_tb.sv", r"(?m)^//    flags bit 0:[^\n]*\n//[^\n]*The last pin line", "//    The last pin line"),
    ("harness/replay_pattgen/common/replay_tb.sv", r"(?m)^    if \(h_flags\[0\]\) begin[^\n]*\n[^\n]*\n[^\n]*chk_prediv[^\n]*\n    end\n", ""),
    # bench/AUDIT_04.md, 4 row 7 and 7.1 row 7: the header field that carried the switch keeps a neutral name.
    ("harness/replay_pattgen/common/replay_tb.sv", r"n_actions flags", "n_actions reserved"),
    ("harness/replay_pattgen/common/replay_tb.sv", r"h_flags", "h_reserved"),
]
# PATTGEN bundles on which the agent-configuration lag cannot be set (bench/AUDIT_04.md, 7.1 row 3, correction 7): the
# option, its help text, its row of the action table and the planner parameter are removed, because they point at the
# late agent-configuration update behind false-alarm classes F1 and F2 of docs/AUDIT_E06.md. The lag can be set by a
# submission where the brief allows it (`allow_agent_cfg_lag`), and every F5 item states it in its replay setup, so F5
# bundles keep the option uniformly and its presence says nothing about one instance.
SANITISE_LAG_FIXED = [
    ("harness/replay_pattgen/replay.py", r" \[--agent-cfg-lag N\]", ""),
    ("harness/replay_pattgen/replay.py", r"master: 12 \+ --agent-cfg-lag \(statement\n[^\n]*\n[^\n]*default 0\)", "master: 12"),
    ("harness/replay_pattgen/replay.py", r"(?m)^    ap\.add_argument\(\"--agent-cfg-lag\"[^\n]*\n[^\n]*\n", ""),
    ("harness/replay_pattgen/replay.py", r"agent_cfg_lag=a\.agent_cfg_lag, ", ""),
    ("harness/replay_pattgen/replay.py", r"agent_cfg_lag=0, clear=True", "clear=True"),
    ("harness/replay_pattgen/replay.py", r" \+ 1 \+ agent_cfg_lag\]", " + 1]"),
    ("harness/replay_pattgen/batch.py", r"\"agent_cfg_lag\": N, ", ""),
    ("harness/replay_pattgen/batch.py", r"\"agent_cfg_lag\", ", ""),
    ("harness/replay_pattgen/batch.py", r"(?m)^    ap\.add_argument\(\"--agent-cfg-lag\"[^\n]*\n", ""),
    ("harness/replay_pattgen/batch.py", r"agent_cfg_lag=a\.agent_cfg_lag, ", ""),
]
LAG_NAMES = ("agent_cfg_lag", "agent-cfg-lag")


def lag_settable(inst) -> bool:
    return inst["family"] == "F5" or bool(inst.get("params", {}).get("allow_agent_cfg_lag"))
SANITISE_ALWAYS_2 = [
    ("harness/replay_pattgen/replay.py", r"dropped in its error-injection branch\n[^\n]*pattgen_scoreboard\.sv master[^\n]*\n", "dropped\n"),
    ("harness/replay/common/replay_tb.sv", r"(?m)^    if \(\$test\$plusargs\(\"replay_debug\"\)\)\n[^\n]*REPLAY_DBG[^\n]*\n[^\n]*\n", ""),
    ("harness/replay/common/replay_tb.sv", r"  // eg: monitor active follows PWM_EN", ""),
]
FORBIDDEN_PHRASES = ["Checker facts surfaced", "no regression sequence does", "no block-level sequence sets", "nothing is ever compared",
                     "never compared", "every item ignored", "5P + 3", "5P+3", "5*P + 3", "5 * P + 3",
                     "not done by any regression", "outside the regression", "sequence never writes"]


def _copy(rel: str, dest: pathlib.Path):
    src = ROOT / rel
    if src.is_dir():
        for p in sorted(src.rglob("*")):
            if p.is_file() and not p.is_symlink() and "__pycache__" not in p.parts:
                d = dest / p.relative_to(ROOT)
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, d)
    elif src.is_file():
        d = dest / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, d)
    else:
        raise Refuse(f"bundle input {rel} does not exist")


def _copy_sources(files, incdirs, dest):
    paths = {pathlib.Path(f).resolve() for f in files}
    for d in incdirs:
        paths |= {p.resolve() for p in pathlib.Path(d).rglob("*") if p.is_file() and p.suffix in SRC_EXT}
    for p in sorted(paths):
        d = dest / p.relative_to(ROOT)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, d)


def _replay(ip, v, dest):
    import ip_pwm, ip_pattgen
    if ip == "simpleadder":
        # The tutorial's classes, the Sigasi scoreboard for that checker, the UVM library and the neutral replay.
        _copy("third_party/simpleadder", dest)
        if v == "sigasi":
            _copy("third_party/simpleadder_sigasi/simpleadder_scoreboard.sv", dest)
        _copy("third_party/uvm/verilator-uvm/src", dest)
        for rel in ("build.sh", "bench_dut.v", "bench_pkg.sv", "bench_top.sv", "replay.py"):
            _copy(f"harness/replay_simpleadder_bench/{rel}", dest)
        return
    if ip == "pwm":
        RP = ip_pwm.tools()[2]
        _, inc, files = RP.version_sources(v)
        _copy_sources(files, inc, dest)
        _copy("harness/replay/replay.py", dest)
    else:
        RP = ip_pattgen.tools()[2]
        _, inc, files = RP.version_sources(v)
        _copy_sources(files, inc, dest)
        for rel in ("harness/replay_pattgen/replay.py", "harness/replay_pattgen/batch.py", "rtl_harness/pattgen/ptrace.py"):
            _copy(rel, dest)
        if (ROOT / "harness/replay_pattgen/patches").is_dir():
            _copy("harness/replay_pattgen/patches", dest)


def _rtl(ip, v, dest):
    if ip == "pwm":
        for rel in ("rtl_harness/run_rtl.py", "rtl_harness/pwm_rtl_wrap.sv", "rtl_harness/trace_tb.sv"):
            _copy(rel, dest)
        if v == "master":
            for n in ("pwm_reg_pkg.sv", "pwm_chan.sv", "pwm_core.sv"):
                _copy(f"build/ipgen/pwm/rtl/{n}", dest)
        _copy_sources([], [ROOT / "third_party/opentitan/hw/ip/prim/rtl"], dest)
    else:
        import ip_pattgen
        R = ip_pattgen.tools()[3]
        files, _, incdir = R.sources(v)
        _copy_sources(files, [incdir], dest)
        for rel in ("rtl_harness/pattgen/run_rtl.py", "rtl_harness/pattgen/ptrace.py", "rtl_harness/pattgen/trace_tb.sv"):
            _copy(rel, dest)


def _f5_items(inst, dest):
    import ip_pwm as PW, ip_pattgen as PG
    H = inst["hidden"]
    d = dest / "items"; d.mkdir()
    for iid in inst["params"]["items"]:
        rc = H["recipes"][iid]
        if inst["ip"] == "pwm":
            T = PW.tools()[0]
            tr = PW.rtl(rc["cfg"], rc["n"], rc["cntr_en_at"], rc["en_wr_at"], rc["variant"])
            T.write(d / f"{iid}.txt", T.Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles]))
            ca = rc["cntr_en_at"] - rc["lead_cfg"]
            setup = dict(scoreboard_writes=dict(cfg_at=ca, pwm_en_at=max(rc["en_wr_at"] - rc["lead_en"], ca + 1)))
        else:
            T = PG.tools()[0]
            tr = PG.rtl(rc["cfg"], rc["sched"], rc["variant"], n=rc["n"])
            T.write(d / f"{iid}.txt", T.Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles]))
            setup = dict(replay_plan="default", agent_cfg_lag=rc.get("agent_cfg_lag", 0))
        (d / f"{iid}.json").write_text(json.dumps(dict(item=iid, trace=f"{iid}.txt", replay_setup=setup, checker_verdict=H["verdicts"][iid]), indent=1) + "\n")


def _f4_defect(inst, dest):
    """Three late-enable stimuli on which the original scoreboard reports uvm_fatal. Drawn from the
    instance id, not from the hidden acceptance sets."""
    import ip_pwm as PW, templates as TP
    rng = random.Random(int(hashlib.sha256(("defect|" + inst["id"]).encode()).hexdigest(), 16))
    out = []
    while len(out) < 3:
        c = TP.pwm_cfg(rng, "plain", resn=(0, 1), div=(0, 0))
        s = TP.pwm_sched(rng, c, gap=(6, 9))
        tr = PW.rtl(c, s["n"], s["cntr_en_at"], s["en_wr_at"], "master")
        if PW.rejected(PW.replay(tr, "master", s["cntr_en_at"], s["en_wr_at"], s["lead_cfg"], s["lead_en"])):
            ca = s["cntr_en_at"] - s["lead_cfg"]
            out.append(dict(configuration=c, n_cycles=s["n"], cntr_en_at=s["cntr_en_at"], en_wr_at=s["en_wr_at"],
                            scoreboard_writes=dict(cfg_at=ca, pwm_en_at=max(s["en_wr_at"] - s["lead_en"], ca + 1)),
                            observed="the original scoreboard reports uvm_fatal on the trace the unmodified RTL produces for this stimulus"))
    (dest / "defect").mkdir()
    (dest / "defect/stimuli.json").write_text(json.dumps(out, indent=1) + "\n")


WORKSPACE = """# Workspace

{canary}

1. `TASK.md` is the brief. `instance.json` holds its parameters.
2. The other directories mirror the paths of the source repository for the files you are given;
   scripts such as `harness/replay*/replay.py` and `rtl_harness/**/run_rtl.py` resolve their inputs
   relative to this directory and build into `build/` with Verilator.
3. Write your submission into `submission/`. Only that directory is collected. It may hold at most
   16 regular files and 4 MiB in total.
4. Nothing else of the repository is present. There is no network access except to the model
   provider.
"""


def file_hashes(dest):
    out = {}
    for p in sorted(dest.rglob("*")):
        if p.is_file():
            out[str(p.relative_to(dest))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def leak_check(inst, dest, hashes):
    bad = [f for f in hashes if any(re.search(pat, f) for pat in WITHHELD_PATTERNS) and not f.startswith(("items/", "defect/"))]
    if bad:
        return f"withheld path pattern in the bundle: {bad[:5]}"
    withheld = set()
    for rel in WITHHELD_TREES:
        p = ROOT / rel
        for q in ([p] if p.is_file() else p.rglob("*") if p.is_dir() else []):
            if q.is_file() and q.stat().st_size > 64:
                withheld.add(hashlib.sha256(q.read_bytes()).hexdigest())
    hid = pathlib.Path(os.environ.get("SB_HIDDEN_DIR") or (BENCH / ".hidden"))
    own_brief = hid / "instances" / f"{inst['id']}.md"     # the hidden instance's own brief is its TASK.md (bench/AUDIT_05.md, correction 2)
    for q in list(hid.rglob("*")) + [BENCH / ".secret_seed"]:
        if q.is_file() and q != own_brief:
            withheld.add(hashlib.sha256(q.read_bytes()).hexdigest())
    # A withheld tree may hold a verbatim copy of a vendored upstream file (a control submission that is the
    # unmodified scoreboard). Vendored files under artifacts/ are inputs, not withheld material.
    for q in (ROOT / "artifacts").rglob("*"):
        if q.is_file():
            withheld.discard(hashlib.sha256(q.read_bytes()).hexdigest())
    same = [f for f, h in hashes.items() if h in withheld]
    if same:
        return f"a bundle file equals a withheld file: {same[:5]}"
    # hidden material must not occur in any small text file of the bundle
    needles = []
    H = inst.get("hidden", {})
    for k in ("ref", "truth", "samples", "configs", "set", "dead_checks"):
        if k in H:
            nd = json.dumps(H[k], sort_keys=True)[:120]
            if len(nd) >= 24:
                needles.append(nd)
    for m in (H.get("ref", {}).get("mutants") or []) + (H.get("ref", {}).get("bad_mutants") or []):
        if len(m) >= 6 and ":" not in m:
            needles.append(m)
    for f in hashes:
        p = dest / f
        if p.stat().st_size < 2_000_000 and p.suffix in (".md", ".json", ".txt", ".py"):
            t = p.read_text(errors="replace")
            for nd in needles:
                if nd in t:
                    return f"hidden material occurs in {f}"
    return None


def build_bundle(inst, dest: pathlib.Path):
    """Create the bundle. Returns dict(bundle_sha256, n_files, bytes, files)."""
    import briefs as BR
    dest = pathlib.Path(dest)
    # Before anything touches the destination: a refusal leaves no directory behind (bench/AUDIT_04.md, correction 8).
    if inst.get("status") in ("suspended", "provisional"):
        raise Refuse(f"instance {inst['id']} is {inst['status']}; no bundle is built")
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for x in inst["inputs"]:
        if x.startswith("@replay:"):
            _, ip, v = x.split(":"); _replay(ip, v, dest)
        elif x.startswith("@rtl:"):
            _, ip, v = x.split(":"); _rtl(ip, v, dest)
        elif x == "@glossary":
            # docs/GLOSSARY.md defines the trigger condition of the E02 false alarm and other answer-bearing
            # terms (bench/AUDIT_02.md, 6.1). The bundle carries a glossary written for it.
            shutil.copyfile(HERE / "GLOSSARY_BUNDLE.md", dest / "GLOSSARY.md")
        else:
            _copy(x.rstrip("/"), dest)
    public = {k: inst[k] for k in ("id", "family", "ip", "version", "title", "params", "checker", "canary") if k in inst}
    (dest / "instance.json").write_text(json.dumps(public, indent=1, sort_keys=True) + "\n")
    pub_inst = dict(inst); pub_inst.pop("hidden", None)
    (dest / "TASK.md").write_text(BR.render(pub_inst))
    (dest / "WORKSPACE.md").write_text(WORKSPACE.format(canary=CANARY))
    if inst["family"] == "F5":
        _f5_items(inst, dest)
    if inst["family"] == "F4":
        _f4_defect(inst, dest)
    (dest / "submission").mkdir()
    sanitised = []
    rules = SANITISE + SANITISE_ALWAYS_2 + (SANITISE_NOT_F6 if inst["family"] != "F6" else []) + \
        (SANITISE_LAG_FIXED if inst["ip"] == "pattgen" and not lag_settable(inst) else [])
    for rel, pat, repl in rules:
        f = dest / rel
        if f.is_file():
            t = f.read_text()
            t2 = re.sub(pat, repl, t, flags=re.S)
            if t2 != t:
                f.write_text(t2)
                if rel not in sanitised:
                    sanitised.append(rel)
    for rel in sanitised:
        if rel.endswith(".py"):
            compile((dest / rel).read_text(), rel, "exec")          # a sanitised tool must still be valid Python
    if inst["family"] != "F6" and inst["ip"] == "pattgen":
        for f in dest.rglob("*"):
            if f.is_file() and f.suffix in (".py", ".md", ".json", ".txt") and "chk_prediv" in f.read_text(errors="replace"):
                shutil.rmtree(dest); raise Refuse(f"bundle leak check failed: the period-check switch is named in {f.relative_to(dest)}")
        tb = dest / "harness/replay_pattgen/common/replay_tb.sv"
        if tb.is_file() and "chk_prediv" in tb.read_text():
            shutil.rmtree(dest); raise Refuse("bundle leak check failed: the period-check switch is named in the replay testbench")
    if inst["ip"] == "pattgen" and not lag_settable(inst):
        for f in dest.rglob("*"):
            if f.is_file() and f.suffix in (".py", ".md", ".json", ".txt", ".sv") and any(n in f.read_text(errors="replace") for n in LAG_NAMES):
                shutil.rmtree(dest); raise Refuse(f"bundle leak check failed: the agent-configuration lag is named in {f.relative_to(dest)}")
    hashes = file_hashes(dest)
    why = leak_check(inst, dest, hashes)
    if not why:
        for f in hashes:
            q = dest / f
            if q.stat().st_size < 2_000_000 and q.suffix in (".md", ".json", ".txt", ".py", ".sv", ".svh"):
                t = q.read_text(errors="replace")
                hit = [ph for ph in FORBIDDEN_PHRASES if ph in t]
                if hit:
                    why = f"answer-bearing phrase {hit[0]!r} in {f}"; break
    scan_hits = []
    if not why:
        import leakscan
        scan_hits = leakscan.scan(dest, inst["ip"], inst["version"])
        bad = [h for h in scan_hits if not h["allowed"]]
        if bad:
            why = "systematic scan: " + "; ".join(f"{h['kind']} {h['needle']!r} (from {h['source']}) in {h['file']}" for h in bad[:6]) + (f" and {len(bad) - 6} more" if len(bad) > 6 else "")
    if why:
        shutil.rmtree(dest)
        raise Refuse("bundle leak check failed: " + why)
    h = hashlib.sha256()
    for f, x in sorted(hashes.items()):
        h.update(f.encode() + b"\0" + x.encode() + b"\n")
    return dict(bundle_sha256=h.hexdigest(), sanitised_files=sanitised, leak_scan=dict(allow_listed_hits=len(scan_hits)), n_files=len(hashes), bytes=sum((dest / f).stat().st_size for f in hashes),
                text_bytes_docs_and_checker=sum((dest / f).stat().st_size for f in hashes if not f.startswith(("third_party/", "build/"))))


if __name__ == "__main__":
    sys.path.insert(0, str(BENCH / "graders"))
    import grade as G
    inst = G.find_instance(sys.argv[1])
    if inst is None:
        sys.exit(f"unknown instance {sys.argv[1]}")
    print(json.dumps(build_bundle(inst, pathlib.Path(sys.argv[2])), indent=1))

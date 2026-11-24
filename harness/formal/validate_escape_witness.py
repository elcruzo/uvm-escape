#!/usr/bin/env python3
"""Validate escape witnesses (experiment E05) and classify them by mechanism.

  validate_escape_witness.py <build/formal/esc_NAME | trace.txt ...> <eg|master> [--out results/e05/NAME]

For every engine_0/trace*.vcd of a run directory (or every canonical trace file given):
  (i)   Python oracle (spec/pwm_spec_model.py): specification layer must report a violation;
  (ii)  Python checker port (checker_models/pwm_checker_model.py): must accept;
  (iii) REAL UVM classes (harness/replay/replay.py), with the scoreboard-side write times of the
        witness: CFG and channel registers at the first line with cntr_en_tl = 1, PWM_EN at the
        first line with en_tl = 1. Must ACCEPT. n_items / n_compared are recorded.
Status:
  CONFIRMED     (i), (ii) and (iii) hold, and the port and the real classes agree on
                n_items and n_compared;
  CANDIDATE-ONLY / INCONSISTENT  anything else; the reason is recorded; never counted.
Only (iii) makes a witness a finding (AGENTS.md 3.1).

Classification (first applicable tag is the primary class; all tags are recorded):
  UNOBSERVED  first violation while the monitor does not sample the pin
  START       master: the reported start pulse is not the first cycle of cntr_en
  FULLCYCLE / FIRSTACT / RESYNC  master: sub-classes of a compared-and-matched covering item
  BLINKX0     earlgrey, BLINK_PARAM.X = 0
  RESETDC     DUTY_CYCLE.A = B = 0x7fff (write skipped by csr_update)
  PHASE       the trace satisfies the specification for a different PHASE_DELAY
  SILENT      no monitor item ends in or after the cycle of the first violation
  STARTWIN / PERIOD / DC0 / SETTLEWIN (earlgrey), IGNORED (master), COMPARED
              disposition of the covering item (first item ending in or after the violation)
"""
import argparse, glob, json, pathlib, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "checker_models"),
                str(ROOT / "harness/replay")]
sys.path.insert(0, str(ROOT / "rtl_harness"))
import trace as T, vcd2trace as V, pwm_spec_model as S, pwm_checker_model as C, replay as R  # noqa: E402
import run_rtl as RTL  # noqa: E402

# Oracle parameter sets (docs/RESULTS_E05.md, Section 3.1). "doc": the documentation (both
# versions state the output register). "impl": the latencies of the earlgrey_1.0.0 RTL, which has
# no output register. An earlgrey trace counts as violating only if it violates under both.
ORACLE_SETS = {"master": [("doc", {})], "eg": [("doc", {}), ("impl", dict(LAT=1, EN_LAT=0))]}
BASELINE_PARAMS = {"master": {}, "eg": dict(LAT=1, EN_LAT=0)}


def judge_all(tr, version):
    """(requirements violated under every parameter set of the version, cycle from which the trace
    violates all of them, per-set detail)."""
    det, firsts, common = {}, [], None
    for name, prm in ORACLE_SETS[version]:
        perm, silent, t, _ = S.judge_trace(tr, **prm)
        det[name] = dict(reqs=perm, first=t, silent=silent)
        firsts.append(t)
        common = perm if common is None else [r for r in common if r in perm]
    if any(t is None for t in firsts):
        return [], None, det
    return (common or det[ORACLE_SETS[version][0][0]]["reqs"]), max(firsts), det


def baseline_clean(tr, version):
    """Unmodified RTL of the version, same configuration and write times: must be oracle-clean
    (specification layer, calibrated parameters). Returns (clean, requirements)."""
    cy = tr.cycles
    k = next((i for i, c in enumerate(cy) if c[0]), None)
    j = next((i for i, c in enumerate(cy) if len(c) > 3 and c[3]), None)
    if k is None or (j is not None and j < 5):
        return None, ["no baseline: counter never enabled, or PWM_EN before cycle 5"]
    cfg = dict(tr.cfg); cfg["en"] = 1
    if j is None:                     # channel never enabled in the witness
        cfg["en"] = 0; j = 5
    import os, tempfile
    fd, tmp = tempfile.mkstemp(suffix=".txt"); os.close(fd)   # private file: run_rtl's default output is shared
    try:
        ref = RTL.run(cfg, max(len(cy), 200), k, version, out=tmp, en_wr_at=j)
    finally:
        os.unlink(tmp)
    reqs = S.judge_trace(ref, **BASELINE_PARAMS[version])[0]
    return (not reqs), reqs


def replay_skip_duty(path, version, pwm_en_at, cfg_at):
    """Replay with the DUTY_CYCLE write omitted. harness/replay/replay.py always issues the six
    register writes; the real sequence calls csr_update(), which returns without a bus write when
    the value equals the RAL mirror (csr_utils_pkg.sv:137), i.e. for A = B = 0x7fff. This function
    repeats replay.run() with the W_DUTY bit removed from the write masks; the checker classes are
    the same unmodified binary."""
    import os, re, subprocess, tempfile
    exe = R.build(version)
    cfg, cycles = R.read_trace(path)
    pre, masks = R.plan_writes(cfg, cycles, pwm_en_at, cfg_at)
    pre &= ~R.W_DUTY; masks = [m & ~R.W_DUTY for m in masks]
    with tempfile.NamedTemporaryFile("w", suffix=".rtr", delete=False) as f:
        f.write(" ".join(str(cfg[k]) for k in R.CFG_KEYS) + f" {len(cycles)} {pre}\n")
        for c, m in zip(cycles, masks):
            f.write(f"{c[0]} {c[1]} {c[2]} {m}\n")
    r = subprocess.run([str(exe), f"+trace={f.name}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES"],
                       capture_output=True, text=True, timeout=600, cwd=exe.parent)
    os.unlink(f.name)
    out = r.stdout + r.stderr
    m = re.search(r"VERDICT (\w+) (.*)", out)
    if not m:
        return {"verdict": "HARNESS_ERROR"}
    res = {"verdict": m.group(1)}
    for kv in m.group(2).split():
        k, v = kv.split("="); res[k] = int(v)
    res["reports"] = [l for l in out.splitlines() if l.startswith(("CHECKER_REPORT", "HARNESS_REPORT"))]
    return res


def run_items(version, tr):
    """pwm_checker_model.run() with the master port's `synced` flag kept per item."""
    cfg, rows = C._normalise(tr, None, version, True)
    ck = (C.MasterChecker if version == "master" else C.EarlgreyChecker)(cfg, csr_update_skip=True)
    items = []
    for k, s in enumerate(rows):
        sync_before = bool(getattr(ck, "sync", 0))
        r = ck.step(s)
        if r is not None:
            rec = dict(r["item"]); rec.update(cycle=k, action=r["action"], exp=r["exp"], synced=bool(r.get("synced")),
                                              sync_before=sync_before)
            items.append(rec)
    return ck.err, items


def tl_times(tr):
    cy = tr.cycles
    if not cy or len(cy[0]) < 6:
        return None, None
    ca = next((i for i, c in enumerate(cy) if c[5]), None)
    ea = next((i for i, c in enumerate(cy) if c[4]), None)
    return ca, ea


def alt_phase_legal(tr, version):
    """PHASE_DELAY values (MSB field) other than the configured one under which the trace is legal."""
    sh = 15 - tr.cfg["dc_resn"]
    n = 1 << (tr.cfg["dc_resn"] + 1)
    if n > 64:
        return []
    r0, ok = tr.cfg["phase_delay"] >> sh, []
    for r in range(n):
        if r == r0:
            continue
        t2 = tr.copy(); t2.cfg["phase_delay"] = r << sh
        if not judge_all(t2, version)[0]:
            ok.append(r << sh)
    return ok


def analyse(tr, version, path, replay=True, alt=True):
    cy = tr.cycles
    perm, t_viol, odet = judge_all(tr, version)
    silent = odet["doc"]["silent"]
    rej, items = run_items(version, tr)
    ca, ea = tl_times(tr)
    if ea is None:
        ea = len(cy)                  # PWM_EN is never written: place the write beyond the trace
    acts = {}
    for it in items:
        acts[it["action"]] = acts.get(it["action"], 0) + 1
    n_cmp_py = sum(1 for it in items if it["action"] in ("compared", "ERROR", "FATAL"))
    tags = []
    cov = None
    if t_viol is not None:
        # monitor sampling window
        if version == "eg":
            mon_from = ea
        else:
            mon_from = next((i for i, c in enumerate(cy) if c[1] and ca is not None and i >= ca), None)
        if mon_from is None or t_viol < mon_from:
            tags.append("UNOBSERVED")
        if version == "master":
            k0 = next((i for i, c in enumerate(cy) if c[0]), None)
            honest = [int(i == k0) for i in range(len(cy))]
            if [c[1] for c in cy] != honest:
                tags.append("START")                # start_cntr is not the first cycle of cntr_en
        if version == "eg" and tr.cfg["blink_x"] == 0:
            tags.append("BLINKX0")
        if tr.cfg["dc_a"] == 0x7fff and tr.cfg["dc_b"] == 0x7fff:
            tags.append("RESETDC")
        if alt and alt_phase_legal(tr, version):
            tags.append("PHASE")
        def carries(it):   # an idle-branch item emitted in the violation cycle describes earlier cycles
            c, inv = it["cycle"], tr.cfg["invert"]
            edge = cy[c][2] != inv and (c == 0 or cy[c - 1][2] == inv)
            return c > t_viol or (c == t_viol and edge)
        k = next((j for j, it in enumerate(items) if carries(it)), None)
        def edge_item(it):
            c, inv = it["cycle"], tr.cfg["invert"]
            return cy[c][2] != inv and (c == 0 or cy[c - 1][2] == inv)
        if k is None:
            tags.append("SILENT")
        else:
            it = items[k]; e = it["exp"]
            cov = dict(index=k, cycle=it["cycle"], action=it["action"], period=it["period"],
                       active=it["active_cnt"], inactive=it["inactive_cnt"], phase=it["phase"],
                       exp_period=e["period"], exp_active=e["active_cnt"], exp_phase=e["phase"])
            a = it["action"]
            if a == "ignored(start)": tags.append("STARTWIN")
            elif a == "ignored(filter)":
                tags.append("PERIOD" if it["period"] != e["period"] else "DC0")
            elif a == "ignored(state_change)": tags.append("SETTLEWIN")
            elif a == "ignored": tags.append("IGNORED")
            elif a == "compared" and version == "master":
                inv, c = tr.cfg["invert"], it["cycle"]
                # sub-classes of a compared-and-matched covering item (master)
                if c >= 1 and cy[c][2] != inv and cy[c - 1][2] != inv:
                    tags.append("FULLCYCLE")        # item emitted by the monitor's idle branch, pin active
                elif (edge_item(it) and not any(edge_item(x) for x in items[:k])) or \
                        (cy[t_viol][2] != inv and (t_viol == 0 or not cy[t_viol - 1][3])):
                    tags.append("FIRSTACT")         # first rising-edge item, or pin active while en_p = 0
                elif tr.cfg["blink_en"] and not it["sync_before"]:
                    tags.append("RESYNC")           # compared while the scoreboard is not yet synchronised
                else:
                    tags.append("COMPARED")
            elif a == "compared": tags.append("COMPARED")
            else: tags.append(a)
    rec = dict(trace=str(path), version=version, cycles=len(cy), cfg=dict(tr.cfg),
               oracle_spec=perm, oracle_silent=silent, first_viol=t_viol, oracle_sets=odet,
               py_checker_rejects=bool(rej), py_items=len(items), py_compared=n_cmp_py, py_actions=acts,
               cfg_at=ca, pwm_en_at=ea, covering_item=cov, tags=tags, cls=tags[0] if tags else None)
    reasons = []
    if not perm: reasons.append("oracle reports no specification violation under every parameter set")
    bc, breqs = baseline_clean(tr, version)
    rec["rtl_baseline_clean"] = bc; rec["rtl_baseline_reqs"] = breqs
    if bc is False: reasons.append("unmodified RTL in this configuration is not oracle-clean: " + ",".join(breqs[:4]))
    if rej: reasons.append("Python checker port rejects")
    if replay:
        skip = tr.cfg["dc_a"] == 0x7fff and tr.cfg["dc_b"] == 0x7fff
        if skip:   # the port models the skipped DUTY_CYCLE write; the replay must do the same
            rec["replay_with_duty_write"] = R.run(str(path), version, pwm_en_at=ea, cfg_at=ca)["verdict"]
            r = replay_skip_duty(str(path), version, ea, ca)
            rec["replay_mode"] = "DUTY_CYCLE write omitted (csr_update skip)"
        else:
            r = R.run(str(path), version, pwm_en_at=ea, cfg_at=ca)
        rec["replay"] = {k: r.get(k) for k in ("verdict", "n_items", "n_compared", "n_matched",
                                                "n_ignored", "n_checker_err", "completed")}
        rec["replay"]["reports"] = r.get("reports", [])[:3]
        if r["verdict"] != "ACCEPT": reasons.append("real UVM classes: " + r["verdict"])
        elif not r.get("completed", 1): reasons.append("replay did not complete")
        else:
            if r.get("n_items") != len(items): reasons.append(f"n_items real {r.get('n_items')} != port {len(items)}")
            if r.get("n_compared") != n_cmp_py: reasons.append(f"n_compared real {r.get('n_compared')} != port {n_cmp_py}")
        rec["vacuous"] = (r.get("n_compared") == 0)
    else:
        reasons.append("not replayed")
    rec["status"] = "CONFIRMED" if not reasons else ("INCONSISTENT: " + "; ".join(reasons))
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="+"); ap.add_argument("version", choices=["eg", "master"])
    ap.add_argument("--out"); ap.add_argument("--no-replay", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    out = []
    for src in a.src:
        p = pathlib.Path(src)
        if p.is_dir():
            files = []
            for vcd in sorted(glob.glob(f"{p}/engine_0/trace*.vcd")):
                txt = pathlib.Path(vcd).with_suffix(".txt")
                tr, samples = V.convert(vcd)
                # The cover statement is clocked: it is evaluated on the values of the step before
                # the last one. The last step is unconstrained by the query and is dropped.
                tr.cycles = tr.cycles[:-1]; samples = samples[:-1]
                T.write(txt, tr)
                files.append((txt, tr, samples))
        else:
            files = [(p, T.read(p), None)]
        for txt, tr, samples in files:
            if a.out:
                dst = pathlib.Path(f"{a.out}_{txt.stem}.txt") if p.is_dir() else txt
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst != txt: shutil.copyfile(txt, dst)
                txt = dst
            rec = analyse(tr, a.version, txt, replay=not a.no_replay)
            try: rec["trace"] = str(pathlib.Path(rec["trace"]).resolve().relative_to(ROOT))
            except ValueError: pass
            if samples:
                rec["sv_spec_viol"] = samples[-1].get("spec_viol"); rec["sv_chk_err"] = samples[-1].get("chk_err")
                if (rec["sv_spec_viol"] != 1 or rec["sv_chk_err"] != 0) and rec["status"] == "CONFIRMED":
                    rec["status"] = "INCONSISTENT: SV models at the last step do not show spec_viol && !chk_err"
            out.append(rec)
            rp = rec.get("replay", {})
            print(f"{rec['trace']}: {rec['status']}  class={rec['cls']} tags={rec['tags']} viol={rec['oracle_spec'][:4]}@{rec['first_viol']} "
                  f"py_items={rec['py_items']} py_cmp={rec['py_compared']} replay={rp.get('verdict')} "
                  f"n_items={rp.get('n_items')} n_compared={rp.get('n_compared')}")
            if not a.quiet:
                print("   cfg", {k: (hex(v) if v > 9 else v) for k, v in tr.cfg.items()}, "cfg_at", rec["cfg_at"], "pwm_en_at", rec["pwm_en_at"])
                print("   covering", rec["covering_item"], rec["py_actions"])
                print("   " + T.show(tr).replace("\n", "\n   "))
    if a.out:
        pathlib.Path(a.out + "_witnesses.json").write_text(json.dumps(out, indent=1))
    return 0 if all(r["status"] == "CONFIRMED" for r in out) else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""ESCAPE corpus: re-label a stored pilot at label revision 3 without simulating its runs again.

  relabel.py SRC_NAME DST_NAME [--campaign NAME ...] [--no-init-control]

Reads <data dir>/SRC_NAME/<campaign>/ and writes <data dir>/DST_NAME/<campaign>/ (the source is
never modified). From the stored traces and the stored per-item decisions of the real classes it
recomputes, per distinct (configuration, trace): the violating lines and whether one is carried by
a matched item (PWM; C1), the relation to the baseline trace and the M-SUBBEAT tag (C4), the
PATTGEN item decisions from the stored counters (C3). The only simulation is the initial-value
control (C5): each mutant is rebuilt, one short run finds the registers that are uninitialised at
reset release, and a mutant that has such registers is simulated over its configurations with a
seeded random value deposited on them (two seeds); a run whose trace differs from the stored one
is flagged init_dependent. One process; nothing is replayed and no oracle verdict is recomputed
except the per-line violation analysis.
"""
from __future__ import annotations
import argparse, json, pathlib, shutil, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scale_lib as SL, gen_src, gen_yosys, label as LB  # noqa: E402
import campaign as CP  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("--campaign", nargs="*")
    ap.add_argument("--no-init-control", action="store_true")
    a = ap.parse_args()
    root = SL.data_dir() / a.src
    for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "campaign.json").exists()):
        if a.campaign and d.name not in a.campaign:
            continue
        out = SL.data_dir() / a.dst / d.name
        if (out / "campaign.json").exists():
            print(json.dumps(dict(campaign=d.name, skipped="already re-labelled"))); continue
        t0 = time.time()
        meta = json.loads((d / "campaign.json").read_text())
        ip = SL.make_ip(meta["ip"], meta["version"])
        configs = json.loads((d / "configs.json").read_text())
        ci = {c["id"]: i for i, c in enumerate(configs)}
        runs = SL.read_jsonl_gz(d / "runs.jsonl.gz")
        traces = SL.read_jsonl_gz(d / "traces.jsonl.gz")
        muts = [json.loads(l) for l in (d / "mutants.jsonl").read_text().splitlines() if l.strip()]
        tr = {(t["cfg_id"], t["sha256"]): t for t in traces}
        cyc = {k: ip.unpack(t["body"]) for k, t in tr.items()}
        base = {r["cfg_id"]: r for r in runs if r["design"] == "base"}
        by_m = {}
        for r in runs:
            by_m.setdefault(r["design"], {})[r["cfg_id"]] = r

        # ---- initial-value control (the only simulation)
        init = {}
        if not a.no_init_control:
            work = SL.ROOT / f"build/scale_{a.dst}" / d.name
            shutil.rmtree(work, ignore_errors=True); (work / "src").mkdir(parents=True)
            paths, hashes = {}, {}
            for n, p0 in ip.source_paths().items():
                shutil.copy2(p0, work / "src" / n); paths[n] = work / "src" / n; hashes[n] = SL.sha256_file(paths[n])
            assert all(meta["source_sha256"].get(n) == h for n, h in hashes.items() if n in meta["source_sha256"]), "sources changed"
            ip.use_snapshot(work / "src", hashes)
            in_lines = [ip.sim_line(c) for c in configs]
            ok, msg = CP.sv2v_flat(ip, paths, work / "base_flat.v"); assert ok, msg
            ok, msg = SL.compile_sim([work / "base_flat.v"] + ip.extra_verilog(), ip.tb, work / "base_sim"); assert ok, msg
            base_x = SL.x_state_at_release(work / "base_sim", in_lines[0], work / "xp_base")
            assert base_x is not None
            gen = meta["generator"]
            text = {}
            if gen == "src":
                g, _, _ = gen_src.generate({n: paths[n] for n in ip.mutable}, 10 ** 6, meta["seed"])
                text = {m["id"]: m for m in g}
            elif gen == "yosys":
                mods = SL.split_modules((work / "base_flat.v").read_text())
                wrap_text, chparam = gen_yosys.strip_params(mods[ip.top_wrap], ip.dut_top)
                (work / "wrap.v").write_text(wrap_text + "\n")
                (work / "dut.v").write_text("\n".join(t for n, t in mods.items() if n != ip.top_wrap) + "\n")
                import re
                ok, msg = gen_yosys.make("dut.v", ip.dut_top, None, work / "identity.v", work, "mk_identity", chparam); assert ok, msg
                have = set(re.findall(r"^module\s+(\S+?)\s*[(;]", (work / "identity.v").read_text(), re.M))
                (work / "aux.v").write_text("\n".join(t for n, t in mods.items() if n != ip.top_wrap and n not in have) + "\n")
            for m in muts:
                if m["n_runs"] == 0:
                    continue
                md = work / "m"; shutil.rmtree(md, ignore_errors=True); md.mkdir()
                if gen == "yosys":
                    ok, msg = gen_yosys.make("dut.v", ip.dut_top, m["command"], md / "mut.v", work, "mk", chparam)
                    srcs = [work / "wrap.v", work / "aux.v", md / "mut.v"]
                else:
                    p2 = dict(paths)
                    if gen == "src":
                        g = text[m["id"]]
                        assert g["source_sha256"] == m["source_sha256"], "regenerated mutant differs from the stored one"
                        (md / g["file"]).write_text(g["_text"]); p2[g["file"]] = md / g["file"]
                    else:
                        for f in ip.planted_dir(m["id"]).glob("*.sv"):
                            shutil.copy2(f, md / f.name); p2[f.name] = md / f.name
                    ok, msg = CP.sv2v_flat(ip, p2, md / "flat.v")
                    srcs = [md / "flat.v"]
                    if ok and m.get("netlist_sha256"):
                        m["netlist_regenerated_equal"] = SL.sha256_file(md / "flat.v") == m["netlist_sha256"]
                assert ok, msg
                srcs = srcs + ip.extra_verilog()
                ok, msg = SL.compile_sim(srcs, ip.tb, md / "sim"); assert ok, msg
                xs = SL.x_state_at_release(md / "sim", in_lines[0], md / "xp")
                if xs is None:
                    init[m["id"]] = (dict(probe="failed"), {c["id"]: True for c in configs}); continue
                regs = {k: v for k, v in xs.items() if k not in base_x and v[1] == "reg"}
                info = dict(probe="ok", uninitialised_registers=len(regs), names=sorted(regs)[:6], runs_dependent=0)
                dep = {c["id"]: False for c in configs}
                if regs:
                    for seed in (0, 1):                     # a random value and its complement
                        (md / f"dep{seed}.v").write_text(SL.deposit_module(regs, m["id"], complement=bool(seed)))
                        ok2, msg2 = SL.compile_sim(srcs + [md / f"dep{seed}.v"], ip.tb, md / f"sim{seed}")
                        if not ok2:
                            info["deposit"] = "compile failed: " + SL.sanitize(msg2)[-120:]; dep = {c["id"]: True for c in configs}; break
                        raw, _ = SL.run_sim_isolated(md / f"sim{seed}", in_lines, md, None, timeout=120, tag=f"d{seed}_")
                        for c, lines in zip(configs, raw):
                            got, _ = ip.parse(lines, c)
                            r = by_m[m["id"]][c["id"]]
                            stored = cyc.get((c["id"], r["trace_sha256"])) if r["trace_sha256"] else None
                            if stored is not None and (got is None or [tuple(x) for x in got] != [tuple(x) for x in stored]):
                                dep[c["id"]] = True
                    info["runs_dependent"] = sum(dep.values())
                init[m["id"]] = (info, dep)
            shutil.rmtree(work, ignore_errors=True)

        # ---- per distinct trace: analysis from stored data
        real_of, orc_of = {}, {}
        for r in runs:
            if r["trace_sha256"]:
                real_of.setdefault((r["cfg_id"], r["trace_sha256"]), r["real"]); orc_of.setdefault((r["cfg_id"], r["trace_sha256"]), r["oracle"])
        ana = {}
        for k, t in tr.items():
            c = configs[ci[k[0]]]
            real = dict(real_of[k])
            if meta["ip"] == "pattgen":                      # C3: decisions from the stored counters
                nc, nm = real.get("n_compared") or 0, real.get("n_matched") or 0
                t["real_items"] = [[it[0], ("M" if j < nm else "X") if j < nc else "-"] for j, it in enumerate(t["real_items"])]
                t["real_items_consistent"] = bool(nc <= len(t["real_items"]) and nm <= nc and (nc <= 1 or nm in (0, nc)))
            real["items"] = t["real_items"]; real["items_consistent"] = t.get("real_items_consistent")
            o = orc_of[k]
            mv = (None, None, None)
            if o["spec_viol"] and real["verdict"] == "ACCEPT" and real["items_consistent"]:
                mv = ip.matched_violation(c, cyc[k], real)
            t["n_violating_lines"], t["n_violating_lines_under_matched_item"] = mv[1], mv[2]
            b = base[k[0]]
            rel = ip.relation(c, cyc[k], cyc[(k[0], b["trace_sha256"])]) if k[1] != b["trace_sha256"] else dict(kind=None, shift=None)
            ana[k] = (mv[0], rel, bool(rel["kind"] and ip.subbeat(c, rel)))

        # ---- records
        new_runs, base_new = [], {}
        for r in runs:
            r = dict(r); r["flags"] = dict(r["flags"]); r["previous_label"] = r["label"]
            if r["trace_sha256"]:
                mvf, rel, sb = ana[(r["cfg_id"], r["trace_sha256"])]
                r["matched_violation"], r["relation"] = mvf, rel
                r["flags"]["subbeat"] = sb
                r["flags"]["init_dependent"] = bool(r["design"] in init and init[r["design"]][1].get(r["cfg_id"]))
            else:
                r["matched_violation"] = None
            if r["design"] == "base":
                r["label"] = LB.label(r, None); base_new[r["cfg_id"]] = r
            new_runs.append(r)
        for r in new_runs:
            if r["design"] != "base":
                r["label"] = LB.label(r, base_new[r["cfg_id"]])
                r["baseline"] = dict(r["baseline"], label=base_new[r["cfg_id"]]["label"]) if "baseline" in r else r.get("baseline")
        out.mkdir(parents=True, exist_ok=True)
        SL.write_jsonl_gz(out / "runs.jsonl.gz", new_runs)
        SL.write_jsonl_gz(out / "traces.jsonl.gz", traces)
        by_d = {}
        for r in new_runs:
            by_d.setdefault(r["design"], []).append(r)
        with open(out / "mutants.jsonl", "w") as f:
            for m in muts:
                m = dict(m); rs = by_d.get(m["id"], [])
                m["labels"] = {}
                for r in rs:
                    m["labels"][r["label"]] = m["labels"].get(r["label"], 0) + 1
                if m["id"] in init:
                    m["init_probe"] = init[m["id"]][0]
                f.write(json.dumps(m, sort_keys=True) + "\n")
        shutil.copy2(d / "configs.json", out / "configs.json")
        meta2 = dict(meta, name=a.dst, label_revision=LB.REVISION, relabelled_from=a.src,
                     relabel=dict(simulation="initial-value control only" if not a.no_init_control else "none",
                                  wall_seconds=round(time.time() - t0, 1), pipeline_code=SL.code_hashes()),
                     initial_value_control=None if a.no_init_control else "x-state probe at reset release; deposit of a seeded random value and of its complement",
                     files={f.name: dict(sha256=SL.sha256_file(f), bytes=f.stat().st_size) for f in sorted(out.iterdir()) if f.name != "campaign.json"})
        (out / "campaign.json").write_text(json.dumps(meta2, indent=1, sort_keys=True))
        lab, ch = {}, 0
        for r in new_runs:
            lab[r["label"]] = lab.get(r["label"], 0) + 1
        nd = sum(1 for i in init.values() if i[0].get("uninitialised_registers"))
        print(json.dumps(dict(campaign=d.name, records=len(new_runs), labels=dict(sorted(lab.items())), mutants_with_uninitialised_registers=nd,
                              runs_init_dependent=sum(r["flags"].get("init_dependent", False) for r in new_runs),
                              wall_s=round(time.time() - t0, 1))), flush=True)


if __name__ == "__main__":
    main()

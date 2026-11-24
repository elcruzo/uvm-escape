#!/usr/bin/env python3
"""ESCAPE corpus: independent re-derivation of a random sample of labels (docs/SCALE_PLAN.md, item 8).

  rederive.py NAME --ip pwm|pattgen [--version master] [--n 30] [--seed 7] [--out FILE]

For each sampled run the label is derived again from the stored mutant description and the stored
configuration, along a path that shares no code with the pipeline (campaign.py, scale_lib.py,
label.py), with one stated exception (item 2, Yosys mutants):

  1. Integrity: the stored trace body is unpacked, written with the repository's trace module
     (tools/trace.py, tools/pattgen_trace.py) and its sha256 compared with the record.
  2. Simulation with a different simulator and, for source-level and planted mutants, a different
     front end: Verilator on the original SystemVerilog with the mutated line (pipeline: sv2v
     translation simulated by Icarus Verilog). Yosys mutants: the stored `mutate` command is run
     again (tools/scale/gen_yosys.py, shared) and the netlist is simulated with Verilator.
     The baseline trace comes from the audited runners rtl_harness/run_rtl.py and
     rtl_harness/pattgen/run_rtl.py (command line, private --out file).
  3. Oracle: spec/pwm_spec_model.py or spec_pattgen/pattgen_spec_model.py, called directly.
  4. Real classes: the audited command-line replays harness/replay/replay.py and
     harness/replay_pattgen/replay.py (the owners' binaries, not the pipeline's copies).
  5. Label: the decision table of docs/SCALE_PLAN.md, Section 5.4 (label revision 2), written out here separately.

A run whose record is `excluded:invalid` because of x or z on an observed signal cannot be
re-derived with a two-state simulator; it is counted separately ("not re-derivable").
The sample: stratified by stored label (equal allocation, remainder uniform), seeded.
Scratch: build/scale_rederive_<NAME>/ (private).
"""
from __future__ import annotations
import argparse, collections, gzip, hashlib, json, os, pathlib, random, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv/bin/python")
OT = ROOT / "third_party/opentitan"


def jl(p):
    with gzip.open(p, "rt") as f:
        return [json.loads(l) for l in f if l.strip()]


def sh(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)


def unpack_body(body):
    return [tuple((int(ch, 16) >> s) & 1 for s in (3, 2, 1, 0)) for ch in body]


# ---------------------------------------------------------------------------------------------
class Pwm:
    def __init__(self, version, scratch):
        self.v, self.scratch = version, scratch
        sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "spec"), str(ROOT / "checker_models")]
        import trace as T, pwm_spec_model as S, pwm_checker_model as C
        self.T, self.S, self.C = T, S, C
        self.rtl = ROOT / "build/ipgen/pwm/rtl" if version == "master" else ROOT / "artifacts/opentitan_pwm/earlgrey_1.0.0/rtl"
        self.files = ["pwm_reg_pkg.sv", "pwm_chan.sv", "pwm_core.sv"]
        self.planted = ROOT / "rtl_harness/mutants"
        self.wrap_sv, self.tb_sv = ROOT / "rtl_harness/pwm_rtl_wrap.sv", ROOT / "rtl_harness/trace_tb.sv"
        self.top_wrap, self.dut_top = "pwm_rtl_wrap", "pwm_core"
        self.sv2v = ["sv2v", "-DSYNTHESIS", "-DSTART_CNTR_PATH=u_core.clr_phase_cntr", f"-I{OT}/hw/ip/prim/rtl"] + \
                    [str(self.rtl / f) for f in self.files] + [str(self.wrap_sv), "--top", self.top_wrap]

    def trace(self, c, cyc):
        cfg = dict(self.T.CFG_DEFAULT); cfg.update(c["cfg"])
        return self.T.Trace(cfg, cyc)

    def text(self, c, cyc):
        p = self.scratch / "canon.txt"; self.T.write(p, self.trace(c, cyc)); return p.read_text()

    def verilate(self, mdir, srcs, defines=()):
        return sh(["verilator", "--binary", "--timing", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNOPTFLAT", "--top-module", "trace_tb",
                   "-Mdir", mdir, "-o", "trace_tb", f"-I{OT}/hw/ip/prim/rtl"] + list(srcs) + [self.tb_sv])

    def sv_sources(self, override):
        return [override.get(f, self.rtl / f) for f in self.files] + [self.wrap_sv]

    def run_exe(self, exe, c, out):
        cfg = dict(self.T.CFG_DEFAULT); cfg.update(c["cfg"]); s = c["sched"]
        r = sh([exe] + [f"+{k}={v}" for k, v in cfg.items()] +
               [f"+n_cycles={c['n_cycles']}", f"+cntr_en_at={s['cntr_en_at']}", f"+en_wr_at={s['en_wr_at']}", f"+out={out}"], timeout=600)
        return [tuple(x) for x in self.T.read(out).cycles]

    def baseline(self, c, out):
        s = c["sched"]
        r = sh([PY, ROOT / "rtl_harness/run_rtl.py", "--out", out, "--variant", self.v, "--n-cycles", c["n_cycles"],
                "--cntr-en-at", s["cntr_en_at"], "--en-wr-at", s["en_wr_at"]] + [f"{k}={v}" for k, v in c["cfg"].items()])
        assert r.returncode == 0, r.stderr[-500:]
        return [tuple(x) for x in self.T.read(out).cycles]

    def oracle(self, c, cyc):
        """-> (violates under every parameter set, requirement ids, first violation line, silent ids, calibrated clean)."""
        tr = self.trace(c, cyc)
        sets = [{}] if self.v == "master" else [{}, dict(LAT=1, EN_LAT=0)]
        res = [self.S.judge_trace(tr, **p) for p in sets]
        viol = all(r[0] for r in res)
        common = [q for q in res[0][0] if all(q in r[0] for r in res)] or res[0][0]
        cal = self.S.judge_trace(tr, **sets[-1])
        return viol, (common if viol else []), (max(r[2] for r in res) if viol else None), cal[1], not cal[0]

    def replay(self, c, cyc, path):
        self.T.write(path, self.trace(c, cyc)); s = c["sched"]
        r = sh([PY, ROOT / "harness/replay/replay.py", path, "--version", self.v, "--pwm-en-at", s["en_wr_at"] - s["lead"],
                "--cfg-at", s["cntr_en_at"] - s["lead"], "--items", "--verbose"], timeout=900)
        j = json.loads(r.stdout)
        dec, cur = [], None            # per-item decisions from the real scoreboard's own messages
        for l in j.get("log", "").splitlines():
            if l.startswith("ITEM "):
                cur = [int(re.search(r"cycle=(\d+)", l).group(1)), "-"]; dec.append(cur)
            elif cur is not None and cur[1] == "-":
                cur[1] = "X" if "did not MATCH" in l else "M" if "] MATCHED" in l else "I" if "IGNORED EXPECTATION" in l else "-"
        return dict(verdict=j["verdict"], n_items=j.get("n_items"), n_compared=j.get("n_compared"), order_ok=True, dec=dec)

    def covering(self, c, cyc, first, rp):
        inv = c["cfg"]["invert"]
        tail = []
        for k, d in rp["dec"]:
            rising = cyc[k][2] != inv and (k == 0 or cyc[k - 1][2] == inv)
            if k > first or (k == first and rising):
                tail.append(d)
        if not any(d in ("M", "X") for d in tail):
            return "none"
        return "covering" if tail[0] in ("M", "X") else "later"

    def race(self, c, cyc):
        return False

    def bench_timeout(self, c, cyc):
        return False

    def matched(self, c, cyc, rp):
        """Is some violating line carried by a matched item? Violating lines: the lines the oracle
        reports as first violation when the trace is judged again from a copy in which every
        earlier violating line is replaced by the value all surviving readings agree on is not
        available from the oracle's interface; this script therefore repeats the elimination loop
        of spec/pwm_spec_model.judge (non-strict) and intersects over the parameter sets."""
        S = self.S
        sets = [{}] if self.v == "master" else [{}, dict(LAT=1, EN_LAT=0)]
        cfg0 = dict(self.T.CFG_DEFAULT); cfg0.update(c["cfg"])
        ce, pw, en = [x[0] for x in cyc], [x[2] for x in cyc], [x[3] for x in cyc]
        bad_all = None
        for prm in sets:
            p = S._cfg(dict(cfg0, **prm)); st = S.stream(p, ce, en); hm = S.hyp_mask(p)
            alive = [(j, h) for j in range(p["LAT_MAX"] - p["LAT_MIN"] + 1) for h in range(S.NH) if hm[h]]
            bad = set()
            for t in range(len(ce)):
                keep = [(j, h) for (j, h) in alive if t - j < 0 or not st[t - j]["s"][h][0] or st[t - j]["s"][h][1] == pw[t]]
                if keep:
                    alive = keep
                else:
                    bad.add(t)
            bad_all = bad if bad_all is None else bad_all & bad
        inv = c["cfg"]["invert"]
        for t in sorted(bad_all):
            rising = cyc[t][2] != inv and (t == 0 or cyc[t - 1][2] == inv)
            carrier = next((d for k, d in rp["dec"] if k > t or (k == t and rising)), None)
            if carrier == "M":
                return True
        return False

    def subbeat(self, c, cyc, base):
        """Pin equal to the baseline pin delayed by one clock (or early by P - 1) from one pulse
        period after PWM_EN + 2, the three other columns equal, CLK_DIV >= 1."""
        if c["cfg"]["clk_div"] < 1 or any((a[0], a[1], a[3]) != (b[0], b[1], b[3]) for a, b in zip(cyc, base)):
            return False
        P = (c["cfg"]["clk_div"] + 1) << (c["cfg"]["dc_resn"] + 1)
        e = c["sched"]["en_wr_at"] + 2
        pm, pb, n, lo = [x[2] for x in cyc], [x[2] for x in base], len(cyc), e + P
        if pm[e:] == pb[e:] or lo >= n:
            return False
        for d in range(1, P):                       # the smallest delay decides, as in the pipeline
            if all(pm[i] == pb[i - d] for i in range(lo, n)):
                return d == 1
        for k in range(1, P):
            if lo < n - k and all(pm[i] == pb[i + k] for i in range(lo, n - k)):
                return P - k == 1
        return False


class Pattgen:
    def __init__(self, version, scratch):
        self.v, self.scratch = version, scratch
        sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "spec_pattgen"), str(ROOT / "rtl_harness/pattgen")]
        import pattgen_trace as PT, pattgen_spec_model as S, run_rtl as RR
        self.PT, self.S, self.RR = PT, S, RR
        self.srcs, self.defines, self.incdir = RR.sources(version)       # ordered; the last entry is the wrapper
        self.planted = ROOT / "rtl_harness/pattgen/mutants"
        self.tb_sv = ROOT / "rtl_harness/pattgen/trace_tb.sv"
        self.top_wrap, self.dut_top = "pattgen_rtl_wrap", "pattgen_core"
        self.sv2v = ["sv2v", "-DSYNTHESIS"] + [f"-D{d}" for d in self.defines] + [f"-I{self.incdir}"] + [str(s) for s in self.srcs] + ["--top", self.top_wrap]

    def trace(self, c, cyc):
        cfg = dict(self.PT.CFG_DEFAULT); cfg.update(c["cfg"])
        return self.PT.Trace(cfg, cyc)

    def text(self, c, cyc):
        return self.PT.dumps(self.trace(c, cyc))

    def verilate(self, mdir, srcs, defines=()):
        return sh(["verilator", "--binary", "--timing", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNOPTFLAT", "--top-module", "trace_tb",
                   "-Mdir", mdir, "-o", "trace_tb", f"-I{self.incdir}"] + [f"-D{d}" for d in self.defines] + list(srcs) + [self.tb_sv])

    def sv_sources(self, override):
        return [override.get(p.name, p) for p in self.srcs]

    def run_exe(self, exe, c, out):
        g, s = c["cfg"], c["sched"]
        sh([exe] + [f"+{k}={g[k]}" for k in self.PT.CFG_KEYS if k != "data"] + [f"+data={g['data']:x}", f"+n_cycles={c['n_cycles']}",
           f"+en_at={s['en_at']}", f"+clr_lag={s['clr_lag']}", f"+dis_lag={s['dis_lag']}", f"+out={out}"], timeout=600)
        return [tuple(int(x) for x in l.split()) for l in pathlib.Path(out).read_text().splitlines() if l.strip()]

    def baseline(self, c, out):
        g, s = c["cfg"], c["sched"]
        r = sh([PY, ROOT / "rtl_harness/pattgen/run_rtl.py", "--out", out, "--variant", self.v, "--n-cycles", c["n_cycles"],
                "--en-at", s["en_at"], "--clr-lag", s["clr_lag"], "--dis-lag", s["dis_lag"]] + [f"{k}={v}" for k, v in g.items()])
        assert r.returncode == 0, r.stderr[-500:]
        return [tuple(x) for x in self.PT.read(out).cycles]

    def oracle(self, c, cyc):
        tr = self.trace(c, cyc)
        doc = {"master": "master", "eg": "earlgrey"}[self.v]
        d = self.S.judge(tr.cfg, tr.enable, tr.intr_done, tr.pcl, tr.pda, doc, PREDIV_W=5)
        lb = self.S.judge(tr.cfg, tr.enable, tr.intr_done, tr.pcl, tr.pda, doc, PREDIV_W=5, LAT_OPEN=0)
        return bool(d.req_ids), d.req_ids, d.first_viol, d.silent_ids, not lb.req_ids

    def replay(self, c, cyc, path):
        self.PT.write(path, self.trace(c, cyc))
        r = sh([PY, ROOT / "harness/replay_pattgen/replay.py", path, "--version", self.v, "--agent-cfg-lag", c["sched"]["agent_cfg_lag"], "--items"], timeout=900)
        j = json.loads(r.stdout)
        return dict(verdict=j["verdict"], n_items=j.get("n_items"), n_compared=j.get("n_compared"),
                    order_ok=j.get("sequence_order_ok", True), item_lines=[it["cycle"] for it in j.get("items", [])])

    def covering(self, c, cyc, first, rp):
        nc = rp.get("n_compared") or 0
        tail = [j < nc for j, k in enumerate(rp.get("item_lines") or []) if k >= first]
        if not any(tail):
            return "none"
        return "covering" if tail[0] else "later"

    def matched(self, c, cyc, rp):
        return True          # one item per pattern, compared and matched (covering != "none")

    def subbeat(self, c, cyc, base):
        return False

    def race(self, c, cyc):
        pol = c["cfg"]["polarity"]
        prev = (0, 0, 0, 0)
        for row in cyc:
            sampling = (prev[2] == 1 and row[2] == 0) if pol else (prev[2] == 0 and row[2] == 1)
            if sampling and row[3] != prev[3]:
                return True
            prev = row
        return False

    def bench_timeout(self, c, cyc):
        return not any(r[1] for r in cyc)


# ---------------------------------------------------------------------------------------------
def decide(is_base, activated, own, base):
    """Decision table of docs/SCALE_PLAN.md, Section 5.4 (label revision 3), written separately
    from tools/scale/label.py. own / base: dicts with keys viol, silent, cal_clean, verdict,
    order_ok, race, timeout, cov, matched, subbeat, n_items."""
    def base_label(b):
        if b["verdict"] not in ("ACCEPT", "REJECT"):
            return "excluded:invalid"
        if b["timeout"]:
            return "excluded:bench_timeout"
        if not b["order_ok"]:
            return "excluded:scn_oob"
        if not b["cal_clean"]:
            return "excluded:rtl_spec_violation"
        if b["verdict"] == "ACCEPT":
            return "agreed_legal"
        return "rejected_unflagged" if b["silent"] else "false_alarm_candidate"
    if is_base:
        return base_label(own)
    if not activated:
        return "not_activated"
    bl = base_label(base)
    if bl != "agreed_legal":
        return {"excluded:rtl_spec_violation": "excluded:baseline_unclean", "false_alarm_candidate": "excluded:baseline_rejected",
                "rejected_unflagged": "excluded:baseline_rejected"}.get(bl, "excluded:baseline_excluded")
    if own["verdict"] not in ("ACCEPT", "REJECT"):
        return "excluded:invalid"
    if own["timeout"]:
        return "bench_timeout"
    if not own["order_ok"]:
        return "seq_not_producible"
    if not own["viol"]:
        return {"ACCEPT": "agreed_legal", "REJECT": "rejected_unflagged"}[own["verdict"]]
    if own["subbeat"]:
        return "m_subbeat"
    if own["race"]:
        return "excluded:race_dependent"
    if own["verdict"] == "REJECT":
        return "detected"
    if not own["n_items"]:
        return "accepted_no_item"
    if own["cov"] == "none":
        return "accepted_uncompared"
    return "escape_matched" if own["matched"] else "escape_unmatched"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("--ip", required=True, choices=["pwm", "pattgen"]); ap.add_argument("--version", default="master")
    ap.add_argument("--n", type=int, default=30); ap.add_argument("--seed", default="7"); ap.add_argument("--out")
    a = ap.parse_args()
    data = pathlib.Path(os.environ.get("UVM_ESCAPE_DATA", ROOT.parent / "uvm-escape-data")).resolve() / a.name
    scratch = ROOT / f"build/scale_rederive_{a.name}" / f"{a.ip}_{a.version}"; scratch.mkdir(parents=True, exist_ok=True)
    ip = (Pwm if a.ip == "pwm" else Pattgen)(a.version, scratch)
    pool, cfgs, muts, traces = [], {}, {}, {}
    for d in sorted(data.glob(f"{a.ip}_{a.version}_*")):
        cfgs[d.name] = {c["id"]: c for c in json.loads((d / "configs.json").read_text())}
        muts[d.name] = {m["id"]: m for m in map(json.loads, (d / "mutants.jsonl").read_text().splitlines())}
        traces[d.name] = {(t["cfg_id"], t["sha256"]): t["body"] for t in jl(d / "traces.jsonl.gz")}
        pool += [(d.name, r) for r in jl(d / "runs.jsonl.gz") if r["design"] != "y_identity"]
    rng = random.Random(f"rederive/{a.name}/{a.ip}/{a.version}/{a.seed}")
    by_label = collections.defaultdict(list)
    for x in pool:
        by_label[x[1]["label"]].append(x)
    labels = sorted(by_label)
    quota = max(1, a.n // len(labels))
    pick = []
    for l in labels:
        pick += rng.sample(by_label[l], min(quota, len(by_label[l])))
    rest = [x for x in pool if x not in pick]
    pick += rng.sample(rest, max(0, a.n - len(pick)))
    pick = pick[:a.n]

    built = {}

    def mutant_exe(camp, m):
        key = (camp, m["id"])
        if key in built:
            return built[key]
        md = scratch / "v" / m["id"]; md.mkdir(parents=True, exist_ok=True)
        if m["generator"] == "src":
            src = [p for p in ip.sv_sources({}) if pathlib.Path(p).name == m["file"]][0]
            lines = pathlib.Path(src).read_text().split("\n")
            old = lines[m["line"] - 1]
            assert old.strip() == m["original"], "stored original line does not match the source"
            lines[m["line"] - 1] = old[:len(old) - len(old.lstrip())] + m["mutated"]
            text = "\n".join(lines)
            sha_ok = hashlib.sha256(text.encode()).hexdigest() == m["source_sha256"]
            (md / m["file"]).write_text(text)
            r = ip.verilate(md / "obj", ip.sv_sources({m["file"]: md / m["file"]}))
        elif m["generator"] == "planted":
            ov = {f.name: f for f in (ip.planted / m["id"]).glob("*.sv")}
            sha_ok = True
            r = ip.verilate(md / "obj", ip.sv_sources(ov))
        else:  # yosys
            sys.path.insert(0, str(ROOT / "tools/scale"))
            import gen_yosys
            flat = sh(ip.sv2v).stdout
            mods = {x.group(2): x.group(1) for x in re.finditer(r"(^module\s+(\S+?)\s*[#(;].*?^endmodule)", flat, re.S | re.M)}
            wrap, chp = gen_yosys.strip_params(mods[ip.top_wrap], ip.dut_top)
            (md / "wrap.v").write_text(wrap + "\n")
            (md / "dut.v").write_text("\n".join(t for n, t in mods.items() if n != ip.top_wrap) + "\n")
            ok, msg = gen_yosys.make("dut.v", ip.dut_top, m["command"], md / "mut.v", md, "mk", chp)
            assert ok, msg
            have = set(re.findall(r"^module\s+(\S+?)\s*[(;]", (md / "mut.v").read_text(), re.M))
            (md / "aux.v").write_text("\n".join(t for n, t in mods.items() if n != ip.top_wrap and n not in have) + "\n")
            sha_ok = True
            r = ip.verilate(md / "obj", [md / "wrap.v", md / "aux.v", md / "mut.v"])
        exe = md / "obj/trace_tb"
        built[key] = (exe if exe.exists() else None, sha_ok, (r.stdout + r.stderr)[-300:])
        return built[key]

    rows = []
    for j, (camp, r) in enumerate(pick):
        c = cfgs[camp][r["cfg_id"]]
        row = dict(campaign=camp, run_id=r["run_id"], stored_label=r["label"])
        try:
            if r["trace_sha256"] is None or r["flags"].get("init_dependent"):
                row.update(status="not re-derivable", note=f"record invalid: {r['invalid'] or 'trace depends on an uninitialised register'}")
                rows.append(row); continue
            stored = unpack_body(traces[camp][(r["cfg_id"], r["trace_sha256"])])
            row["integrity_sha256"] = hashlib.sha256(ip.text(c, stored).encode()).hexdigest() == r["trace_sha256"]
            base_cyc = ip.baseline(c, scratch / f"b{j}.txt")
            if r["design"] == "base":
                cyc = base_cyc
            else:
                exe, sha_ok, msg = mutant_exe(camp, muts[camp][r["design"]])
                row["mutant_source_sha256_match"] = sha_ok
                if exe is None:
                    row.update(status="verilator build failed", note=msg); rows.append(row); continue
                cyc = ip.run_exe(exe, c, scratch / f"m{j}.txt")
            row["trace_match"] = (cyc == stored)

            def facts(cy, tag):
                viol, reqs, first, silent, cal = ip.oracle(c, cy)
                rp = ip.replay(c, cy, scratch / f"{tag}{j}.trace.txt")
                acc = viol and rp["verdict"] == "ACCEPT"
                cmpv = ip.covering(c, cy, first, rp) if acc else None
                mt = ip.matched(c, cy, rp) if acc and cmpv != "none" and rp.get("n_items") else None
                sbt = ip.subbeat(c, cy, base_cyc) if cy is not base_cyc and cy != base_cyc else False
                return dict(viol=viol, reqs=reqs, first=first, silent=bool(silent), cal_clean=cal, verdict=rp["verdict"],
                            order_ok=rp["order_ok"], race=ip.race(c, cy), timeout=ip.bench_timeout(c, cy), cov=cmpv,
                            matched=mt, subbeat=sbt, n_items=rp.get("n_items"),
                            n_compared=rp.get("n_compared"))
            own = facts(cyc, "o")
            base = own if r["design"] == "base" else facts(base_cyc, "p")
            lab = decide(r["design"] == "base", cyc != base_cyc, own, base)
            row.update(rederived_label=lab, label_match=(lab == r["label"]), status="ok",
                       oracle_req_ids=own["reqs"], real_verdict=own["verdict"], n_compared=own["n_compared"],
                       stored_req_ids=(r["oracle"] or {}).get("req_ids"), stored_verdict=r["real"]["verdict"])
        except Exception as e:  # noqa: BLE001
            row.update(status="error", note=f"{type(e).__name__}: {e}"[:300])
        rows.append(row)
        print(json.dumps(row), flush=True)
    ok = [x for x in rows if x.get("status") == "ok"]
    summary = dict(name=a.name, ip=a.ip, version=a.version, seed=a.seed, sampled=len(rows), rederived=len(ok),
                   label_match=sum(x["label_match"] for x in ok), trace_match=sum(bool(x.get("trace_match")) for x in ok),
                   integrity_ok=sum(bool(x.get("integrity_sha256")) for x in ok),
                   not_rederivable=sum(x.get("status") == "not re-derivable" for x in rows),
                   failed=sum(x.get("status") not in ("ok", "not re-derivable") for x in rows),
                   stored_labels=dict(collections.Counter(x["stored_label"] for x in rows)))
    out = pathlib.Path(a.out) if a.out else ROOT / f"results/scale_pilot/rederive_{a.name}_{a.ip}_{a.version}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

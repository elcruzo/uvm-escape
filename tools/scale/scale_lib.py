"""ESCAPE corpus: shared library (paths, hashing, trace packing, simulation, per-IP adapters).

Design: docs/SCALE_PLAN.md. Every audited component is used unchanged and read-only:
  PWM      spec/pwm_spec_model.py, checker_models/pwm_checker_model.py, harness/replay (binary and
           write planner), rtl_harness/pwm_rtl_wrap.sv
  PATTGEN  spec_pattgen/pattgen_spec_model.py, checker_models/pattgen/pattgen_checker_model.py,
           harness/replay_pattgen (binary, planner), rtl_harness/pattgen/pattgen_rtl_wrap.sv
The replay binaries are copied once into build/scale_bin/ (private), so that a rebuild by their
owner does not change a running campaign; the sha256 of each copy is recorded in the manifest.

No record written by this library contains an absolute path or a user name: paths are relative to
the repository root or to the data directory.
"""
from __future__ import annotations
import gzip, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
OT = ROOT / "third_party/opentitan"
BIN = ROOT / "build/scale_bin"


def data_dir() -> pathlib.Path:
    """External data directory: $UVM_ESCAPE_DATA, default <repository>/../uvm-escape-data."""
    return pathlib.Path(os.environ.get("UVM_ESCAPE_DATA", ROOT.parent / "uvm-escape-data")).resolve()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def rel(p) -> str:
    """Path relative to the repository root (never absolute in a record)."""
    p = pathlib.Path(p).resolve()
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return p.name


def sanitize(s: str) -> str:
    """Remove absolute paths and user names from a tool message."""
    s = s.replace(str(ROOT) + "/", "").replace(str(ROOT), "<repo>")
    return re.sub(r"/(?:Users|home|private/var|var|tmp)/[^\s:]*/", "<abs>/", s)


def tool_versions() -> dict:
    def v(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()[0]
        except Exception as e:  # noqa: BLE001
            return f"unavailable ({type(e).__name__})"
    return dict(sv2v=v(["sv2v", "--version"]), iverilog=v(["iverilog", "-V"]), yosys=v(["yosys", "-V"]),
                verilator=v(["verilator", "--version"]), python=sys.version.split()[0])


def git_commit() -> str:
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip()


# ------------------------------------------------------------------------------------------------
# Trace packing. A trace is identified by the sha256 of its canonical text (the text written by
# tools/trace.py or tools/pattgen_trace.py for the same configuration and lines). The stored body
# is one hexadecimal digit per line: the four columns as a 4-bit number, first column = bit 3.
# ------------------------------------------------------------------------------------------------
def pack(cycles) -> str:
    return "".join("%x" % (c[0] << 3 | c[1] << 2 | c[2] << 1 | c[3]) for c in cycles)


def unpack(body: str):
    return [((v >> 3) & 1, (v >> 2) & 1, (v >> 1) & 1, v & 1) for v in (int(ch, 16) for ch in body)]


class Timer:
    """Wall-clock and run counters per pipeline stage."""
    def __init__(self):
        self.t, self.n = {}, {}

    def add(self, stage, dt, n=1):
        self.t[stage] = self.t.get(stage, 0.0) + dt
        self.n[stage] = self.n.get(stage, 0) + n

    def summary(self):
        return {k: dict(seconds=round(self.t[k], 2), count=self.n[k],
                        per_second=round(self.n[k] / self.t[k], 2) if self.t[k] > 0 else None) for k in self.t}


# ------------------------------------------------------------------------------------------------
# Simulation of a design variant: sv2v translation, Icarus compilation, one vvp process per batch.
# ------------------------------------------------------------------------------------------------
RUN_RE = re.compile(r"^#RUN (\d+)$")


def split_modules(flat_text: str) -> dict:
    return {m.group(2): m.group(1) for m in re.finditer(r"(^module\s+(\S+?)\s*[#(;].*?^endmodule)", flat_text, re.S | re.M)}


def compile_sim(verilog_files, tb, exe, timeout=120):
    """iverilog -g2012. Returns (ok, message)."""
    r = subprocess.run(["iverilog", "-g2012", "-o", str(exe), str(tb)] + [str(f) for f in verilog_files],
                       capture_output=True, text=True, timeout=timeout)
    return r.returncode == 0, (r.stdout + r.stderr)[-600:]


def run_sim(exe, in_lines, workdir, timeout=120):
    """Run a batch. Returns a list (one entry per input line) of line-string lists, or None for a
    run that the simulator did not produce (time-out or abort), and a status string."""
    inp = pathlib.Path(workdir) / "in.txt"
    inp.write_text("\n".join(in_lines) + "\n")
    status = "ok"
    try:
        r = subprocess.run(["vvp", "-n", str(exe), f"+in={inp}"], capture_output=True, text=True, timeout=timeout)
        out = r.stdout
        if r.returncode != 0:
            status = "sim_abort"
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        status = "sim_timeout"
    runs, cur = {}, None
    for l in out.splitlines():
        m = RUN_RE.match(l)
        if m:
            cur = int(m.group(1)); runs[cur] = []
        elif cur is not None and l and l[0] in "01xzXZ" and len(l) == 7:
            runs[cur].append(l)
    return [runs.get(i) for i in range(len(in_lines))], status


def run_sim_isolated(exe, in_lines, workdir, order=None, timeout=60, tag="iso"):
    """One simulator process per run: no state survives from one configuration to the next (a
    mutant that drops a reset assignment starts every run from the simulator's initial value, x).
    `order` is the order in which the runs are executed (a permutation of the indices); the
    result list is indexed like in_lines. Returns (runs, statuses)."""
    n = len(in_lines)
    runs, stats = [None] * n, ["ok"] * n
    for i in (order if order is not None else range(n)):
        d = pathlib.Path(workdir) / f"{tag}{i}"
        d.mkdir(exist_ok=True)
        r, st = run_sim(exe, [in_lines[i]], d, timeout=timeout)
        runs[i], stats[i] = r[0], st
        shutil.rmtree(d, ignore_errors=True)
    return runs, stats


def parse_lines(lines, n_expected):
    """-> (cycles, invalid_reason). A line with x or z, or a short run, makes the run invalid."""
    if lines is None or len(lines) != n_expected:
        return None, "sim_incomplete"
    cyc = []
    for l in lines:
        if "x" in l or "z" in l or "X" in l or "Z" in l:
            return None, "x_on_observed_signal"
        cyc.append((int(l[0]), int(l[2]), int(l[4]), int(l[6])))
    return cyc, None


# ------------------------------------------------------------------------------------------------
# Adapters
# ------------------------------------------------------------------------------------------------
class PwmIP:
    """OpenTitan PWM, one channel, scenario v2 (PWM_EN after CNTR_EN). Sources of the rules:
    experiments/e05_mutants.py (three per-run conditions), harness/formal/validate_escape_witness.py
    (oracle parameter sets, covering item), docs/RESULTS_E05.md Section 3.1 and 3.7.2."""
    name = "pwm"
    tb = HERE / "tb/pwm_batch_tb.v"
    top_wrap = "pwm_rtl_wrap"
    dut_top = "pwm_core"
    mutable = ["pwm_chan.sv", "pwm_core.sv"]
    # Oracle parameter sets: "doc" = documentation; "impl" = latencies of the earlgrey RTL, which has
    # no output register. An earlgrey trace violates only if it violates under both.
    ORACLE_SETS = {"master": [("doc", {})], "eg": [("doc", {}), ("impl", dict(LAT=1, EN_LAT=0))]}
    BASELINE_PARAMS = {"master": {}, "eg": dict(LAT=1, EN_LAT=0)}
    STRATA = ["plain", "blink", "htbt"]

    def __init__(self, version):
        self.version = version
        self.rtl_dir = ROOT / "build/ipgen/pwm/rtl" if version == "master" else ROOT / "artifacts/opentitan_pwm/earlgrey_1.0.0/rtl"
        self.files = ["pwm_reg_pkg.sv", "pwm_chan.sv", "pwm_core.sv"]
        self.wrap = ROOT / "rtl_harness/pwm_rtl_wrap.sv"
        sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "checker_models"), str(ROOT / "harness/replay")]
        import pwm_spec_model as S, pwm_checker_model as C, replay as R, trace as T
        self.S, self.C, self.R, self.T = S, C, R, T
        self.replay_exe = BIN / f"pwm_replay_{version}"
        if not self.replay_exe.exists():
            BIN.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / f"build/replay_{version}/replay_tb", self.replay_exe)


    # -- shared by the four-column adapters -------------------------------------------------------
    def extra_verilog(self):
        return []

    def parse(self, lines, c):
        return parse_lines(lines, c["n_cycles"])

    def pack(self, cycles):
        return pack(cycles)

    def use_snapshot(self, snap, hashes):
        """Wrapper and testbench are copied into the snapshot; nothing outside it is read later."""
        for attr in ("wrap", "tb"):
            src = getattr(self, attr)
            shutil.copy2(src, snap / src.name); setattr(self, attr, snap / src.name)
            hashes[src.name] = sha256_file(snap / src.name)

    # -- sources ------------------------------------------------------------------------------
    def source_paths(self):
        return {n: self.rtl_dir / n for n in self.files}

    def planted_dir(self, name):
        return ROOT / "rtl_harness/mutants" / name

    def sv2v_cmd(self, paths):
        return ["sv2v", "-DSYNTHESIS", "-DSTART_CNTR_PATH=u_core.clr_phase_cntr", f"-I{OT}/hw/ip/prim/rtl"] + \
               [str(paths[n]) for n in self.files] + [str(self.wrap), "--top", self.top_wrap]

    # -- configurations -----------------------------------------------------------------------
    def sample_config(self, rng, stratum):
        """Regression-shaped configuration inside the validated slice: CLK_DIV 0..3, DC_RESN 0..3
        (regression: CLK_DIV 0..MAX_CLK_DIV, DC_RESN 0..14, pwm_base_vseq.sv:99-100), PWM_EN after
        CNTR_EN with a gap of at most two pulse periods plus one, scoreboard lead 3 or 4."""
        r = rng.randint(0, 3)
        n, sh = 1 << (r + 1), 15 - r
        cfg = dict(clk_div=rng.randint(0, 3), dc_resn=r, en=1, invert=rng.choice([0, 0, 1]),
                   phase_delay=(rng.randrange(n) << sh) | rng.randrange(1 << sh),
                   dc_a=(rng.randrange(1, n) << sh) | rng.randrange(1 << sh),
                   dc_b=(rng.randrange(0, n) << sh) | rng.randrange(1 << sh),
                   blink_en=int(stratum != "plain"), htbt_en=int(stratum == "htbt"),
                   blink_x=rng.randint(0, 9), blink_y=rng.randint(0, 9))
        if stratum == "htbt":
            cfg["blink_y"] = rng.choice([0x7ff, 0x1fff, 0x3fff])
        period = (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)
        cntr_at = rng.randint(9, 14)
        en_at = cntr_at + rng.randint(1, 2 * period + 1)
        seq = (cfg["blink_x"] + cfg["blink_y"] + 2) if cfg["blink_en"] else 1
        n_cyc = min(en_at + 40 + period * max(14, 3 * seq if not cfg["htbt_en"] else 40), 2500)
        return dict(cfg=cfg, sched=dict(cntr_en_at=cntr_at, en_wr_at=en_at, lead=rng.choice([3, 4])),
                    n_cycles=n_cyc, stratum=stratum)

    def cfg_oob(self, c):
        g = c["cfg"]
        if g["clk_div"] > 3 or g["dc_resn"] > 3:
            return "outside the slice CLK_DIV <= 3, DC_RESN <= 3"
        if g["dc_a"] == 0x7fff and g["dc_b"] == 0x7fff:
            return "DUTY_CYCLE at its reset value (csr_update skip; start-up dependent verdict)"
        if c["sched"]["en_wr_at"] <= c["sched"]["cntr_en_at"]:
            return "PWM_EN not after CNTR_EN"
        return None

    def sim_line(self, c):
        g, s = c["cfg"], c["sched"]
        return " ".join(str(x) for x in [g["clk_div"], g["dc_resn"], g["invert"], g["phase_delay"], g["blink_en"],
                                         g["htbt_en"], g["dc_a"], g["dc_b"], g["blink_x"], g["blink_y"],
                                         s["en_wr_at"], s["cntr_en_at"], c["n_cycles"]])

    def canonical(self, c, cycles) -> str:
        cfg = dict(self.T.CFG_DEFAULT); cfg.update(c["cfg"])
        return "\n".join([f"{k}={cfg[k]}" for k in self.T.CFG_KEYS] + ["---"] + [" ".join(map(str, x)) for x in cycles]) + "\n"

    def _trace(self, c, cycles):
        cfg = dict(self.T.CFG_DEFAULT); cfg.update(c["cfg"])
        return self.T.Trace(cfg, [tuple(x) for x in cycles])

    # -- oracle -------------------------------------------------------------------------------
    def oracle(self, c, cycles):
        tr = self._trace(c, cycles)
        det, firsts, common = {}, [], None
        for name, prm in self.ORACLE_SETS[self.version]:
            perm, silent, t, ts = self.S.judge_trace(tr, **prm)
            det[name] = dict(req_ids=perm, first=t, silent_ids=silent, first_silent=ts)
            firsts.append(t)
            common = perm if common is None else [r for r in common if r in perm]
        if any(t is None for t in firsts):
            spec, first = [], None
        else:
            spec, first = (common or det["doc"]["req_ids"]), max(firsts)
        cal = self.S.judge_trace(tr, **self.BASELINE_PARAMS[self.version])
        # silent layer: read under the calibrated parameter set (earlgrey: LAT=1, EN_LAT=0), the set
        # under which the baseline is judged; the documentation-set ids are kept in `sets`.
        return dict(spec_viol=bool(spec), req_ids=spec, first_viol=first,
                    silent_viol=bool(cal[1]), silent_ids=cal[1], first_silent=cal[3],
                    calibrated_req_ids=cal[0], sets=det, oracle_oob=False)

    # -- checker port -------------------------------------------------------------------------
    def _rows(self, c, cycles):
        s = c["sched"]
        ea, ca = s["en_wr_at"] - s["lead"], s["cntr_en_at"] - s["lead"]
        return [(x[0], x[1], x[2], x[3], int(i >= ea), int(i >= ca)) for i, x in enumerate(cycles)]

    def port(self, c, cycles):
        cfg = dict(self.T.CFG_DEFAULT); cfg.update(c["cfg"])
        err, items, _ = self.C.run(self.version, cfg, self._rows(c, cycles))
        inv = cfg["invert"]

        def edge(k):
            return cycles[k][2] != inv and (k == 0 or cycles[k - 1][2] == inv)
        return dict(reject=bool(err), n_items=len(items),
                    n_compared=sum(it["action"] in ("compared", "ERROR", "FATAL") for it in items),
                    items=[[it["cycle"], it["action"], int(edge(it["cycle"]))] for it in items], port_oob=False)

    # -- real classes -------------------------------------------------------------------------
    def replay(self, c, cycles, workdir, tag, timeout=300):
        R, s = self.R, c["sched"]
        cfg = dict(R.CFG_DEFAULT); cfg.update(c["cfg"])
        pre, masks = R.plan_writes(cfg, cycles, s["en_wr_at"] - s["lead"], s["cntr_en_at"] - s["lead"])
        tp = pathlib.Path(workdir) / f"{tag}.rtr"
        with open(tp, "w") as f:
            f.write(" ".join(str(cfg[k]) for k in R.CFG_KEYS) + f" {len(cycles)} {pre}\n")
            f.writelines(f"{x[0]} {x[1]} {x[2]} {m}\n" for x, m in zip(cycles, masks))
        try:
            r = subprocess.run([str(self.replay_exe), f"+trace={tp}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES",
                                "+replay_verbose"], capture_output=True, text=True, timeout=timeout, cwd=workdir)
            out = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            tp.unlink(missing_ok=True)
            return dict(verdict="TIMEOUT")
        tp.unlink(missing_ok=True)
        m = re.search(r"VERDICT (\w+) (.*)", out)
        if not m:
            return dict(verdict="HARNESS_ERROR", log_tail=sanitize(out)[-300:])
        res = dict(verdict=m.group(1))
        for kv in m.group(2).split():
            k, v = kv.split("="); res[k] = int(v)
        # Per-item decision of the real scoreboard, from its own messages (+replay_verbose): the
        # message that follows an ITEM line and precedes the next one. M = compared and matched,
        # X = compared and mismatched, I = ignored, - = no message.
        items = []
        for l in out.splitlines():
            if l.startswith("ITEM "):
                items.append([int(re.search(r"cycle=(\d+)", l).group(1)), "-"])
            elif items and items[-1][1] == "-":
                if "did not MATCH" in l:
                    items[-1][1] = "X"
                elif "] MATCHED" in l:
                    items[-1][1] = "M"
                elif "IGNORED EXPECTATION" in l:
                    items[-1][1] = "I"
        res["items"] = items
        res["items_consistent"] = (sum(d == "M" for _, d in items) == res.get("n_matched") and
                                   sum(d == "I" for _, d in items) == res.get("n_ignored"))
        res["reports"] = [sanitize(l)[:240] for l in out.splitlines() if l.startswith(("CHECKER_REPORT", "HARNESS_REPORT"))][:3]
        res["sequence_order_ok"] = True
        return res

    # -- derived flags ------------------------------------------------------------------------
    def race(self, c, cycles):
        return False     # no race criterion is defined for PWM (pin sampled through a clocking block)

    def bench_timeout(self, c, cycles):
        return None      # the PWM sequences do not wait for a design event

    def covering(self, c, cycles, first_viol, port, real):
        """Disposition of the violation in an accepted run, from the real scoreboard's per-item
        decisions. The covering item is the first item that can carry the first violation: emitted
        after the violation line, or on it by a rising-edge item (docs/RESULTS_E05.md, 3.2 item 3;
        validate_escape_witness.py, `carries`).
          "covering_compared"  the covering item was compared and matched
          "later_compared"     the covering item was ignored; a later item was compared
          "none_compared"      no item at or after the violation was compared (or no such item)
          None                 the per-item decisions are not consistent with the counters"""
        if first_viol is None or not real.get("items_consistent"):
            return None
        inv = c["cfg"]["invert"]
        tail = []
        for k, d in real["items"]:
            edge = cycles[k][2] != inv and (k == 0 or cycles[k - 1][2] == inv) if k < len(cycles) else False
            if k > first_viol or (k == first_viol and edge):
                tail.append(d)
        if not tail or not any(d in "MX" for d in tail):
            return "none_compared"
        return "covering_compared" if tail[0] in "MX" else "later_compared"

    def enable_line(self, c):
        return c["sched"]["en_wr_at"]


class PattgenIP:
    """OpenTitan PATTGEN, channel 0, one pattern, configuration before enable. Sources of the
    rules: experiments/e06_pattgen.py (`mutants`), docs/RESULTS_E06.md Sections 3.0, 3.1, 3.4.1."""
    name = "pattgen"
    tb = HERE / "tb/pattgen_batch_tb.v"
    top_wrap = "pattgen_rtl_wrap"
    dut_top = "pattgen_core"
    mutable = ["pattgen_chan.sv", "pattgen_core.sv"]
    STRATA = ["pd0_single", "pd0_rep", "pdN_single", "pdN_rep"]
    MAX_LINES = 1500      # slice: 2 (PREDIV+1)(LEN+1)(REPS+1) <= MAX_LINES (regression maximum: 14322)

    def __init__(self, version):
        self.version = version
        for p in ("harness/replay_pattgen", "harness/formal_pattgen"):
            sys.path.insert(0, str(ROOT / p))
        import e06lib as L
        import replay as RP
        self.L, self.RP = L, RP
        self.replay_exe = BIN / f"pattgen_replay_{version}"
        if not self.replay_exe.exists():
            BIN.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / f"build/pattgen_replay_{version}/replay_tb", self.replay_exe)
        srcs, self.defines, self.incdir = L.R.sources(version)
        self.src_list = srcs                                   # ordered: prims, IP, wrapper


    # -- shared by the four-column adapters -------------------------------------------------------
    def extra_verilog(self):
        return []

    def parse(self, lines, c):
        return parse_lines(lines, c["n_cycles"])

    def pack(self, cycles):
        return pack(cycles)

    def use_snapshot(self, snap, hashes):
        self.src_list = [snap / q.name for q in self.src_list]      # includes the wrapper
        shutil.copy2(self.tb, snap / self.tb.name); self.tb = snap / self.tb.name
        hashes[self.tb.name] = sha256_file(self.tb)

    def source_paths(self):
        return {p.name: p for p in self.src_list}

    def planted_dir(self, name):
        return ROOT / "rtl_harness/pattgen/mutants" / name

    def sv2v_cmd(self, paths):
        return ["sv2v", "-DSYNTHESIS"] + [f"-D{d}" for d in self.defines] + [f"-I{self.incdir}"] + \
               [str(paths[p.name]) for p in self.src_list] + ["--top", self.top_wrap]

    def sample_config(self, rng, stratum):
        """Regression range (pattgen_env_pkg.sv:42-47: PREDIV 0..20, LEN 0..10, REPS 0..30; inactive
        levels 0), restricted to traces of at most MAX_LINES pattern lines. Schedule as in the E06
        mutant campaign: enable line 15..29, clear lag 3..8, disable lag clear + 2..8. Master: the
        agent-configuration update on line 12 or 14 (agent_cfg_lag 0 or 2)."""
        while True:
            pd = 0 if stratum.startswith("pd0") else rng.choice([1, 2, 3, 20, rng.randrange(1, 21)])
            reps = 0 if stratum.endswith("single") else rng.choice([1, 2, rng.randrange(1, 8), rng.randrange(1, 31)])
            cfg = dict(prediv=pd, len=rng.choice([0, 10, rng.randrange(11), rng.randrange(11)]), reps=reps,
                       data=rng.choice([0, (1 << 64) - 1, 0xAAAAAAAAAAAAAAAA, rng.getrandbits(64), rng.getrandbits(64)]),
                       polarity=rng.randrange(2), inact_pcl=0, inact_pda=0)
            if 2 * (pd + 1) * (cfg["len"] + 1) * (reps + 1) <= self.MAX_LINES:
                break
        clr = rng.randrange(3, 9)
        sched = dict(en_at=rng.randrange(15, 30), clr_lag=clr, dis_lag=clr + rng.randrange(2, 9),
                     agent_cfg_lag=rng.choice([0, 2]) if self.version == "master" else 0)
        n = sched["en_at"] + 2 * self.L.R.duration(cfg) + sched["dis_lag"] + 40
        return dict(cfg=cfg, sched=sched, n_cycles=n, stratum=stratum)

    def cfg_oob(self, c):
        g = c["cfg"]
        if not (g["prediv"] <= 20 and g["len"] <= 10 and g["reps"] <= 30 and not g["inact_pcl"] and not g["inact_pda"]):
            return "outside the regression range"
        if c["sched"]["en_at"] < 13:
            return "enable before the bus minimum (line 13)"
        return None

    def sim_line(self, c):
        g, s = c["cfg"], c["sched"]
        return f"{g['prediv']} {g['len']} {g['reps']} {g['data']:x} {g['polarity']} {g['inact_pcl']} {g['inact_pda']} " \
               f"{s['en_at']} {s['clr_lag']} {s['dis_lag']} {c['n_cycles']}"

    def _trace(self, c, cycles):
        cfg = dict(self.L.PT.CFG_DEFAULT); cfg.update(c["cfg"])
        return self.L.PT.Trace(cfg, [tuple(x) for x in cycles])

    def canonical(self, c, cycles) -> str:
        return self.L.PT.dumps(self._trace(c, cycles))

    def oracle(self, c, cycles):
        tr = self._trace(c, cycles)
        d = self.L.judge(tr, self.version, PREDIV_W=5)
        lb = self.L.judge(tr, self.version, PREDIV_W=5, LAT_OPEN=0)
        return dict(spec_viol=bool(d["spec"]), req_ids=d["spec"], first_viol=d["first"],
                    silent_viol=bool(d["silent"]), silent_ids=d["silent"], first_silent=None,
                    calibrated_req_ids=lb["spec"],              # baseline rule: clean under LAT_OPEN = 0
                    sets=dict(default=dict(req_ids=d["spec"], first=d["first"]),
                              lat_bound=dict(req_ids=lb["spec"], first=lb["first"])),
                    oracle_oob=bool(d["oob"]), done_missing=bool(d["done_missing"]))

    def _agent_line(self, c):
        ctrl = self.RP.WRAP_LINES["ctrl"]
        return ctrl - 1 if self.version == "eg" else ctrl + 1 + c["sched"]["agent_cfg_lag"]

    def port(self, c, cycles):
        chk = self.L.C.run(self.version, self._trace(c, cycles), full=True, cfg_upd_line=self._agent_line(c))
        return dict(reject=bool(chk.chk_err), n_items=len(chk.items), n_compared=chk.n_compared, items=[],
                    port_oob=bool(chk.scn_oob or chk.cfg_oob))

    def replay(self, c, cycles, workdir, tag, timeout=300):
        try:
            text, meta = self.RP.prepare(self._trace(c, cycles), self.version, agent_cfg_lag=c["sched"]["agent_cfg_lag"])
        except BaseException as e:  # noqa: BLE001  (the planner exits on a trace it cannot schedule)
            return dict(verdict="HARNESS_ERROR", log_tail=f"{type(e).__name__}: {e}"[:300])
        res = self.RP.simulate(self.replay_exe, text, meta, timeout=timeout)
        if res["verdict"] == "HARNESS_ERROR" and "timeout" in res.get("log_tail", ""):
            return dict(verdict="TIMEOUT")
        out = {k: res[k] for k in res if k in ("verdict", "n_items", "n_compared", "n_matched", "n_ignored", "n_checker_err",
                                               "n_harness_err", "completed", "last_cycle", "sequence_order_ok")}
        # one item per published pattern; the scoreboard compares published items in order
        nc = res.get("n_compared") or 0
        out["items"] = [[it["cycle"], "M" if j < nc else "-"] for j, it in enumerate(res.get("items", []))]
        out["items_consistent"] = True
        out["reports"] = [sanitize(l)[:240] for l in res.get("reports", [])][:3]
        if res["verdict"] == "HARNESS_ERROR":
            out["log_tail"] = sanitize(res.get("log_tail", ""))[-300:]
        return out

    def race(self, c, cycles):
        """pda changes on the line of a sampling edge of pcl (harness/replay_pattgen/SAMPLING.md,
        Section 5, item 4; harness/formal_pattgen/validate_pg.py, race_lines)."""
        pol = c["cfg"]["polarity"]
        for i in range(len(cycles)):
            pp, dp = (cycles[i - 1][2], cycles[i - 1][3]) if i else (0, 0)
            edge = (pp and not cycles[i][2]) if pol else (not pp and cycles[i][2])
            if edge and cycles[i][3] != dp:
                return True
        return False

    def bench_timeout(self, c, cycles):
        """The sequence waits for the done interrupt before it reads and clears it. A trace in
        which intr_done never rises within the window (enable-to-done duration of the unmodified
        design, doubled, plus a margin) corresponds to a test that ends by time-out in the bench:
        the scoreboard issues no verdict on it."""
        return None if any(x[1] for x in cycles) else "intr_done never rises within the trace window"

    def covering(self, c, cycles, first_viol, port, real):
        """The scoreboard compares one item per pattern, published when the pattern completes. The
        covering item is the first item published on or after the line of the first violation."""
        if first_viol is None:
            return None
        tail = [d for k, d in real.get("items", []) if k >= first_viol]
        if not tail or "M" not in tail:
            return "none_compared"
        return "covering_compared" if tail[0] == "M" else "later_compared"

    def enable_line(self, c):
        return c["sched"]["en_at"]


def make_ip(name, version):
    return {"pwm": PwmIP, "pattgen": PattgenIP}[name](version)


def write_jsonl_gz(path, records):
    """gzip with a fixed header time and no file name, so that equal content gives equal bytes."""
    with open(path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", compresslevel=6, fileobj=raw, mtime=0) as f:
        for r in records:
            f.write((json.dumps(r, separators=(",", ":"), sort_keys=True) + "\n").encode())


def code_hashes() -> dict:
    """sha256 of every pipeline file (tools/scale/**), and one hash over all of them."""
    files = sorted(p for p in HERE.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    h = {str(p.relative_to(HERE)): sha256_file(p) for p in files}
    return dict(files=h, tree_sha256=sha256_text("".join(f"{k}:{v}\n" for k, v in sorted(h.items()))))


def read_jsonl_gz(path):
    with gzip.open(path, "rt") as f:
        return [json.loads(l) for l in f if l.strip()]

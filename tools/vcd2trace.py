#!/usr/bin/env python3
"""Convert a SymbiYosys witness VCD of harness/formal/conf_top.sv into a canonical trace.

  vcd2trace.py <trace.vcd> <out.txt>

Takes one sample per solver step (the values during that clock cycle), which is the sampling
convention of harness/INTERFACE.md. The reset cycle (rst_n = 0) is
dropped, so line 0 is the first cycle after reset release, as in rtl_harness traces.
"""
import pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import trace as T  # noqa: E402

WANT = T.CFG_KEYS + ["cntr_en", "start_cntr", "pwm", "rst_n", "clk", "spec_viol", "chk_err",
                     "en_tl", "cntr_en_tl", "silent_viol", "t", "en", "en_q",
                     "en_wr_at", "cntr_at", "skew_c", "skew_e"]


def parse(path):
    ids, scope, vals, t, samples = {}, [], {}, 0, []
    lines = pathlib.Path(path).read_text().splitlines()
    i = 0
    while i < len(lines) and "$enddefinitions" not in lines[i]:
        m = re.match(r"\s*\$scope\s+\S+\s+(\S+)", lines[i])
        if m: scope.append(m.group(1))
        if "$upscope" in lines[i]: scope.pop()
        m = re.match(r"\s*\$var\s+\S+\s+\d+\s+(\S+)\s+(\S+)", lines[i])
        if m and len(scope) == 1 and m.group(2) in WANT:
            ids[m.group(1)] = m.group(2)
        i += 1
    # smtbmc writes one block per half clock: "#<10k>" holds the values during step k (clk = 1),
    # "#<10k+5>" only lowers clk. One sample is taken at the end of every clk = 1 block.
    def flush():
        if vals.get("clk") == 1:
            samples.append(dict(vals))
            vals["clk"] = None          # one sample per clk = 1 block
    started = False
    for ln in lines[i:]:
        ln = ln.strip()
        if not ln:
            continue
        if ln[0] == "#":
            if started:
                flush()
            started = True
        elif ln[0] == "b":
            v, k = ln[1:].split()
            if k in ids:
                vals[ids[k]] = int(v.replace("x", "0").replace("z", "0"), 2)
        elif ln[0] in "01xz" and ln[1:] in ids:
            vals[ids[ln[1:]]] = int(ln[0] == "1")
    flush()
    # smtbmc ends the file with a repeated final time marker; drop the duplicated last sample.
    if len(samples) >= 2 and "t" in samples[-1] and samples[-1]["t"] == samples[-2].get("t") and samples[-1]["t"] != 255:
        samples.pop()
    return samples


def convert(vcd, out=None):
    s = [x for x in parse(vcd) if "pwm" in x]
    s = [x for x in s if x.get("rst_n", 1)]
    cfg = {k: s[-1].get(k, T.CFG_DEFAULT[k]) for k in T.CFG_KEYS}
    v2 = any("en_tl" in x for x in s)          # conf_top2 witness: en is a per-cycle signal
    cfg["en"] = 1
    if v2:
        tr = T.Trace(cfg, [(x.get("cntr_en", 0), x.get("start_cntr", 0), x.get("pwm", 0), x.get("en", 0),
                            x.get("en_tl", 0), x.get("cntr_en_tl", 0)) for x in s])
    else:
        tr = T.Trace(cfg, [(x.get("cntr_en", 0), x.get("start_cntr", 0), x.get("pwm", 0)) for x in s])
    if out: T.write(out, tr)
    return tr, s


if __name__ == "__main__":
    tr, s = convert(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print({k: (hex(v) if v > 9 else v) for k, v in tr.cfg.items()})
    print(T.show(tr))
    print("spec_v  " + "".join(str(x.get("spec_viol", 0)) for x in s))
    print("chk_err " + "".join(str(x.get("chk_err", 0)) for x in s))

"""Netlist-level mutant generator: Yosys `mutate` on the sv2v translation (docs/SCALE_PLAN.md, item 1).

Flow: the design modules of the sv2v translation (everything except the harness wrapper) are read
by Yosys, elaborated (`hierarchy -top <dut>; proc; opt_clean`), and `mutate -list K -seed S`
writes K mutation commands (modes inv, const0, const1, cnot0, cnot1 on a cell port bit). Commands
whose module is not an IP module (primitives) are dropped; the first N of the remainder are kept,
in the order Yosys wrote them. Each mutant is the same elaboration followed by one command and
`write_verilog -noattr`. The identity mutant (no command) is the round-trip control: its traces
must equal the traces of the sv2v translation.
"""
from __future__ import annotations
import hashlib, pathlib, re, subprocess

PRE = "read_verilog -sv {dut}\nhierarchy -top {top}{chparam}\nproc\nopt_clean\n"


def strip_params(wrap_text, top):
    """The wrapper instantiates the design with parameter overrides; Yosys resolves parameters, so
    the overrides move to `hierarchy -chparam` and are removed from the wrapper text.
    -> (wrapper text without the overrides, chparam string)."""
    m = re.search(r"\b" + re.escape(top) + r"\s*#\(((?:[^()]|\([^()]*\))*)\)", wrap_text)
    if not m:
        return wrap_text, ""
    ch = "".join(f" -chparam {k} {v}" for k, v in re.findall(r"\.(\w+)\(([^()]*)\)", m.group(1)))
    return wrap_text[:m.start()] + top + wrap_text[m.end():], ch


def list_mutations(dut_name, top, n, seed, workdir, ip_modules, chparam="", oversample=4):
    """-> (commands, statistics). dut_name: file name inside workdir (Yosys runs there, so that no
    cell name contains an absolute path). ip_modules: module base names whose mutations are kept."""
    workdir = pathlib.Path(workdir); workdir.mkdir(parents=True, exist_ok=True)
    lst = workdir / "mutations.txt"
    ys = workdir / "list.ys"
    ys.write_text(PRE.format(dut=dut_name, top=top, chparam=chparam) + f"mutate -list {n * oversample} -seed {seed} -o mutations.txt\n")
    r = subprocess.run(["yosys", "-q", "-l", "list.log", "list.ys"], capture_output=True, text=True, cwd=workdir)
    if r.returncode != 0:
        raise SystemExit("yosys mutate -list failed:\n" + (r.stdout + r.stderr)[-1500:])
    keep = []
    for line in lst.read_text().splitlines():
        m = re.search(r"-module (\S+)", line)
        mod = m.group(1) if m else ""
        base = re.sub(r"^\$paramod\\([^\\]+)\\.*$", r"\1", mod).lstrip("\\")
        if base in ip_modules:
            keep.append(line.strip())
    log = (workdir / "list.log").read_text().splitlines()
    stats = [l for l in log if l.startswith(("Raw database size", "Covered", "Reduced database size"))]
    return keep[:n], dict(requested=n * oversample, kept_ip=len(keep), yosys=stats)


def describe(cmd):
    g = lambda k: (re.search(rf"-{k} (\S+)", cmd) or [None, None])[1]
    srcs = re.findall(r"-src \S+?:(\d+)\.", cmd)
    return dict(operator=g("mode"), module=re.sub(r"^\$paramod\\([^\\]+)\\.*$", r"\1", g("module") or ""),
                cell=g("cell"), port=g("port"), portbit=g("portbit"), wire=g("wire"), wirebit=g("wirebit"),
                flat_lines=sorted({int(s) for s in srcs}))


def make(dut_name, top, cmd, out_v, workdir, tag, chparam=""):
    """Write the mutated netlist. cmd = None gives the identity (round-trip) netlist. Yosys runs in
    `workdir`, which holds `dut_name`; out_v is absolute."""
    ys = pathlib.Path(workdir) / f"{tag}.ys"
    ys.write_text(PRE.format(dut=dut_name, top=top, chparam=chparam) + (cmd + "\n" if cmd else "") + f"write_verilog -noattr {out_v}\n")
    r = subprocess.run(["yosys", "-q", ys.name], capture_output=True, text=True, cwd=workdir)
    ys.unlink(missing_ok=True)
    return r.returncode == 0, (r.stdout + r.stderr)[-400:]


def mutant_id(cmd):
    return "y" + hashlib.sha256(cmd.encode()).hexdigest()[:10]

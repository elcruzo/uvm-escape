"""Typed view of the canonical CSRNG trace (harness/csrng/INTERFACE.md Section 6) and the
command/seed bookkeeping shared by the replay engine and the RTL harness.

Reading and writing are done by tools/csrng_trace.py (delivered 2026-11-24 by the oracle author;
a reader and writer without any model). This module adds what the checker side needs and the
oracle author must not see: the meaning of the columns c1 (arb_idx) and c2 (eot), the concrete
data columns as integers, the command bookkeeping, the reference history of
INTERFACE_CHECKER.md Section 5.1 item 2, the tag mapping and monitor_twin
(harness/replay_csrng/README.md Section 6).

Body line:
  <req_valid> <req_ready> <req_bus> <rsp_ack> <rsp_sts> <gb_valid> <gb_ready> <gb_fips> <gb_tag>
  <es_req> <es_ack> <es_fips> [<arb_idx> <eot>] [| <gb_bus> <es_bits>]
"""
from __future__ import annotations
import dataclasses, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
import csrng_trace as CT  # noqa: E402  canonical reader and writer (tools/csrng_trace.py)

CFG_DEFAULT = CT.CFG_DEFAULT
INS, RES, GEN, UPD, UNI = 1, 2, 3, 4, 5
ACMD_NAME = {1: "INS", 2: "RES", 3: "GEN", 4: "UPD", 5: "UNI"}
MUBI4_TRUE = 0x6
LC_ON_DATA, LC_OFF_DATA = 123456789, 987654321   # dv/env/csrng_env_pkg.sv:39-40 (both versions)
M128 = (1 << 128) - 1
M384 = (1 << 384) - 1


@dataclasses.dataclass
class Line:
    rv: int = 0; rr: int = 0; bus: int = 0; ack: int = 0; sts: int = 0
    gv: int = 0; gr: int = 0; gf: int = 0; tag: int = 0
    er: int = 0; ea: int = 0; ef: int = 0
    arb: int = 0; eot: int = 0
    gb: int | None = None       # concrete genbits_bus (128 bits) or None
    es: int | None = None       # concrete seed (384 bits) or None

    def copy(self):
        return dataclasses.replace(self)


@dataclasses.dataclass
class Trace:
    cfg: dict
    lines: list
    comments: list = dataclasses.field(default_factory=list)
    has_c: bool = True

    def copy(self):
        return Trace(dict(self.cfg), [l.copy() for l in self.lines], list(self.comments), self.has_c)


def parse(text: str) -> Trace:
    """Read with tools/csrng_trace.py (the canonical reader) and attach the typed view: the
    checker-side columns c1 (arb_idx), c2 (eot) and the data columns as integers."""
    t = CT.parse(text)
    lines = []
    for i, row in enumerate(t.cycles):
        l = Line(*row)
        if t.extra is not None and t.extra[i]:
            l.arb, l.eot = int(t.extra[i][0]), int(t.extra[i][1])
        if t.data is not None and t.data[i] is not None:
            g, e = t.data[i]
            l.gb = None if g == "-" else int(g, 16)
            l.es = None if e == "-" else int(e, 16)
        lines.append(l)
    return Trace(dict(t.cfg), lines, list(t.comments), t.extra is not None)


def read(path) -> Trace:
    return parse(pathlib.Path(path).read_text())


def dumps(tr: Trace, data=True) -> str:
    """Write with tools/csrng_trace.py (the canonical writer)."""
    cycles = [(l.rv, l.rr, l.bus, l.ack, l.sts, l.gv, l.gr, l.gf, l.tag, l.er, l.ea, l.ef) for l in tr.lines]
    extra = [(str(l.arb), str(l.eot)) for l in tr.lines] if tr.has_c else None
    dat = [("-" if l.gb is None else f"{l.gb:032x}", "-" if l.es is None else f"{l.es:096x}")
           for l in tr.lines] if data else None
    return CT.dumps(CT.Trace(dict(tr.cfg), cycles, extra, dat, list(tr.comments)))


def write(path, tr: Trace, data=True):
    pathlib.Path(path).write_text(dumps(tr, data))


def n_lines(tr: Trace) -> int:
    """Lines up to and including the first eot line."""
    for i, l in enumerate(tr.lines):
        if l.eot:
            return i + 1
    return len(tr.lines)


# ------------------------------------------------------------------------------------------------
@dataclasses.dataclass
class Cmd:
    acmd: int; clen: int; flag0: int; glen: int
    hdr_line: int
    last_line: int | None = None      # line of the last command-word handshake (None: incomplete)
    data: list = dataclasses.field(default_factory=list)
    ack_line: int | None = None       # first rsp_ack line after last_line and before the next header
    seed: int | None = None           # first seed handshake in (hdr_line, ack_line]
    seed_fips: int = 0
    seed_line: int | None = None
    gb_lines: list = dataclasses.field(default_factory=list)   # genbits handshakes attributed (GEN)

    @property
    def add(self) -> int:
        v = 0
        for i, w in enumerate(self.data):
            v |= w << (32 * i)           # csrng_scoreboard.sv master :645-648, eg :631-634
        return v

    @property
    def seeded(self) -> bool:
        return self.acmd in (INS, RES) and self.flag0 != MUBI4_TRUE


def commands(tr: Trace):
    """Command stream as the command-bus monitor assembles it: a header, then clen data words."""
    n = n_lines(tr)
    cmds, cur, need = [], None, 0
    for i in range(n):
        l = tr.lines[i]
        if l.rv and l.rr:
            if cur is None:
                cur = Cmd(l.bus & 0xF, (l.bus >> 4) & 0xF, (l.bus >> 8) & 0xF, (l.bus >> 12) & 0xFFF, i)
                need = cur.clen
            else:
                cur.data.append(l.bus)
                need -= 1
            if need == 0:
                cur.last_line = i
                cmds.append(cur)
                cur = None
    if cur is not None:
        cmds.append(cur)
    # acknowledgements, seeds, genbits: by position between command boundaries
    for k, c in enumerate(cmds):
        if c.last_line is None:
            continue
        end = cmds[k + 1].hdr_line if k + 1 < len(cmds) else n
        for i in range(c.last_line + 1, end):
            if tr.lines[i].ack:
                c.ack_line = i
                break
        stop = c.ack_line if c.ack_line is not None else end - 1
        for i in range(c.hdr_line, stop + 1):
            l = tr.lines[i]
            if l.er and l.ea and c.seed_line is None:
                c.seed_line, c.seed, c.seed_fips = i, l.es, l.ef
        if c.acmd == GEN:
            c.gb_lines = [i for i in range(c.hdr_line, end) if tr.lines[i].gv and tr.lines[i].gr]
    return cmds


def lc_const(tr: Trace) -> int:
    return LC_ON_DATA if tr.cfg["lc_hw_debug_en"] else LC_OFF_DATA


def reference_ops(tr: Trace, cmds=None):
    """Reference history (INTERFACE_CHECKER.md Section 5.1 item 2) as an operation list for the
    real model: tuples ("I"|"R", seed384, add384, fips) / ("U", add) / ("G", glen, clen, add) /
    ("X",). Returns (ops, gen_index) with gen_index[k] = position among "G" ops of command k, or
    None when the documentation defines no output stream for it.

    A command changes the reference state iff the documentation gives it the status SUCCESS:
    Instantiate on an uninstantiated instance; Reseed, Generate (glen > 0, reseed counter below
    RESEED_INTERVAL), Update on an instantiated instance; Uninstantiate always. A seeded
    Instantiate/Reseed for which no seed was transferred does not complete and ends the history."""
    cmds = commands(tr) if cmds is None else cmds
    ops, gen_index = [], {}
    inst, rsd = False, 0
    k_lc = lc_const(tr)
    n_gen = 0
    for k, c in enumerate(cmds):
        if c.last_line is None:
            break
        if c.acmd in (INS, RES):
            ok = (not inst) if c.acmd == INS else inst
            if not ok:
                continue
            seed, fips = 0, 0
            if c.seeded:
                if c.seed_line is None:
                    break
                seed, fips = ((c.seed or 0) ^ k_lc), c.seed_fips
            ops.append(("I" if c.acmd == INS else "R", seed, c.add, fips))
            inst, rsd = True, 0
        elif c.acmd == GEN:
            if not inst or c.glen == 0 or rsd >= tr.cfg["reseed_interval"]:
                continue
            ops.append(("G", c.glen, c.clen, c.add))
            gen_index[k] = n_gen
            n_gen += 1
            rsd += 1
        elif c.acmd == UPD:
            if inst:
                ops.append(("U", c.add))
        elif c.acmd == UNI:
            ops.append(("X",))
            inst, rsd = False, 0
    return ops, gen_index


def ops_text(ops, n_blocks=8) -> str:
    """Input of the model mode of the replay binary (+ops=<file>): one operation per line."""
    out = [f"{len(ops)} {n_blocks}"]
    for o in ops:
        if o[0] in "IR":
            out.append(f"{o[0]} {o[1]:096x} {o[2]:096x} {o[3]}")
        elif o[0] == "U":
            out.append(f"U {o[1]:096x} {0:096x} 0")
        elif o[0] == "G":
            out.append(f"G {o[3]:096x} {(o[1] << 4) | o[2]:096x} 0")
        else:
            out.append(f"X {0:096x} {0:096x} 0")
    return "\n".join(out) + "\n"


def gen_of_line(tr: Trace, cmds):
    """For each line: index k of the request in progress (most recent Generate whose header has
    been transferred on or before the line), or None. INTERFACE.md Section 5 item 2."""
    res, cur = [], None
    hdr = {c.hdr_line: k for k, c in enumerate(cmds)}
    for i in range(len(tr.lines)):
        if i in hdr and cmds[hdr[i]].acmd == GEN:
            cur = hdr[i]
        res.append(cur)
    return res


def label(tr: Trace, blocks_fn) -> Trace:
    """Concrete trace -> tags. blocks_fn(ops) returns, per "G" op, the list of its first blocks
    (computed by the real model). gb_tag = k if gb_bus equals block k (k in 0..6) of the request in
    progress, else 7."""
    out = tr.copy()
    cmds = commands(tr)
    ops, gi = reference_ops(tr, cmds)
    blocks = blocks_fn(ops) if any(o[0] == "G" for o in ops) else []
    cur = gen_of_line(tr, cmds)
    for i, l in enumerate(out.lines):
        if not l.gv:
            l.tag = 0
            continue
        l.tag = 7
        k = cur[i]
        if k is not None and k in gi and l.gb is not None:
            b = blocks[gi[k]]
            for t in range(min(7, len(b))):
                if b[t] == l.gb:
                    l.tag = t
                    break
    return out


def junk_word(i: int, avoid) -> int:
    """Word for tag 7: differs from every block in `avoid`; fixed function of the line index."""
    w = (0xC5C5_0000_0000_0000_0000_0000_0000_0000 | (i * 0x9E3779B97F4A7C15 + 1)) & M128
    while w in avoid or w == 0:
        w = (w + 1) & M128
    return w


def concretise(tr: Trace, blocks_fn, seed_fn=None, history="reference") -> Trace:
    """Tags -> concrete data. Seeds already present are kept; a missing seed on an es_ack line is
    generated by seed_fn(line) (default: a fixed function of the line index). Then gb_bus of each
    gb_valid line := block `tag` of the request in progress (tag 7, or no stream: junk_word).
    The result carries .unrealised: the lines with a tag 0..6 for which no stream is defined (no
    Generate in progress, or the reference history does not reach it); they receive a junk word."""
    out = tr.copy()
    for i, l in enumerate(out.lines):
        if l.ea:
            if l.es is None:
                l.es = seed_fn(i) if seed_fn else default_seed(i)
        else:
            l.es = None
    cmds = commands(out)
    if history == "scoreboard":
        # tag k := block k the scoreboard's own model predicts for the Generate in progress
        # (README Section 6.6); command k of the framing is item k of the monitor.
        ops, gi = scoreboard_ops(out)
        cur, c = [], None
        hdr = {x.hdr_line: k for k, x in enumerate(cmds)}
        for i in range(len(out.lines)):
            if i in hdr and (cmds[hdr[i]].acmd & 7) == GEN:
                c = hdr[i]
            cur.append(c)
    else:
        ops, gi = reference_ops(out, cmds)
        cur = gen_of_line(out, cmds)
    blocks = blocks_fn(ops) if any(o[0] == "G" for o in ops) else []
    unreal = []   # lines whose tag (0..6) names a block of a stream that is not defined
    for i, l in enumerate(out.lines):
        if not l.gv:
            l.gb = None
            continue
        k = cur[i]
        b = blocks[gi[k]] if (k is not None and k in gi) else []
        if l.tag < min(7, len(b)):
            l.gb = b[l.tag]
        else:
            l.gb = junk_word(i, set(b))
            if l.tag != 7:
                unreal.append(i)
    out.unrealised = unreal
    return out


def default_seed(i: int) -> int:
    x = (i + 1) * 0x9E3779B97F4A7C15F39CC0605CEDC8341082276BF3A27251F86C6A11D0C18E95
    return (x * x ^ (x >> 7)) & M384


def monitor_twin(tr):
    """Items the ORIGINAL csrng_monitor::collect_valid_trans prescribes for a trace, as
    (line, status, n_words): a reading of the unpatched source (master csrng_monitor.sv:55-101,
    earlgrey :56-102; csrng_if.sv:68-85), written independently of the testbench. Rules: a command
    is complete on the line of its last word; a non-Generate item (and a Generate with glen 0) is
    written on that line with the status of that line; a Generate collects one word per rising edge
    of the sampled genbits_valid on LATER lines and is written on the line of the glen-th rising
    edge or of the first acknowledgement on a later line, whichever is first; command words that
    arrive meanwhile queue up and are decoded in the time step in which the item is written."""
    return [(x["line"], x["status"], x["words"]) for x in twin(tr)["items"]]


def twin(tr):
    """monitor_twin with the decoded fields. Returns {"items": [...], "m11": [lines],
    "gen_open": bool}. The command code is the 3-bit acmd_e the monitor casts the header nibble
    to (csrng_pkg.sv master :79-86, earlgrey :47-56; csrng_monitor.sv master :66): a nibble 0xB
    is a Generate for the monitor. "m11": lines on which the glen-th rising edge and an
    acknowledgement coincide while a Generate is open (the two fork branches are both runnable;
    IEEE 1800 does not order them). "gen_open": a Generate collection is open after the last line."""
    n = n_lines(tr)
    L = tr.lines
    items, fifo, m11 = [], [], []
    cur, need, gen = None, 0, None
    for i in range(n):
        if L[i].rv and L[i].rr:
            fifo.append(L[i].bus)
        if gen is not None and i > gen["start"]:
            rise = L[i].gv and not (L[i - 1].gv if i > 0 else 0)
            if rise:
                gen["words"] += 1
            if rise and gen["words"] == gen["glen"] and L[i].ack:
                m11.append(i)
            if gen["words"] == gen["glen"] or L[i].ack:
                items.append(dict(gen["cmd"], line=i, status=L[i].sts, words=gen["words"]))
                gen = None
        while gen is None and fifo:
            w = fifo.pop(0)
            if cur is None:
                cur = dict(acmd=w & 0x7, clen=(w >> 4) & 0xF, flag0=(w >> 8) & 0xF, glen=(w >> 12) & 0xFFF,
                           data=[])
                need = cur["clen"]
            else:
                cur["data"].append(w)
                need -= 1
            if need == 0:
                if cur["acmd"] == GEN and cur["glen"] > 0:
                    gen = dict(start=i, glen=cur["glen"], words=0, cmd=cur)
                else:
                    items.append(dict(cur, line=i, status=L[i].sts, words=0))
                cur = None
    return dict(items=items, m11=m11, gen_open=gen is not None)


def scoreboard_ops(tr: Trace):
    """The history the SCOREBOARD's model executes for a trace (not the reference history):
    every item in the order the monitor writes it, each command executed whatever its legality
    (csrng_scoreboard.sv master :651-703, earlgrey :636-704); a seeded Instantiate/Reseed takes
    the oldest seed handshake attributed to instance 0 (arb_idx of the following line = 0),
    wherever it lies in the trace; without one the thread blocks and the history ends.
    Returns (ops, gen_index) with gen_index[k] = position among "G" ops of item k."""
    n = n_lines(tr)
    L = tr.lines
    k_lc = lc_const(tr)
    seeds = [(L[i].es or 0, L[i].ef) for i in range(n)
             if L[i].er and L[i].ea and (L[i + 1].arb if i + 1 < n else L[i].arb) == 0]
    ops, gen_index, n_gen = [], {}, 0
    for k, it in enumerate(twin(tr)["items"]):
        add = 0
        for i, w in enumerate(it["data"]):
            add |= w << (32 * i)
        a = it["acmd"]
        if a in (INS, RES):
            seed, fips = 0, 0
            if it["flag0"] != MUBI4_TRUE:
                if not seeds:
                    break
                s, fips = seeds.pop(0)
                seed = s ^ k_lc
            ops.append(("I" if a == INS else "R", seed, add, fips))
        elif a == GEN:
            ops.append(("G", it["glen"], it["clen"], add))
            gen_index[k] = n_gen
            n_gen += 1
        elif a == UPD:
            ops.append(("U", add))
        elif a == UNI:
            ops.append(("X",))
    return ops, gen_index


def _fold(v: int) -> int:
    r = 0
    while v:
        r ^= v & 0xFFFFFFFF
        v >>= 32
    return r


def _mix(h: int, x: int) -> int:
    return (h * 1000003 + x) & 0xFFFFFFFF


def sampled_hashes(tr: Trace):
    """Hashes of the data the clocking blocks must deliver (same functions as replay_tb.sv)."""
    n = n_lines(tr)
    L = tr.lines[:n]
    h = dict(h_cmd=0, h_gb=0, h_es=0, h_gv=0, h_sts=0)
    for i, l in enumerate(L):
        if l.rv and l.rr:
            h["h_cmd"] = _mix(h["h_cmd"], _fold(l.bus))
        if l.gv and l.gr:
            h["h_gb"] = _mix(h["h_gb"], _fold(l.gb or 0))
        if l.gv and not (i > 0 and L[i - 1].gv):
            h["h_gv"] = _mix(h["h_gv"], _fold((l.gf << 128) | (l.gb or 0)))
        if l.er and l.ea:
            h["h_es"] = _mix(h["h_es"], _fold((l.ef << 384) | (l.es or 0)))
        h["h_sts"] = _mix(h["h_sts"], l.sts)
    return h


def expected_counts(tr: Trace):
    """What each monitor must have observed (liveness reference, counted from the trace)."""
    n = n_lines(tr)
    L = tr.lines[:n]
    return dict(cmd_words=sum(1 for l in L if l.rv and l.rr),
                gb_handshakes=sum(1 for l in L if l.gv and l.gr),
                seeds=sum(1 for l in L if l.er and l.ea),
                gv_rises=sum(1 for i, l in enumerate(L) if l.gv and not (i > 0 and L[i - 1].gv)),
                acks=sum(1 for l in L if l.ack),
                csrng_items=len(monitor_twin(tr)), items=monitor_twin(tr), gen_open=twin(tr)["gen_open"],
                **sampled_hashes(tr))

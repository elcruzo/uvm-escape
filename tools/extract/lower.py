#!/usr/bin/env python3
"""Second back end: lowering of the derived PATTGEN model to a synthesizable transition system.

  .venv/bin/python tools/extract/lower.py master|eg [--max-len 3] [--max-reps 3]

Method (design: docs/EXTRACTION_STUDY.md Section 8).  The generated coroutines of sv2py.py are
executed on SYMBOLIC state, one process slice at a time:

  1. The executable model is run concretely through reset (derived_pattgen.Bench.startup). The
     live processes, their suspension points and all values at that moment are the reset state.
  2. Every process has a static identity, its SLOT (root name, or parent slot / fork location .
     branch).  A suspension point of a slot is a PC: the stack of resume offsets of its
     coroutine frames plus the shape of its frames (which handles are null, values of
     never-assigned locals).
  3. For every reachable (slot, pc) the slice that starts there is executed with every state
     variable replaced by a symbol.  A branch on a symbolic value forks the exploration
     (re-execution with a forced decision prefix).  Each path yields: path condition, new values
     of state variables, effects (report, spawn, kill, item), and the next pc with its wake-up
     condition.  The same is done for every environment step of the binding (clock edges, pin
     update, each sequence-side action, end-of-test check).
  4. emit.py prints the transitions as SystemVerilog under a hand-written within-cycle schedule.

State variables are the SystemVerilog variables reachable from the bench objects and from the
frames of live coroutines; their widths come from the declared types in the syntax tree.
Containers get bounds from BOUNDS (annotation); a bound that is exceeded raises a flag.
"""
import argparse, collections, inspect, json, pathlib, pickle, re, sys, time, types
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import astlib, rt, sym, sv2py      # noqa: E402
import derived_pattgen as DP        # noqa: E402
from sym import E, lift, mk        # noqa: E402

# ---- annotations (hand-written, PATTGEN) -----------------------------------------------------
# Containers: (regular expression on the state path, capacity, element class or None for bits).
# The element type is an annotation because Verilator 5.050's JSON tree does not carry it
# (QUEUEDTYPE nodes have an empty childDTypep and no refDTypep).
BOUNDS = [(r"\.data_q$", 16, None),                      # bits of one item: (len+1)(reps+1) <= 16
          (r"item_fifo\[\d\]\.q$", 3, "pattgen_item"),    # published items not yet taken by compare_trans
          (r"exp_item_q\[\d\]$", 2, "pattgen_item")]      # expected items
CFG_INPUTS = dict(prediv=32, len=6, reps=10, data=64, polarity=1, inact_pcl=1, inact_pda=1)
STUB_CELLS = {("RegField", "mirror"): lambda o: o.size}   # state inside library stubs: width
SKIP_CLASSES = ("Logger", "RegMap", "Sim")

Unmodelled = type("Unmodelled", (Exception,), {})


# ---- symbolic containers -----------------------------------------------------------------------
class SymBits:
    """Queue of bits with capacity cap: (len, bits); bit i of `bits` is element i; bits above len are 0."""

    def __init__(self, name, cap, ln, bits):
        self.name, self.cap, self.len, self.bits = name, cap, ln, bits

    def sv_size(self):
        return self.len

    def append(self, v):
        X.effect("ovf", mk("eq", lift(self.len), lift(self.cap)))
        self.bits = mk("or", lift(self.bits), mk("shl", mk("and", lift(v), lift(1)), lift(self.len)))
        self.len = mk("add", lift(self.len), lift(1))

    def clear(self):
        self.len, self.bits = 0, 0

    def sv_ne(self, other):
        la, ba = lift(self.len), lift(self.bits)
        lb, bb = pack_bits(other)
        return mk("or", mk("ne", la, lift(lb)), mk("ne", ba, lift(bb)))

    def __len__(self):
        return int(lift(self.len))

    def __iter__(self):
        return iter([mk("and", mk("shr", lift(self.bits), lift(i)), lift(1)) for i in range(len(self))])


def pack_bits(q):
    """(len, bits) of a bit queue in either representation."""
    if isinstance(q, SymBits):
        return q.len, q.bits
    bits = lift(0)
    for i, b in enumerate(q):
        bits = mk("or", bits, mk("shl", mk("and", lift(b), lift(1)), lift(i)))
    return len(q), bits


class LazyQ:
    """Queue of objects with capacity cap.  The length is chosen (path fork) at the first access;
    until then the queue is untouched and produces no state update."""

    def __init__(self, name, cap, ln, slots):
        self.name, self.cap, self.len, self.slots, self.l = name, cap, ln, slots, None

    def mat(self):
        if self.l is None:
            n = self.cap
            for k in range(self.cap):
                if mk("eq", lift(self.len), lift(k)):
                    n = k
                    break
            self.l = list(self.slots[:n])
        return self.l

    def sv_size(self):
        return self.len if self.l is None else len(self.l)

    def append(self, v): self.mat().append(v)
    def insert(self, i, v): self.mat().insert(i, v)
    def pop(self, i=-1): return self.mat().pop(i)
    def clear(self): self.mat().clear()
    def __len__(self): return len(self.mat())
    def __iter__(self): return iter(self.mat())
    def __getitem__(self, i): return self.mat()[i]
    def __delitem__(self, i): del self.mat()[i]
    def __bool__(self): return bool(self.mat())


# ---- state walker ------------------------------------------------------------------------------
class Cell:
    __slots__ = ("name", "kind", "holder", "key", "w", "cap", "cls", "static", "imm")

    def get(self):
        h = self.holder
        return h[self.key] if isinstance(h, (list, dict)) else getattr(h, self.key)

    def set(self, v):
        h = self.holder
        if isinstance(h, (list, dict)):
            h[self.key] = v
        else:
            setattr(h, self.key, v)


class Walker:
    def __init__(self, A, T, gen_module):
        self.A, self.T, self.G = A, T, gen_module
        self.var_cache = {}
        # locals that are never assigned after their initialisation
        wr = collections.Counter()
        init = set()
        for n in astlib.walk(A.root):
            if n["type"] == "INITIALAUTOMATICSTMT":
                for x in astlib.walk(n):
                    if x["type"] == "VARREF" and x.get("access") in ("WR", "RW"):
                        init.add(id(x))
        for n in astlib.walk(A.root):
            if n["type"] == "VARREF" and n.get("access") in ("WR", "RW") and id(n) not in init:
                wr[n.get("varp")] += 1
        self.assigned = set(wr)

    def member_dtype(self, obj, attr):
        name = getattr(type(obj), "_sv_name", None)
        key = (name, attr)
        if key in self.var_cache:
            return self.var_cache[key]
        d = None
        c = self.A.classes.get(name) or self.A.ifaces.get(name)
        chain = ([c] + (self.T.ancestors(name) if name in self.A.classes else [])) if c is not None else []
        for k in chain:
            if k["type"] == "CLASS" and self.T.is_boundary(k):
                continue            # members of library classes behind the boundary are not state
            for s in k.get("stmtsp", []):
                if s["type"] == "VAR" and self.T.ident(s["name"]) == attr:
                    d = self.T.resolve(self.A.dtype(s))
                    break
            if d is not None:
                break
        self.var_cache[key] = d
        return d

    def frame_dtype(self, attr):
        m = re.search(r"__([A-Z]+)_$", attr)
        v = self.A.by_addr.get(f"({m.group(1)})") if m else None
        return (self.T.resolve(self.A.dtype(v)), v) if v is not None else (None, None)

    def cap_of(self, path):
        for rx, cap, cls in BOUNDS:
            if re.search(rx, path):
                return cap, cls
        raise SystemExit(f"no bound annotated for the container {path}")

    def walk(self, roots, frames):
        """roots: [(name, object)] static; frames: [rt.Frame] of live coroutines. -> [Cell]"""
        cells, seen = [], set()

        def leaf(path, holder, key, d, static, var=None):
            v = holder[key] if isinstance(holder, (list, dict)) else getattr(holder, key)
            t = d["type"] if d is not None else None
            c = Cell()
            c.name, c.holder, c.key, c.static, c.cap, c.cls, c.w = path, holder, key, static, None, None, None
            c.imm = var is not None and var["addr"] not in self.assigned
            if isinstance(v, (SymBits, LazyQ)):
                c.kind = "bq" if isinstance(v, SymBits) else "oq"
                c.cap, c.cls = self.cap_of(path)
                cells.append(c)
                if isinstance(v, LazyQ):
                    for i, o in enumerate(v.slots):
                        obj(f"{path}.s{i}", o, static)
                return
            if isinstance(v, rt.Ref):      # a ref or output formal: an accessor, not storage
                return
            if t in ("BASICDTYPE", "ENUMDTYPE", "PACKARRAYDTYPE"):
                w = self.T.dwidth(d)
                if w is None or isinstance(v, str) or v is None:
                    return
                c.kind, c.w = "int", w
                cells.append(c)
            elif t == "UNPACKARRAYDTYPE":
                el = self.T.resolve(self.A.by_addr.get(d.get("refDTypep")))
                for i in range(len(v)):
                    leaf(f"{path}[{i}]", v, i, el, static)
            elif t == "QUEUEDTYPE":
                c.cap, c.cls = self.cap_of(path)
                if c.cls is not None:
                    c.kind = "oq"
                    cells.append(c)
                    for i, o in enumerate(v):
                        obj(f"{path}.s{i}", o, static)
                else:
                    c.kind = "bq"
                    cells.append(c)
            elif t in ("CLASSREFDTYPE", "IFACEREFDTYPE"):
                if v is not None and not isinstance(v, (int, str, E)):
                    obj(path, v, static)

        def obj(path, o, static):
            if id(o) in seen or type(o).__name__ in SKIP_CLASSES or isinstance(o, (types.FunctionType, rt.Ref)):
                return
            seen.add(id(o))
            cn = type(o).__name__
            for attr in sorted(getattr(o, "__dict__", {})):
                if attr.startswith("_"):
                    continue
                if (cn, attr) in STUB_CELLS:
                    c = Cell()
                    c.name, c.kind, c.holder, c.key, c.static, c.cap, c.cls, c.imm = f"{path}.{attr}", "int", o, attr, static, None, None, False
                    c.w = STUB_CELLS[(cn, attr)](o)
                    cells.append(c)
                    continue
                if attr == "q" and cn == "TlmAnalysisFifo":
                    v = getattr(o, attr)
                    c = Cell()
                    c.name, c.kind, c.holder, c.key, c.static, c.imm, c.w = f"{path}.{attr}", "oq", o, attr, static, False, None
                    c.cap, c.cls = self.cap_of(c.name)
                    cells.append(c)
                    for i, e in enumerate(v.slots if isinstance(v, LazyQ) else v):
                        obj(f"{path}.{attr}.s{i}", e, static)
                    continue
                d = self.member_dtype(o, attr)
                if d is not None:
                    leaf(f"{path}.{attr}", o, attr, d, static)

        for name, o in roots:
            obj(name, o, True)
        for f in frames:
            if id(f) in seen:
                continue
            seen.add(id(f))
            for attr in sorted(f.__dict__):
                if attr == "_fn":
                    continue
                d, var = self.frame_dtype(attr)
                if d is not None:
                    leaf(f"{f._fn}.{attr}", f, attr, d, False, var)
        return cells


def gen_stack(g):
    """Coroutine frames of a process, outermost first (the ycall adaptors are skipped)."""
    out = []
    while inspect.isgenerator(g) and g.gi_frame is not None:
        if g.gi_frame.f_code.co_name != "ycall":
            out.append(g.gi_frame)
        g = g.gi_yieldfrom
    return out


def frames_of(g):
    out = []
    for f in gen_stack(g):
        for v in f.f_locals.values():
            if isinstance(v, rt.Frame) and v not in out:
                out.append(v)
    return out


# ---- exploration -------------------------------------------------------------------------------
class Slot:
    def __init__(self, sid, gen):
        self.id, self.gen, self.cmd, self.group = sid, gen, None, None
        self.children = []         # for rt.disable_fork(): filled by the explorer on demand


class Path:
    def __init__(self):
        self.conds, self.writes, self.effects, self.end = [], {}, [], None
        self.spawn, self.kill, self.block = [], [], None


class Explorer:
    def __init__(self, version, max_len, max_reps):
        self.version = version
        self.A = astlib.load(version)
        self.T = sv2py.Translator(self.A)
        self.G = DP.gen(version)
        self.W = Walker(self.A, self.T, self.G)
        self.max_len, self.max_reps = max_len, max_reps
        self.inputs = {k: sym.var(f"in.{k}", w, hi={"len": max_len, "reps": max_reps}.get(k)) for k, w in CFG_INPUTS.items()}
        self.inputs["chk_prediv"] = sym.var("in.chk_prediv", 1)
        self.inputs["pcl"], self.inputs["pda"] = sym.var("in.pcl", 1), sym.var("in.pda", 1)
        self.vars = collections.OrderedDict()      # state variable -> width
        self.init = {}                             # state variable -> reset value
        self.nonconst = set()                      # static variables that some transition writes
        self.pcs = collections.OrderedDict()       # (slot, pckey) -> dict(recipe, wake, code)
        self.trans = {}                            # (slot, pckey) -> [Path]
        self.env = collections.OrderedDict()       # environment step -> [Path]
        self.slots = []                            # slot ids in priority order
        self.stats = collections.Counter()
        self.notes = []
        self.t_bench = 0.0
        self.max_paths = 5000
        self.hi = {}                               # static variable -> assumed upper bound (range invariant)
        self.widen = collections.Counter()
        self.mask = {}                             # static variable -> bits that can be 1 (range invariant)

    # -- concrete start ---------------------------------------------------------------------
    def bench(self):
        t0 = time.time()
        b = DP.Bench(self.version, dict(DP.replay.T.CFG_DEFAULT), False, "fifo")
        b.startup()
        self.t_bench += time.time() - t0
        sim = b.sim
        world = collections.OrderedDict()
        for p in sim.procs:
            if p.state in ("done", "killed"):
                continue
            s = Slot(p.slot, p.gen)
            s.cmd, s.group = p.cmd, [c.slot for c in (p.group or [])]
            s.state, s.prev = p.state, p.prev
            world[p.slot] = s
        b.world = world
        b.roots = [("pif", b.pif), ("clk", b.clk_rst), ("ac", b.agent_cfg), ("ral", b.ral), ("scb", b.scb), ("mon", b.mon)]
        sim.report = self.report
        sim.kill = self.kill
        b.logger.write = self.item_written
        b.cfg = {k: self.inputs[k] for k in CFG_INPUTS}
        b.chk_prediv = self.inputs["chk_prediv"]
        return b

    def cells(self, b):
        frames = []
        for s in b.world.values():
            for f in frames_of(s.gen):
                if f not in frames:
                    frames.append(f)
        for f in getattr(b, "env_frames", []):
            if f not in frames:
                frames.append(f)
        return self.W.walk(b.roots, frames)

    def pckey(self, s):
        st = gen_stack(s.gen)
        key = tuple((f.f_code.co_name, f.f_code.co_firstlineno, f.f_lasti) for f in st)
        shape = []
        for fr in frames_of(s.gen):
            if not fr._fn.startswith(s.id + "|"):
                continue
            for attr in sorted(fr.__dict__):
                if attr == "_fn":
                    continue
                v = getattr(fr, attr)
                d, var = self.W.frame_dtype(attr)
                if v is None:
                    shape.append((fr._fn.split("|")[1], attr, "null"))
                elif isinstance(v, int) and not isinstance(v, bool) and var is not None and var["addr"] not in self.W.assigned:
                    shape.append((fr._fn.split("|")[1], attr, v))
                elif not isinstance(v, (int, str, E, list, rt.Ref, SymBits, LazyQ)):
                    shape.append((fr._fn.split("|")[1], attr, type(v).__name__))
        return key, tuple(shape)

    # -- symbolic state ---------------------------------------------------------------------
    def new_obj(self, cname):
        return getattr(self.G, "C_" + self.T.ident(cname))("slot")

    def symbolise(self, b):
        done = set()

        def one(c):
            if (id(c.holder), c.key) in done:
                return
            done.add((id(c.holder), c.key))
            if c.kind == "int":
                v = c.get()
                if c.imm and isinstance(v, int):
                    return
                self.vars.setdefault(c.name, c.w)
                if c.name in self.static_names and c.name not in self.nonconst:
                    c.set(self.init.get(c.name, 0))
                else:
                    c.set(sym.var(c.name, c.w, hi=self.hi.get(c.name), mask=self.mask.get(c.name)))
                return
            wl = c.cap.bit_length()
            nl, nb = c.name + ".len", c.name + ".bits"
            self.vars.setdefault(nl, wl)
            ln = self.init.get(nl, 0) if (nl in self.static_names and nl not in self.nonconst) else sym.var(nl, wl, hi=c.cap)
            if c.kind == "bq":
                self.vars.setdefault(nb, c.cap)
                bits = self.init.get(nb, 0) if (nb in self.static_names and nb not in self.nonconst) else sym.var(nb, c.cap)
                c.set(SymBits(c.name, c.cap, ln, bits))
            else:
                c.set(LazyQ(c.name, c.cap, ln, [self.new_obj(c.cls) for _ in range(c.cap)]))
        for c in self.cells(b):
            one(c)
        for c in self.cells(b):      # the slot objects of the object queues
            one(c)

    def collect(self, b, path):
        """State after a slice: every variable whose value is no longer its own symbol."""
        def put(name, w, v):
            self.vars.setdefault(name, w)
            v = lift(v)
            static_const = name in self.static_names and name not in self.nonconst
            if name in self.static_names:        # range invariant: the bound must cover every written value
                top = min(v.hi, (1 << w) - 1)
                if top > self.hi.get(name, self.init.get(name, 0)):
                    self.new_hi[name] = max(self.new_hi.get(name, 0), top)
                mk_ = (v.m | self.init.get(name, 0)) & ((1 << w) - 1)      # possible-ones mask, same fixed point
                if mk_ & ~self.mask.get(name, self.init.get(name, 0)):
                    self.new_mask[name] = self.new_mask.get(name, 0) | mk_
            if static_const:
                if not (v.is_const() and v.val == self.init.get(name, 0)):
                    self.new_nonconst.add(name)
                    path.writes[name] = v
                return
            if not (v.op == "var" and v.args[0] == name):
                path.writes[name] = v

        for c in self.cells(b):
            v = c.get()
            if c.kind == "int":
                if c.imm and isinstance(v, int) and c.name not in self.vars:
                    continue
                if isinstance(v, (int, E)):
                    put(c.name, c.w, int(v) if isinstance(v, bool) else v)
            elif c.kind == "bq":
                ln, bits = pack_bits(v)
                put(c.name + ".len", c.cap.bit_length(), ln)
                put(c.name + ".bits", c.cap, bits)
                if isinstance(ln, int) and ln > c.cap:
                    path.effects.append(("ovf", lift(1)))
            elif c.kind == "oq":
                if isinstance(v, LazyQ) and v.l is None:
                    continue
                lst = v.l if isinstance(v, LazyQ) else v
                if len(lst) > c.cap:
                    path.effects.append(("ovf", lift(1)))
                put(c.name + ".len", c.cap.bit_length(), min(len(lst), c.cap))
                for i, o in enumerate(lst[:c.cap]):
                    for sc in self.W.walk([(f"{c.name}.s{i}", o)], []):
                        sv = sc.get()
                        if sc.kind == "int":
                            put(sc.name, sc.w, sv)
                        elif sc.kind == "bq":
                            ln, bits = pack_bits(sv)
                            put(sc.name + ".len", sc.cap.bit_length(), ln)
                            put(sc.name + ".bits", sc.cap, bits)

    # -- hooks called by the model during a slice ---------------------------------------------
    def decide(self, e):
        p = self.cur
        if e.uid in p.memo:
            return p.memo[e.uid]
        i = len(p.taken)
        d = p.forced[i] if i < len(p.forced) else True
        p.taken.append(d)
        p.memo[e.uid] = d
        p.path.conds.append((e, d))
        if len(p.taken) > 400:
            raise Unmodelled("more than 400 decisions in one slice")
        return d

    def effect(self, kind, e=None):
        e = lift(1) if e is None else lift(e)
        if not (e.is_const() and e.val == 0):
            self.cur.path.effects.append((kind, e))

    def report(self, sev, client, rid, msg, fname="", line=0):
        who = client.get_full_name() if client is not None else ""
        for k in DP.classify_report(sev, who, str(rid), str(msg)):
            self.cur.path.effects.append((k, lift(1)))
        if sev == "FATAL":
            raise rt.Fatal(msg)

    def item_written(self, t):
        ln, bits = pack_bits(t.data_q)
        self.cur.path.effects.append(("item", lift(ln), lift(bits)))

    def kill(self, s):
        """rt.disable_fork(): every descendant slot of the running slot is killed."""
        pass       # the explorer records the kill by slot prefix in run_slice

    # -- one slice ----------------------------------------------------------------------------
    def drive(self, b, slot, forced, env=None):
        """Execute one slice of `slot` (or the environment step `env`) on symbolised state."""
        run = types.SimpleNamespace(forced=list(forced), taken=[], memo={}, path=Path())
        self.cur = run
        sym.CTX = self
        global X
        X = self
        path = run.path
        self.symbolise(b)
        sim = b.sim
        killer = types.SimpleNamespace(children=[])
        if slot is not None:
            sid = slot.id
        else:
            sid = "env"
        killed = []

        def disable():
            killed.append(sid)
            for k in [k for k in b.world if k.startswith(sid + "/")]:
                b.world[k].gen.close()
                del b.world[k]
        rt_disable, rt.disable_fork = rt.disable_fork, disable
        rt.CUR_SLOT = sid
        if slot is not None and isinstance(slot.cmd, rt.Fork) and slot.cmd.kind == "JOIN":
            # the slot resumes from fork..join: all children of the group have ended
            for cid in slot.group or []:
                for k in [k for k in b.world if k == cid or k.startswith(cid + "/")]:
                    b.world[k].gen.close()
                    del b.world[k]
        gen = slot.gen if slot is not None else rt.ycall(env())
        try:
            while True:
                try:
                    cmd = next(gen) if inspect.isgenerator(gen) else None
                    if cmd is None:
                        raise StopIteration
                except StopIteration:
                    path.end = "done"
                    if slot is not None:
                        b.world.pop(sid, None)
                    break
                if isinstance(cmd, rt.Fork):
                    ids = []
                    for bi, g in enumerate(cmd.gens):
                        cid = f"{sid}/{cmd.loc}.{bi}"
                        if cid in b.world:
                            raise Unmodelled(f"second live instance of fork branch {cid}: a bound is needed")
                        b.world[cid] = Slot(cid, g)
                        ids.append(cid)
                        path.spawn.append(cid)
                    if cmd.kind == "JOIN_NONE" or not ids:
                        continue
                    path.block = dict(kind="join", any=cmd.kind == "JOIN_ANY", group=ids)
                    slot.group = ids
                elif isinstance(cmd, rt.Ev):
                    path.block = dict(kind="ev", prev=[lift(t()) for _e, t in cmd.items], edges=[e for e, _t in cmd.items])
                elif isinstance(cmd, rt.Wait):
                    path.block = dict(kind="wait")
                elif isinstance(cmd, rt.Delay):
                    if cmd.ps != 1000:
                        raise Unmodelled(f"delay of {cmd.ps} ps: only #1 ns is supported by the schedule")
                    path.block = dict(kind="delay")
                elif isinstance(cmd, rt.WaitFork):
                    path.block = dict(kind="waitfork")
                else:
                    raise Unmodelled(f"kernel command {cmd!r}")
                if slot is None:
                    raise Unmodelled("an environment step suspended")
                slot.cmd = cmd
                path.end = "block"
                break
        except rt.Fatal:
            path.end = "halt"
        except (Unmodelled, TypeError, IndexError, AttributeError, KeyError, ValueError) as ex:
            path.end = "unmod"
            self.stats["unmodelled_paths"] += 1
            self.unmod_notes[f"{sid}: {type(ex).__name__}: {str(ex)[:120]}"] += 1
        finally:
            rt.disable_fork = rt_disable
            rt.CUR_SLOT = "env"
        path.kill = killed
        if path.end in ("done", "block", "halt"):
            if slot is None:
                b.env_frames = []
            self.collect(b, path)
        return run

    def wake_of(self, b, slot):
        """Wake-up condition of the slot's current suspension as an expression over state."""
        self.cur = types.SimpleNamespace(forced=[], taken=[], memo={}, path=Path())
        self.symbolise(b)
        cmd = slot.cmd
        if isinstance(cmd, rt.Ev):
            return dict(kind="ev", cur=[lift(t()) for _e, t in cmd.items], edges=[e for e, _t in cmd.items])
        if isinstance(cmd, rt.Wait):
            return dict(kind="wait", cond=lift(cmd.cond()))
        if isinstance(cmd, rt.Delay):
            return dict(kind="delay")
        if isinstance(cmd, rt.Fork):
            return dict(kind="join", any=cmd.kind == "JOIN_ANY", group=list(slot.group))
        if isinstance(cmd, rt.WaitFork):
            return dict(kind="waitfork")
        raise Unmodelled(f"suspension {cmd!r}")

    def reach(self, recipe):
        b = self.bench()
        for sid, forced in recipe:
            if sid.startswith("env:"):
                fn = self.steps[sid[4:]]
                self.drive(b, None, forced, lambda: fn(b))
            else:
                self.drive(b, b.world[sid], forced)
        return b

    def register(self, b, sid, recipe):
        s = b.world[sid]
        key = (sid, self.pckey(s))
        if key not in self.pcs:
            entry = inspect.getgeneratorstate(s.gen) == inspect.GEN_CREATED
            self.pcs[key] = dict(recipe=list(recipe), entry=entry, wake=None if entry else self.wake_of(b, s))
            if sid not in self.slots:
                self.slots.append(sid)
            self.todo.append(key)
        return key

    def explore_paths(self, make, sid, env_name=None):
        """All paths of one slice.  make() -> (bench, slot or None, env callable or None)."""
        paths, work = [], [[]]
        while work:
            forced = work.pop()
            b, slot, env = make()
            run = self.drive(b, slot, forced, env)
            p = run.path
            for i in range(len(run.taken) - 1, len(forced) - 1, -1):
                work.append(run.taken[:i] + [False])
            p.next = None
            step = [((sid if slot is not None else "env:" + env_name), run.taken)]
            p.spawn_pc = {}
            if p.end == "block":
                p.next = self.register(b, sid, self.recipe_now + step)
            for cid in p.spawn:
                if cid in b.world:
                    p.spawn_pc[cid] = self.register(b, cid, self.recipe_now + step)
            paths.append(p)
            self.stats["paths"] += 1
            if len(paths) > self.max_paths:
                conds = collections.Counter(str(e) + ":" + ",".join(sorted(sym.variables([e]))[:3]) for e, _d in p.conds)
                raise SystemExit(f"more than {self.max_paths} paths in one slice of {sid} {env_name or ''}; "
                                 f"decisions of the last path: {len(p.conds)}; {list(conds.items())[:40]}")
        return paths

    def explore(self):
        """One complete exploration under the current set of non-constant static variables."""
        self.pcs.clear(); self.trans.clear(); self.env.clear()
        self.static_names = set()
        self.slots, self.todo = [], collections.deque()
        self.new_nonconst, self.unmod_notes, self.new_hi, self.new_mask = set(), collections.Counter(), {}, {}
        b = self.bench()
        # reset values and the static variable names
        for c in self.cells(b):
            names = [c.name] if c.kind == "int" else [c.name + ".len"] + ([c.name + ".bits"] if c.kind == "bq" else [])
            if c.static:
                self.static_names.update(names)
            v = c.get()
            if c.kind == "int":
                if not (c.imm and not c.static):
                    self.init[c.name] = int(v)
            elif c.kind == "bq":
                self.init[c.name + ".len"], self.init[c.name + ".bits"] = len(v), sum(int(x) << i for i, x in enumerate(v))
            else:
                self.init[c.name + ".len"] = len(v)
        self.recipe_now = []
        self.reset_pc, self.reset_prev = {}, {}
        for sid, s in list(b.world.items()):
            if s.state == "ev":
                self.reset_prev[sid] = [int(x) for x in s.prev]
        b2 = self.bench()
        for sid in list(b2.world):
            self.reset_pc[sid] = self.register(b2, sid, [])
        # environment steps of the binding
        steps = collections.OrderedDict()
        steps["clk1"] = lambda bb: bb.set_clk(1)
        steps["pins"] = lambda bb: bb.set_pins(self.inputs["pcl"], self.inputs["pda"])
        for a in DP.replay.ORDER[astlib.base(self.version)]:
            steps["act_" + a] = (lambda name: (lambda bb: bb.action_gen(name)))(a)
        steps["clk0"] = lambda bb: bb.set_clk(0)
        steps["eot"] = lambda bb: bb.scb.check_phase(None)
        self.steps = steps
        for name, fn in steps.items():
            self.recipe_now = []

            def make(fn=fn):
                bb = self.bench()
                return bb, None, (lambda: fn(bb))
            self.env[name] = self.explore_paths(make, "env", name)
        while self.todo:
            key = self.todo.popleft()
            sid, _pk = key
            self.recipe_now = self.pcs[key]["recipe"]

            def make(key=key):
                bb = self.reach(self.pcs[key]["recipe"])
                if (key[0], self.pckey(bb.world[key[0]])) != key:
                    raise SystemExit(f"recipe of {key[0]} does not reproduce its pc")
                return bb, bb.world[key[0]], None
            self.trans[key] = self.explore_paths(make, sid)
            self.stats["slices"] += 1

    def run(self):
        rounds = 0
        while True:
            rounds += 1
            t0 = time.time()
            self.stats.clear()
            self.explore()
            print(f"  round {rounds}: {len(self.slots)} slots, {len(self.pcs)} pcs, {self.stats['paths']} paths, "
                  f"{len(self.new_nonconst)} new non-constant static variables, {len(self.new_hi)} raised bounds, {time.time() - t0:.0f} s", flush=True)
            if not self.new_nonconst and not self.new_hi and not self.new_mask:
                break
            for name, mk_ in self.new_mask.items():
                self.mask[name] = self.mask.get(name, self.init.get(name, 0)) | mk_
            self.nonconst |= self.new_nonconst
            for name, top in self.new_hi.items():
                self.widen[name] += 1
                self.hi[name] = top if self.widen[name] <= 3 else (1 << self.vars[name]) - 1
            if rounds > 12:
                raise SystemExit("constant propagation did not converge")
        self.rounds = rounds


X = None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("--max-len", type=int, default=3)
    ap.add_argument("--max-reps", type=int, default=3)
    a = ap.parse_args()
    ex = Explorer(a.version, a.max_len, a.max_reps)
    t0 = time.time()
    ex.run()
    kinds = collections.Counter(re.sub(r"0x[0-9a-f]+", "", k.split(": ", 1)[1])[:60] for k in ex.unmod_notes.elements())
    print(f"explored in {time.time() - t0:.0f} s; paths ending in an exception (flag unmod if taken): {dict(kinds)}")
    import emit
    emit.write(ex)


if __name__ == "__main__":
    main()

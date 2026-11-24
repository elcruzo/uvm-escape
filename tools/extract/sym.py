"""Symbolic values for the lowering of the derived model (tools/extract/lower.py).

E is a hash-consed expression over unsigned integers.  Every node carries hi, an upper bound of
its value; w = bit length of hi is the width of the wire that the SystemVerilog back end
declares for it.  Python operators on E build expressions, so the generated coroutines of
sv2py.py run unchanged on symbolic state.  A truth test of a non-constant E asks the current
exploration context for a decision (path forking by re-execution).

Not supported, and raised loudly: a subtraction or bitwise inversion whose result is used
without a mask, int() of a symbol, a symbol as a container index.
"""

CTX = None          # the exploration context: object with decide(e) -> bool
_TABLE = {}
CMPS = ("eq", "ne", "lt", "le", "gt", "ge")


class E:
    __slots__ = ("op", "args", "hi", "lo", "uid", "m")     # m: mask of the bits that can be 1
    sv_sym = True

    @property
    def w(self):
        return max(1, self.hi.bit_length())

    def is_const(self):
        return self.op == "const"

    @property
    def val(self):
        return self.args[0]

    # arithmetic ---------------------------------------------------------------------------
    def __add__(self, o): return mk("add", self, lift(o))
    __radd__ = __add__
    def __mul__(self, o): return mk("mul", self, lift(o))
    __rmul__ = __mul__
    def __sub__(self, o): return Pending("sub", self, lift(o))
    def __rsub__(self, o): return Pending("sub", lift(o), self)
    def __invert__(self): return Pending("inv", self, None)
    def __neg__(self): return Pending("sub", lift(0), self)

    def __and__(self, o):
        if isinstance(o, Pending):
            return o.__and__(self)
        if isinstance(o, int) and o < 0:
            o &= (1 << self.w) - 1
        return mk("and", self, lift(o))
    __rand__ = __and__
    def __or__(self, o): return mk("or", self, lift(o))
    __ror__ = __or__
    def __xor__(self, o): return mk("xor", self, lift(o))
    __rxor__ = __xor__
    def __lshift__(self, o): return mk("shl", self, lift(o))
    def __rlshift__(self, o): return mk("shl", lift(o), self)
    def __rshift__(self, o): return mk("shr", self, lift(o))
    def __rrshift__(self, o): return mk("shr", lift(o), self)
    # comparison ---------------------------------------------------------------------------
    def __eq__(self, o): return mk("eq", self, lift(o)) if _num(o) else lift(0)
    def __ne__(self, o): return mk("ne", self, lift(o)) if _num(o) else lift(1)
    def __lt__(self, o): return mk("lt", self, lift(o))
    def __le__(self, o): return mk("le", self, lift(o))
    def __gt__(self, o): return mk("lt", lift(o), self)
    def __ge__(self, o): return mk("le", lift(o), self)
    def __hash__(self): return self.uid

    def __bool__(self):
        if self.op == "const":
            return self.args[0] != 0
        return CTX.decide(self)

    def __int__(self):
        if self.op == "const":
            return self.args[0]
        raise TypeError("int() of a symbolic value")
    __index__ = __int__

    def sv_signed(self, w):
        return self if self.hi < 1 << (w - 1) else Signed(self, w)

    def sv_lnot(self):
        return mk("eq", self, lift(0))

    def __repr__(self):
        if self.op == "const":
            return str(self.args[0])
        if self.op == "var":
            return self.args[0]
        return f"<{self.op}#{self.uid}>"
    __str__ = __repr__

    def __format__(self, spec):
        return repr(self)


class Signed:
    """A w-bit value read as two's complement; only comparisons are defined on it."""

    def __init__(self, e, w):
        self.e, self.w = e, w

    def _cmp(self, op, o, swap=False):
        if isinstance(o, Signed):
            b = o.e
        elif isinstance(o, int):
            b = lift(o & ((1 << self.w) - 1))
        else:
            b = lift(o)
        a = self.e
        if swap:
            a, b = b, a
        return mk(op, a, b, lift(self.w))

    def __lt__(self, o): return self._cmp("slt", o)
    def __le__(self, o): return self._cmp("sle", o)
    def __gt__(self, o): return self._cmp("slt", o, True)
    def __ge__(self, o): return self._cmp("sle", o, True)
    def __eq__(self, o): return mk("eq", self.e, o.e if isinstance(o, Signed) else lift(o & ((1 << self.w) - 1)))
    def __ne__(self, o): return mk("ne", self.e, o.e if isinstance(o, Signed) else lift(o & ((1 << self.w) - 1)))
    __hash__ = None


class Pending:
    """a - b or ~a before the mask that every translated statement applies."""

    def __init__(self, op, a, b):
        self.op, self.a, self.b = op, a, b

    def __and__(self, o):
        if isinstance(o, E) and not o.is_const():
            if self.op == "inv":            # ~a & x  with x symbolic
                return mk("andn", o, self.a)
            raise TypeError("mask of a pending subtraction is symbolic")
        m = o.val if isinstance(o, E) else o
        if m < 0:
            raise TypeError("negative mask")
        W = m.bit_length()
        if self.op == "inv":
            return mk("and", mk("notw", self.a, lift(W)), lift(m))
        return mk("and", mk("subw", self.a, self.b, lift(W)), lift(m))
    __rand__ = __and__

    def _bad(self, *a):
        raise TypeError("a subtraction or inversion of a symbolic value is used without a mask")
    __add__ = __radd__ = __eq__ = __lt__ = __gt__ = __le__ = __ge__ = __bool__ = __int__ = __or__ = _bad


def _num(o):
    return isinstance(o, (int, E)) and not isinstance(o, type(None))


def lift(x):
    if isinstance(x, E):
        return x
    if isinstance(x, bool):
        x = int(x)
    if not isinstance(x, int) or x < 0:
        raise TypeError(f"cannot lift {x!r} to a symbolic value")
    return _new("const", (x,), x, x)


def var(name, w, hi=None, mask=None):
    e = _new("var", (name, w), (1 << w) - 1 if hi is None else hi, 0)
    if mask is not None:
        e.m &= mask
        e.hi = min(e.hi, e.m)
    return e


def _new(op, args, hi, lo):
    key = (op,) + tuple(a.uid if isinstance(a, E) else a for a in args)
    e = _TABLE.get(key)
    if e is None:
        e = E.__new__(E)
        e.op, e.args, e.lo, e.uid = op, args, lo, len(_TABLE) + 1
        a = [x for x in args if isinstance(x, E)]
        full = (1 << max(1, hi.bit_length())) - 1 if hi else 0
        if op == "const":
            m = hi
        elif op in ("and", "andn"):
            m = a[0].m & (a[1].m if op == "and" else full)
        elif op in ("or", "xor"):
            m = a[0].m | a[1].m
        elif op == "shl" and a[1].is_const():
            m = a[0].m << a[1].val
        elif op == "shr" and a[1].is_const():
            m = a[0].m >> a[1].val
        elif op == "ite":
            m = a[1].m | a[2].m
        else:
            m = full
        e.m = m & full if op != "const" else m
        e.hi = min(hi, e.m)
        _TABLE[key] = e
    return e


def mk(op, *a):
    c = [x.is_const() for x in a]
    v = [x.val if x.is_const() else None for x in a]
    if op == "add":
        if all(c): return lift(v[0] + v[1])
        if c[0] and v[0] == 0: return a[1]
        if c[1] and v[1] == 0: return a[0]
        if c[0]: a = (a[1], a[0])
        return _new(op, a, a[0].hi + a[1].hi, a[0].lo + a[1].lo)
    if op == "mul":
        if all(c): return lift(v[0] * v[1])
        if (c[0] and v[0] == 0) or (c[1] and v[1] == 0): return lift(0)
        if c[0] and v[0] == 1: return a[1]
        if c[1] and v[1] == 1: return a[0]
        return _new(op, a, a[0].hi * a[1].hi, a[0].lo * a[1].lo)
    if op == "and":
        if all(c): return lift(v[0] & v[1])
        if c[0]: a, c, v = (a[1], a[0]), (c[1], c[0]), (v[1], v[0])
        if c[1]:
            if v[1] == 0 or a[0].hi == 0 or (a[0].m & v[1]) == 0: return lift(0)
            if a[0].m & ~v[1] == 0: return a[0]
            full = (1 << a[0].w) - 1
            if v[1] & full == full: return a[0]
            if a[0].op == "and" and a[0].args[1].is_const():          # (x & m1) & m2
                return mk("and", a[0].args[0], lift(a[0].args[1].val & v[1]))
            if a[0].op == "or":                                        # distribute a mask over an insertion
                l, r_ = mk("and", a[0].args[0], a[1]), mk("and", a[0].args[1], a[1])
                if l.is_const() or r_.is_const():
                    return mk("or", l, r_)
            if a[0].op == "shl" and a[0].args[1].is_const() and (v[1] >> a[0].args[1].val) == 0:
                return lift(0)
        if a[0] is a[1]: return a[0]
        return _new(op, a, min(a[0].hi, a[1].hi), 0)
    if op == "andn":                                                   # a & ~b
        if all(c): return lift(v[0] & ~v[1])
        return _new(op, a, a[0].hi, 0)
    if op in ("or", "xor"):
        if all(c): return lift(v[0] | v[1] if op == "or" else v[0] ^ v[1])
        if c[0] and v[0] == 0: return a[1]
        if c[1] and v[1] == 0: return a[0]
        if a[0] is a[1]: return a[0] if op == "or" else lift(0)
        return _new(op, a, (1 << max(a[0].w, a[1].w)) - 1 if (a[0].hi or a[1].hi) else 0,
                    max(a[0].lo, a[1].lo) if op == "or" else 0)
    if op == "shl":
        if all(c): return lift(v[0] << v[1])
        if c[0] and v[0] == 0: return lift(0)
        if c[1] and v[1] == 0: return a[0]
        if a[1].hi > 128: raise TypeError("shift amount too large")
        return _new(op, a, a[0].hi << a[1].hi, a[0].lo << a[1].lo)
    if op == "shr":
        if all(c): return lift(v[0] >> v[1])
        if c[1] and v[1] == 0: return a[0]
        if a[0].hi >> a[1].lo == 0: return lift(0)
        if c[1] and a[0].op == "shl" and a[0].args[1].is_const() and a[0].args[1].val == v[1]:
            return a[0].args[0]                                        # (x << k) >> k
        if c[1] and a[0].op == "or":                                   # shift distributes over an insertion
            l, r_ = mk("shr", a[0].args[0], a[1]), mk("shr", a[0].args[1], a[1])
            if l.is_const() or r_.is_const():
                return mk("or", l, r_)
        if c[1] and a[0].op == "and" and a[0].args[1].is_const():
            return mk("and", mk("shr", a[0].args[0], a[1]), lift(a[0].args[1].val >> v[1]))
        return _new(op, a, a[0].hi >> a[1].lo, a[0].lo >> a[1].hi)
    if op == "notw":                                                   # ~a mod 2^W
        W = v[1]
        if c[0]: return lift(~v[0] & ((1 << W) - 1))
        return _new(op, a, (1 << W) - 1, 0)
    if op == "subw":                                                   # (a - b) mod 2^W
        W = v[2]
        if c[0] and c[1]: return lift((v[0] - v[1]) & ((1 << W) - 1))
        if c[1] and v[1] == 0 and a[0].hi < (1 << W): return a[0]
        return _new(op, a, (1 << W) - 1, 0)
    if op in CMPS:
        if all(c):
            return lift(int({"eq": v[0] == v[1], "ne": v[0] != v[1], "lt": v[0] < v[1], "le": v[0] <= v[1]}[op]))
        x, y = a
        if op == "eq":
            if x is y: return lift(1)
            if x.hi < y.lo or y.hi < x.lo: return lift(0)
            if c[0]: a = (y, x)
        elif op == "ne":
            if x is y: return lift(0)
            if x.hi < y.lo or y.hi < x.lo: return lift(1)
            if c[0]: a = (y, x)
        elif op == "lt":
            if x is y or x.lo >= y.hi: return lift(0)
            if x.hi < y.lo: return lift(1)
        elif op == "le":
            if x is y or x.hi <= y.lo: return lift(1)
            if x.lo > y.hi: return lift(0)
        if a[0].hi <= 1 and a[1].is_const() and op in ("eq", "ne"):   # truth value compared with 0 / 1
            if (a[1].val == 1) == (op == "eq"): return a[0]
            if a[0].op in ("eq", "ne") or a[0].op in CMPS:
                return _neg(a[0])
        return _new(op, a, 1, 0)
    if op in ("slt", "sle"):                                           # signed comparison of W-bit values
        W = v[2]
        sg = lambda x: x - (1 << W) if (x >> (W - 1)) & 1 else x       # noqa: E731
        if c[0] and c[1]:
            return lift(int(sg(v[0]) < sg(v[1]) if op == "slt" else sg(v[0]) <= sg(v[1])))
        if a[0].hi < 1 << (W - 1) and a[1].hi < 1 << (W - 1):
            return mk("lt" if op == "slt" else "le", a[0], a[1])
        return _new(op, a, 1, 0)
    if op == "ite":
        if c[0]: return a[1] if v[0] else a[2]
        if a[1] is a[2]: return a[1]
        return _new(op, a, max(a[1].hi, a[2].hi), min(a[1].lo, a[2].lo))
    raise ValueError(op)


def _neg(e):
    inv = {"eq": "ne", "ne": "eq"}
    if e.op in inv:
        return mk(inv[e.op], *e.args)
    if e.op == "lt":
        return mk("le", e.args[1], e.args[0])
    if e.op == "le":
        return mk("lt", e.args[1], e.args[0])
    if e.op == "slt":
        return mk("sle", e.args[1], e.args[0], e.args[2])
    if e.op == "sle":
        return mk("slt", e.args[1], e.args[0], e.args[2])
    return _new("eq", (e, lift(0)), 1, 0)


def ite(c, a, b):
    return mk("ite", lift(c), lift(a), lift(b))


def band(a, b):
    return mk("and", lift(a), lift(b))


def bnot(a):
    return _neg(lift(a))


def nodes(roots):
    """All nodes reachable from the roots, in topological order (operands first)."""
    seen, out = set(), []
    stack = [(r, False) for r in roots]
    while stack:
        e, done = stack.pop()
        if done:
            out.append(e)
            continue
        if e.uid in seen:
            continue
        seen.add(e.uid)
        stack.append((e, True))
        for x in e.args:
            if isinstance(x, E) and x.uid not in seen:
                stack.append((x, False))
    return out


def variables(roots):
    return {e.args[0] for e in nodes(roots) if e.op == "var"}

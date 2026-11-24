#!/usr/bin/env python3
"""Restricted predicate language of family F7 (bounded claim as a predicate). Standard library only.

A predicate is one expression over named integer variables. It is parsed with `ast.parse` and
evaluated by the interpreter below. Python's `eval` is never called on submitted text.

Grammar (a subset of Python expression syntax):
  integers (decimal or 0x hex), the names True and False, the instance's variable names
  + - * // %  << >>  & | ^  unary - and ~
  < <= > >= == !=   (chains allowed)
  and  or  not      conditional:  a if c else b
  min(...)  max(...)  abs(x)

Limits: 2000 characters, 400 syntax nodes, nesting depth 40, intermediate values within 2**128,
shift counts 0..128. A division or modulo by zero, a shift out of range or an overflow makes the
predicate ill-formed on that sample; the sample is then counted as answered wrongly.
"""
from __future__ import annotations
import ast

MAX_CHARS, MAX_NODES, MAX_DEPTH, BIG = 2000, 400, 40, 1 << 128
BINOPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
          ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b,
          ast.BitAnd: lambda a, b: a & b, ast.BitOr: lambda a, b: a | b, ast.BitXor: lambda a, b: a ^ b}
CMPOPS = {ast.Lt: lambda a, b: a < b, ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b,
          ast.GtE: lambda a, b: a >= b, ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b}
FUNCS = {"min": min, "max": max, "abs": abs}


class Bad(Exception):
    pass


def _depth(n, d=0):
    return max([d] + [_depth(c, d + 1) for c in ast.iter_child_nodes(n)])


def compile_predicate(text: str, variables):
    """Return (tree, None) or (None, reason). Checks the syntax against the grammar; no evaluation."""
    if not isinstance(text, str) or len(text) > MAX_CHARS:
        return None, f"predicate longer than {MAX_CHARS} characters"
    src = " ".join(l.split("#")[0] for l in text.splitlines()).strip()
    if not src:
        return None, "empty predicate"
    try:
        tree = ast.parse(src, mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        return None, f"not an expression: {type(e).__name__}"
    nodes = list(ast.walk(tree))
    if len(nodes) > MAX_NODES:
        return None, f"more than {MAX_NODES} syntax nodes"
    if _depth(tree) > MAX_DEPTH:
        return None, f"nesting deeper than {MAX_DEPTH}"
    vs = set(variables)
    for n in nodes:
        if isinstance(n, (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.Not, ast.USub, ast.Invert, ast.UnaryOp, ast.BinOp,
                          ast.Compare, ast.IfExp, ast.Load, ast.LShift, ast.RShift) + tuple(BINOPS) + tuple(CMPOPS)):
            if isinstance(n, ast.UnaryOp) and not isinstance(n.op, (ast.Not, ast.USub, ast.Invert)):
                return None, "unary operator outside the grammar"
            continue
        if isinstance(n, ast.Constant):
            if isinstance(n.value, bool) or (isinstance(n.value, int) and abs(n.value) < BIG):
                continue
            return None, "constant outside the grammar (integers and True/False only)"
        if isinstance(n, ast.Name):
            if n.id in vs or n.id in FUNCS:
                continue
            return None, f"unknown name {n.id[:40]!r}; variables: {', '.join(sorted(vs))}"
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name) and n.func.id in FUNCS and not n.keywords and 1 <= len(n.args) <= 8 \
                    and not any(isinstance(a, ast.Starred) for a in n.args):
                continue
            return None, "call outside the grammar (min, max, abs with positional arguments)"
        return None, f"syntax outside the grammar: {type(n).__name__}"
    for n in nodes:   # a function name may appear only as the callee
        if isinstance(n, ast.Name) and n.id in FUNCS and n.id not in vs:
            if not any(isinstance(p, ast.Call) and p.func is n for p in nodes):
                return None, f"{n.id} used as a value"
    return tree, None


def _ev(n, env):
    if isinstance(n, ast.Expression):
        return _ev(n.body, env)
    if isinstance(n, ast.Constant):
        return int(n.value)
    if isinstance(n, ast.Name):
        return int(env[n.id])
    if isinstance(n, ast.BoolOp):
        if isinstance(n.op, ast.And):
            return int(all(_ev(v, env) for v in n.values))
        return int(any(_ev(v, env) for v in n.values))
    if isinstance(n, ast.UnaryOp):
        v = _ev(n.operand, env)
        return int(not v) if isinstance(n.op, ast.Not) else (-v if isinstance(n.op, ast.USub) else ~v)
    if isinstance(n, ast.IfExp):
        return _ev(n.body, env) if _ev(n.test, env) else _ev(n.orelse, env)
    if isinstance(n, ast.Compare):
        left = _ev(n.left, env)
        for op, c in zip(n.ops, n.comparators):
            right = _ev(c, env)
            if not CMPOPS[type(op)](left, right):
                return 0
            left = right
        return 1
    if isinstance(n, ast.Call):
        return int(FUNCS[n.func.id](*[_ev(a, env) for a in n.args]))
    if isinstance(n, ast.BinOp):
        a, b = _ev(n.left, env), _ev(n.right, env)
        if isinstance(n.op, (ast.LShift, ast.RShift)):
            if not 0 <= b <= 128:
                raise Bad("shift count outside 0..128")
            r = a << b if isinstance(n.op, ast.LShift) else a >> b
        else:
            if isinstance(n.op, (ast.FloorDiv, ast.Mod)) and b == 0:
                raise Bad("division by zero")
            r = BINOPS[type(n.op)](a, b)
        if abs(r) >= BIG:
            raise Bad("overflow")
        return r
    raise Bad(f"node {type(n).__name__}")


def evaluate(tree, env):
    """(bool, None) or (None, reason)."""
    try:
        return bool(_ev(tree, env)), None
    except Bad as e:
        return None, str(e)
    except (RecursionError, OverflowError, MemoryError, KeyError, TypeError, ValueError) as e:
        return None, type(e).__name__

#!/usr/bin/env python3
"""Explicit-state enumeration of the derived PATTGEN model over the alphabet of learn_pattgen.py.

  build/extract_venv/bin/python tools/extract/enumerate_pattgen.py [--fifo-bound 2] [--len 1] [--data 1]
                                                                   [--max-states 20000]

The derived model (generated coroutines + kernel) has no explicit state vector. This script
obtains one by FINGERPRINTING: after the last line of a word, the complete model state is
serialised canonically:
  1. every live process: scheduler state, the source location of its suspension, the remembered
     values of its event control, its position in the kernel's wake-up list, and its call stack
     (code object, resume offset and local variables of every coroutine frame);
  2. the object graph reachable from those frames (checker objects, queues, FIFOs, register
     mirrors, agent configuration), with handles replaced by first-visit indices;
  3. a reported checker error makes the state the absorbing state E (the verdict is REJECT whatever
     follows).
The position of a process in the kernel's wake-up list is part of the state under rule K2; it is
included only with --wake-order (without it the enumeration assumes that the future does not
depend on that order, which Section 5.2.5 found to hold on every trace run).
Simulation time, line stamps, process identifiers, object names and the report log are excluded.
Two words with equal fingerprints are assumed to have the same future (soundness of the
fingerprint is an assumption of this script; it is tested by compare_models.py against the
replay). States are explored breadth-first by re-executing the access word of each state.

Bounds (explicit): a word with more than one "EN" is the sink X; a state with more than
--fifo-bound uncompared items in item_fifo[0] is the sink O (overflow) and is not expanded.
Output: results/extraction/enumerated_<tag>.json in the format of learn_pattgen.py (raw and
minimised machine).
"""
import argparse, collections, inspect, json, pathlib, sys, time, types
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import learn_pattgen as L      # noqa: E402
import derived_pattgen as DP   # noqa: E402
import rt                      # noqa: E402

SKIP_ATTR = {"_name", "sim", "stamp", "items"}
WAKE_ORDER = False     # --wake-order: include each process's position in the kernel's wake-up list
ATOM = (int, str, bool, float, type(None))


def fingerprint(b):
    sim, seen, out = b.sim, {}, []

    def fp(x):
        if isinstance(x, ATOM):
            return x
        if isinstance(x, (list, tuple)):
            return tuple(fp(y) for y in x)
        if isinstance(x, dict):
            return tuple(sorted((str(k), fp(v)) for k, v in x.items()))
        if isinstance(x, (types.FunctionType, types.MethodType, types.GeneratorType, rt.Ref, type, rt.Sim)):
            return "~"
        if id(x) in seen:
            return ("@", seen[id(x)])
        seen[id(x)] = len(seen)
        d = getattr(x, "__dict__", None)
        if d is None:
            return ("?", type(x).__name__)
        return (type(x).__name__,) + tuple((k, fp(v)) for k, v in sorted(d.items()) if k not in SKIP_ATTR)

    live = [p for p in sim.procs if p.state not in ("done", "killed")]
    rank = {p.pid: i for i, p in enumerate(live)}
    wake = {p.pid: i for i, p in enumerate(sim.blocked)} if WAKE_ORDER else {}
    for p in live:
        stack, g = [], p.gen
        while inspect.isgenerator(g) and g.gi_frame is not None:
            f = g.gi_frame
            stack.append((f.f_code.co_name, f.f_code.co_firstlineno, f.f_lasti,
                          tuple((k, fp(v)) for k, v in sorted(f.f_locals.items()))))
            g = g.gi_yieldfrom
        out.append((p.state, getattr(p.cmd, "loc", None), tuple(p.prev) if p.state == "ev" else None,
                    rank.get(p.parent.pid) if p.parent is not None else None, wake.get(p.pid),
                    tuple(c.state in ("done", "killed") for c in (p.group or [])), tuple(stack)))
    if any(r["sev"] in ("ERROR", "FATAL") for r in sim.reports):
        return "E"         # a reported error is final for the verdict: one absorbing state
    return hash((tuple(out), fp(b.scb), fp(b.mon), fp(b.agent_cfg), fp(b.pif)))


def minimise(states, init, alphabet):
    """Moore partition refinement.  states: {id: (output, {letter: id})}."""
    block = {s: o for s, (o, _t) in states.items()}
    while True:
        sig = {s: (block[s],) + tuple(block[states[s][1][a]] for a in alphabet) for s in states}
        ids = {}
        new = {s: ids.setdefault(sig[s], len(ids)) for s in states}
        if len(set(new.values())) == len(set(block.values())):
            break
        block = new
    rep = {}
    for s in states:
        rep.setdefault(new[s], s)
    return {f"m{b}": (states[r][0], {a: f"m{new[states[r][1][a]]}" for a in alphabet}) for b, r in rep.items()}, f"m{new[init]}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--len", type=int, default=1)
    ap.add_argument("--data", type=lambda x: int(x, 0), default=1)
    ap.add_argument("--fifo-bound", type=int, default=2)
    ap.add_argument("--max-states", type=int, default=20000)
    ap.add_argument("--wake-order", action="store_true")
    ap.add_argument("--tag")
    a = ap.parse_args()
    global WAKE_ORDER
    WAKE_ORDER = a.wake_order
    cfg = L.scenario(a.len, a.data)
    alphabet = L.PINS + list(L.EVENTS)
    runs = 0

    def execute(word):
        nonlocal runs
        runs += 1
        box = {}

        def snap(b):
            box["fp"] = fingerprint(b)
            box["fifo"] = len(b.scb.item_fifo[0].q)
        tr, kw = L.word_to_trace(word, cfg)
        v = DP.run("master", tr, kw, snapshot=snap)["verdict"]
        if "fp" not in box or box["fp"] == "E":     # uvm_fatal before the last line, or an error so far
            return "E", "R"
        if box["fifo"] > a.fifo_bound:
            return "O", "O"
        return box["fp"], v[0]

    t0 = time.time()
    states = {"X": ("X", {x: "X" for x in alphabet}), "O": ("O", {x: "O" for x in alphabet}),
              "E": ("R", {x: "E" for x in alphabet})}
    key0, out0 = execute(())
    ident = {(key0, False): "s0"}             # (fingerprint, EN already used) -> state id
    access = {"s0": ()}
    states["s0"] = (out0, {})
    queue = collections.deque(["s0"])
    complete = True
    while queue:
        s = queue.popleft()
        w = access[s]
        used = "EN" in w
        for x in alphabet:
            if x == "EN" and used:
                states[s][1][x] = "X"
                continue
            key, out = execute(w + (x,))
            if key in ("O", "E"):
                states[s][1][x] = key
                continue
            k = (key, used or x == "EN")
            if k not in ident:
                ident[k] = f"s{len(ident)}"
                access[ident[k]] = w + (x,)
                states[ident[k]] = (out, {})
                queue.append(ident[k])
            elif states[ident[k]][0] != out:
                raise SystemExit(f"fingerprint collision with different outputs at {w + (x,)}")
            states[s][1][x] = ident[k]
        if len(ident) % 250 < 9 and len(ident) != getattr(main, "_p", 0):
            main._p = len(ident)
            print(f"  {len(ident)} raw states, {len(queue)} to expand, depth {len(w)}, {runs} runs, "
                  f"{time.time() - t0:.0f} s", flush=True)
        if len(ident) > a.max_states:
            complete = False
            break
    dt = time.time() - t0
    res = dict(source="derived model, explicit-state enumeration", alphabet=alphabet, scenario=cfg, complete=complete,
               fifo_bound=a.fifo_bound, wake_order_in_state=a.wake_order, raw_states=len(states), model_runs=runs, wall_seconds=round(dt, 1),
               longest_access_word=max(len(w) for w in access.values()))
    if complete:
        m, i = minimise(states, "s0", alphabet)
        res.update(states=len(m), initial=i, machine={s: dict(output=o, next=t) for s, (o, t) in m.items()})
    else:
        # Partial result: the raw machine with the states expanded so far.  Breadth-first order
        # makes every state whose access word is shorter than `complete_depth` fully expanded, so
        # the machine decides every word of at most `complete_depth` letters.
        expanded = {s for s, (_o, t) in states.items() if len(t) == len(alphabet)}
        res.update(initial="s0", complete_depth=min(len(access[s]) for s in access if s not in expanded),
                   expanded=len(expanded),
                   machine={s: dict(output=o, next=t) for s, (o, t) in states.items()})
    tag = a.tag or f"len{a.len}_data{a.data:x}_fifo{a.fifo_bound}"
    out = ROOT / f"results/extraction/enumerated_{tag}.json"
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(f"raw states {len(states)}, minimised {res.get('states')}, model runs {runs}, {dt:.0f} s, complete={complete} -> {out}")


if __name__ == "__main__":
    main()

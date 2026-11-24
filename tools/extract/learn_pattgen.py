#!/usr/bin/env python3
"""Active automata learning of the PATTGEN checker's accept/reject behaviour (spike, route C).

  build/extract_venv/bin/python tools/extract/learn_pattgen.py --oracle hand|derived|replay
        [--alg lstar|kv] [--len 1] [--data 1] [--no-rd0] [--seed 1] [--jobs 2] [--budget N]

Scenario (fixed, explicit): master version, channel 0, PREDIV = 0, REPS = 0, LEN = --len
(pattern of len+1 bits), DATA = --data, POLARITY = 0, inactive levels 0, all configuration
actions and update_pattgen_agent_cfg before line 0 (replay plan "pre").

Input alphabet: one letter = one trace line.
  "00" "01" "10" "11"   the pins (pcl, pda) take these values on the line; no action
  "EN"                  pins held; CTRL write with enable_ch0 = 1
  "DONE"                pins held; INTR_STATE read returning done_ch0 = 1 and channel_done = 2'b01
  "DIS"                 pins held; CTRL write with enable_ch0 = 0
  "CD0"                 pins held; channel_done = 2'b00
  "RD0"                 pins held; INTR_STATE read returning 0           (omitted with --no-rd0)
Output of a word: the checker's verdict if the test ends after the last line: "A" (ACCEPT) or
"R" (REJECT).  Bound: a word with more than one "EN" has output "X" (outside the scenario;
without this bound the expectation queue is unbounded and the language is not regular).

Oracles (membership):
  replay   harness/replay_pattgen (the real UVM classes; one simulator run per word)
  hand     checker_models/pattgen/pattgen_checker_model.py (hand port)
  derived  tools/extract/derived_pattgen.py (mechanically derived model)
Equivalence is approximated by testing: per round, for every hypothesis state its access word
followed by random continuations, plus random scenario words (BatchEq).  The learned model is
written to results/extraction/learned_<oracle>_<tag>.json with the query counts.
"""
import argparse, collections, concurrent.futures as cf, json, pathlib, random, sys, time
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "checker_models/pattgen/xcheck"))
import replay_diff as RD       # noqa: E402
RP, T, PM = RD.RP, RD.T, RD.PM

PINS = ["00", "01", "10", "11"]
EVENTS = {"EN": "en", "DONE": "rd1", "DIS": "dis", "CD0": "cd0", "RD0": "rd0"}


def scenario(length=1, data=1):
    return dict(prediv=0, len=length, reps=0, data=data, polarity=0, inact_pcl=0, inact_pda=0)


def word_to_trace(word, cfg):
    """(trace, plan options) of a word."""
    cyc, at, pcl, pda = [], {v: [] for v in EVENTS.values()}, 0, 0
    for i, a in enumerate(word):
        if a in PINS:
            pcl, pda = int(a[0]), int(a[1])
        else:
            at[EVENTS[a]].append(i)
        cyc.append((0, 0, pcl, pda))
    plan_kw = dict(cfg_at=-1, clear=False, disable=False, at=at)
    return T.Trace(dict(cfg), cyc), plan_kw


class Membership:
    def __init__(self, kind, cfg, jobs=2):
        self.kind, self.cfg, self.jobs = kind, cfg, jobs
        self.cache, self.runs, self.seconds = {}, 0, 0.0
        if kind == "replay":
            self.exe = RP.build("master")
        if kind == "derived":
            import derived_pattgen
            self.DP = derived_pattgen

    def _run(self, word):
        tr, kw = word_to_trace(word, self.cfg)
        if self.kind == "replay":
            text, meta = RP.prepare(tr, "master", False, **kw)
            v = RP.simulate(self.exe, text, meta)["verdict"]
        elif self.kind == "hand":
            v = RD.run_port("master", tr, kw)["verdict"]
        else:
            v = self.DP.run("master", tr, kw)["verdict"]
        if v not in ("ACCEPT", "REJECT"):
            raise RuntimeError(f"oracle failure on {word}: {v}")
        return v[0]

    def out(self, word):
        word = tuple(word)
        if word.count("EN") > 1:
            return "X"
        if word not in self.cache:
            t0 = time.time()
            self.cache[word] = self._run(word)
            self.runs += 1
            self.seconds += time.time() - t0
        return self.cache[word]

    def batch(self, words):
        todo = [w for w in set(map(tuple, words)) if w.count("EN") <= 1 and w not in self.cache]
        t0 = time.time()
        if self.kind == "replay" and self.jobs > 1:
            with cf.ThreadPoolExecutor(max_workers=self.jobs) as ex:
                res = list(ex.map(self._run, todo))
        else:
            res = [self._run(w) for w in todo]
        self.cache.update(zip(todo, res))
        self.runs += len(todo)
        self.seconds += time.time() - t0


def rand_word(rng, alphabet, max_len, one_en=0.9):
    n = rng.randint(1, max_len)
    w, en = [], False
    ev = [a for a in alphabet if a not in PINS]
    for _ in range(n):
        a = rng.choice(PINS) if rng.random() < 0.6 else rng.choice(ev)
        if a == "EN" and en and rng.random() < one_en:
            a = rng.choice(PINS)
        en = en or a == "EN"
        w.append(a)
    return tuple(w)


def moore_out(states, init, word):
    s = init
    for a in word:
        s = states[s][1][a]
    return states[s][0]


def to_table(hyp):
    """aalpy MooreMachine -> ({state_id: (output, {letter: state_id})}, initial id)."""
    return {s.state_id: (s.output, {a: t.state_id for a, t in s.transitions.items()}) for s in hyp.states}, \
        hyp.initial_state.state_id


def difference(m1, i1, m2, i2, alphabet):
    """Shortest word on which two Moore machines differ, or None (product breadth-first search)."""
    seen, q = {(i1, i2)}, collections.deque([((i1, i2), ())])
    while q:
        (a, b), w = q.popleft()
        if m1[a][0] != m2[b][0]:
            return w
        for x in alphabet:
            nxt = (m1[a][1][x], m2[b][1][x])
            if nxt not in seen:
                seen.add(nxt)
                q.append((nxt, w + (x,)))
    return None


def main():
    from aalpy.base import SUL, Oracle
    from aalpy.learning_algs import run_Lstar, run_KV
    ap = argparse.ArgumentParser()
    ap.add_argument("--oracle", required=True, choices=["hand", "derived", "replay"])
    ap.add_argument("--alg", default="lstar", choices=["lstar", "kv"])
    ap.add_argument("--len", type=int, default=1)
    ap.add_argument("--data", type=lambda x: int(x, 0), default=1)
    ap.add_argument("--no-rd0", action="store_true")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--per-state", type=int, default=6, help="equivalence test: random continuations per state")
    ap.add_argument("--walk", type=int, default=8, help="equivalence test: maximum continuation length")
    ap.add_argument("--n-random", type=int, default=200, help="equivalence test: random scenario words per round")
    ap.add_argument("--max-len", type=int, default=24)
    ap.add_argument("--budget", type=int, default=0,
                    help="stop after this many oracle runs (0: none); the last hypothesis is written with complete=false")
    ap.add_argument("--tag")
    a = ap.parse_args()
    alphabet = PINS + [e for e in EVENTS if not (a.no_rd0 and e == "RD0")]
    cfg = scenario(a.len, a.data)
    mem = Membership(a.oracle, cfg, a.jobs)
    rng = random.Random(a.seed)
    log = []

    class BudgetExceeded(Exception):
        pass

    class WordSUL(SUL):
        def pre(self):
            self.w = []

        def post(self):
            pass

        def step(self, letter):
            if letter is not None:
                self.w.append(letter)
            return mem.out(self.w)

        def query(self, word):
            self.num_queries += 1
            self.num_steps += len(word)
            if a.budget and mem.runs > a.budget:
                raise BudgetExceeded()
            return [None] * (max(len(word), 1) - 1) + [mem.out(word)]

    class BatchEq(Oracle):
        def find_cex(self, hyp):
            states, init = to_table(hyp)
            last["hyp"] = hyp                 # kept so that a run stopped by --budget still yields a model
            words = set()
            for s in hyp.states:
                for _ in range(a.per_state):
                    words.add(tuple(s.prefix) + tuple(rng.choice(alphabet) for _ in range(rng.randint(1, a.walk))))
            for _ in range(a.n_random):
                words.add(rand_word(rng, alphabet, a.max_len))
            before = mem.runs
            mem.batch(words)
            self.num_queries += len(words)
            cex = None
            for w in sorted(words, key=len):
                if moore_out(states, init, w) != mem.out(w):
                    cex = w
                    break
            log.append(dict(states=len(states), eq_words=len(words), eq_runs=mem.runs - before, runs_total=mem.runs,
                            cex_len=len(cex) if cex else None, seconds=round(time.time() - t0, 1)))
            print(f"  round {len(log)}: {len(states)} states, {mem.runs} oracle runs, "
                  f"cex {'none' if cex is None else len(cex)}", flush=True)
            if a.budget and mem.runs > a.budget:
                raise BudgetExceeded()
            return cex

    last = {}
    sul = WordSUL()
    eq = BatchEq(alphabet, sul)
    t0 = time.time()
    hyp, complete = None, True
    try:
        if a.alg == "lstar":
            hyp = run_Lstar(alphabet, sul, eq, automaton_type="moore", cache_and_non_det_check=False, print_level=0)
        else:
            hyp = run_KV(alphabet, sul, eq, automaton_type="moore", cache_and_non_det_check=False, print_level=0)
    except BudgetExceeded:
        complete = False
        hyp = last.get("hyp")             # the last hypothesis the learner proposed
    dt = time.time() - t0
    tag = a.tag or f"len{a.len}_data{a.data:x}{'_nord0' if a.no_rd0 else ''}_{a.alg}"
    res = dict(oracle=a.oracle, algorithm=a.alg, alphabet=alphabet, scenario=cfg, seed=a.seed, complete=complete,
               oracle_runs=mem.runs, oracle_seconds=round(mem.seconds, 1), wall_seconds=round(dt, 1),
               learner_membership_queries=sul.num_queries, equivalence_rounds=log,
               eq_settings=dict(per_state=a.per_state, walk=a.walk, n_random=a.n_random, max_len=a.max_len))
    if hyp is not None:
        states, init = to_table(hyp)
        res.update(states=len(states), initial=init,
                   machine={s: dict(output=o, next=tr) for s, (o, tr) in states.items()})
    out = ROOT / f"results/extraction/learned_{a.oracle}_{tag}.json"
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(f"{a.oracle}/{a.alg}: complete={complete} states={res.get('states')} oracle runs={mem.runs} "
          f"({mem.seconds:.0f} s in the oracle, {dt:.0f} s wall), rounds={len(log)} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

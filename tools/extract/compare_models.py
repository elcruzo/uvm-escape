#!/usr/bin/env python3
"""Compare learned Moore machines with each other and with an oracle.

  build/extract_venv/bin/python tools/extract/compare_models.py diff A.json B.json
  build/extract_venv/bin/python tools/extract/compare_models.py test MODEL.json --oracle replay|hand|derived
                                                                [--n 2000] [--seed 7] [--max-len 24] [--jobs 2]

  build/extract_venv/bin/python tools/extract/compare_models.py bounded ENUMERATED.json B.json

diff: exact comparison by product breadth-first search; prints the shortest distinguishing word.
bounded: ENUMERATED.json is a partial machine of enumerate_pattgen.py; exhaustive comparison on
      all words up to the depth to which it is complete, except words with a second "EN"
      (output X) and words that exceed the FIFO bound of the enumeration (output O).
test: conformance test of a model against an oracle on words that the learner did not choose:
      for every state of the model its access word plus a random continuation, and random
      scenario words; prints the agreement count and writes results/extraction/conf_<...>.json.
"""
import argparse, collections, json, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import learn_pattgen as L  # noqa: E402


def load(path):
    d = json.load(open(path))
    return {s: (v["output"], v["next"]) for s, v in d["machine"].items()}, d["initial"], d


def access_words(m, init, alphabet):
    acc, q = {init: ()}, collections.deque([init])
    while q:
        s = q.popleft()
        for a in alphabet:
            t = m[s][1][a]
            if t not in acc:
                acc[t] = acc[s] + (a,)
                q.append(t)
    return acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["diff", "test", "bounded"])
    ap.add_argument("models", nargs="+")
    ap.add_argument("--oracle", choices=["replay", "hand", "derived"])
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--max-len", type=int, default=24)
    ap.add_argument("--walk", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    m1, i1, d1 = load(a.models[0])
    alphabet = d1["alphabet"]
    if a.cmd == "bounded":
        # models[0]: a partial machine of enumerate_pattgen.py (complete to depth D); models[1]: a
        # total machine.  Exhaustive comparison on all words of at most D letters that do not
        # reach the overflow state O of the partial machine.
        m2, i2, d2 = load(a.models[1])
        depth, seen, q, n_pairs = d1["complete_depth"], {(i1, i2)}, collections.deque([((i1, i2), ())]), 0
        found = None
        while q and found is None:
            (x, y), w = q.popleft()
            n_pairs += 1
            if m2[y][0] == "X":       # second EN: outside the scenario in both conventions
                continue
            if m1[x][0] != "O" and m1[x][0] != m2[y][0]:
                found = w
                break
            if m1[x][0] == "O" or len(w) >= depth:
                continue
            for l in alphabet:
                nxt = (m1[x][1][l], m2[y][1][l])
                if nxt not in seen:
                    seen.add(nxt)
                    q.append((nxt, w + (l,)))
        print(f"{pathlib.Path(a.models[0]).name} (partial, complete to depth {depth}) vs {pathlib.Path(a.models[1]).name} "
              f"({len(m2)} states): {n_pairs} state pairs examined; " +
              ("no difference on any word of at most %d letters outside the overflow bound" % depth if found is None
               else f"differ on {' '.join(found)} (length {len(found)}): {m1[x][0]} vs {m2[y][0]}"))
        return 0
    if a.cmd == "diff":
        m2, i2, d2 = load(a.models[1])
        w = L.difference(m1, i1, m2, i2, alphabet)
        print(f"{pathlib.Path(a.models[0]).name} ({len(m1)} states) vs {pathlib.Path(a.models[1]).name} "
              f"({len(m2)} states): " + ("EQUIVALENT" if w is None else
              f"differ on {' '.join(w)} (length {len(w)}): {L.moore_out(m1, i1, w)} vs {L.moore_out(m2, i2, w)}"))
        return 0
    rng = random.Random(a.seed)
    mem = L.Membership(a.oracle, d1["scenario"], a.jobs)
    acc = access_words(m1, i1, alphabet)
    words = set()
    states = sorted(acc)
    while len(words) < a.n // 2:
        s = rng.choice(states)
        words.add(acc[s] + tuple(rng.choice(alphabet) for _ in range(rng.randint(1, a.walk))))
    while len(words) < a.n:
        words.add(L.rand_word(rng, alphabet, a.max_len))
    words = sorted(words)
    mem.batch(words)
    bad = [w for w in words if L.moore_out(m1, i1, w) != mem.out(w)]
    outs = collections.Counter(mem.out(w) for w in words)
    res = dict(model=a.models[0], model_states=len(m1), oracle=a.oracle, words=len(words), agree=len(words) - len(bad),
               oracle_outputs=dict(outs), oracle_runs=mem.runs, oracle_seconds=round(mem.seconds, 1), seed=a.seed,
               disagreements=[dict(word=" ".join(w), model=L.moore_out(m1, i1, w), oracle=mem.out(w)) for w in bad[:20]])
    out = ROOT / f"results/extraction/conf_{pathlib.Path(a.models[0]).stem}_vs_{a.oracle}_s{a.seed}.json"
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(f"{pathlib.Path(a.models[0]).name} ({len(m1)} states) vs oracle {a.oracle}: {res['agree']} of {len(words)} "
          f"words agree; oracle outputs {dict(outs)}; {mem.runs} runs in {mem.seconds:.0f} s -> {out.name}")
    for b in res["disagreements"][:3]:
        print("   ", b)
    return 0


if __name__ == "__main__":
    sys.exit(main())

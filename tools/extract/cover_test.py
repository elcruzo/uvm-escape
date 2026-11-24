#!/usr/bin/env python3
"""Transition-cover test: the words that reach every enumerated state of the derived model,
each extended by every letter, run through another oracle.

  build/extract_venv/bin/python tools/extract/cover_test.py ENUMERATED.json --oracle hand|replay
                                                            [--sample N] [--seed 5] [--jobs 2]

ENUMERATED.json is the (partial or complete) machine of enumerate_pattgen.py. For every expanded
state s with access word w and every letter x, the word w.x has the output the derived model
gave when the machine was built. The oracle is run on the same word and the outputs are
compared. Words whose derived output is O (FIFO bound of the enumeration) or X are skipped.
Unlike random words, these words reach every enumerated state at least once.
Output: results/extraction/cover_<enumerated>_vs_<oracle>.json.
"""
import argparse, collections, json, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import learn_pattgen as L       # noqa: E402
import compare_models as C      # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--oracle", required=True, choices=["hand", "replay"])
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    m, init, d = C.load(a.model)
    alphabet = d["alphabet"]
    acc, q = {init: ()}, collections.deque([init])
    while q:
        s = q.popleft()
        for x in alphabet:
            t = m[s][1].get(x)
            if t is not None and t not in acc:
                acc[t] = acc[s] + (x,)
                q.append(t)
    words = {}
    for s, w in acc.items():
        if m[s][0] in ("O", "X") or s == "E":
            continue
        for x in alphabet:
            t = m[s][1].get(x)
            if t is not None and m[t][0] not in ("O", "X"):
                words[w + (x,)] = m[t][0]
    items = sorted(words.items())
    if a.sample and a.sample < len(items):
        items = random.Random(a.seed).sample(items, a.sample)
    mem = L.Membership(a.oracle, d["scenario"], a.jobs)
    mem.batch([w for w, _o in items])
    bad = [(w, o, mem.out(w)) for w, o in items if mem.out(w) != o]
    res = dict(model=a.model, oracle=a.oracle, transition_cover_words=len(words), words_run=len(items),
               agree=len(items) - len(bad), outputs=dict(collections.Counter(o for _w, o in items)),
               longest_word=max(len(w) for w, _o in items), oracle_seconds=round(mem.seconds, 1),
               disagreements=[dict(word=" ".join(w), derived=o, oracle=r) for w, o, r in bad[:20]])
    out = ROOT / f"results/extraction/cover_{pathlib.Path(a.model).stem}_vs_{a.oracle}.json"
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(f"{a.oracle}: {res['agree']} of {len(items)} transition-cover words agree (of {len(words)}); "
          f"derived outputs {res['outputs']}; longest {res['longest_word']}; {mem.seconds:.0f} s -> {out.name}")
    for b in res["disagreements"][:3]:
        print("   ", b)


if __name__ == "__main__":
    main()

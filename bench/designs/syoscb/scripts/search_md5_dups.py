#!/usr/bin/env python3
"""Exhaustive small search for streams with duplicate items on MD5 (hash) queues, ordered_next=1 (default).
Q2 is every distinct permutation of Q1 (so OOO spec is always PASS, IO/IOP spec PASS iff identical order).
Two timings: 'q1first' (all Q1 items, then all Q2 items) and 'alt' (Q1[i] then Q2[i]).
Usage: search_md5_dups.py <binary> <outdir> <cmp> <maxlen>
"""
import itertools, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_case

ALPHA = {"A": (0x10, 0x11223344), "B": (0x20, 0x55667788), "C": (0x30, 0x99AABBCC)}

def events(s1, s2, timing):
    ev = []
    for i, c in enumerate(s1):
        ev.append([10 * i if timing == "q1first" else 20 * i, "add", "Q1", "P1", *ALPHA[c], -1])
    for i, c in enumerate(s2):
        ev.append([1000 + 10 * i if timing == "q1first" else 20 * i + 10, "add", "Q2", "P1", *ALPHA[c], -1])
    return sorted(ev, key=lambda e: e[0])

def main():
    binary, outdir, cmp, maxlen = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    os.makedirs(outdir, exist_ok=True)
    rows, cnt = [], collections.Counter()
    for n in range(2, maxlen + 1):
        for s1 in itertools.product("ABC" if n <= 4 else "AB", repeat=n):
            if len(set(s1)) == len(s1):
                continue                      # only streams with at least one duplicate
            for s2 in sorted(set(itertools.permutations(s1))):
                for timing in ("q1first", "alt"):
                    name = f"{cmp}_{''.join(s1)}_{''.join(s2)}_{timing}"
                    case = dict(name=name, args={"CMP": cmp, "QT": "md5"}, events=events(s1, s2, timing))
                    r = run_case.run(binary, case, outdir)
                    cnt[r["cls"]] += 1
                    rows.append(r)
                    if r["cls"] != "agree":
                        print(f"{name:<40} spec={r['spec']} checker={r['checker']} ids={r['ids']} => {r['cls']}", flush=True)
                    else:
                        os.remove(os.path.join(outdir, name + ".log")); os.remove(os.path.join(outdir, name + ".ev"))
    json.dump(rows, open(os.path.join(outdir, f"search_{cmp}.json"), "w"), indent=0)
    print(cmp, dict(cnt))

if __name__ == "__main__":
    main()

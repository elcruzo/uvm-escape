#!/usr/bin/env python3
"""E11 arithmetic oracle, written from the protocol description only (no checker code):
an operation with unsigned 2-bit operands a, b is correct iff the 3-bit result y == a + b.

  arithmetic_oracle.py                 print the 128-case table summary
  arithmetic_oracle.py <unit-log>      check a sb_unit_test log: for every CASE line, the original
                                       scoreboard's message must be 'Test: OK!' iff the oracle says correct
"""
import re, sys

def correct(a: int, b: int, y: int) -> bool:
    return y == a + b

def table():
    return [(a, b, y, correct(a, b, y)) for a in range(4) for b in range(4) for y in range(8)]

if __name__ == "__main__":
    t = table()
    print(f"cases={len(t)} correct={sum(c for *_, c in t)} wrong={sum(not c for *_, c in t)}")
    if len(sys.argv) > 1:
        lines = open(sys.argv[1]).read().splitlines()
        agree = n = 0
        for i, l in enumerate(lines):
            m = re.match(r"CASE a=(\d) b=(\d) y=(\d)", l)
            if not m: continue
            a, b, y = map(int, m.groups())
            msg = next(x for x in lines[i + 1:] if "[compare]" in x)
            n += 1; agree += (("Test: OK!" in msg) == correct(a, b, y))
        print(f"scoreboard comparison agrees with oracle on {agree}/{n} cases")

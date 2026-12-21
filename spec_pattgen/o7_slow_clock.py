#!/usr/bin/env python3
"""O7 regression corpus: a `pcl` period two or three times the configured one must be reported.

Each trace is the documented pattern of a configuration whose half period is k times the configured one (k = 2, 3), rendered by
`reading()` under the default reading of every other choice (start latency LAT_DEF, register inactive levels), and judged against
the configured value. Every such trace breaks REQ-01, so `judge` must set a violation; before the fix the open-latency reading
(`late`) swallowed some of them (bench/AUDIT_04.md 5.3, bench/AUDIT_05b.md: 23 of 32 on f3-pattgen-eg-prediv). Correct traces of the
same configurations (k = 1) must stay accepted, so the fix cannot be "report everything".

  python3 o7_slow_clock.py            prints counts; exit 0 only if every slow trace is reported and every correct one accepted
"""
import itertools
import sys

import pattgen_spec_model as M

DATA = (0x8E, 0x01, 0xA5, 0x3C)


def configs():
    for ver, pol, ipcl, ipda, prediv, ln, data in itertools.product(("master", "earlgrey"), (0, 1), (0, 1), (0, 1), range(8), (3, 8), DATA):
        yield ver, dict(prediv=prediv, len=ln, reps=0, data=data, polarity=pol, inact_pcl=ipcl, inact_pda=ipda)


def trace(cfg, k, ver):
    slow = dict(cfg, prediv=k * (cfg["prediv"] + 1) - 1)
    n = 8 + 2 * (slow["prediv"] + 1) * (cfg["len"] + 1) + 24
    en = [0] * 4 + [1] * (n - 4)
    pcl, pda, done = M.reading(slow, en, ver)
    return en, done, pcl, pda


def judge(cfg, k, ver):
    en, done, pcl, pda = trace(cfg, k, ver)
    return M.judge(cfg, en, done, pcl, pda, ver)


def main():
    missed, false_rej, n_slow, n_ok = [], [], 0, 0
    for ver, cfg in configs():
        r = judge(cfg, 1, ver)
        n_ok += 1
        if r.req_ids or r.late:
            false_rej.append((ver, cfg, r.req_ids, r.late))
        for k in (2, 3):
            r = judge(cfg, k, ver)
            n_slow += 1
            if not r.req_ids:
                missed.append((ver, k, cfg, r.late))
    print(f"slow-clock traces reported: {n_slow - len(missed)} of {n_slow}; correct traces accepted: {n_ok - len(false_rej)} of {n_ok}")
    for x in missed[:8]:
        print("MISSED", x)
    for x in false_rej[:8]:
        print("FALSE REJECT", x)
    return 0 if not missed and not false_rej else 1


if __name__ == "__main__":
    sys.exit(main())

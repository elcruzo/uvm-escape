#!/usr/bin/env python3
"""Independent data check of RTL traces: CTR_DRBG (NIST SP 800-90A, AES-256, no derivation
function, 32-bit counter field) written from the standard, AES from the Python `cryptography`
package (not installed in .venv; run with an interpreter that has it, e.g. the system python3).
For every Generate of the reference history (ctrace.reference_ops) the j-th transferred genbits
word must equal block j. This is a third implementation beside the RTL and the scoreboard model;
it is not the labeller of the replay engine.

  python3 rtl_harness/csrng/check_drbg.py TRACE [TRACE ...]      exit 0 iff every word matches
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "harness/replay_csrng"))
import ctrace as T
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def aes(key, blk):
    e = Cipher(algorithms.AES(key.to_bytes(32, "big")), modes.ECB()).encryptor()
    return int.from_bytes(e.update(blk.to_bytes(16, "big")), "big")


def inc(v):
    return (v >> 32 << 32) | ((v + 1) & 0xFFFFFFFF)


def update(key, v, data):
    temp = 0
    for _ in range(3):
        v = inc(v)
        temp = (temp << 128) | aes(key, v)
    temp ^= data
    return temp >> 128, temp & T.M128


def blocks(ops):
    key = v = 0
    out = []
    for o in ops:
        if o[0] == "I":
            key, v = update(0, 0, o[1] ^ o[2])
        elif o[0] == "R":
            key, v = update(key, v, o[1] ^ o[2])
        elif o[0] == "U":
            key, v = update(key, v, o[1])
        elif o[0] == "G":
            _, glen, clen, add = o
            if clen:
                key, v = update(key, v, add)
            b = []
            for _ in range(glen):
                v = inc(v)
                b.append(aes(key, v))
            key, v = update(key, v, add)
            out.append(b)
        else:
            key = v = 0
    return out


def check(tr):
    cmds = T.commands(tr)
    ops, gi = T.reference_ops(tr, cmds)
    bl = blocks(ops)
    n = bad = 0
    for k, c in enumerate(cmds):
        if c.acmd != T.GEN or k not in gi:
            continue
        for j, i in enumerate(c.gb_lines):
            n += 1
            b = bl[gi[k]]
            if j >= len(b) or tr.lines[i].gb != b[j]:
                bad += 1
                print(f"  MISMATCH command {k} word {j} line {i}: {tr.lines[i].gb:032x}")
        if len(c.gb_lines) != c.glen:
            bad += 1
            print(f"  COUNT command {k}: {len(c.gb_lines)} words, glen {c.glen}")
    return n, bad


if __name__ == "__main__":
    rc = 0
    for p in sys.argv[1:]:
        n, bad = check(T.read(p))
        print(f"{p}: words={n} bad={bad}")
        rc |= bad != 0
    sys.exit(rc)

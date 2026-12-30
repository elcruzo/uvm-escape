"""Decode the tutorial's negedge PIN trace into operations and result frames."""
import re


def decode_pins(text):
    lines = [line for line in text.splitlines() if line.startswith("PIN ")]
    if not lines:
        return None
    ops, frames = [], []
    input_high = None
    output_bits = []
    last_time = None
    step = None
    for line in lines:
        match = re.fullmatch(
            r"PIN t=(\d+) en_i=([01]) ina=([01]) inb=([01]) en_o=([01]) out=([01])",
            line,
        )
        if not match:
            raise ValueError("malformed or unknown-valued PIN sample")
        t, en_i, ina, inb, en_o, out = map(int, match.groups())
        if last_time is not None:
            delta = t - last_time
            if delta <= 0 or (step is not None and delta != step):
                raise ValueError("PIN samples are out of order or have gaps")
            step = delta
        last_time = t
        if en_i:
            if input_high is not None:
                raise ValueError("overlapping input operations")
            input_high = (ina, inb)
        elif input_high is not None:
            a = (input_high[0] << 1) | ina
            b = (input_high[1] << 1) | inb
            ops.append((a, b))
            input_high = None

        if en_o:
            if output_bits:
                raise ValueError("overlapping output frames")
            output_bits = [out]
        elif output_bits:
            output_bits.append(out)
            if len(output_bits) == 3:
                frames.append((output_bits[0] << 2) | (output_bits[1] << 1) | output_bits[2])
                output_bits = []
    if input_high is not None or output_bits:
        raise ValueError("trace ends inside an operation or frame")
    if not ops:
        raise ValueError("no complete input operations")
    mismatch = sum(a + b != y for (a, b), y in zip(ops, frames))
    return {
        "spec_ops": len(ops),
        "spec_frames": len(frames),
        "spec_value_mismatch": mismatch,
        "spec_missing": max(0, len(ops) - len(frames)),
        "spec_extra": max(0, len(frames) - len(ops)),
        "spec_violation": int(mismatch != 0 or len(ops) != len(frames)),
    }


def decode_oracle_events(text):
    """Recompute sums from the tutorial's logged operation and frame records."""
    ops, frames = [], []
    seen = False
    for line in text.splitlines():
        if line.startswith("ORACLE_OP "):
            seen = True
            match = re.fullmatch(r"ORACLE_OP k=(\d+) t=(\d+) a=(\d+) b=(\d+) exp=(\d+)", line)
            if not match:
                raise ValueError("malformed operation record")
            k, _, a, b, expected = map(int, match.groups())
            if k != len(ops) or a > 3 or b > 3 or expected != a + b:
                raise ValueError("invalid operation index or operands")
            ops.append((a, b))
        elif line.startswith("ORACLE_FRAME "):
            seen = True
            match = re.fullmatch(r"ORACLE_FRAME k=(\d+) t=(\d+) y=(\d+)", line)
            if not match:
                raise ValueError("malformed frame record")
            k, _, y = map(int, match.groups())
            if k != len(frames) or y > 7:
                raise ValueError("invalid frame index or value")
            frames.append(y)
    if not seen:
        return None
    if not ops:
        raise ValueError("no operation records")
    mismatch = sum(a + b != y for (a, b), y in zip(ops, frames))
    return {
        "spec_ops": len(ops),
        "spec_frames": len(frames),
        "spec_value_mismatch": mismatch,
        "spec_missing": max(0, len(ops) - len(frames)),
        "spec_extra": max(0, len(frames) - len(ops)),
        "spec_violation": int(mismatch != 0 or len(ops) != len(frames)),
    }

"""Source-level mutant generator for SystemVerilog RTL (ESCAPE corpus, docs/SCALE_PLAN.md, item 1).

Every candidate is one textual edit of one line of the original source. The candidate list is a
deterministic function of the source text; the sample is a deterministic function of the list and
the seed. No operator, weight or site is chosen with knowledge of a checker.

Operators (class: edits):
  AOR    arithmetic operator replacement      + <-> -
  ROR    relational operator replacement      == <-> !=, < -> <=, <= -> <, > -> >=, >= -> >
  LOR    logical / bitwise replacement        && <-> ||, & <-> |, ^ -> |
  NEG    condition negation                   if (c) -> if (!(c));  c ? a : b -> !(c) ? a : b
  UOD    unary operator deletion              ~x -> x, !x -> x
  CONST  constant perturbation                1'b0 <-> 1'b1, '0 <-> '1, N'dK / N'hK -> K+1 and K-1
  MISS   missing term                         a & b -> a, a | b -> a, a && b -> a, a || b -> a
  OBO    off-by-one on a compared operand     a OP b -> a OP (b + 1'b1), a OP (b - 1'b1)
  STUCK  stuck signal                         lhs = rhs / lhs <= rhs -> lhs = '0 / '1
  DROP   dropped assignment                   lhs <= rhs;  ->  ;   (non-blocking only)

Lines never edited: comments, declarations (module header, ports, parameters, typedefs, signal
declarations without an initialiser expression), assertions and macros, generate constructs.

  gen_src.py FILE [FILE ...] --n N --seed S          prints a JSON list of mutants
"""
from __future__ import annotations
import argparse, hashlib, json, pathlib, random, re

SKIP_LINE = re.compile(r"^\s*(//|`|module\b|endmodule|import\b|parameter\b|localparam\b|typedef\b|input\b|output\b|inout\b|"
                       r"logic\b|wire\b|reg\b|genvar\b|for\b|generate\b|endgenerate|package\b|endpackage|\)|\.|#)")
ASSERT = re.compile(r"ASSERT|assert\b|\$")
ID = r"[A-Za-z_][\w\.]*(?:\[[^\]]+\])*"


def strip_comment(line):
    i = line.find("//")
    return (line, "") if i < 0 else (line[:i], line[i:])


def depth_at(code, pos):
    return code.count("(", 0, pos) - code.count(")", 0, pos)


def in_brackets(code, pos):
    return code.count("[", 0, pos) > code.count("]", 0, pos)


def is_relational_le(code, pos):
    """A '<=' is relational inside parentheses or after an '=' / '?' / 'return' on the same line."""
    before = code[:pos]
    return depth_at(code, pos) > 0 or bool(re.search(r"(?<![<>=!])=(?!=)|\?", before))


def candidates_line(code):
    """Yield (operator, start, end, replacement, note) for one comment-free line."""
    out = []

    def add(op, s, e, rep):
        if code[s:e] != rep:
            out.append((op, s, e, rep))
    # AOR
    for m in re.finditer(r"(?<![+\-])([+\-])(?![+\-:=])", code):
        if in_brackets(code, m.start()) or not code[:m.start()].strip():
            continue
        prev = code[:m.start()].rstrip()[-1:]
        if prev and (prev.isalnum() or prev in ")]_'"):          # binary use only
            add("AOR", m.start(), m.end(), "-" if m.group(1) == "+" else "+")
    # ROR
    for m in re.finditer(r"===|!==|==|!=|<=|>=|<<|>>|<|>", code):
        t = m.group(0)
        if t in ("===", "!==", "<<", ">>") or in_brackets(code, m.start()):
            continue
        if t == "<=" and not is_relational_le(code, m.start()):
            continue
        rep = {"==": "!=", "!=": "==", "<": "<=", "<=": "<", ">": ">=", ">=": ">"}[t]
        add("ROR", m.start(), m.end(), rep)
    # LOR
    for m in re.finditer(r"&&|\|\||(?<![&|~^])&(?![&=])|(?<![&|~^])\|(?![|=])|(?<![~^])\^(?![~=])", code):
        t = m.group(0)
        prev = code[:m.start()].rstrip()[-1:]
        if not prev or not (prev.isalnum() or prev in ")]_'"):   # reduction operators are unary
            continue
        add("LOR", m.start(), m.end(), {"&&": "||", "||": "&&", "&": "|", "|": "&", "^": "|"}[t])
    # NEG: if-conditions (balanced parentheses on the line) and ternary conditions
    m = re.search(r"\bif\s*\(", code)
    if m:
        s = m.end() - 1; d = 0
        for i in range(s, len(code)):
            d += code[i] == "("; d -= code[i] == ")"
            if d == 0:
                add("NEG", s, i + 1, "(!" + code[s:i + 1] + ")")
                break
    m = re.search(r"=\s*([^=?;]+?)\s*\?", code)
    if m and m.group(1).count("(") == m.group(1).count(")"):
        add("NEG", m.start(1), m.end(1), "!(" + m.group(1) + ")")
    # UOD
    for m in re.finditer(r"(?<![=!<>])([~!])(?=[\w(])", code):
        add("UOD", m.start(), m.end(), "")
    # CONST
    for m in re.finditer(r"(\d+)'([bdh])([0-9a-fA-F_]+)", code):
        w, base, val = int(m.group(1)), m.group(2), int(m.group(3).replace("_", ""), {"b": 2, "d": 10, "h": 16}[m.group(2)])
        fmt = {"b": "b", "d": "d", "h": "x"}[base]
        for nv in ((val + 1) % (1 << w), (val - 1) % (1 << w)):
            if nv != val:
                add("CONST", m.start(), m.end(), f"{w}'{base}{nv:{fmt}}")
    for m in re.finditer(r"(?<![\w'])'([01])(?!\w)", code):
        add("CONST", m.start(), m.end(), "'1" if m.group(1) == "0" else "'0")
    for m in re.finditer(r"(?<![\w'.])(\d+)(?![\w'.])", code):
        if in_brackets(code, m.start()) or code[m.end():m.end() + 1] == "{" or code[:m.start()].rstrip().endswith("{"):
            continue                                    # index, range or replication count
        k = int(m.group(1))
        add("CONST", m.start(), m.end(), str(k + 1))
        if k > 0:
            add("CONST", m.start(), m.end(), str(k - 1))
    # MISS: missing term (right operand of a logical or bitwise operator deleted)
    for m in re.finditer(r"\s*(&&|\|\||(?<![&|~^])&(?![&=])|(?<![&|~^])\|(?![|=]))\s*[~!]?" + ID + r"(?=\s*[)&|;?:]|\s*$)", code):
        prev = code[:m.start()].rstrip()[-1:]
        if prev and (prev.isalnum() or prev in ")]_'"):
            add("MISS", m.start(), m.end(), "")
    # OBO: the right operand of a comparison, when it is a plain identifier
    for m in re.finditer(r"(==|!=|>=|<=|<|>)\s*(" + ID + r")(?=\s*[)&|;?:]|\s*$)", code):
        if m.group(1) == "<=" and not is_relational_le(code, m.start()):
            continue
        if in_brackets(code, m.start()) or m.group(2)[0].isdigit():
            continue
        add("OBO", m.start(2), m.end(2), f"({m.group(2)} + 1'b1)")
        add("OBO", m.start(2), m.end(2), f"({m.group(2)} - 1'b1)")
    # STUCK and DROP: complete single-line assignments
    m = re.match(r"^(\s*(?:assign\s+)?)(" + ID + r")\s*(<=|=)\s*([^;]+);\s*$", code)
    if m and not re.match(r"\s*(if|else|case|end|begin|default)\b", code):
        s, e = m.start(4), m.end(4)
        rhs = m.group(4).strip()
        for v in ("'0", "'1"):
            if rhs not in (v, "1'b" + v[1], "'" + v[1]):
                add("STUCK", s, e, v)
        if m.group(3) == "<=":
            out.append(("DROP", len(m.group(1)), len(code.rstrip()), ";"))
    return out


def enumerate_file(path, name=None):
    """All candidates of one file: list of dicts with file, line (1-based), operator, original
    line, mutated line."""
    name = name or pathlib.Path(path).name
    cands, seen = [], set()
    in_block_comment = False
    for ln, line in enumerate(pathlib.Path(path).read_text().split("\n"), 1):
        if "/*" in line:
            in_block_comment = "*/" not in line
            continue
        if in_block_comment:
            in_block_comment = "*/" not in line
            continue
        code, com = strip_comment(line)
        if not code.strip() or SKIP_LINE.match(code) or ASSERT.search(code):
            continue
        for op, s, e, rep in candidates_line(code):
            new = code[:s] + rep + code[e:] + com
            key = (ln, new)
            if key in seen or new == line:
                continue
            seen.add(key)
            cands.append(dict(file=name, line=ln, operator=op, original=line.strip(), mutated=new.strip(), _new=new))
    return cands


def apply(path, cand) -> str:
    lines = pathlib.Path(path).read_text().split("\n")
    assert lines[cand["line"] - 1].strip() == cand["original"], "source changed since enumeration"
    lines[cand["line"] - 1] = cand["_new"]
    return "\n".join(lines)


def generate(paths: dict, n: int, seed):
    """paths: {file name: path}. Returns (mutants, n_candidates_by_operator). A mutant is a
    candidate plus an id; the sample is uniform without replacement over all candidates of all
    files, drawn with random.Random(f"{seed}/src")."""
    cands = []
    for name in sorted(paths):
        cands += enumerate_file(paths[name], name)
    by_op = {}
    for c in cands:
        by_op[c["operator"]] = by_op.get(c["operator"], 0) + 1
    rng = random.Random(f"{seed}/src")
    pick = rng.sample(cands, min(n, len(cands)))
    out = []
    for c in pick:
        text = apply(paths[c["file"]], c)
        mid = "s" + hashlib.sha256(f"{c['file']}:{c['line']}:{c['mutated']}".encode()).hexdigest()[:10]
        out.append(dict(id=mid, generator="src", operator=c["operator"], file=c["file"], line=c["line"],
                        original=c["original"], mutated=c["mutated"], source_sha256=hashlib.sha256(text.encode()).hexdigest(),
                        _text=text))
    return out, by_op, len(cands)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+"); ap.add_argument("--n", type=int, default=20); ap.add_argument("--seed", default="1")
    a = ap.parse_args()
    muts, by_op, total = generate({pathlib.Path(f).name: f for f in a.files}, a.n, a.seed)
    print(json.dumps(dict(candidates=total, by_operator=by_op,
                          mutants=[{k: v for k, v in m.items() if not k.startswith("_")} for m in muts]), indent=1))

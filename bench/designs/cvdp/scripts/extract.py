"""Extract one CVDP datapoint (by id) from a jsonl file into a directory tree.
usage: python3 -I extract.py <jsonl> <id> <outdir>
Layout: outdir/context/<path>, outdir/solution/<path>, outdir/harness/<path>, outdir/prompt.md"""
import json, sys, os
jl, pid, out = sys.argv[1:4]
def w(path, content):
    path = os.path.normpath(path)
    assert not path.startswith('..') and not os.path.isabs(path), path
    full = os.path.join(out, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w').write(content)
for line in open(jl):
    d = json.loads(line)
    if d['id'] != pid: continue
    inp = d.get('input', {}) if isinstance(d.get('input'), dict) else {}
    prompt = inp.get('prompt') or d.get('prompt', '')
    w('prompt.md', prompt)
    ctx = inp.get('context') or d.get('context') or {}
    for p, c in ctx.items(): w(os.path.join('context', p), c)
    sol = d.get('output') or d.get('patch') or {}
    if isinstance(sol, dict):
        if 'context' in sol: sol = sol['context']
        for p, c in sol.items():
            if isinstance(c, str): w(os.path.join('solution', p), c)
    h = d.get('harness') or {}
    h = h.get('files', h) if isinstance(h, dict) else {}
    for p, c in h.items(): w(os.path.join('harness', p), c)
    print('extracted', pid, d['categories'])
    break
else:
    sys.exit('not found')

"""Inventory CVDP v1.1.0 jsonl files: counts per category and file, plus checker-language hints."""
import json, sys, glob, os, re, collections, ast
src = sys.argv[1]
def files_of(d):
    # return dict of all file-path->content across input/context/harness
    out = {}
    for key in ('input','output','context','harness','patch'):
        v = d.get(key)
        if isinstance(v, dict):
            for k2, v2 in v.items():
                if isinstance(v2, dict):
                    for p, c in v2.items(): out[f'{key}:{k2}:{p}'] = c if isinstance(c,str) else str(c)
                elif isinstance(v2, str): out[f'{key}:{k2}'] = v2
    return out
tot = collections.Counter()
rows = []
for f in sorted(glob.glob(os.path.join(src, 'cvdp_v1.1.0_*.jsonl'))):
    name = os.path.basename(f).replace('cvdp_v1.1.0_','').replace('.jsonl','')
    for line in open(f):
        d = json.loads(line)
        cats = d['categories']; cid = cats[0]; diff = cats[1] if len(cats)>1 else ''
        fs = files_of(d)
        paths = ' '.join(fs.keys())
        allc = '\n'.join(fs.values())
        lang = []
        if re.search(r'import cocotb|@cocotb', allc): lang.append('cocotb')
        if re.search(r'uvm_scoreboard|uvm_component|`include "uvm_macros', allc): lang.append('UVM')
        if re.search(r'\bassert property\b', allc): lang.append('SVA')
        if 'xrun' in allc or 'xcelium' in allc.lower(): lang.append('xcelium')
        has_spec = bool(re.search(r'docs/|spec', paths)) or len(str(d.get('input',{}).get('prompt',d.get('prompt',''))))>800
        has_ctx_rtl = any(re.search(r'(input|context):.*rtl/.*\.(s?v)$', p) and fs[p].strip() for p in fs)
        has_ctx_tb = any(re.search(r'(input|context):.*(verif|tb|test).*\.(s?v)$', p) and fs[p].strip() for p in fs)
        has_harness_tb_sv = any(p.startswith('harness') and re.search(r'\.(s?v)$', p) and fs[p].strip() for p in fs)
        out_nonempty = any(p.startswith(('output','patch')) and fs[p].strip() for p in fs)
        rows.append(dict(file=name, id=d['id'], cid=cid, diff=diff, lang='+'.join(lang), spec=has_spec, ctx_rtl=has_ctx_rtl, ctx_tb=has_ctx_tb, harness_sv=has_harness_tb_sv, solution_present=out_nonempty))
json.dump(rows, open(sys.argv[2],'w'), indent=0)
c = collections.Counter((r['file'], r['cid']) for r in rows)
for (fn,cid),n in sorted(c.items()): print(f'{fn:45s} {cid} {n}')
print()
bycid = collections.defaultdict(collections.Counter)
for r in rows:
    k = bycid[r['cid']]; k['n']+=1; k['lang:'+(r['lang'] or 'none')]+=1
    for f in ('spec','ctx_rtl','ctx_tb','harness_sv','solution_present'): k[f]+=r[f]
for cid in sorted(bycid): print(cid, dict(bycid[cid]))
print('total rows', len(rows), 'solutions present', sum(r['solution_present'] for r in rows))

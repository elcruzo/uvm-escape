"""Census of checker material per category in CVDP v1.1.0 (public HF files).
usage: python3 -I checker_census.py <hf_dir>"""
import json, sys, glob, os, re, collections
src = sys.argv[1]
C = collections.defaultdict(collections.Counter)
uvm_hits = []
for f in sorted(glob.glob(os.path.join(src, 'cvdp_v1.1.0_*.jsonl'))):
    fn = os.path.basename(f)
    for line in open(f):
        d = json.loads(line); cid = d['categories'][0]; c = C[cid]; c['rows'] += 1
        inp = d['input'] if isinstance(d.get('input'), dict) else {}
        ctx = inp.get('context') or d.get('context') or {}
        h = d.get('harness') or {}; h = h.get('files', h) if isinstance(h, dict) else {}; h = {k: (v or '') for k, v in h.items()}; ctx = {k: (v or '') for k, v in ctx.items()}
        allt = json.dumps(d)
        if re.search(r'\buvm_', allt, re.I): uvm_hits.append((d['id'], cid))
        tests = [k for k, v in h.items() if k.endswith('.py') and ('@cocotb.test' in v)]
        if tests: c['cocotb_checker_in_harness'] += 1
        xc = any(('xrun' in v) or ('VERIF_EDA_IMAGE' in v) for v in h.values())
        if xc: c['needs_xcelium'] += 1
        if any('__OSS_SIM_IMAGE__' in v for v in h.values()) and not xc: c['oss_sim_only'] += 1
        hsv = [k for k in h if re.search(r'\.s?v$', k)]
        if hsv: c['rtl_in_harness'] += 1
        env = h.get('src/.env', '')
        m = re.search(r'NUM_BUGS\s*=\s*(\d+)', env)
        if m: c['has_BUG_mutants'] += 1; c['total_BUG_mutants'] += int(m.group(1))
        if 'coverage' in ' '.join(h.keys()) or 'imc' in allt: c['coverage_graded'] += 1
        ctb = [(k, v) for k, v in ctx.items() if re.search(r'(verif|tb|test)', k) and re.search(r'\.s?v$', k)]
        if ctb: c['ctx_sv_testbench'] += 1
        if any(re.search(r'\$error|\$fatal|!==|\bFAIL|ERROR|mismatch', v) for k, v in ctb): c['ctx_sv_tb_selfchecking'] += 1
        if any(re.search(r'\bassert property|\bproperty\b', v) for v in list(ctx.values()) + list(h.values())): c['has_SVA'] += 1
        docs = [k for k in ctx if k.startswith('docs/')]
        if docs: c['docs_spec_file'] += 1
for cid in sorted(C): print(cid, dict(C[cid]))
print('rows mentioning uvm_:', len(uvm_hits), uvm_hits[:10])

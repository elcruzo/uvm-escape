#!/usr/bin/env python3
# Classification test of RESULTS_E12.md, Section 4, item 3: replay the unclassified survivors on
# faulty long heartbeat traces. Each faulty trace is an RTL trace of deep_heartbeat.py's six
# configurations with one pwm pulse lengthened by one cycle (the cycle after one falling edge set
# to 1). A survivor is KILLED when some faulty trace gets a different verdict than the unmutated checker.
# Run from the repository root: python3 tools/checker_mut/faulty_heartbeat.py
import sys, subprocess, pathlib, shutil
sys.argv = ['x']; sys.path.insert(0, 'tools/checker_mut'); sys.path.insert(0, 'tools')
import cm, trace as T
W = pathlib.Path('build/cm_faulty').resolve(); shutil.rmtree(W, ignore_errors=True); W.mkdir(parents=True)
CFGS = [dict(blink_en=1, htbt_en=1, blink_x=x, blink_y=y, dc_a=a, dc_b=b, dc_resn=3, clk_div=0, en=1, invert=0, phase_delay=0)
        for x in (4, 7) for (y, a, b) in ((0x0fff, 0x2000, 0x8000), (0x0fff, 0x9000, 0x3000), (0x1fff, 0x1000, 0xc000))]
SURV = {'eg': ['SDL-335', 'SDL-342', 'SDL-367', 'SDL-368', 'SDL-375'], 'master': ['SDL-392']}
STEP = 5
for v in ('eg', 'master'):
    rtrs = []
    for i, c in enumerate(CFGS):
        out = W / f'{v}_{i}.txt'
        subprocess.run(['.venv/bin/python', 'rtl_harness/run_rtl.py', '--out', str(out), '--variant', v, '--n-cycles', '4000',
                        '--cntr-en-at', '11', '--en-wr-at', '20'] + [f'{k}={val}' for k, val in c.items()], check=True, capture_output=True)
        cyc = [list(r) for r in T.read(str(out)).cycles]
        falls = [t for t in range(1, len(cyc) - 1) if cyc[t - 1][2] == 1 and cyc[t][2] == 0 and cyc[t + 1][2] == 0]
        for j, t in enumerate(falls[3::STEP]):
            f = [r[:] for r in cyc]; f[t][2] = 1
            body = ''.join('%x' % ((r[0] << 3) | (r[1] << 2) | (r[2] << 1) | r[3]) for r in f)
            p = W / f'{v}_{i}_{j}.rtr'
            cm.write_rtr(dict(cfg=dict(cfg=c, sched=dict(cntr_en_at=11, en_wr_at=20, lead=3)), body=body), p); rtrs.append(p)
    base = cm.build(v, 'base')
    b = [cm.run_one(base, p, timeout=600)[0] for p in rtrs]
    print(v, 'faulty traces', len(rtrs), 'unmutated ACCEPT', b.count('ACCEPT'), 'REJECT', b.count('REJECT'), flush=True)
    muts = {m['id']: m for m in cm.enumerate_mutants(v)}
    for mid in SURV[v]:
        exe = cm.build(v, 'faulty_' + mid, muts[mid])
        r = [cm.run_one(exe, p, timeout=600)[0] for p in rtrs]
        weaker = sum(1 for x, y in zip(b, r) if x == 'REJECT' and y == 'ACCEPT')
        stronger = sum(1 for x, y in zip(b, r) if x == 'ACCEPT' and y == 'REJECT')
        print(v, mid, 'KILLED' if weaker or stronger else 'SURVIVED', f'weaker={weaker} stronger={stronger}', flush=True)
        shutil.rmtree(exe.parent, ignore_errors=True)
shutil.rmtree(W, ignore_errors=True)

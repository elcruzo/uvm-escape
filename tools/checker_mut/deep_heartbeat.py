import sys, json, subprocess, pathlib
# Deciding test of RESULTS_E12.md, Section 4: replay heartbeat survivors on six long RTL traces with X in {4, 7}.
# Run from the repository root: python3 tools/checker_mut/deep_heartbeat.py
sys.argv=['x']; sys.path.insert(0,'tools/checker_mut'); sys.path.insert(0,'tools')
import cm, trace as T
S=pathlib.Path('build/cm_deep'); S.mkdir(exist_ok=True)
CFGS=[dict(blink_en=1,htbt_en=1,blink_x=x,blink_y=y,dc_a=a,dc_b=b,dc_resn=3,clk_div=0,en=1,invert=0,phase_delay=0)
      for x in (4,7) for (y,a,b) in ((0x0fff,0x2000,0x8000),(0x0fff,0x9000,0x3000),(0x1fff,0x1000,0xc000))]
SURV={'eg':['SDL-333','SDL-335','SDL-342','SDL-367','SDL-368','SDL-375','ROR-374->=','ROR-340->='],
      'master':['SDL-453','ROR-452-<=','SDL-478','ROR-477->=','ROR-467-==','SDL-392']}
for v in ('eg','master'):
    trs=[]
    for i,c in enumerate(CFGS):
        out=S/f'{v}_{i}.txt'
        subprocess.run(['.venv/bin/python','rtl_harness/run_rtl.py','--out',str(out),'--variant',v,'--n-cycles','4000','--cntr-en-at','11','--en-wr-at','20']+[f'{k}={val}' for k,val in c.items()],check=True,capture_output=True)
        tr=T.read_trace(str(out)) if hasattr(T,'read_trace') else T.read(str(out))
        cyc=tr.cycles if hasattr(tr,'cycles') else tr['cycles']
        body=''.join('%x'%((r[0]<<3)|(r[1]<<2)|(r[2]<<1)|r[3]) for r in cyc)
        d=dict(cfg=dict(cfg=c,sched=dict(cntr_en_at=11,en_wr_at=20,lead=3)),body=body)
        p=S/f'{v}_{i}.rtr'; cm.write_rtr(d,p); trs.append(p)
    muts={m['id']:m for m in cm.enumerate_mutants(v)}
    base=cm.build(v,'base')
    b=[cm.run_one(base,p,timeout=600) for p in trs]
    print(v,'baseline',b, flush=True)
    for mid in SURV[v]:
        exe=cm.build(v,'deep_'+mid.replace('>','gt').replace('<','lt').replace('=','eq'),muts[mid])
        r=[cm.run_one(exe,p,timeout=600) for p in trs]
        print(v,mid,'KILLED' if [x[0] for x in r]!=[x[0] for x in b] else 'SURVIVED',[x[0] for x in r], flush=True)
        import shutil; shutil.rmtree(exe.parent,ignore_errors=True)

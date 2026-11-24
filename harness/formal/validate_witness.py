#!/usr/bin/env python3
"""Validate SymbiYosys cover witnesses of conf_top against the independent Python models.

  validate_witness.py <build/formal/NAME> <eg|master>

For every engine_0/trace*.vcd: convert to a canonical trace, then
  * Python checker port   -> rejected?            (must equal the SV port's chk_err at the end)
  * Python oracle, permissive and strict readings -> violated requirements
and classify the witness:
  ESCAPE       permissive oracle violated, checker accepts
  FALSE-ALARM  checker rejects, strict oracle not violated
  INCONSISTENT anything else (an encoding or port disagreement; must be investigated)
Agreement between the SV models (solver) and the Python models (this script) is a check on the
formal encoding; it is not a check against the real UVM classes (see harness/replay).
"""
import glob, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "checker_models")]
import trace as T, vcd2trace as V, pwm_spec_model as S, pwm_checker_model as C  # noqa: E402

PERM = dict(WRAP_MODE=1, HB_EQ_MODE=2, CHECK_IDLE=0, CHECK_IDLE_INV=0)


def main(d, version):
    out = []
    for vcd in sorted(glob.glob(f"{d}/engine_0/trace*.vcd")):
        tr, samples = V.convert(vcd, vcd.replace(".vcd", ".txt"))
        rej, items, _ = C.run(version, tr)
        perm, t_perm = S.judge_trace(tr, **PERM)
        strict, t_strict = S.judge_trace(tr)
        sv_err, sv_viol = samples[-1].get("chk_err"), samples[-1].get("spec_viol")
        kind = ("ESCAPE" if perm and not rej else "FALSE-ALARM" if rej and not strict else "INCONSISTENT")
        acts = {}
        for it in items:
            a = it.get("action", "?"); acts[a] = acts.get(a, 0) + 1
        r = dict(witness=pathlib.Path(vcd).name, kind=kind, cycles=len(tr.cycles),
                 cfg={k: v for k, v in tr.cfg.items()}, py_checker_rejects=bool(rej),
                 sv_chk_err=sv_err, sv_spec_viol=sv_viol, oracle_permissive=perm, first_viol=t_perm,
                 oracle_strict=strict, items=len(items), item_actions=acts)
        out.append(r)
        print(f"{r['witness']}: {kind}  cycles={r['cycles']} py_rej={r['py_checker_rejects']} sv_err={sv_err} "
              f"perm={perm[:4]}@{t_perm} strict={'viol' if strict else 'ok'} items={acts}")
        print("   cfg", {k: (hex(v) if v > 9 else v) for k, v in tr.cfg.items()})
        print("   " + T.show(tr).replace("\n", "\n   "))
    pathlib.Path(d, "witnesses.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

# PATTGEN specification oracle: independence log

## 1. Files read

1.1 `artifacts/opentitan_pattgen/master/{README.md, doc/theory_of_operation.md,
doc/programmers_guide.md, doc/interfaces.md, doc/registers.md, doc/checklist.md (keyword search
only), data/pattgen.hjson}`.

1.2 The same files under `artifacts/opentitan_pattgen/earlgrey_1.0.0/`, read as a `diff` against
master plus the full earlgrey `README.md`.

1.3 `harness/pattgen/INTERFACE.md`; `tools/trace.py` (PWM trace reader, read as the style
reference for `tools/pattgen_trace.py`, which is written by this deliverable and not listed as a
source).

1.4 PWM worked example, for method and structure only: `spec/requirements.md`,
`spec/ambiguities.md`, `spec/silent_defaults.md` (opening sections), `spec/AUDIT_01.md` (full),
`spec/pwm_spec_oracle.sv` (first 90 lines), `spec/test_oracle_equiv.py` (first 60 lines and the
function index), `spec/pwm_spec_model.py` (function index only).

## 2. Forbidden files

2.1 No file under any `rtl/`, `dv/`, `pattgen_agent/`, `docs/`, `checker_models/`, `rtl_harness/`,
`third_party/`, `bench/`, `paper/`, `results/` or `experiments/` directory was opened. Not opened:
`harness/pattgen/INTERFACE_CHECKER.md`, `harness/replay*`, `MEMORY.md`. No network access was
used.

2.2 Directory listings of `artifacts/opentitan_pattgen/{master,earlgrey_1.0.0}/`, `harness/pattgen/`
and `spec/` were printed once at the start. They exposed file and directory names only (`dv`,
`rtl`, `lint`, `pattgen_agent`, `pattgen.core`, `INTERFACE_CHECKER.md`, `spec/INDEPENDENCE_LOG.md`).
No content was read and nothing in the deliverable depends on those names.

## 3. Content exposure through permitted files

3.1 `spec/AUDIT_01.md` (permitted) restates one RTL-derived fact about the PWM IP. It concerns a
different IP and has no bearing on PATTGEN.

3.2 `harness/pattgen/INTERFACE.md` states that `intr_done` is the interrupt state bit and that
`enable` is the core-domain value. Both are used as interface definitions (A-10, A-19).

## 4. Accidental openings

None.

## 5. Revision 2

5.1 Additional file read: `spec_pattgen/AUDIT_01.md` (the audit of revision 1), in full. It
contains documentation-derived content only.

5.2 The reading of the PWM deliverables under `spec/` recorded in 1.4 was permitted by the
commissioning brief ("as a worked example") and confirmed in the revision request.

5.3 No forbidden file was opened during the revision. No network access was used.

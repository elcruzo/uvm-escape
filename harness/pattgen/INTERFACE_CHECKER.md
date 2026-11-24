# PATTGEN checker-side interface (not to be read by the oracle author)

Adds two per-cycle inputs to the common port list of `INTERFACE.md`, for checker models and the
replay engine only:

```
input  logic        done_seen,     // cycle in which the test sequence has read INTR_STATE.done_ch0 = 1
                                   // and sets cfg.channel_done; the scoreboard forms its expectation
                                   // on that read. Constrained to occur at or after the first cycle
                                   // with intr_done = 1 (bounded lag).
input  logic        eot            // final step of the trace: end-of-test queue checks apply
```

Checker outputs: `chk_err` (sticky; the real scoreboard would have raised `uvm_error`/`uvm_fatal`
or failed an end-of-test check by now), `n_compared`, `n_ignored`, `item_valid`.

Open point to be settled by the first replay run and then recorded here as binding: the monitor
samples `pda` in the time step of a `pcl` edge without a clocking block, so whether it reads trace
line *i* or *i-1* at an edge on line *i* must be determined by execution, not by reading.

The scoreboard-side timing of register writes relative to the core-domain register update (TL-UL
address phase leads the CDC'd update) must be modelled as explicit inputs with a bounded lead, as
`en_tl` / `cntr_en_tl` are in the PWM v2 ports; derive which writes matter from the sequences.

Source of the draft: `docs/TARGET_SURVEY.md` Sections 2 and 7 (code reading only; every blind
spot listed there is a hypothesis).

## Settled by execution (2026-11-23; binding)

1. Sampling: at a `pcl` edge on trace line *i* the monitor reads `pda` of line *i*, for both
   polarities and both versions (`harness/replay_pattgen/SAMPLING.md`).
2. Scoreboard lead over the core-domain register value: 0 cycles. PATTGEN has one clock and no
   register CDC (derived from source, not from a full-bench simulation).
3. The `INTR_STATE` read is processed at least 2 lines after `intr_done` rises.

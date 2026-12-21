# E11 target: simpleadder, requirements

Date: 2026-12-20. Source: the tutorial protocol as described in the target's README link and the
interface (`third_party/simpleadder/simpleadder_if.sv`), commit `c2cc072`.

| ID | Requirement | Layer |
|---|---|---|
| R1 | An operation starts in the cycle in which `en_i` is 1. `ina`, `inb` carry operand bit 1 in that cycle and bit 0 in the next cycle. | spec |
| R2 | Every operation produces exactly one result frame: `en_o` is 1 for one cycle, and `out` carries the 3-bit result, most significant bit first, starting in that cycle. | spec |
| R3 | The result equals `ina + inb` (unsigned, 3 bits). | spec |
| R4 | Result frames appear in operation order. | spec |
| R5 | `out` and `en_o` are 0 or 1 (no X or Z) while a frame is transmitted. Not implemented by any oracle (note below). | silent (the tutorial does not state it; adopted default) |

Independence: not independent. The author of these requirements read the RTL, the monitors and the
scoreboard before writing them (`INDEPENDENCE_LOG.md`). The oracle is a pin-level checker in
`harness/replay_simpleadder/tb_instr_top.sv` (R1 to R4) and `arithmetic_oracle.py` (R3).

Note on R5 (correction of 2026-12-20, `docs/AUDIT_E11.md`, correction K12): R5 is not implemented
by any oracle. The pin-level oracle captures `out` into `bit [2:0] y`
(`harness/replay_simpleadder/tb_instr_top.sv:26, 35-37`), so an X or Z on `out` is converted to 0
or 1 before any check; `arithmetic_oracle.py` reads logged values only. No E11 run can therefore
observe a violation of R5 (`docs/RESULTS_E11.md`, Section 3.6). The text before this note, which
names the oracles of R1 to R4 and R3 and none for R5, is unchanged; revision 1 of this file did not
state that R5 had no oracle.

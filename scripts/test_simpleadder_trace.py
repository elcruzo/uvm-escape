import unittest

from analyze_uvm_log import analyze
from simpleadder_trace import decode_oracle_events, decode_pins


def trace(last_bit=1):
    rows = [
        (1, 0, 0, 0, 0),
        (0, 0, 1, 0, 0),
        (0, 0, 0, 1, 0),
        (0, 0, 0, 0, 0),
        (0, 0, 0, 0, last_bit),
    ]
    return "\n".join(
        f"PIN t={5 + 10 * i} en_i={en_i} ina={ina} inb={inb} en_o={en_o} out={out}"
        for i, (en_i, ina, inb, en_o, out) in enumerate(rows)
    )


class TraceTests(unittest.TestCase):
    def test_reconstructs_arithmetic(self):
        self.assertEqual(decode_pins(trace())["spec_value_mismatch"], 0)
        self.assertEqual(decode_pins(trace(0))["spec_value_mismatch"], 1)

    def test_rejects_gaps_unknowns_and_partial_frames(self):
        for bad in (trace().replace("t=25", "t=26"),
                    trace().replace("out=1", "out=x"),
                    "\n".join(trace().splitlines()[:-1])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                decode_pins(bad)

    def test_pin_only_evidence_requires_comparisons(self):
        log = trace(0) + "\nUVM_ERROR : 0\nUVM_FATAL : 0\n"
        self.assertIn("no observed checker comparisons", "\n".join(analyze(log)))
        log += "UVM_INFO file @ 10: sb [compare] Test: Fail!\n"
        self.assertIn("candidate escape", "\n".join(analyze(log)))

    def test_result_disagreement_is_inconclusive(self):
        log = (trace(0) + "\nUVM_ERROR : 0\nUVM_FATAL : 0\n"
               "RESULT uvm_error=0 uvm_fatal=0 test_passes=1 compares=1 "
               "spec_ops=1 spec_frames=1 spec_value_mismatch=0 "
               "spec_missing=0 spec_extra=0 spec_violation=0\n")
        self.assertIn("trace reconstruction disagrees", "\n".join(analyze(log)))

    def test_operation_records_recompute_sums(self):
        events = "ORACLE_OP k=0 t=25 a=1 b=2 exp=3\nORACLE_FRAME k=0 t=55 y=4"
        self.assertEqual(decode_oracle_events(events)["spec_value_mismatch"], 1)
        with self.assertRaises(ValueError):
            decode_oracle_events(events.replace("exp=3", "exp=4"))

    def test_event_only_log_requires_checker_evidence(self):
        log = ("ORACLE_OP k=0 t=25 a=1 b=2 exp=3\n"
               "ORACLE_FRAME k=0 t=55 y=4\nUVM_ERROR : 0\nUVM_FATAL : 0\n")
        self.assertIn("no observed checker comparisons", "\n".join(analyze(log)))
        log += "UVM_INFO file @ 60: sb [compare] Test: Fail!\n"
        self.assertIn("candidate escape", "\n".join(analyze(log)))

    def test_concatenated_runs_are_inconclusive(self):
        log = "UVM_ERROR : 0\nUVM_FATAL : 0\n" * 2
        self.assertIn("multiple run summaries", "\n".join(analyze(log)))


if __name__ == "__main__":
    unittest.main()

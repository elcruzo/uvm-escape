// Minimal repro for patch L1: Verilator 5.054 returns 0 from aa.next("") on a string-keyed AA.
// LRM 7.9.5: next() finds the smallest index greater than the given index, so this should print P1, P2.
// Build: verilator_bin --binary -Wno-fatal -Wno-lint -Mdir /tmp/o scripts/verilator_aa_next_repro.sv && /tmp/o/Vverilator_aa_next_repro
module verilator_aa_next_repro;
  initial begin
    int aa[string]; string k; int n;
    aa["P1"] = 1; aa["P2"] = 2;
    while (aa.next(k)) begin $display("next-loop: %s", k); n++; end
    $display("next-loop iterations = %0d (LRM expects 2)", n);
    $finish;
  end
endmodule

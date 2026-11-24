"""SystemVerilog back end of tools/extract/lower.py.

write(ex) prints build/extract_sv/pg_derived_<version>.sv from the transitions that the explorer
extracted, under the hand-written within-cycle schedule of TOP_TEMPLATE below, and
results/extraction/lower_<version>.json with the statistics.

Generated modules (state is one packed bus of all live state variables):
  pgd_<v>_micro   one scheduler micro-step: examine every suspended process (rule K2), select
                  the first ready process in the static priority order (REV: reverse order),
                  run its slice (rule K1)
  pgd_<v>_rel     release of `#1` delays that are due at a time point of the cycle (rule K5)
  pgd_<v>_env_*   one module per environment step of the binding (clock edges, pins, each
                  sequence-side action, end-of-test check)
  pgd_<v>_cyc     start of a cycle: clears the per-cycle observation outputs
Hand-written: TOP_TEMPLATE (module pg_derived_<v>: the schedule of one clock cycle, the action
order, reset, outputs and flags).
"""
import collections, json, pathlib, re
import sym
from sym import E, lift, mk

ROOT = pathlib.Path(__file__).resolve().parents[2]
K_DEFAULT = dict(A=4, B=18, C=20, D=4, E=2, F=2)     # micro-steps per phase (measured maxima: 2, 14, 15, 1, 0, 0)

# ---- the hand-written schedule ---------------------------------------------------------------
TOP_TEMPLATE = r'''
// Within-cycle schedule of the lowered model (hand-written; docs/EXTRACTION_STUDY.md Section 8.3).
// One clock cycle = one trace line.  Order, as harness/replay_pattgen/common/replay_tb.sv fixes it:
//   A  rising clock edge: delays due at the edge are released; processes waiting for the clock run
//   B  the two pin flops take the values of the line (NBA region); processes woken by the pins run
//   C  +1 ns: all sequence-side actions of the line, in the statement order of the sequence, as
//      ONE slice (no checker process runs between two actions); then the processes they woke
//   D  `#1` delays issued in A or B are released (the testbench resumes first, then the checker)
//   X  end of test (input eot): pattgen_scoreboard::check_phase
//   E  delays issued in C or D are released; F  falling clock edge
// Within A..F the micro-step module runs the first ready process in a static priority order.
// The IEEE standard does not fix the order of simultaneously ready processes: instantiate the
// module twice (REV = 0, 1) and compare the outputs to detect a dependence on that order.
// While rst_n = 0 the model computes one cycle from the reset state: this is "line -1"
// (actions before the first line; the pins are 0).
module pg_derived_@V@ #(parameter REV = 0, parameter KA = @KA@, parameter KB = @KB@, parameter KC = @KC@,
                        parameter KD = @KD@, parameter KE = @KE@, parameter KF = @KF@) (
  input  wire        clk,
  input  wire        rst_n,
  input  wire [31:0] prediv,
  input  wire [5:0]  len,
  input  wire [9:0]  reps,
  input  wire [63:0] data,
  input  wire        polarity,
  input  wire        inact_pcl,
  input  wire        inact_pda,
  input  wire        chk_prediv,     // update_pattgen_agent_cfg also sets cfg.chk_prediv (no block-level sequence does)
  input  wire        pcl,
  input  wire        pda,
  input  wire [@NACT1@:0] act,        // one bit per action, in statement order: @ORDER@
  input  wire        eot,
  // registered: state after the last completed cycle
  output wire        chk_err,        // a uvm_error or uvm_fatal of the checker has been reported
  output wire        err_early,      // the first report was raised in phase A or B (line stamp of the replay: line - 1)
  output wire [7:0]  n_items,        // item_port.write executions
  output wire [7:0]  n_compared,     // compare() executions
  output wire [7:0]  n_ignored,      // "drop exp_item" executions
  output wire [1:0]  cyc_items,      // items published in the last cycle (saturating)
  output wire        item_early,     // the first of them in phase A or B
  output wire [@LW1@:0] item_len,
  output wire [@BW1@:0] item_bits,
  output wire        flag_unmod,     // a transition that was not derived was needed, or len/reps exceed the bounds
  output wire        flag_ovf,       // a container bound was exceeded
  output wire        flag_sched,     // a phase needed more micro-steps than provided
  output wire        flag_slot,      // a second live instance of a process slot was requested
  // combinational: the same quantities after the current cycle
  output wire        chk_err_c,
  output wire [7:0]  n_compared_c,
  output wire [7:0]  n_ignored_c,
  output wire [1:0]  cyc_items_c,
  output wire        flag_c          // any of the four flags
);
  localparam NS = @NS@;
  localparam [NS-1:0] INIT = @INIT@;
  reg  [NS-1:0] q;
  reg           q_bound;
  wire [NS-1:0] s_base = rst_n ? q : INIT;
  wire [NS-1:0] s_cyc, s_a0, s_a1, s_b0, s_c0, s_d0, s_x, s_e0, s_f0;
  wire [NS-1:0] s_a [0:KA], s_b [0:KB], s_c [0:KC], s_d [0:KD], s_e [0:KE], s_f [0:KF];
  wire [NS-1:0] s_act [0:@NACT@];
  wire [5:0]    busy;
  wire          stop = s_base[@HALT@] | s_base[@ENDED@];
  genvar g;
  pgd_@V@_cyc      u_cyc  (.si(s_base), .so(s_cyc));
  // A
  pgd_@V@_env_clk1 u_clk1 (.si(s_cyc), .so(s_a0));
  pgd_@V@_rel #(3) u_rela (.si(s_a0), .so(s_a[0]));
  generate for (g = 0; g < KA; g = g + 1) begin : ga
    wire b; pgd_@V@_micro #(REV) u (.si(s_a[g]), .early(1'b1), .tp(2'd0), .so(s_a[g+1]), .busy(b));
  end endgenerate
  assign busy[0] = ga[KA-1].b;
  // B
  pgd_@V@_env_pins u_pins (.si(s_a[KA]), .in_pcl(pcl), .in_pda(pda), .so(s_b[0]));
  generate for (g = 0; g < KB; g = g + 1) begin : gb
    wire b; pgd_@V@_micro #(REV) u (.si(s_b[g]), .early(1'b1), .tp(2'd0), .so(s_b[g+1]), .busy(b));
  end endgenerate
  assign busy[1] = gb[KB-1].b;
  // C: the actions of the line as one slice
  assign s_act[0] = s_b[KB];
@ACTIONS@
  assign s_c[0] = s_act[@NACT@];
  generate for (g = 0; g < KC; g = g + 1) begin : gc
    wire b; pgd_@V@_micro #(REV) u (.si(s_c[g]), .early(1'b0), .tp(2'd1), .so(s_c[g+1]), .busy(b));
  end endgenerate
  assign busy[2] = gc[KC-1].b;
  // D
  pgd_@V@_rel #(1) u_reld (.si(s_c[KC]), .so(s_d[0]));
  generate for (g = 0; g < KD; g = g + 1) begin : gd
    wire b; pgd_@V@_micro #(REV) u (.si(s_d[g]), .early(1'b0), .tp(2'd1), .so(s_d[g+1]), .busy(b));
  end endgenerate
  assign busy[3] = gd[KD-1].b;
  // X: end of test
  wire [NS-1:0] s_eot;
  pgd_@V@_env_eot u_eot (.si(s_d[KD]), .so(s_eot));
  assign s_x = eot ? (s_eot | ({{(NS-1){1'b0}}, 1'b1} << @ENDED@)) : s_d[KD];
  // E, F
  pgd_@V@_rel #(2) u_rele (.si(s_x), .so(s_e[0]));
  generate for (g = 0; g < KE; g = g + 1) begin : ge
    wire b; pgd_@V@_micro #(REV) u (.si(s_e[g]), .early(1'b0), .tp(2'd2), .so(s_e[g+1]), .busy(b));
  end endgenerate
  assign busy[4] = ge[KE-1].b;
  pgd_@V@_env_clk0 u_clk0 (.si(s_e[KE]), .so(s_f[0]));
  generate for (g = 0; g < KF; g = g + 1) begin : gf
    wire b; pgd_@V@_micro #(REV) u (.si(s_f[g]), .early(1'b0), .tp(2'd2), .so(s_f[g+1]), .busy(b));
  end endgenerate
  assign busy[5] = gf[KF-1].b;
  wire          bound   = (len > 6'd@MAXLEN@) | (reps > 10'd@MAXREPS@);
  wire [NS-1:0] s_sched = s_f[KF] | ({{(NS-1){1'b0}}, |busy} << @FSCHED@);
  wire [NS-1:0] s_next  = stop ? s_base : s_sched;
  always @(posedge clk) begin
    q       <= s_next;
    q_bound <= rst_n ? (q_bound | bound) : bound;
  end
  assign chk_err    = q[@OERR@];
  assign err_early  = q[@OERRE@];
  assign n_items    = q[@ONITEM@ +: 8];
  assign n_compared = q[@ONCMP@ +: 8];
  assign n_ignored  = q[@ONDROP@ +: 8];
  assign cyc_items  = q[@OCYC@ +: 2];
  assign item_early = q[@OITEME@];
  assign item_len   = q[@OILEN@ +: @LW@];
  assign item_bits  = q[@OIBITS@ +: @BW@];
  assign flag_unmod = q[@FUNMOD@] | q_bound;
  assign flag_ovf   = q[@FOVF@];
  assign flag_sched = q[@FSCHED@];
  assign flag_slot  = q[@FSLOT@];
  assign chk_err_c    = s_next[@OERR@];
  assign n_compared_c = s_next[@ONCMP@ +: 8];
  assign n_ignored_c  = s_next[@ONDROP@ +: 8];
  assign cyc_items_c  = s_next[@OCYC@ +: 2];
  assign flag_c       = s_next[@FUNMOD@] | s_next[@FOVF@] | s_next[@FSCHED@] | s_next[@FSLOT@] | bound | (rst_n & q_bound);
endmodule
'''
TEMPLATE_LINES = TOP_TEMPLATE.count("\n")


class Emitter:
    def __init__(self, ex, K=None):
        self.ex, self.v = ex, ex.version.replace("@", "_")
        self.K = dict(K_DEFAULT, **(K or {}))
        self.order = ex.steps and [n[4:] for n in ex.steps if n.startswith("act_")]
        self.slots = list(ex.slots)
        self.sidx = {s: i for i, s in enumerate(self.slots)}
        self.codes = collections.defaultdict(dict)          # slot -> pckey -> code
        for (sid, pk) in ex.pcs:
            self.codes[sid][pk] = 2 + len(self.codes[sid])
        self.cap_bits = max(c for _r, c, k in __import__("lower").BOUNDS if k is None)
        self.out = []

    # ---- state layout ----------------------------------------------------------------------
    def layout(self):
        ex = self.ex
        allp = [p for ps in list(ex.trans.values()) + list(ex.env.values()) for p in ps]
        written = set()
        for p in allp:
            written |= set(p.writes)
        # variables never written keep their reset value: substitute
        self.const = {n: ex.init.get(n, 0) for n in ex.vars if n not in written}
        # liveness: read by a guard, a wake-up condition, an effect, or by the new value of a live variable
        roots = []
        for p in allp:
            roots += [e for e, _d in p.conds]
            for ef in p.effects:
                roots += [x for x in ef[1:] if isinstance(x, E)]
            if p.block and p.block["kind"] == "ev":
                roots += p.block["prev"]
        for info in ex.pcs.values():
            w = info["wake"]
            if w and w["kind"] == "ev":
                roots += w["cur"]
            elif w and w["kind"] == "wait":
                roots.append(w["cond"])
        live = sym.variables(roots)
        changed = True
        while changed:
            changed = False
            for p in allp:
                for n, e in p.writes.items():
                    if n in live:
                        new = sym.variables([e]) - live
                        if new:
                            live |= new
                            changed = True
        self.live = {n for n in live if not n.startswith("in.") and n not in self.const}
        self.dead = [n for n in ex.vars if n not in self.live and n not in self.const]
        # layout: observers and flags first, then control, then data
        self.fields = collections.OrderedDict()             # sv name -> (lsb, width, reset)
        self.pos = 0

        def add(name, w, reset=0):
            self.fields[name] = (self.pos, w, reset)
            self.pos += w
        lw = self.cap_bits.bit_length()
        for name, w in [("o_err", 1), ("o_err_early", 1), ("o_halt", 1), ("o_ended", 1), ("o_nitem", 8), ("o_ncmp", 8),
                        ("o_ndrop", 8), ("o_cyc", 2), ("o_item_early", 1), ("o_ilen", lw), ("o_ibits", self.cap_bits),
                        ("f_unmod", 1), ("f_ovf", 1), ("f_sched", 1), ("f_slot", 1)]:
            add(name, w)
        self.lw = lw
        self.prevw = collections.defaultdict(dict)          # slot -> index -> width
        for (sid, pk), info in ex.pcs.items():
            w = info["wake"]
            if w and w["kind"] == "ev":
                for j, (edge, cur) in enumerate(zip(w["edges"], w["cur"])):
                    width = 1 if edge in ("POS", "NEG") else cur.w
                    self.prevw[sid][j] = max(self.prevw[sid].get(j, 0), width)
        self.has_delay = {sid for (sid, pk), info in ex.pcs.items() if info["wake"] and info["wake"]["kind"] == "delay"}
        for sid in self.slots:
            i = self.sidx[sid]
            reset_pc = self.codes[sid][ex.reset_pc[sid][1]] if sid in ex.reset_pc else 0
            add(f"pc{i}", (1 + len(self.codes[sid])).bit_length(), reset_pc)
            add(f"rdy{i}", 1)
            for j, w in sorted(self.prevw[sid].items()):
                rv = ex.reset_prev.get(sid, [])
                add(f"pv{i}_{j}", w, (rv[j] & ((1 << w) - 1)) if j < len(rv) else 0)
            if sid in self.has_delay:
                add(f"dl{i}", 2)
        self.vname = {}
        for k, n in enumerate(sorted(self.live)):
            self.vname[n] = f"v{k}"
            add(f"v{k}", ex.vars[n], ex.init.get(n, 0) & ((1 << ex.vars[n]) - 1))
        self.ns = self.pos

    # ---- expressions -----------------------------------------------------------------------
    def subst(self, e):
        """Replace never-written variables by their reset value."""
        memo = {}

        def go(x):
            if x.uid in memo:
                return memo[x.uid]
            if x.op == "const":
                r = x
            elif x.op == "var":
                r = lift(self.const[x.args[0]]) if x.args[0] in self.const else x
            elif x.op in ("notw",):
                r = mk(x.op, go(x.args[0]), x.args[1])
            elif x.op in ("subw", "slt", "sle"):
                r = mk(x.op, go(x.args[0]), go(x.args[1]), x.args[2])
            else:
                r = mk(x.op, *[go(a) for a in x.args])
            memo[x.uid] = r
            return r
        return go(lift(e))

    def ref(self, e):
        if e.op == "const":
            return f"{e.w}'d{e.val}"
        if e.op == "var":
            n = e.args[0]
            return "in_" + n[3:] if n.startswith("in.") else "c_" + self.vname[n]
        return f"t{e.uid}"

    def sl(self, e, w):
        """Reference to e truncated to w bits."""
        if e.is_const():
            return f"{w}'d{e.val & ((1 << w) - 1)}"
        return self.ref(e) + (f"[{w - 1}:0]" if e.w > w else "")

    def wires(self, roots, lines):
        """Continuous assignments for every operator node under the roots."""
        ops = {"add": "+", "mul": "*", "and": "&", "or": "|", "xor": "^", "shl": "<<", "shr": ">>",
               "eq": "==", "ne": "!=", "lt": "<", "le": "<="}
        for e in sym.nodes(roots):
            if e.op in ("const", "var"):
                continue
            a = [self.ref(x) if isinstance(x, E) else x for x in e.args]
            if e.op in ops:
                rhs = f"{a[0]} {ops[e.op]} {a[1]}"
            elif e.op == "andn":
                rhs = f"{a[0]} & ~{a[1]}"
            elif e.op == "notw":
                rhs = f"~{a[0]}"
            elif e.op == "subw":
                rhs = f"{a[0]} - {a[1]}"
            elif e.op in ("slt", "sle"):
                W = e.args[2].val
                lines.append(f"  wire signed [{W - 1}:0] t{e.uid}_a = {self.sl(e.args[0], W)};")
                lines.append(f"  wire signed [{W - 1}:0] t{e.uid}_b = {self.sl(e.args[1], W)};")
                rhs = f"t{e.uid}_a {'<' if e.op == 'slt' else '<='} t{e.uid}_b"
            elif e.op == "ite":
                rhs = f"(|{a[0]}) ? {a[1]} : {a[2]}"
            else:
                raise ValueError(e.op)
            lines.append(f"  wire [{e.w - 1}:0] t{e.uid} = {rhs};")

    # ---- one module ------------------------------------------------------------------------
    def unpack(self, lines, names=None):
        for n, (lsb, w, _r) in self.fields.items():
            lines.append(f"  wire [{w - 1}:0] c_{n} = si[{lsb + w - 1}:{lsb}];")
            lines.append(f"  reg  [{w - 1}:0] n_{n};")
        lines.append("  assign so = {" + ", ".join(f"n_{n}" for n in reversed(self.fields)) + "};")

    def guard(self, p):
        terms = []
        for e, d in p.conds:
            e = self.subst(e)
            if e.is_const():
                if bool(e.val) != d:
                    return None                    # infeasible after constant substitution
                continue
            terms.append(("(|" if d else "(~|") + self.ref(e) + ")")
        return " & ".join(terms) if terms else "1'b1"

    def path_body(self, p, sid, ind, roots_only=False):
        """Statements of one path (writes, effects, control).  With roots_only: the expressions it needs."""
        ex, roots, st = self.ex, [], []
        for n, e in p.writes.items():
            if n in self.live:
                e = self.subst(e)
                roots.append(e)
                w = ex.vars[n]
                st.append(f"n_{self.vname[n]} = {self.sl(e, w)};")
        ncmp = ndrop = nitem = 0
        for ef in p.effects:
            k = ef[0]
            c = self.subst(ef[1])
            if k == "ovf":
                if not (c.is_const() and c.val == 0):
                    roots.append(c)
                    st.append(f"if (|{self.ref(c)}) n_f_ovf = 1'b1;")
            elif k == "err":
                st.append("if (!c_o_err) n_o_err_early = early;")
                st.append("n_o_err = 1'b1;")
            elif k == "harness":
                st.append("n_f_unmod = 1'b1;")
            elif k == "cmp":
                ncmp += 1
            elif k == "drop":
                ndrop += 1
            elif k == "item":
                ln, bits = self.subst(ef[1]), self.subst(ef[2])
                roots += [ln, bits]
                if nitem == 0:
                    st.append(f"if (c_o_cyc == 2'd0) begin n_o_ilen = {self.sl(ln, self.lw)}; "
                              f"n_o_ibits = {self.sl(bits, self.cap_bits)}; n_o_item_early = early; end")
                nitem += 1
        # observation counters: 8 bits, saturating; reaching the limit raises flag_ovf (a bound)
        for cnt, k in (("o_ncmp", ncmp), ("o_ndrop", ndrop), ("o_nitem", nitem)):
            if k:
                st.append(f"if (c_{cnt} > 8'd{255 - k}) begin n_{cnt} = 8'd255; n_f_ovf = 1'b1; end else n_{cnt} = c_{cnt} + 8'd{k};")
        if nitem:
            st.append(f"n_o_cyc = (c_o_cyc > 2'd{3 - nitem}) ? 2'd3 : c_o_cyc + 2'd{nitem};")
        # control
        for k in p.kill:
            for d in self.slots:
                if d.startswith(k + "/"):
                    i = self.sidx[d]
                    st.append(f"n_pc{i} = 0; n_rdy{i} = 1'b0;" + (f" n_dl{i} = 2'd0;" if d in self.has_delay else ""))
        for cid, key in p.spawn_pc.items():
            i = self.sidx[cid]
            st.append(f"if (c_pc{i} > 1) n_f_slot = 1'b1;")
            st.append(f"n_pc{i} = {self.codes[cid][key[1]]}; n_rdy{i} = 1'b1;")
        if p.end == "halt":
            st.append("n_o_halt = 1'b1;")
        elif p.end == "unmod":
            st.append("n_f_unmod = 1'b1;")
        if sid is not None:
            i = self.sidx[sid]
            if p.end == "done":
                st.append(f"n_pc{i} = 1;")
            elif p.end == "block":
                st.append(f"n_pc{i} = {self.codes[sid][p.next[1]]};")
                if p.block["kind"] == "ev":
                    for j, (edge, e) in enumerate(zip(p.block["edges"], p.block["prev"])):
                        e = self.subst(e)
                        roots.append(e)
                        w = self.prevw[sid][j]
                        st.append(f"n_pv{i}_{j} = {self.sl(e, w)};")
                elif p.block["kind"] == "delay":
                    st.append(f"n_dl{i} = tp + 2'd1;")
        if roots_only:
            return roots
        return [ind + s for s in st]

    def paths_block(self, paths, sid, ind):
        lines, first = [], True
        for p in paths:
            g = self.guard(p)
            if g is None:
                continue
            if p.end == "unmod" and not p.spawn_pc and not p.kill:
                continue                               # falls into the final else: flag
            lines.append(f"{ind}{'if' if first else 'else if'} ({g}) begin")
            lines += self.path_body(p, sid, ind + "  ")
            lines.append(f"{ind}end")
            first = False
        lines.append(f"{ind}{'' if first else 'else '}n_f_unmod = 1'b1;")
        return lines

    def path_roots(self, paths, sid):
        roots = []
        for p in paths:
            if self.guard_roots(p) is None:
                continue
            roots += self.guard_roots(p) + self.path_body(p, sid, "", roots_only=True)
        return roots

    def guard_roots(self, p):
        out = []
        for e, d in p.conds:
            e = self.subst(e)
            if e.is_const():
                if bool(e.val) != d:
                    return None
                continue
            out.append(e)
        return out

    def module_env(self, name, paths):
        L = [f"module pgd_{self.v}_env_{name} (", f"  input  wire [{self.ns - 1}:0] si,"]
        ins = sorted(sym.variables(self.path_roots(paths, None)) & {v for v in self.ex.inputs_names})
        for n in ins:
            L.append(f"  input  wire [{self.ex.input_w[n] - 1}:0] in_{n[3:]},")
        L.append(f"  output wire [{self.ns - 1}:0] so")
        L.append(");")
        self.unpack(L)
        self.wires(self.path_roots(paths, None), L)
        L.append("  wire early = 1'b0;")
        L.append("  always @* begin")
        L += [f"    n_{n} = c_{n};" for n in self.fields]
        L.append("    if (!c_o_halt) begin")
        L += self.paths_block(paths, None, "      ")
        L.append("    end")
        L.append("  end")
        L.append("endmodule")
        self.env_inputs[name] = [n[3:] for n in ins]
        return L

    def module_micro(self):
        ex = self.ex
        L = [f"module pgd_{self.v}_micro #(parameter REV = 0) (", f"  input  wire [{self.ns - 1}:0] si,",
             "  input  wire early,", "  input  wire [1:0] tp,", f"  output wire [{self.ns - 1}:0] so,", "  output reg  busy", ");"]
        self.unpack(L)
        roots = []
        for (sid, pk), info in ex.pcs.items():
            w = info["wake"]
            if w and w["kind"] == "ev":
                info["cur_s"] = [self.subst(e) for e in w["cur"]]
                roots += info["cur_s"]
            elif w and w["kind"] == "wait":
                info["cond_s"] = self.subst(w["cond"])
                roots.append(info["cond_s"])
        for key, paths in ex.trans.items():
            roots += self.path_roots(paths, key[0])
        self.wires(roots, L)
        n = len(self.slots)
        L.append(f"  reg [{n - 1}:0] r;")
        L.append(f"  reg [{max(1, n.bit_length()) - 1}:0] sel;")
        L.append("  reg found;")
        L.append("  integer k;")
        L.append("  always @* begin")
        L += [f"    n_{f} = c_{f};" for f in self.fields]
        L.append("    busy = 1'b0; found = 1'b0; sel = 0;")
        L.append("    // examine (K2): wake-up conditions of the suspended processes")
        children = collections.defaultdict(list)
        for s in self.slots:
            par = s.rsplit("/", 1)[0] if "/" in s else None
            if par in self.sidx:
                children[par].append(s)
        for sid in self.slots:
            i = self.sidx[sid]
            L.append(f"    r[{i}] = c_rdy{i};")
            arms = []
            for pk, code in self.codes[sid].items():
                info = ex.pcs[(sid, pk)]
                w = info["wake"]
                if not w or w["kind"] == "delay":
                    continue
                if w["kind"] == "ev":
                    fire, upd = [], []
                    for j, (edge, cur) in enumerate(zip(w["edges"], info["cur_s"])):
                        pw = self.prevw[sid][j]
                        c, b0 = self.sl(cur, pw), self.sl(cur, 1)
                        if edge == "POS":
                            fire.append(f"(~c_pv{i}_{j}[0] & {b0})")
                            upd.append(f"n_pv{i}_{j} = {b0};")
                        elif edge == "NEG":
                            fire.append(f"(c_pv{i}_{j}[0] & ~{b0})")
                            upd.append(f"n_pv{i}_{j} = {b0};")
                        else:
                            fire.append(f"(c_pv{i}_{j} != {c})")
                            upd.append(f"n_pv{i}_{j} = {c};")
                    arms.append((code, f"begin if ({' | '.join(fire)}) r[{i}] = 1'b1; {' '.join(upd)} end"))
                elif w["kind"] == "wait":
                    arms.append((code, f"if (|{self.ref(info['cond_s'])}) r[{i}] = 1'b1;"))
                elif w["kind"] == "join":
                    g = [self.sidx[c] for c in w["group"] if c in self.sidx]
                    cond = (" | ".join(f"(c_pc{c} == 1)" for c in g) if w["any"] else " & ".join(f"(c_pc{c} <= 1)" for c in g)) or "1'b1"
                    arms.append((code, f"if ({cond}) r[{i}] = 1'b1;"))
                elif w["kind"] == "waitfork":
                    cond = " & ".join(f"(c_pc{self.sidx[c]} <= 1)" for c in children[sid]) or "1'b1"
                    arms.append((code, f"if ({cond}) r[{i}] = 1'b1;"))
            if arms:
                L.append(f"    if (!c_rdy{i}) case (c_pc{i})")
                L += [f"      {code}: {txt}" for code, txt in arms]
                L.append("      default: ;")
                L.append("    endcase")
        L.append("    // select: first ready process in the static priority order (creation order; REV: reversed)")
        L.append(f"    for (k = 0; k < {n}; k = k + 1)")
        L.append(f"      if (!found && r[REV ? {n - 1} - k : k]) begin found = 1'b1; sel = REV ? {n - 1} - k : k; end")
        for sid in self.slots:
            L.append(f"    n_rdy{self.sidx[sid]} = r[{self.sidx[sid]}];")
        L.append("    // run one slice (K1)")
        L.append("    if (found && !c_o_halt) begin")
        L.append("      busy = 1'b1;")
        L.append("      case (sel)")
        for sid in self.slots:
            i = self.sidx[sid]
            L.append(f"        {i}: begin  // {sid}")
            L.append(f"          n_rdy{i} = 1'b0;")
            L.append(f"          case (c_pc{i})")
            for pk, code in self.codes[sid].items():
                L.append(f"            {code}: begin")
                L += self.paths_block(ex.trans.get((sid, pk), []), sid, "              ")
                L.append("            end")
            L.append("            default: n_f_unmod = 1'b1;")
            L.append("          endcase")
            L.append("        end")
        L.append("        default: ;")
        L.append("      endcase")
        L.append("    end")
        L.append("  end")
        L.append("endmodule")
        return L

    def module_rel(self):
        L = [f"module pgd_{self.v}_rel #(parameter D = 1) (", f"  input  wire [{self.ns - 1}:0] si,", f"  output wire [{self.ns - 1}:0] so", ");"]
        self.unpack(L)
        L.append("  always @* begin")
        L += [f"    n_{f} = c_{f};" for f in self.fields]
        for sid in self.slots:
            if sid in self.has_delay:
                i = self.sidx[sid]
                L.append(f"    if (c_dl{i} == D) begin n_dl{i} = 2'd0; n_rdy{i} = 1'b1; end")
        L += ["  end", "endmodule"]
        return L

    def module_cyc(self):
        L = [f"module pgd_{self.v}_cyc (", f"  input  wire [{self.ns - 1}:0] si,", f"  output wire [{self.ns - 1}:0] so", ");"]
        self.unpack(L)
        L.append("  always @* begin")
        L += [f"    n_{f} = c_{f};" for f in self.fields]
        L += ["    n_o_cyc = 2'd0;", "  end", "endmodule"]
        return L

    def top(self):
        f, t = self.fields, TOP_TEMPLATE
        acts = []
        for k, a in enumerate(self.order):
            ins = "".join(f".in_{n}({n}), " for n in self.env_inputs["act_" + a])
            acts.append(f"  wire [NS-1:0] s_act_{a}; pgd_{self.v}_env_act_{a} u_act_{a} (.si(s_act[{k}]), {ins}.so(s_act_{a}));")
            acts.append(f"  assign s_act[{k + 1}] = act[{k}] ? s_act_{a} : s_act[{k}];")
        init = 0
        for n, (lsb, w, r) in f.items():
            init |= (r & ((1 << w) - 1)) << lsb
        subs = {"V": self.v, "NS": self.ns, "INIT": f"{self.ns}'h{init:x}", "NACT": len(self.order), "NACT1": len(self.order) - 1,
                "ORDER": " ".join(f"{k}:{a}" for k, a in enumerate(self.order)), "ACTIONS": "\n".join(acts),
                "HALT": f["o_halt"][0], "ENDED": f["o_ended"][0], "OERR": f["o_err"][0], "OERRE": f["o_err_early"][0],
                "ONITEM": f["o_nitem"][0], "ONCMP": f["o_ncmp"][0], "ONDROP": f["o_ndrop"][0], "OCYC": f["o_cyc"][0],
                "OITEME": f["o_item_early"][0], "OILEN": f["o_ilen"][0], "OIBITS": f["o_ibits"][0], "LW": self.lw, "LW1": self.lw - 1,
                "BW": self.cap_bits, "BW1": self.cap_bits - 1, "FUNMOD": f["f_unmod"][0], "FOVF": f["f_ovf"][0],
                "FSCHED": f["f_sched"][0], "FSLOT": f["f_slot"][0], "MAXLEN": self.ex.max_len, "MAXREPS": self.ex.max_reps}
        subs.update({"K" + p: self.K[p] for p in self.K})
        for k, val in subs.items():
            t = t.replace(f"@{k}@", str(val))
        assert "@" not in re.sub(r"always @", "", t), re.findall(r"@\w+@", t)
        return t.strip("\n").split("\n")


def write(ex, K=None):
    ex.inputs_names = {e.args[0] for e in ex.inputs.values()}
    ex.input_w = {e.args[0]: e.args[1] for e in ex.inputs.values()}
    em = Emitter(ex, K)
    em.layout()
    em.env_inputs = {}
    L = [f"// GENERATED by tools/extract/lower.py and emit.py from build/extract_ast/gen_{ex.version}.py. Do not edit.",
         f"// Bounds: len <= {ex.max_len}, reps <= {ex.max_reps}; containers: {__import__('lower').BOUNDS}", "`default_nettype none"]
    for name, paths in ex.env.items():
        L += em.module_env(name, paths) + [""]
    L += em.module_micro() + [""] + em.module_rel() + [""] + em.module_cyc() + [""]
    n_generated = len(L)
    L += em.top() + ["`default_nettype wire"]
    out = ROOT / "build/extract_sv"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"pg_derived_{em.v}.sv").write_text("\n".join(L) + "\n")
    stats = dict(version=ex.version, max_len=ex.max_len, max_reps=ex.max_reps, rounds=ex.rounds, slots=len(ex.slots),
                 pcs=len(ex.pcs), paths=sum(len(p) for p in ex.trans.values()), env_paths={n: len(p) for n, p in ex.env.items()},
                 state_bits=em.ns, live_variables=len(em.live), constant_variables=len(em.const), dead_variables=len(em.dead),
                 variables={n: dict(sv=em.vname[n], width=ex.vars[n], reset=ex.init.get(n, 0)) for n in sorted(em.live)},
                 slot_list=[dict(index=i, slot=s, pcs=len(em.codes[s])) for i, s in enumerate(em.slots)],
                 micro_steps=em.K, generated_lines=n_generated, template_lines=TEMPLATE_LINES, sv_lines=len(L),
                 unmodelled_paths=dict(ex.unmod_notes), action_order=em.order,
                 wake_kinds=dict(collections.Counter(i["wake"]["kind"] if i["wake"] else "entry" for i in ex.pcs.values())))
    (ROOT / f"results/extraction/lower_{em.v}.json").write_text(json.dumps(stats, indent=1) + "\n")
    print(f"build/extract_sv/pg_derived_{em.v}.sv: {len(L)} lines ({n_generated} generated, {TEMPLATE_LINES} schedule template); "
          f"{em.ns} state bits, {len(em.live)} live data variables, {len(em.const)} constant, {len(em.dead)} dead; "
          f"{len(ex.slots)} slots, {len(ex.pcs)} pcs")

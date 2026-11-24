#!/usr/bin/env python3
"""Phase-level lowering: the scheduler is evaluated at generation time.

  .venv/bin/python tools/extract/lower_phase.py master|eg|master@<variant>

Stage 1 (lower.py, emit.py) printed one transition per process slice and left the scheduling to
50 chained micro-step instances per clock cycle.  Here the unit of extraction is a PHASE of the
within-cycle schedule.  The control state of all processes together (for every live slot its
program counter, ready bit and delay due point) is one value, the CONFIGURATION; the model has
one register `g` for it.  For every reachable configuration and every phase the explorer runs
the phase symbolically to quiescence: environment step, then repeatedly "examine all suspended
slots, select the first ready slot in priority order, run its slice" with the same rules as the
micro-step module of stage 1, forking on every symbolic wake-up condition and branch.  Each path
is one guarded update of the data and one next configuration.

Phases of a clock cycle (the same order as emit.TOP_TEMPLATE):
  A   clock rises, delays due at the edge are released, settle
  B   pin flops, settle
  c_<action>   one sequence-side action (no settle: the actions of a line are one slice)
  C   settle after the actions
  D   `#1` delays issued in A or B are released, settle
  X   end-of-test check
  E   delays issued in C or D are released, settle;   F   clock falls, settle

Remembered values of event controls.  At a quiescent point every suspended event control has
seen the current value of its expression, so the remembered value equals the expression on the
state at the start of the next settling phase and needs no storage.  The exception is phase C,
which follows the actions without an examination in between: for an event control whose
expression reads a variable that an action can write, the remembered value is a state variable
(pv.<slot>.<i>), written at the end of every settling phase.

The constants and range invariants of state variables are those of the slice-level exploration
(lower.Explorer.run), which is executed first.
"""
import argparse, collections, inspect, json, pathlib, sys, time, types
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import astlib, rt, sym, lower, emit      # noqa: E402
import derived_pattgen as DP              # noqa: E402
from sym import lift, mk                  # noqa: E402
from lower import Unmodelled, Path, Slot  # noqa: E402

SETTLE = ("A", "B", "C", "D", "E", "F")
DUE = {"A": 1, "B": 1, "C": 2, "D": 2, "E": 3, "F": 3}      # a `#1` issued in the phase is released at D, E or the next A
RELEASE = {"A": 3, "D": 1, "E": 2}


class PhaseExplorer(lower.Explorer):
    def prio(self, sid):
        if sid not in self.slots:
            self.slots.append(sid)
        return self.slots.index(sid)

    def bench(self):
        b = super().bench()
        for s in b.world.values():
            s.ready, s.dly, s.finished = False, 0, set()
            s.kind = {"ev": "ev", "wait": "wait", "join": "join", "waitfork": "waitfork"}[s.state]
            s.any = isinstance(s.cmd, rt.Fork) and s.cmd.kind == "JOIN_ANY"
        return b

    @staticmethod
    def group(sid):
        """Process group: a root process, or one child of a root with all its descendants.  The
        groups interact through variables only (no join or kill crosses a group)."""
        return "/".join(sid.split("/")[:2])

    def key(self, b, grp):
        return tuple((s.id, self.pckey(s), s.ready, s.dly, s.kind)
                     for s in sorted(b.world.values(), key=lambda s: self.prio(s.id)) if self.group(s.id) == grp)

    # one slice inside a phase (no symbolisation, no collection) -------------------------------
    def slice(self, b, slot, env, path, step):
        sid = slot.id if slot is not None else "env"

        def disable():
            for k in [k for k in b.world if k.startswith(sid + "/")]:
                b.world[k].gen.close()
                del b.world[k]
        keep, rt.disable_fork = rt.disable_fork, disable
        rt.CUR_SLOT = sid
        gen = slot.gen if slot is not None else rt.ycall(env())
        try:
            while True:
                try:
                    cmd = next(gen)
                except StopIteration:
                    if slot is not None:
                        b.world.pop(sid, None)
                        par = sid.rsplit("/", 1)[0]
                        if par in b.world:
                            b.world[par].finished.add(sid)
                    return
                if isinstance(cmd, rt.Fork):
                    ids = []
                    for bi, g in enumerate(cmd.gens):
                        cid = f"{sid}/{cmd.loc}.{bi}"
                        if cid in b.world:
                            raise Unmodelled(f"second live instance of fork branch {cid}")
                        c = Slot(cid, g)
                        c.ready, c.dly, c.finished, c.kind, c.any, c.prev = True, 0, set(), "entry", False, None
                        b.world[cid] = c
                        self.prio(cid)
                        ids.append(cid)
                    if cmd.kind == "JOIN_NONE" or not ids:
                        continue
                    if slot is None:
                        raise Unmodelled("an environment step suspended")
                    slot.kind, slot.any, slot.group, slot.finished = "join", cmd.kind == "JOIN_ANY", ids, set()
                elif slot is None:
                    raise Unmodelled("an environment step suspended")
                elif isinstance(cmd, rt.Ev):
                    slot.kind, slot.prev = "ev", [lift(t()) for _e, t in cmd.items]
                elif isinstance(cmd, rt.Wait):
                    slot.kind = "wait"
                elif isinstance(cmd, rt.Delay):
                    if cmd.ps != 1000:
                        raise Unmodelled(f"delay of {cmd.ps} ps")
                    slot.kind, slot.dly = "delay", DUE[step]
                elif isinstance(cmd, rt.WaitFork):
                    slot.kind = "waitfork"
                else:
                    raise Unmodelled(f"kernel command {cmd!r}")
                slot.cmd = cmd
                return
        finally:
            rt.disable_fork = keep
            rt.CUR_SLOT = "env"

    def examine(self, b, grp):
        for s in sorted(b.world.values(), key=lambda s: self.prio(s.id)):
            if s.ready or self.group(s.id) != grp:
                continue
            if s.kind == "ev":
                cur = [lift(t()) for _e, t in s.cmd.items]
                fire = lift(0)
                for (edge, _t), a, c in zip(s.cmd.items, s.prev, cur):
                    if lift(a) is c:             # unchanged expression: no event
                        continue
                    if edge == "POS":
                        f = mk("and", mk("eq", mk("and", lift(a), lift(1)), lift(0)), mk("and", c, lift(1)))
                    elif edge == "NEG":
                        f = mk("and", mk("and", lift(a), lift(1)), mk("eq", mk("and", c, lift(1)), lift(0)))
                    else:
                        f = mk("ne", lift(a), c)
                    fire = mk("or", fire, f)
                s.prev = cur
                if fire:
                    s.ready = True
            elif s.kind == "wait":
                if lift(s.cmd.cond()):
                    s.ready = True
            elif s.kind == "join":
                gone = [c for c in s.group if c not in b.world]
                if (s.any and s.finished & set(s.group)) or (not s.any and len(gone) == len(s.group)):
                    s.ready = True
            elif s.kind == "waitfork":
                if not any(k.rsplit("/", 1)[0] == s.id for k in b.world):
                    s.ready = True

    def pvname(self, sid, j):
        return f"pv.{sid}.{j}"

    def phase(self, b, step, forced, grp=None):
        """One environment step (grp None: step in A_env, B_env, c_<action>, X, F_env) or the
        settling of one process group in phase `step` (A..F)."""
        run = types.SimpleNamespace(forced=list(forced), taken=[], memo={}, path=Path())
        self.cur, sym.CTX, lower.X = run, self, self
        path = run.path
        path.n_slices = 0
        self.symbolise(b)
        mine = [s for s in b.world.values() if self.group(s.id) == grp] if grp else []
        try:
            for s in mine:
                if s.kind == "ev":           # remembered values are state: pv.<slot>.<i>
                    cur = [lift(t()) for _e, t in s.cmd.items]
                    s.prev = [c if c.is_const() else sym.var(self.pvname(s.id, j), self.vars.setdefault(self.pvname(s.id, j), self.pvw(s, j, c)))
                              for j, c in enumerate(cur)]
            if step == "A_env":
                b.set_clk(1)
            elif step == "B_env":
                b.set_pins(self.inputs["pcl"], self.inputs["pda"])
            elif step == "F_env":
                b.set_clk(0)
            elif step == "X":
                self.slice(b, None, lambda: b.scb.check_phase(None), path, step)
            elif step.startswith("c_"):
                self.slice(b, None, lambda: b.action_gen(step[2:]), path, step)
            if grp:
                if step in RELEASE:
                    for s in mine:
                        if s.dly == RELEASE[step]:
                            s.dly, s.ready = 0, True
                while True:
                    self.examine(b, grp)
                    ready = [s for s in sorted(b.world.values(), key=lambda s: self.prio(s.id)) if s.ready and self.group(s.id) == grp]
                    if not ready:
                        break
                    ready[0].ready = False
                    self.slice(b, ready[0], None, path, step)
                    path.n_slices += 1
                    if path.n_slices > 200:
                        raise Unmodelled("more than 200 slices of one group in one phase")
                self.max_slices[step] = max(self.max_slices.get(step, 0), path.n_slices)
            path.end = "ok"
        except rt.Fatal:
            path.end = "halt"
        except (Unmodelled, TypeError, IndexError, AttributeError, KeyError, ValueError) as ex:
            path.end = "unmod"
            self.unmod_notes[f"{step}: {type(ex).__name__}: {str(ex)[:90]}"] += 1
        if path.end in ("ok", "halt"):
            if path.end == "ok" and grp:
                for s in b.world.values():
                    if s.kind == "ev" and self.group(s.id) == grp:
                        for j, c in enumerate(s.prev):
                            c = lift(c)
                            if not c.is_const():
                                self.vars.setdefault(self.pvname(s.id, j), self.pvw(s, j, c))
                                if not (c.op == "var" and c.args[0] == self.pvname(s.id, j)):
                                    path.writes[self.pvname(s.id, j)] = mk("and", c, lift(1)) if s.cmd.items[j][0] in ("POS", "NEG") else c
            self.collect(b, path)
        return run

    @staticmethod
    def pvw(s, j, c):
        return 1 if s.cmd.items[j][0] in ("POS", "NEG") else max(1, c.w)

    def reach_cfg(self, recipe):
        b = self.bench()
        for step, grp, forced in recipe:
            self.phase(b, step, forced, grp)
        return b

    def explore_phases(self):
        self.max_slices, self.unmod_notes = {}, collections.Counter()
        self.new_nonconst, self.new_hi, self.new_mask = set(), {}, {}
        order = DP.replay.ORDER[astlib.base(self.version)]
        self.env_steps = ["A_env", "B_env"] + ["c_" + a for a in order] + ["X", "F_env"]
        b = self.bench()
        self.groups = []
        for s in sorted(b.world.values(), key=lambda s: self.prio(s.id)):
            if self.group(s.id) not in self.groups:
                self.groups.append(self.group(s.id))
            if s.kind == "ev":                        # reset values of the remembered values
                for j, v in enumerate(s.prev):
                    self.init[self.pvname(s.id, j)] = int(v) & 1 if s.cmd.items[j][0] in ("POS", "NEG") else int(v)
        self.gcfg = {g: collections.OrderedDict() for g in self.groups}     # group -> key -> dict(id, recipe)
        self.ptrans = {}                              # (step, group or None, config id) -> [Path]
        todo = collections.deque()

        def register(bb, grp, recipe):
            if grp not in self.gcfg:
                self.groups.append(grp)
                self.gcfg[grp] = collections.OrderedDict()
                self.gcfg[grp][()] = dict(id=0, recipe=None)      # a group that does not exist at reset: absent
            k = self.key(bb, grp)
            if k not in self.gcfg[grp]:
                self.gcfg[grp][k] = dict(id=len(self.gcfg[grp]), recipe=list(recipe))
                todo.append((grp, k))
            return self.gcfg[grp][k]["id"]

        for g in list(self.groups):
            register(b, g, [])

        def all_paths(recipe, step, grp, start_key):
            paths, work = [], [[]]
            while work:
                forced = work.pop()
                bb = self.reach_cfg(recipe)
                if grp and self.key(bb, grp) != start_key:
                    raise SystemExit(f"the recipe of a configuration of group {grp} does not reproduce it")
                before = {g: self.key(bb, g) for g in {self.group(s) for s in bb.world}}
                run = self.phase(bb, step, forced, grp)
                p = run.path
                p.spawn_pc, p.gnext = {}, {}
                for i in range(len(run.taken) - 1, len(forced) - 1, -1):
                    work.append(run.taken[:i] + [False])
                if p.end == "ok":
                    for g in {self.group(s) for s in bb.world} | set(before):
                        if self.key(bb, g) != before.get(g, ()):
                            if g != grp and g in before and before[g] != ():
                                p.end = "unmod"       # an environment step changed the control state of a live group
                                self.unmod_notes[f"{step}: live group {g} changed by another step"] += 1
                                break
                            p.gnext[g] = register(bb, g, recipe + [(step, grp, run.taken)])
                paths.append(p)
                self.stats["phase_paths"] += 1
                if len(paths) > 4000:
                    raise SystemExit(f"more than 4000 paths in {step} {grp}")
            return paths

        for step in self.env_steps:
            self.ptrans[(step, None, 0)] = all_paths([], step, None, None)
        t0 = time.time()
        while todo:
            grp, k = todo.popleft()
            cfg = self.gcfg[grp][k]
            for ph in SETTLE:
                self.ptrans[(ph, grp, cfg["id"])] = all_paths(cfg["recipe"], ph, grp, k)
            if sum(len(c) for c in self.gcfg.values()) > 3000:
                raise SystemExit("more than 3000 group configurations")
        print(f"    {len(self.groups)} groups, configurations per group {[len(self.gcfg[g]) for g in self.groups]}, "
              f"{self.stats['phase_paths']} paths, {time.time() - t0:.0f} s", flush=True)
        if self.new_nonconst or self.new_hi or self.new_mask:
            raise SystemExit(f"phase exploration wrote outside the invariants of the slice exploration: "
                             f"{sorted(self.new_nonconst)[:5]} {sorted(self.new_hi)[:5]} {sorted(self.new_mask)[:5]}")


# ---- emission ------------------------------------------------------------------------------------
# Hand-written schedule of the phase-level model.  SWEEPS[P]: in the settling of phase P the
# process groups are run to quiescence one after the other, in creation order, this many times;
# a group that still runs a slice in the last sweep raises flag_sched.
SWEEPS = dict(A=2, B=3, C=3, D=2, E=1, F=1)
HEAD2 = r"""
// Phase-level model (hand-written schedule; the phase order is that of emit.TOP_TEMPLATE):
//   A: clock rises | B: pin flops | actions of the line, one slice | C | D: `#1` delays of A, B
//   X: end-of-test check | E: delays of C, D | F: clock falls
// After each of A, B, C, D, E, F the process groups settle: each group module runs its processes
// to quiescence (scheduling inside a group evaluated by the generator, first ready slot in
// creation order); the groups are swept in creation order SWEEPS times.
module pg_phase_@V@ #(parameter REV = 0) (
  input  wire        clk,
  input  wire        rst_n,
  input  wire [31:0] prediv,
  input  wire [5:0]  len,
  input  wire [9:0]  reps,
  input  wire [63:0] data,
  input  wire        polarity,
  input  wire        inact_pcl,
  input  wire        inact_pda,
  input  wire        chk_prediv,
  input  wire        pcl,
  input  wire        pda,
  input  wire [@NACT1@:0] act,        // @ORDER@
  input  wire        eot,
  output wire        chk_err,
  output wire        err_early,
  output wire [7:0]  n_items,
  output wire [7:0]  n_compared,
  output wire [7:0]  n_ignored,
  output wire [1:0]  cyc_items,
  output wire        item_early,
  output wire [@LW1@:0] item_len,
  output wire [@BW1@:0] item_bits,
  output wire        flag_unmod,
  output wire        flag_ovf,
  output wire        flag_sched,
  output wire        flag_slot,      // constant 0: a second live instance is reported through flag_unmod
  output wire        chk_err_c,
  output wire [7:0]  n_compared_c,
  output wire [7:0]  n_ignored_c,
  output wire [1:0]  cyc_items_c,
  output wire        flag_c
);
  localparam NS = @NS@;
  localparam [NS-1:0] INIT = @INIT@;
  reg  [NS-1:0] q;
  reg           q_bound;
  wire [NS-1:0] s_base = rst_n ? q : INIT;
  wire          stop = s_base[@HALT@] | s_base[@ENDED@];
  wire [NS-1:0] w0;
  pgq_@V@_cyc u_cyc (.si(s_base), .so(w0));
"""
FOOT2 = r"""
  wire          bound  = (len > 6'd@MAXLEN@) | (reps > 10'd@MAXREPS@);
  wire [NS-1:0] s_end  = @LAST@ | ({{(NS-1){1'b0}}, busy_any} << @FSCHED@);
  wire [NS-1:0] s_next = stop ? s_base : s_end;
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
  assign flag_slot  = 1'b0;
  assign chk_err_c    = s_next[@OERR@];
  assign n_compared_c = s_next[@ONCMP@ +: 8];
  assign n_ignored_c  = s_next[@ONDROP@ +: 8];
  assign cyc_items_c  = s_next[@OCYC@ +: 2];
  assign flag_c       = s_next[@FUNMOD@] | s_next[@FOVF@] | s_next[@FSCHED@] | bound | (rst_n & q_bound);
endmodule
"""
SCHEDULE_LINES = HEAD2.count("\n") + FOOT2.count("\n") + 40      # the two templates and PhaseEmitter.top2


class PhaseEmitter(emit.Emitter):
    def layout(self):
        ex = self.ex
        allp = [p for ps in ex.ptrans.values() for p in ps]
        written = set()
        for p in allp:
            written |= set(p.writes)
        self.const = {n: ex.init.get(n, 0) for n in ex.vars if n not in written}
        roots = []
        for p in allp:
            roots += [e for e, _d in p.conds]
            for ef in p.effects:
                roots += [x for x in ef[1:] if isinstance(x, sym.E)]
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
        self.fields, self.pos = collections.OrderedDict(), 0

        def add(name, w, reset=0):
            self.fields[name] = (self.pos, w, reset)
            self.pos += w
        self.lw = self.cap_bits.bit_length()
        for name, w in [("o_err", 1), ("o_err_early", 1), ("o_halt", 1), ("o_ended", 1), ("o_nitem", 8), ("o_ncmp", 8),
                        ("o_ndrop", 8), ("o_cyc", 2), ("o_item_early", 1), ("o_ilen", self.lw), ("o_ibits", self.cap_bits),
                        ("f_unmod", 1), ("f_ovf", 1), ("f_sched", 1), ("f_slot", 1)]:
            add(name, w)
        self.gix = {g: i for i, g in enumerate(ex.groups)}
        for g in ex.groups:
            add(f"g{self.gix[g]}", max(1, (len(ex.gcfg[g]) - 1).bit_length()), 0)
        self.vname = {}
        for k, n in enumerate(sorted(self.live)):
            self.vname[n] = f"v{k}"
            add(f"v{k}", ex.vars[n], ex.init.get(n, 0) & ((1 << ex.vars[n]) - 1))
        self.ns = self.pos
        self.slots, self.sidx, self.has_delay = [], {}, set()

    def body(self, p, grp, ind):
        L = self.path_body(p, None, ind)
        for g, cid in p.gnext.items():
            if g != grp:
                L.append(f"{ind}if (c_g{self.gix[g]} != 0) n_f_unmod = 1'b1;      // a second live instance of a spawned group")
            L.append(f"{ind}n_g{self.gix[g]} = {cid};")
        if getattr(p, "n_slices", 0):
            L.append(f"{ind}busy = 1'b1;")
        return L

    def chain(self, paths, grp, ind):
        L, first = [], True
        for p in paths:
            gd = self.guard(p)
            if gd is None or p.end == "unmod":
                continue
            L.append(f"{ind}{'if' if first else 'else if'} ({gd}) begin")
            L += self.body(p, grp, ind + "  ")
            L.append(f"{ind}end")
            first = False
        L.append(f"{ind}{'' if first else 'else '}n_f_unmod = 1'b1;")
        return L

    def module(self, name, step, grp, early):
        """Module of one environment step (grp None) or of one group in one settling phase.
        Returns None if the module would be the identity."""
        ex = self.ex
        arms = sorted((cid, ps) for (st, g, cid), ps in ex.ptrans.items() if st == step and g == grp)
        if grp and all(len(ps) == 1 and ps[0].end == "ok" and not ps[0].writes and not ps[0].effects and not ps[0].gnext
                       and not ps[0].n_slices and self.guard(ps[0]) == "1'b1" for _c, ps in arms):
            return None
        roots = []
        for _c, ps in arms:
            for p in ps:
                gr = self.guard_roots(p)
                if gr is not None and p.end != "unmod":
                    roots += gr + self.path_body(p, None, "", roots_only=True)
        L = [f"module {name} (", f"  input  wire [{self.ns - 1}:0] si,"]
        ins = sorted(sym.variables(roots) & ex.inputs_names)
        L += [f"  input  wire [{ex.input_w[n] - 1}:0] in_{n[3:]}," for n in ins]
        L += [f"  output wire [{self.ns - 1}:0] so,", "  output reg busy", ");"]
        self.unpack(L)
        self.wires(roots, L)
        L.append(f"  wire early = 1'b{int(early)};")
        L.append("  always @* begin")
        L += [f"    n_{n} = c_{n};" for n in self.fields]
        L.append("    busy = 1'b0;")
        if grp is None:
            L.append("    if (!c_o_halt) begin")
            L += self.chain(arms[0][1], None, "      ")
            L.append("    end")
        else:
            L.append(f"    if (!c_o_halt) case (c_g{self.gix[grp]})")
            for cid, ps in arms:
                L.append(f"      {cid}: begin")
                L += self.chain(ps, grp, "        ")
                L.append("      end")
            L += ["      default: ;", "    endcase"]      # configuration 0 of a spawned group: absent
        L += ["  end", "endmodule"]
        self.mod_inputs[name] = [n[3:] for n in ins]
        return L

    def top2(self, mods):
        """The schedule of one clock cycle as a chain of module instances."""
        v, L, n, busy = self.v, [], [0], []

        def inst(name, cond=None, last=False):
            if name not in mods:
                return
            ins = "".join(f".in_{x}({x}), " for x in self.mod_inputs[name])
            n[0] += 1
            L.append(f"  wire [NS-1:0] w{n[0]}{'x' if cond else ''}; wire b{n[0]};")
            L.append(f"  {name} u{n[0]} (.si(w{n[0] - 1}), {ins}.so(w{n[0]}{'x' if cond else ''}), .busy(b{n[0]}));")
            if cond:
                L.append(f"  wire [NS-1:0] w{n[0]} = {cond.replace('@', f'w{n[0]}x')} : w{n[0] - 1};")
            if last:
                busy.append(f"b{n[0]}")

        def settle(ph):
            for k in range(SWEEPS[ph]):
                for g in self.ex.groups:
                    inst(f"pgq_{v}_{ph}_g{self.gix[g]}", last=(k == SWEEPS[ph] - 1))
        inst(f"pgq_{v}_A_env"); settle("A")
        inst(f"pgq_{v}_B_env"); settle("B")
        for k, a in enumerate(self.order):
            inst(f"pgq_{v}_c_{a}", cond=f"act[{k}] ? @")
        settle("C"); settle("D")
        inst(f"pgq_{v}_X", cond="eot ? (@ | ({{(NS-1){1'b0}}, 1'b1} << " + str(self.fields["o_ended"][0]) + "))")
        settle("E")
        inst(f"pgq_{v}_F_env"); settle("F")
        L.append(f"  wire busy_any = {' | '.join(busy) if busy else chr(49) + chr(39) + 'b0'};")
        f = self.fields
        init = 0
        for _n, (lsb, w, r) in f.items():
            init |= (r & ((1 << w) - 1)) << lsb
        subs = {"V": v, "NS": self.ns, "INIT": f"{self.ns}'h{init:x}", "NACT1": len(self.order) - 1, "LAST": f"w{n[0]}",
                "ORDER": " ".join(f"{k}:{a}" for k, a in enumerate(self.order)),
                "HALT": f["o_halt"][0], "ENDED": f["o_ended"][0], "OERR": f["o_err"][0], "OERRE": f["o_err_early"][0],
                "ONITEM": f["o_nitem"][0], "ONCMP": f["o_ncmp"][0], "ONDROP": f["o_ndrop"][0], "OCYC": f["o_cyc"][0],
                "OITEME": f["o_item_early"][0], "OILEN": f["o_ilen"][0], "OIBITS": f["o_ibits"][0], "LW": self.lw, "LW1": self.lw - 1,
                "BW": self.cap_bits, "BW1": self.cap_bits - 1, "FUNMOD": f["f_unmod"][0], "FOVF": f["f_ovf"][0],
                "FSCHED": f["f_sched"][0], "MAXLEN": self.ex.max_len, "MAXREPS": self.ex.max_reps}
        head, foot = HEAD2, FOOT2
        for k, val in subs.items():
            head, foot = head.replace(f"@{k}@", str(val)), foot.replace(f"@{k}@", str(val))
        self.instances = n[0]
        return head.strip("\n").split("\n") + L + foot.strip("\n").split("\n")


def write(ex):
    ex.inputs_names = {e.args[0] for e in ex.inputs.values()}
    ex.input_w = {e.args[0]: e.args[1] for e in ex.inputs.values()}
    em = PhaseEmitter(ex)
    em.order = [n[2:] for n in ex.env_steps if n.startswith("c_")]
    em.layout()
    em.mod_inputs = {}
    L = [f"// GENERATED by tools/extract/lower_phase.py from build/extract_ast/gen_{em.v}.py. Do not edit.", "`default_nettype none"]
    mods = set()
    for step in ex.env_steps:
        m = em.module(f"pgq_{em.v}_{step}", step, None, step in ("A_env", "B_env"))
        mods.add(f"pgq_{em.v}_{step}")
        L += m + [""]
    for ph in SETTLE:
        for g in ex.groups:
            name = f"pgq_{em.v}_{ph}_g{em.gix[g]}"
            m = em.module(name, ph, g, ph in ("A", "B"))
            if m is not None:
                mods.add(name)
                L += m + [""]
    cyc = em.module_cyc()
    cyc[0] = cyc[0].replace("pgd_", "pgq_")
    L += cyc + [""]
    n_gen = len(L)
    L += em.top2(mods) + ["`default_nettype wire"]
    out = ROOT / "build/extract_sv"
    (out / f"pg_phase_{em.v}.sv").write_text("\n".join(L) + "\n")
    stats = dict(version=ex.version, groups=[dict(index=em.gix[g], group=g, configurations=len(ex.gcfg[g])) for g in ex.groups],
                 phase_paths=sum(len(p) for p in ex.ptrans.values()), modules=len(mods), instances_per_cycle=em.instances,
                 state_bits=em.ns, live_variables=len(em.live), constant_variables=len(em.const), dead_variables=len(em.dead),
                 max_slices_of_a_group_per_phase=ex.max_slices, sweeps=SWEEPS, generated_lines=n_gen, sv_lines=len(L),
                 schedule_lines=SCHEDULE_LINES,
                 underived_paths=dict(collections.Counter(k.split(": ", 1)[1][:70] for k in ex.unmod_notes.elements())),
                 action_order=em.order, max_len=ex.max_len, max_reps=ex.max_reps)
    (ROOT / f"results/extraction/phase_{em.v}.json").write_text(json.dumps(stats, indent=1) + "\n")
    print(f"build/extract_sv/pg_phase_{em.v}.sv: {len(L)} lines; {len(ex.groups)} groups, {stats['phase_paths']} paths, {len(mods)} modules, "
          f"{em.instances} instances per cycle, {em.ns} state bits, {len(em.live)} live data variables")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("--max-len", type=int, default=3)
    ap.add_argument("--max-reps", type=int, default=3)
    a = ap.parse_args()
    ex = PhaseExplorer(a.version, a.max_len, a.max_reps)
    t0 = time.time()
    ex.run()                      # slice-level exploration: constants, range invariants, wake-up expressions
    print(f"slice-level exploration {time.time() - t0:.0f} s", flush=True)
    t0 = time.time()
    ex.explore_phases()
    print(f"phase-level exploration {time.time() - t0:.0f} s; underived paths {dict(ex.unmod_notes)}"[:900])
    write(ex)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Cycle-level Python port of the OpenTitan PWM UVM checker (monitor + scoreboard).

Two versions are modelled:
  * "master"  : artifacts/opentitan_pwm/master/{pwm_monitor,dv/env}        (OT d19cc6e4)
  * "eg"      : artifacts/opentitan_pwm/earlgrey_1.0.0/{pwm_monitor,dv/env} (OT 5f6c2406)

Scenarios: harness/INTERFACE.md v1 (all writes before the counter) and v2 (DUTY_CYCLE,
BLINK_PARAM, PWM_PARAM, INVERT before the counter; CFG(CNTR_EN=1); PWM_EN=1 at a free time).
The scoreboard's CFG and PWM_EN write handling is triggered by the rise of the TL-side inputs
`cntr_en_tl` / `en_tl`; the core-domain `en` is not read by the checker (FIDELITY.md section 3).

Stdlib only.  The behaviour (including apparent bugs) is reproduced, not fixed.  See FIDELITY.md
for the line-by-line mapping; comments here cite <version>:<file>:<line>.

Trace convention (INTERFACE.md "Sampling convention"): row k holds the values during core cycle
k after reset release; a clocking-block sample `cb.x` at the posedge ending cycle k is row k.
Items produced by row k are compared in zero time (same step).  TL write events of row k are
applied before the monitor sample of row k.

API:
    run(version, cfg, rows, active_from_reset=True, csr_update_skip=True)
    run(version, Trace_or_path)
        -> (rejected: bool, items: list[dict], log: list[str])
    rows: dicts or tuples (cntr_en, start_cntr, pwm[, en[, en_tl, cntr_en_tl]]).
      3 columns: v1 trace, TL columns derived by v1_tl_columns() (active_from_reset selects
                 the v1 tie-off); 4 columns: TL columns = core columns (skew 0); see
                 add_tl_columns() for skewed TL columns.
    cfg keys: clk_div, dc_resn, en, invert, phase_delay, blink_en, htbt_en, dc_a, dc_b,
              blink_x, blink_y  (cfg["en"] is only used by the v1 tie-off)
"""

M32 = 0xFFFFFFFF
M17 = 0x1FFFF
PHASE_UNKNOWN = M32  # pwm_item::PhaseUnknown = -1 as a 32-bit int


def s32(x):
    x &= M32
    return x - (1 << 32) if x & 0x80000000 else x


def sdiv32(a, b):
    """SV signed 32-bit '/' (truncate toward zero). Division by zero -> 0 (2-state int)."""
    a, b = s32(a), s32(b)
    if b == 0:
        return 0
    q = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        q = -q
    return q & M32


def sv_real_to_int(x):
    """SV real->int conversion: round to nearest, ties away from zero."""
    import math
    if x >= 0:
        return int(math.floor(x + 0.5))
    return -int(math.floor(-x + 0.5))


FIELDS = ("period", "duty_cycle", "active_cnt", "inactive_cnt", "phase", "invert", "monitor_id")


def uvm_compare(a, b):
    # `uvm_field_int(..., UVM_DEFAULT) on all 7 fields in both versions' pwm_item.sv:19-27/15-23
    return all(a[f] == b[f] for f in FIELDS)


# --------------------------------------------------------------------------------------------
# master
# --------------------------------------------------------------------------------------------
class MasterChecker:
    SETTLE = 4  # master pwm_scoreboard.sv:29

    def __init__(self, cfg, csr_update_skip=True):
        self.c = dict(cfg)
        c = self.c
        # ---- monitor state after reset (pwm_monitor.sv:122-131 + initial values :19-31,118-119)
        self.m_cd = 0x8000
        self.m_res = 7
        self.m_out_delay = 2
        self._phase_config_changed()
        self.m_mon = 0
        self.m_cnt = 0
        self.m_act = 0
        self.m_prev = 0
        self.mcfg_active = 0       # monitor cfg.active  (set by set_cfg_reg, base_vseq:88)
        self.mcfg_cd = 0           # monitor cfg.clk_div (base_vseq:85; pwm_monitor_cfg.sv:11)
        self.mcfg_res = 0          # monitor cfg.resolution (base_vseq:84; pwm_monitor_cfg.sv:10)
        self.en_tl_q = 0
        self.cntr_en_tl_q = 0
        # ---- scoreboard: DECLARATION values (pwm_scoreboard.sv:31-51).  The reset branch
        # (:410-431) never runs in a single-reset test (FIDELITY.md section 3.1, audit D1).
        self.channel_en = 0
        self.invert = 0
        self.sb_fa = 1
        self.sync = 0
        self.prev = None
        self.bst = 0  # CycleA
        self.bcnt = 0
        self.ign = self.SETTLE
        self.idc = 0
        self.dcA, self.dcB = 0, 0           # duty_cycle_t, no initialiser
        self.X, self.Y = 0, 0               # blink_param_t, no initialiser
        self.pd, self.blink_en, self.htbt_en = 0, 0, 0
        self.pc_cd, self.pc_res, self.pc_en = 0, 0, 0   # phase_cfg = '0
        # Static TL writes before the counter (both v1 and v2): duty_cycle, blink_param,
        # pwm_param (csr_update: skipped when equal to the RAL mirror, csr_utils_pkg.sv:137),
        # invert (csr_wr).
        def upd(cond):
            return (not csr_update_skip) or cond
        if upd((c["dc_a"], c["dc_b"]) != (0x7FFF, 0x7FFF)):          # duty_cycle  :223-228
            self.dcA, self.dcB = c["dc_a"], c["dc_b"]
        if upd((c["blink_x"], c["blink_y"]) != (0, 0)):              # blink_param :231-236
            self.X, self.Y = c["blink_x"], c["blink_y"]
        if upd((c["phase_delay"], c["blink_en"], c["htbt_en"]) != (0, 0, 0)):  # pwm_param :210-220
            self.pd, self.htbt_en, self.blink_en = c["phase_delay"], c["htbt_en"], c["blink_en"]
        self.invert = c["invert"]                                    # invert (csr_wr) :201-207
        self.n_compared = 0
        self.n_ignored = 0
        self.err = False

    def tl_write_cfg(self):
        """CFG write with CNTR_EN=1 (pwm_scoreboard.sv:177-199) plus the monitor cfg fields that
        set_cfg_reg assigns just before the csr_update (pwm_base_vseq.sv:83-89)."""
        c = self.c
        self.mcfg_res, self.mcfg_cd, self.mcfg_active = c["dc_resn"], c["clk_div"], 1
        if not self.pc_en:  # next_cfg.CntrEn & ~phase_cfg.CntrEn  :182
            self.pc_cd, self.pc_res = c["clk_div"], c["dc_resn"]
        self.pc_en = 1
        self.sb_fa = 1
        self.sync = 0
        self.prev = None

    def tl_write_pwm_en(self, en):  # pwm_scoreboard.sv:158-175 (csr_wr, never skipped)
        prev_en = self.channel_en
        self.channel_en = en
        if self.channel_en and not prev_en:
            self.bcnt = self.X
            self.bst = 0
            self.idc = self.dcA
        self.ign = self.SETTLE

    def _tl_step(self, s):
        # cfg before pwm_en if both rise together (they touch disjoint state; order irrelevant)
        if s["cntr_en_tl"] and not self.cntr_en_tl_q:
            self.tl_write_cfg()
        if s["en_tl"] and not self.en_tl_q:
            self.tl_write_pwm_en(1)
        self.cntr_en_tl_q |= s["cntr_en_tl"]
        self.en_tl_q |= s["en_tl"]

    # pwm_monitor.sv:69-84
    def _phase_config_changed(self):
        self.m_ce = 0
        self.m_fa = 1
        self.m_pcc = ((1 + self.m_cd) * (2 ** (self.m_res + 1))) & M32
        self.m_pcs = self.m_out_delay

    # pwm_monitor.sv:87-114
    def _send_item(self, inactive, active):
        it = {"invert": self.c["invert"], "monitor_id": 0}
        it["active_cnt"] = active & M32
        it["inactive_cnt"] = inactive & M32
        it["period"] = (inactive + active) & M32
        it["duty_cycle"] = sdiv32((it["active_cnt"] << 16) & M32, it["period"])  # pwm_item.sv:48
        if self.m_fa and active == 0:
            it["phase"] = PHASE_UNKNOWN
        else:
            x = (self.m_ce - self.m_out_delay) & M32
            pdl = ((x // (1 + self.m_cd)) * (2 ** (15 - self.m_res))) & M32
            it["phase"] = pdl & 0xFFFF
        return it

    def _mon_step(self, s, p):
        c = self.c
        active = self.mcfg_active
        item = None
        if active and s["start_cntr"]:                            # :137-143
            self.m_cd, self.m_res = self.mcfg_cd, self.mcfg_res
            self._phase_config_changed()
            self.m_mon = 1
        else:
            self.m_ce = (self.m_ce + 1) & M32                        # :148
        if self.m_mon:
            self.m_cnt = (self.m_cnt + 1) & M32                      # :152
            if p != self.m_prev:                                     # :154
                self.m_prev = p
                if p == c["invert"]:
                    self.m_act = self.m_cnt                          # :162
                else:
                    if self.m_fa:
                        self.m_fa = 0                                # :168
                    else:
                        item = self._send_item(self.m_cnt, self.m_act)  # :171
                    self.m_pcs = self.m_ce                           # :176
                self.m_cnt = 0
            elif self.m_ce >= ((self.m_pcs + self.m_pcc) & M32):    # :179
                item = self._send_item((self.m_pcc - self.m_act) & M32, self.m_act)  # :192
                self.m_pcs = self.m_ce
                self.m_act = 0
                self.m_cnt = 0
        else:
            self.m_cnt = 0                                           # :198-203
            self.m_act = 0
            self.m_prev = p
            self.m_fa = 1
        if not active:
            self.m_mon = 0                                           # :209-211
        return item

    # ---- scoreboard -------------------------------------------------------------------------
    def _advance(self):  # pwm_scoreboard.sv:437-499
        if self.htbt_en:
            large_a = self.dcA > self.dcB
            if self.bst == 0:
                self.idc = ((self.idc - (self.Y + 1)) if large_a else (self.idc + (self.Y + 1))) & M17
                if large_a:
                    if (self.idc >> 16) or self.idc <= self.dcB:
                        self.bst = 1
                else:
                    if (self.idc >> 16) or self.idc >= self.dcB:
                        self.bst = 1
            else:
                self.idc = ((self.idc - (self.Y + 1)) if not large_a else (self.idc + (self.Y + 1))) & M17
                if not large_a:
                    if (self.idc >> 16) or self.idc <= self.dcA:
                        self.bst = 0
                else:
                    if (self.idc >> 16) or self.idc >= self.dcA:
                        self.bst = 0
            self.bcnt = self.X
        else:
            if self.bst == 1:
                self.bst, self.bcnt = 0, self.X
            else:
                self.bst, self.bcnt = 1, self.Y

    def _gen_exp(self):  # pwm_scoreboard.sv:501-610
        pd = self.pd
        dc = 0
        if not self.channel_en:
            pd = 0
        elif self.blink_en:
            if not self.htbt_en:
                dc = self.dcA if self.bst == 0 else self.dcB
            else:
                large_b = not (self.dcA > self.dcB)
                dc = self.idc
                if dc >> 16:
                    dc = 0xFFFF if large_b else 0
            if self.bcnt == 0:
                self._advance()
                self.ign = self.SETTLE
            else:
                self.bcnt -= 1
        else:
            dc = self.dcA
        r, cd = self.pc_res, self.pc_cd
        period = ((2 ** (r + 1)) * (cd + 1)) & M32
        act = (((dc & 0xFFFF) >> (16 - (r + 1))) * (cd + 1)) & M32
        inact = (period - act) & M32
        e = {"monitor_id": 0, "invert": self.invert, "period": period, "active_cnt": act,
             "inactive_cnt": inact}
        e["duty_cycle"] = sdiv32((act << 16) & M32, period)
        if self.sb_fa and act == 0:
            e["phase"] = PHASE_UNKNOWN
        else:
            self.sb_fa = 0
            mask = (~(((1 << (15 - r)) & M32) - 1)) & M32
            e["phase"] = pd & mask
        return e

    def _sb_item(self, it):  # compare_trans pwm_scoreboard.sv:340-409
        untrusted = (not self.sync) and (self.bcnt < self.SETTLE or self.ign > 0)
        synced_now = False
        if untrusted and self.prev is not None and not uvm_compare(it, self.prev):
            # synchronize_blink_state :307-330
            if self.ign > 0:
                if self.htbt_en:
                    self.bcnt = self.X
                else:
                    self.bcnt = self.Y if self.bst == 1 else self.X
            else:
                self._advance()
            self.sync = 1
            self.ign = 0
            synced_now = True
        e = self._gen_exp()
        matched = uvm_compare(it, e)
        if self.sync or self.ign <= 0:
            action = "compared"
            self.n_compared += 1
            if not matched:
                action = "FATAL"
                self.err = True
            if self.channel_en and self.blink_en:
                self.prev = dict(it)
            else:
                self.sync = 1
        else:
            action = "ignored"
            self.ign -= 1
            self.n_ignored += 1
        return e, action, synced_now

    def step(self, s):
        self._tl_step(s)
        it = self._mon_step(s, s["pwm"])
        if it is None:
            return None
        e, action, synced = self._sb_item(it)
        return {"item": it, "exp": e, "action": action, "synced": synced}


# --------------------------------------------------------------------------------------------
# earlgrey_1.0.0
# --------------------------------------------------------------------------------------------
class EarlgreyChecker:
    SETTLE = 2  # eg pwm_scoreboard.sv:24

    def __init__(self, cfg, csr_update_skip=True):
        self.c = dict(cfg)
        c = self.c
        # monitor (eg pwm_monitor.sv:27-36)
        self.m_cnt = 0
        self.m_act = 0
        self.m_prev = 0
        self.mcfg_active = 0   # <- PWM_EN bit, after csr_wr returns (eg base_vseq:51-56)
        self.mcfg_res = 0      # <- DcResn, after csr_update returns (eg base_vseq:27-35)
        self.en_tl_q = 0
        self.cntr_en_tl_q = 0
        # scoreboard initial values (eg pwm_scoreboard.sv:28-43): no reset() of these
        self.channel_en = 0
        self.invert = 0
        self.bst = 0
        self.bcnt = 0
        self.isp = 2
        self.isc = 0
        self.sub = 1
        self.init_dc = 0
        self.idc = 0
        self.pd = self.htbt_en = self.blink_en = 0
        self.dcA = self.dcB = 0
        self.X = self.Y = 0
        self.cd = self.res = 0
        def upd(cond):
            return (not csr_update_skip) or cond
        # duty_cycle (csr_update; RAL reset 0x7fff/0x7fff -> write skipped if equal!)  :160-171
        if upd((c["dc_a"], c["dc_b"]) != (0x7FFF, 0x7FFF)):
            self.dcA, self.dcB = c["dc_a"], c["dc_b"]
        # blink_param (csr_update; reset 0)  :173-185
        if upd((c["blink_x"], c["blink_y"]) != (0, 0)):
            self.X, self.Y = c["blink_x"], c["blink_y"]
            self.bcnt = self.X
        # pwm_param (csr_update; reset 0)  :142-158
        if upd((c["phase_delay"], c["blink_en"], c["htbt_en"]) != (0, 0, 0)):
            self.pd, self.htbt_en, self.blink_en = c["phase_delay"], c["htbt_en"], c["blink_en"]
        self.invert = c["invert"]                                    # :134-140
        self.n_compared = 0
        self.n_ignored = 0
        self.err = False

    def tl_write_cfg(self):  # eg pwm_scoreboard.sv:125-132 (+ monitor resolution, eV:32-34)
        self.cd, self.res = self.c["clk_div"], self.c["dc_resn"]
        self.mcfg_res = self.c["dc_resn"]

    def tl_write_pwm_en(self, en):  # eg pwm_scoreboard.sv:106-123; channel_en otherwise unused
        self.channel_en = en
        if en:
            self.bst = 0
        self.mcfg_active = en          # eg base_vseq:54 (monitor cfg.active)

    def _tl_step(self, s):
        if s["cntr_en_tl"] and not self.cntr_en_tl_q:
            self.tl_write_cfg()
        if s["en_tl"] and not self.en_tl_q:
            self.tl_write_pwm_en(1)
        self.cntr_en_tl_q |= s["cntr_en_tl"]
        self.en_tl_q |= s["en_tl"]

    def _mon_step(self, s, p):  # eg pwm_monitor.sv:26-67
        c = self.c
        active = self.mcfg_active  # monitor cfg.active <- set_ch_enables (eg base_vseq:51-56)
        if not active:
            self.m_cnt = 0
            self.m_act = 0
            return None
        item = None
        self.m_cnt = (self.m_cnt + 1) & M32
        if p != self.m_prev:
            self.m_prev = p
            if p == c["invert"]:
                self.m_act = self.m_cnt
            else:
                it = {"invert": c["invert"], "monitor_id": 0}
                it["active_cnt"] = self.m_act
                it["inactive_cnt"] = self.m_cnt
                it["period"] = (self.m_cnt + self.m_act) & M32
                it["duty_cycle"] = self._dc(it)
                r = self.mcfg_res  # monitor cfg.resolution (set_cfg_reg :32-34)
                per = s32(it["period"])
                q = per // (2 ** (r + 1)) if per >= 0 else -((-per) // (2 ** (r + 1)))
                pc = (q * (2 ** (16 - (r - 1)))) & M32
                it["phase"] = pc % 65536
                item = it
            self.m_cnt = 0
        return item

    @staticmethod
    def _dc(it):  # eg pwm_item.sv:40-45 (real arithmetic, then real->int)
        per = s32(it["period"])
        if per == 0:
            return 0
        num = s32(it["inactive_cnt"]) if it["invert"] else s32(it["active_cnt"])
        dc = float(num) / float(per) * 100
        return sv_real_to_int(dc) & M32

    def _gen_exp(self):  # eg pwm_scoreboard.sv:271-446
        A, B, X, Y = self.dcA, self.dcB, self.X, self.Y
        large_a = A > B  # dc_mod == LargeA (0)
        if self.blink_en:
            if not self.htbt_en:
                if self.bcnt == 0:
                    if self.bst == 1:
                        self.bst, self.bcnt, self.idc = 0, X, A
                    else:
                        self.bst, self.bcnt, self.idc = 1, Y, B
                    self.isc = self.SETTLE
                else:
                    self.idc = A if self.bst == 0 else B
                    self.bcnt -= 1
            else:
                if self.bst == 0:
                    self.idc = self.idc if self.init_dc else A
                    if self.sub == X + 1:
                        self.idc = ((self.idc - (Y + 1)) if large_a else (self.idc + (Y + 1))) & M17
                        self.sub = 1
                        self.isc = self.SETTLE
                        self.init_dc += 1
                    else:
                        self.sub += 1
                        self.init_dc += 1
                    if large_a:
                        if self.idc <= B:
                            self.bst, self.sub, self.isc, self.init_dc = 1, 1, self.SETTLE, 0
                    else:
                        if self.idc >= B:
                            self.bst, self.isc, self.sub, self.init_dc = 1, self.SETTLE, 1, 0
                else:
                    if self.sub == X + 1:
                        self.idc = ((self.idc - (Y + 1)) if not large_a else (self.idc + (Y + 1))) & M17
                        self.sub = 1
                        self.isc = self.SETTLE
                        self.init_dc += 1
                    else:
                        self.sub += 1
                        self.init_dc += 1
                    if not large_a:
                        if self.idc <= A:
                            self.bst, self.isc, self.sub, self.init_dc = 0, self.SETTLE, 1, 0
                    else:
                        if self.idc >= A:
                            self.bst, self.isc, self.sub, self.init_dc = 0, self.SETTLE, 1, 0
        else:
            self.idc = A
        if self.sub == X + 1:                                        # :397-399
            self.isc = self.SETTLE
        if (self.idc >> 16) and B > A:                               # :402-417
            self.idc = (self.idc & 0x10000) | 0xFFFF
            self.init_dc = 1
            if self.sub == X + 1:
                v = (A + 1 + ((0xFFFF - A) // (Y + 1)) * Y) & 0xFFFF
                self.idc = v
                self.sub = 1
            self.bst = 0
        if (self.idc >> 16) and B < A:                               # :419-427
            self.idc = (self.idc + Y + 1) & M17
            self.idc &= 0xFFFF
            self.sub = 1
            self.bst = 1
        r, cd = self.res, self.cd
        period = ((2 ** (r + 1)) * (cd + 1)) & M32
        high = (((self.idc & 0xFFFF) >> (16 - (r + 1))) * (cd + 1)) & M32
        low = (period - high) & M32
        pc = ((period // (2 ** (r + 1))) * ((2 ** ((16 - ((r - 1) & M32)) & M32)) & M32)) & M32
        e = {"monitor_id": 0, "invert": self.invert, "period": period, "active_cnt": high,
             "inactive_cnt": low}
        e["duty_cycle"] = self._dc(e)
        e["phase"] = pc % 65536
        return e

    def _sb_item(self, it):  # eg compare_trans :222-269
        if self.isp in (1, 2):
            e = self._gen_exp()
            action = "ignored(start)"
            self.n_ignored += 1
        else:
            e = self._gen_exp()
            if self.isc not in (1, 2):
                if e["active_cnt"] != 0 and e["inactive_cnt"] != 0 and it["period"] == e["period"]:
                    self.n_compared += 1
                    if not uvm_compare(it, e):
                        action = "ERROR"
                        self.err = True
                    else:
                        action = "compared"
                else:
                    action = "ignored(filter)"
                    self.n_ignored += 1
            else:
                action = "ignored(state_change)"
                self.n_ignored += 1
            self.isc -= 1
        self.isp -= 1
        return e, action

    def step(self, s):
        self._tl_step(s)
        it = self._mon_step(s, s["pwm"])
        if it is None:
            return None
        e, action = self._sb_item(it)
        return {"item": it, "exp": e, "action": action}


def v1_tl_columns(cfg, cyc, version, active_from_reset=True):
    """Map a v1 trace (3 columns) to the v2 inputs so that the v2 ports reproduce the v1 ports:
       master AFR=1: en_tl = en (cfg) from cycle 0,          cntr_en_tl = 1 from cycle 0
       master AFR=0: en_tl = en (cfg) from cycle 0,          cntr_en_tl = cntr_en
       eg     AFR=1: en_tl = en (cfg) from cycle 0,          cntr_en_tl = 1 from cycle 0
       eg     AFR=0: en_tl = en (cfg) & cntr_en seen so far, cntr_en_tl = 1 from cycle 0"""
    out, seen = [], 0
    for x in cyc:
        ce, st, p = x[0], x[1], x[2]
        seen |= ce
        en = cfg["en"]
        if active_from_reset:
            entl, cetl = en, 1
        elif version == "master":
            entl, cetl = en, ce
        else:
            entl, cetl = en & seen, 1
        out.append((ce, st, p, en, entl, cetl))
    return out


def add_tl_columns(cyc, en_skew=0, cntr_skew=0):
    """4-column v2 trace (cntr_en, start_cntr, pwm, en) -> 6 columns: the TL-side signals rise
    `skew` cycles before the core-domain ones (clamped at cycle 0)."""
    n = len(cyc)
    ce = [x[0] for x in cyc]
    en = [x[3] for x in cyc]
    def early(v, k):
        r = list(v)
        first = next((i for i, b in enumerate(v) if b), None)
        if first is not None:
            for i in range(max(0, first - k), n):
                r[i] = 1
        return r
    entl, cetl = early(en, en_skew), early(ce, cntr_skew)
    return [(x[0], x[1], x[2], en[i], entl[i], cetl[i]) for i, x in enumerate(cyc)]


def _normalise(cfg, trace, version, active_from_reset):
    """Accept (cfg dict, list) or a tools/trace.py Trace / trace-file path.  Rows may be dicts
    or tuples of 3 (v1), 4 (v2 without TL columns: skew 0) or 6 columns."""
    if trace is None:
        tr = cfg
        if isinstance(tr, (str, bytes)) or hasattr(tr, "__fspath__"):
            import pathlib
            import sys as _sys
            _sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
            import trace as _T
            tr = _T.read(tr)
        cfg, trace = tr.cfg, tr.cycles
    rows = [tuple(s[k] for k in ("cntr_en", "start_cntr", "pwm", "en", "en_tl", "cntr_en_tl")
                  if k in s) if isinstance(s, dict) else tuple(s) for s in trace]
    if rows and len(rows[0]) == 3:
        rows = v1_tl_columns(cfg, rows, version, active_from_reset)
    elif rows and len(rows[0]) == 4:
        rows = add_tl_columns(rows)
    out = [dict(zip(("cntr_en", "start_cntr", "pwm", "en", "en_tl", "cntr_en_tl"), r)) for r in rows]
    return cfg, out


def run(version, cfg, trace=None, active_from_reset=True, csr_update_skip=True):
    """run(version, cfg_dict, rows) or run(version, Trace_or_path).  `active_from_reset` only
    selects the v1 tie-off when 3-column rows are given."""
    cfg, trace = _normalise(cfg, trace, version, active_from_reset)
    cls = MasterChecker if version == "master" else EarlgreyChecker
    ck = cls(cfg, csr_update_skip=csr_update_skip)
    items, log = [], []
    for k, s in enumerate(trace):
        r = ck.step(s)
        if r is not None:
            rec = dict(r["item"])
            rec["cycle"] = k
            rec["action"] = r["action"]
            rec["exp"] = r["exp"]
            items.append(rec)
            log.append("cyc %d item per=%d act=%d inact=%d ph=%#x -> %s (exp per=%d act=%d ph=%#x)" % (
                k, rec["period"], rec["active_cnt"], rec["inactive_cnt"], rec["phase"],
                r["action"], r["exp"]["period"], r["exp"]["active_cnt"], r["exp"]["phase"]))
    return ck.err, items, log


if __name__ == "__main__":
    import sys
    # usage: pwm_checker_model.py master|eg <trace file in tools/trace.py format>
    rej, items, log = run(sys.argv[1], sys.argv[2])
    print("\n".join(log))
    print("REJECTED" if rej else "ACCEPTED")

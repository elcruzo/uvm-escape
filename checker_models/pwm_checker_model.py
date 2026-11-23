#!/usr/bin/env python3
"""Cycle-level Python port of the OpenTitan PWM UVM checker (monitor + scoreboard).

Two versions are modelled:
  * "master"  : artifacts/opentitan_pwm/master/{pwm_monitor,dv/env}        (OT d19cc6e4)
  * "eg"      : artifacts/opentitan_pwm/earlgrey_1.0.0/{pwm_monitor,dv/env} (OT 5f6c2406)

Scenario (harness/INTERFACE.md v1): single channel 0, static config, TL writes in the order
duty_cycle, blink_param, pwm_param, invert, pwm_en, cfg(CNTR_EN=1), all before cntr_en rises.

Stdlib only.  The behaviour (including apparent bugs) is reproduced, not fixed.  See FIDELITY.md
for the line-by-line mapping; comments here cite <version>:<file>:<line>.

Trace convention: trace[k] is the dict {cntr_en, start_cntr, pwm} presented during the k-th clock
cycle after reset release.  The value a UVM clocking block `cb.x` returns after the k-th
`@(cb)` is the pre-edge (#1step) value, i.e. exactly trace[k][x].  The checker processes sample k
"at" that posedge; an item produced by sample k is compared in zero time (same step).

API:
    run(version, cfg, trace, **params) -> (rejected: bool, items: list[dict], log: list[str])
    cfg keys: clk_div, dc_resn, en, invert, phase_delay, blink_en, htbt_en, dc_a, dc_b,
              blink_x, blink_y
    params:   active_from_reset (default True), csr_update_skip (default True)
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

    def __init__(self, cfg, active_from_reset=True, csr_update_skip=True):
        self.c = dict(cfg)
        self.afr = active_from_reset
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
        self.cntr_en_seen = 0
        # ---- scoreboard state after reset branch (pwm_scoreboard.sv:410-431) and the TL writes
        self.channel_en = 0
        self.invert = 0
        self.sb_fa = 1
        self.sync = 0
        self.prev = None
        self.bst = 0  # CycleA
        self.bcnt = 0
        self.ign = self.SETTLE
        self.idc = 0x7FFF
        self.dcA, self.dcB = 0x7FFF, 0x7FFF
        self.X, self.Y = 0, 0
        self.pd, self.blink_en, self.htbt_en = 0, 0, 0
        self.pc_cd, self.pc_res, self.pc_en = 0x8000, 7, 0
        # TL writes in INTERFACE.md order. csr_update() skips writes equal to the mirror
        # (csr_utils_pkg.sv:137); for master the skipped values equal the scoreboard reset
        # values, so skipping is observationally irrelevant -- modelled anyway.
        def upd(cond):
            return (not csr_update_skip) or cond
        if upd((c["dc_a"], c["dc_b"]) != (0x7FFF, 0x7FFF)):          # duty_cycle  :223-228
            self.dcA, self.dcB = c["dc_a"], c["dc_b"]
        if upd((c["blink_x"], c["blink_y"]) != (0, 0)):              # blink_param :231-236
            self.X, self.Y = c["blink_x"], c["blink_y"]
        if upd((c["phase_delay"], c["blink_en"], c["htbt_en"]) != (0, 0, 0)):  # pwm_param :210-220
            self.pd, self.htbt_en, self.blink_en = c["phase_delay"], c["htbt_en"], c["blink_en"]
        self.invert = c["invert"]                                    # invert (csr_wr) :201-207
        # cfg (csr_update, never skipped since CntrEn 0->1)  :177-199
        if not self.pc_en:  # next_cfg.CntrEn & ~phase_cfg.CntrEn
            self.pc_cd, self.pc_res = c["clk_div"], c["dc_resn"]
        self.pc_en = 1
        self.sb_fa = 1
        self.sync = 0
        self.prev = None
        self.n_compared = 0
        self.n_ignored = 0
        self.err = False
        # PWM_EN write: separable step (v2 will move it). It touches only channel_en, blink_cnt,
        # blink_state, int_dc, ignore_state_change -- disjoint from the cfg write -- so applying
        # it after the cfg write is equivalent to the v1 order pwm_en -> cfg.
        self.tl_write_pwm_en(c["en"])

    def tl_write_pwm_en(self, en):  # pwm_scoreboard.sv:158-175 (csr_wr, never skipped)
        prev_en = self.channel_en
        self.channel_en = en
        if self.channel_en and not prev_en:
            self.bcnt = self.X
            self.bst = 0
            self.idc = self.dcA
        self.ign = self.SETTLE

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
        active = 1 if (self.afr or s.get("cntr_en", 0) or self.cntr_en_seen) else 0
        if s.get("cntr_en", 0):
            self.cntr_en_seen = 1
        item = None
        if active and s["start_cntr"]:                            # :137-143
            self.m_cd, self.m_res = c["clk_div"], c["dc_resn"]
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

    def __init__(self, cfg, active_from_reset=True, csr_update_skip=True):
        self.c = dict(cfg)
        c = self.c
        self.afr = active_from_reset
        # monitor (eg pwm_monitor.sv:27-36)
        self.m_cnt = 0
        self.m_act = 0
        self.m_prev = 0
        self.cntr_en_seen = 0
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
        self.cd, self.res = c["clk_div"], c["dc_resn"]               # cfg :125-132
        self.n_compared = 0
        self.n_ignored = 0
        self.err = False
        self.tl_write_pwm_en(c["en"])  # separable step (order vs cfg irrelevant: disjoint state)

    def tl_write_pwm_en(self, en):  # eg pwm_scoreboard.sv:106-123
        self.channel_en = en
        if en:
            self.bst = 0

    def _mon_step(self, s, p):  # eg pwm_monitor.sv:26-67
        c = self.c
        gate = 1 if (self.afr or s.get("cntr_en", 0) or self.cntr_en_seen) else 0
        if s.get("cntr_en", 0):
            self.cntr_en_seen = 1
        active = c["en"] and gate  # monitor cfg.active <- set_ch_enables (eg base_vseq:51-56)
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
                r = c["dc_resn"]  # monitor cfg.resolution (set_cfg_reg :32-34)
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
        it = self._mon_step(s, s["pwm"])
        if it is None:
            return None
        e, action = self._sb_item(it)
        return {"item": it, "exp": e, "action": action}


def _normalise(cfg, trace):
    """Accept (cfg dict, list of dicts) or a tools/trace.py Trace / trace-file path."""
    if trace is None:
        tr = cfg
        if isinstance(tr, (str, bytes)) or hasattr(tr, "__fspath__"):
            import pathlib
            import sys as _sys
            _sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
            import trace as _T
            tr = _T.read(tr)
        cfg, trace = tr.cfg, tr.cycles
    out = []
    for s in trace:
        if isinstance(s, dict):
            out.append(s)
        else:
            out.append({"cntr_en": s[0], "start_cntr": s[1], "pwm": s[2]})
    return cfg, out


def run(version, cfg, trace=None, active_from_reset=True, csr_update_skip=True):
    """run(version, cfg_dict, list_of_dicts) or run(version, Trace_or_path)."""
    cfg, trace = _normalise(cfg, trace)
    cls = MasterChecker if version == "master" else EarlgreyChecker
    ck = cls(cfg, active_from_reset=active_from_reset, csr_update_skip=csr_update_skip)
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

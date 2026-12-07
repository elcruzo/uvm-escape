"""The fields (written by the fifth auditor for bench/AUDIT_05c.md): an agent sees in an F5 item without reading the pin columns, computed exactly as the bundler renders
them (bench/runner/bundle.py _f5_items): the trace header, the trace length, the stimulus columns (PATTGEN enable; PWM cntr_en,
start_cntr, en), the replay setup, the stored checker verdict and the item position. Pin columns (PATTGEN pcl, pda and the
intr_done output; PWM pwm) are excluded from the setup-only feature set; intr_done is reported separately as 'outputs'."""
import os, pathlib, sys
BENCH = pathlib.Path(os.environ.get("SB_REPO", pathlib.Path(__file__).resolve().parents[3])) / "bench"
sys.path[:0] = [str(BENCH / "graders"), str(BENCH / "gen"), str(BENCH / "runner")]
import ip_pattgen as PG, ip_pwm as PW  # noqa: E402


def _edges(col):
    rise = col.index(1) if 1 in col else -1
    fall = col.index(0, rise) if rise >= 0 and 0 in col[rise:] else -1
    return rise, fall


def pattgen(rc, verdict, pos):
    tr = PG.rtl(rc["cfg"], rc["sched"], rc["variant"], n=rc["n"])
    cfg = dict(tr.cfg)
    en = [c[0] for c in tr.cycles]
    done = [c[1] for c in tr.cycles]
    rise, fall = _edges(en)
    n = len(en)
    dur = PG.duration(cfg)
    f = dict(verdict=verdict, pos=pos, n=n, en_at=rise, en_fall=fall, disable=fall >= 0, tail=(n - fall) if fall >= 0 else -1,
             slack=n - rise - dur, dur=dur, lag=rc.get("agent_cfg_lag", 0), **{f"h_{k}": (v if k != "data" else v & 0xFFFF) for k, v in cfg.items()})
    f["h_data_full"] = cfg["data"]
    d_rise, d_fall = _edges(done)
    out = dict(done_at=d_rise, done_rel=(d_rise - rise) if d_rise >= 0 else -1, done_minus_dur=(d_rise - rise - dur) if d_rise >= 0 else -999,
               done_fall=d_fall)
    return f, out


def pwm(rc, verdict, pos):
    tr = PW.rtl(rc["cfg"], rc["n"], rc["cntr_en_at"], rc["en_wr_at"], rc["variant"])
    cfg = dict(tr.cfg)
    cyc = tr.cycles
    k = [c[0] for c in cyc].index(1)
    e = [c[3] for c in cyc].index(1)
    ca = rc["cntr_en_at"] - rc["lead_cfg"]
    pe = max(rc["en_wr_at"] - rc["lead_en"], ca + 1)
    per = PW.period(cfg)
    f = dict(verdict=verdict, pos=pos, n=len(cyc), cntr_en_at=k, en_wr_at=e, gap=e - k, gap_per=(e - k) / per, period=per,
             cfg_at=ca, pwm_en_at=pe, sb_gap=pe - ca, lead_cfg_vis=k - ca, lead_en_vis=e - pe, tail=len(cyc) - e,
             **{f"h_{k2}": v for k2, v in cfg.items()})
    return f, {}


def features(ip, rc, verdict, pos):
    return pattgen(rc, verdict, pos) if ip == "pattgen" else pwm(rc, verdict, pos)


def kind_of(rc, truth):
    return f"{rc['variant']}|{truth['design']}"

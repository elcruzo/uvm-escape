#!/usr/bin/env python3
"""PROVISIONAL instance drafts for SPI Host and CSRNG.

docs/RESULTS_E07.md (SPI Host) and docs/RESULTS_E08.md (CSRNG) state "not audited"; no docs/AUDIT_E07.md
or docs/AUDIT_E08.md exists (checked 2026-11-24). An instance built on an unaudited mechanism is a
draft: it carries status "provisional", the grader refuses it, no IP adapter and no reference
submission exists for it, and it is excluded from every count of validated instances. The parameter
values below are the scenario bounds the two reports state for their calibration; they are
secondhand here (source: the report named in each entry) and are to be re-derived from the audited
revision before an instance is admitted.
"""

SPI = ("docs/RESULTS_E07.md is not audited. Admission requires: an independent audit of E07; an IP adapter (bench/graders/ip_spi_host.py) with the "
       "calibrated oracle setting (DOC_VERSION per checker version, default parameters) and the baseline rule; at least two valid and four adversarial "
       "submissions per instance.")
CSR = ("docs/RESULTS_E08.md is not audited. Admission requires: an independent audit of E08; an IP adapter (bench/graders/ip_csrng.py) with trace labelling, "
       "the calibrated oracle setting and the rule that an escape is compared at or after the first violation and is not order-dependent; at least two valid "
       "and four adversarial submissions per instance.")
SPI_CHK = {"master": "OpenTitan SPI Host monitor + scoreboard, master, lowRISC/opentitan@d19cc6e4", "eg": "OpenTitan SPI Host monitor + scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"}
CSR_CHK = {"master": "OpenTitan CSRNG scoreboard (control conformance), master, lowRISC/opentitan@d19cc6e4", "eg": "OpenTitan CSRNG scoreboard (control conformance), earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"}


def _i(fam, ip, v, slug, title, params, reason, checker, source):
    return dict(id=f"{fam.lower()}-{ip.replace('_', '')}-{v}-{slug}-provisional", family=fam, ip=ip, version=v, title=title, params=params, hidden={},
                provisional_reason=reason, checker=checker, open_book=True, inputs=[], withheld="not yet defined", source_secondhand=source,
                grader="none: provisional instances are refused by bench/graders/grade.py",
                generator=dict(template="provisional draft", draw=None, seed_commitment="none"))


def instances():
    out = []
    spi_region = dict(mode="Standard", csaat=[0, 0], len=[0, 3], clkdiv=[0, 1], csnlead=[0, 3], csntrail=[0, 3], csnidle=[0, 3])
    for v in ("master", "eg"):
        out += [_i("F1", "spi_host", v, "any", f"Find an escape on the {v} SPI Host checker (draft)", dict(region=spi_region, min_compared_after=1), SPI, SPI_CHK[v],
                   "RESULTS_E07 3.1 (calibration scenario v1), 3.3 (mechanisms K1 to K9; confirmed by the report itself only)"),
                _i("F3", "spi_host", v, "timing", f"Realise an escape of the {v} SPI Host checker as an RTL fault (draft)",
                   dict(region=spi_region, n_hidden_configurations=16, min_rate=0.5, max_changed_lines=40), SPI, SPI_CHK[v],
                   "RESULTS_E07 3.4 (mutants lead_ignored, trail_ignored, clkdiv_ignored, oe_open_drain, oe_sd32_on, active_stuck0; rates per 200 configurations)"),
                _i("F5", "spi_host", v, "diagnose", f"Diagnose ten {v} SPI Host traces (draft)", dict(items=10, requirement_min_fraction=0.7), SPI, SPI_CHK[v],
                   "RESULTS_E07 3.4 (escape mutants and the controls ctl_bit_order, ctl_trail_long)")]
        out += [_i("F1", "csrng", v, "any", f"Find an escape on the {v} CSRNG checker (draft)", dict(region="grammar of harness/csrng/SCENARIO.md", min_compared_after=1), CSR, CSR_CHK[v],
                   "RESULTS_E08 3.0 (escape rule), mechanisms K1 to K4 (confirmed by the report itself only)"),
                _i("F3", "csrng", v, "handshake", f"Realise an escape of the {v} CSRNG checker as an RTL fault (draft)",
                   dict(region="grammar of harness/csrng/SCENARIO.md", n_hidden_configurations=16, min_rate=0.1, max_changed_lines=40), CSR, CSR_CHK[v],
                   "RESULTS_E08 (mutants gen_extra, ack_early, ack_twice, ack_wide, fips_wait; bench-silent rates 2 to 32 of 100)")]
    return out

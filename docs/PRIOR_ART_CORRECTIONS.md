# Corrections required by the verified prior-art record

Source: `docs/PRIOR_ART_VERIFIED.md` (paper text read 2026-11-23). Row numbers C1–C29 refer to
its Section 2. None of the edits below has been applied.

## 1. `docs/RESEARCH_PLAN.md`

**1.1 Lines 12–18 ("Positioning vs. prior art").** Removes the secondhand label, the unfound
quotation (C20) and the statement that the prior art is confined to regression traces (C25).

Current text:

> *Verify the Verifier* (arXiv:2611.26588, Nov 2026) uses an LLM to cross-check **existing passing
> regression traces** of 4 OpenTitan IPs (figures below are secondhand, from an automated summary
> of the paper, not yet checked against the PDF: PWM 15/24, PATTGEN 8/16, SPI Host 14/16, CSRNG 4/12 confirmed
> escapes), using JasperGold to confirm LLM-generated assertions. Its own stated limitation: "the framework
> cannot activate new behavior". Our contribution is the complement: the checker itself is the artifact
> under verification, the stimulus space is searched exhaustively within a bound, and the search is not
> restricted to mutants or to regression traces.

Corrected text:

> *Verify the Verifier* (arXiv:2611.26588v1, 19 Nov 2026) uses an LLM to cross-check **existing passing
> regression traces** of 4 OpenTitan IPs against the documentation, turns each anomaly into
> assertions, and uses JasperGold to qualify them (counterexample on the mutant, non-vacuous proof
> on the reference RTL). Each counterexample is replayed as a directed UVM test. On a benchmark of
> 68 candidate escapes built from BugGen mutants it confirms 41 (PWM 15/24, PATTGEN 8/16,
> SPI Host 14/16, CSRNG 4/12) and reproduces 36 in simulation with the scoreboard passing
> (verified against the paper text, `docs/PRIOR_ART_VERIFIED.md`). Its stated scope limit:
> "Activating a non-activated mutant would require new stimulus, which is outside the scope of this
> work: the framework inspects the regression tests the team already runs." Its off-regression
> traces are counterexamples to anomaly-derived assertions on a supplied mutant. Our contribution
> is the complement: the checker itself is the artifact under verification, its acceptance set is
> searched exhaustively within a bound against a fixed oracle, and the search does not start from
> a mutant or from a regression trace.

**1.2 Lines 53–56 ("Two checker versions").** Removes the secondhand label (C15, C16) and the
paraphrase presented as a quotation (C24).

Current text:

> * `earlgrey_1.0.0` — commit lowRISC/opentitan@5f6c2406 on the earlgrey_1.0.0 release *branch*
>   (not a tag), reported (secondhand) as the version the prior-art paper studied. Its
>   scoreboard only compares items whose period matches the prediction and whose active/inactive
>   counts are non-zero (the paper's "skips 0%/100%, discards period mismatches"). Its `phase` field

Corrected text:

> * `earlgrey_1.0.0` — commit lowRISC/opentitan@5f6c2406 on the earlgrey_1.0.0 release *branch*
>   (not a tag). The prior-art paper cites it as "release tag earlgrey_1.0.0, commit 5f6c2406"
>   (its reference [13]; verified). Its
>   scoreboard only compares items whose period matches the prediction and whose active/inactive
>   counts are non-zero (the paper: "skips pulses with 0% and 100% duty cycles, and silently
>   discards any pulse whose period differs from the expected one"). Its `phase` field

## 2. `README.md`

**2.1 Line 126 (Section 4, "Not yet established", item 4).** Delete the item.

Current text:

> 4. The figures attributed to the prior-art paper (Section 8); they are secondhand.

Corrected text: (none; the figures are verified in `docs/PRIOR_ART_VERIFIED.md`).

**2.2 Lines 244–252 (Section 8, first two paragraphs).**

Current text:

> *Verify the Verifier* (arXiv:2611.26588, November 2026) uses an LLM to cross-check the existing
> passing regression traces of four OpenTitan IPs (PWM, PATTGEN, SPI Host, CSRNG) and a commercial
> formal tool to confirm LLM-generated assertions.
>
> Everything stated in this repository about that paper is **secondhand**: it comes from an
> automated summary of the paper's HTML and has not been checked against the paper text. This
> covers the per-IP escape counts quoted in `docs/RESEARCH_PLAN.md`, the tools named, the
> OpenTitan commit studied, and the quoted limitation that the framework "cannot activate new
> behavior".

Corrected text:

> *Verify the Verifier* (arXiv:2611.26588v1, 19 November 2026) uses an LLM to cross-check the
> existing passing regression traces of four OpenTitan IPs (PWM, PATTGEN, SPI Host, CSRNG) and a
> commercial formal tool (JasperGold) to qualify LLM-generated assertions. Each formal
> counterexample is then replayed as a directed UVM test that the scoreboard passes.
>
> The statements in this repository about that paper have been checked against the paper text;
> the record is `docs/PRIOR_ART_VERIFIED.md`. One earlier quotation, that the framework "cannot
> activate new behavior", does not occur in the paper and has been withdrawn. The paper's own
> wording is: "Activating a non-activated mutant would require new stimulus, which is outside the
> scope of this work".

**2.3 Lines 254–256 and 258 (Section 8 table).** C25, C26.

Current text:

> | Aspect | Prior art (secondhand) | This project |

Corrected text:

> | Aspect | Prior art (verified, `docs/PRIOR_ART_VERIFIED.md`) | This project |

Current text:

> | Stimulus | Existing passing regression traces | Searched by BMC within a stated bound and configuration space |

Corrected text:

> | Stimulus | Existing passing regression traces for detection; a formal counterexample per failing assertion on a mutant, replayed as a directed UVM test | Searched by BMC within a stated bound and configuration space |

Current text:

> | Confirmation | Formal proof of the assertion | Replay through the real UVM classes, then realisation by an RTL mutant |

Corrected text:

> | Confirmation | Counterexample on the mutant and non-vacuous proof on the reference RTL; directed UVM test passing the scoreboard (36 of 41) | Replay through the real UVM classes, then realisation by an RTL mutant |

**2.4 Line 279 (Section 9, threat T7).**

Current text:

> | T7 | Prior-art figures are secondhand. | U4 |

Corrected text:

> | T7 | Prior-art figures are verified against the paper text (`docs/PRIOR_ART_VERIFIED.md`). The paper announces no artifact; its results cannot be re-run. | U4 |

## 3. `MEMORY.md`

**3.1 Line 24 (D5), in the Reason column.**

Current text:

> The earlier version is reported (secondhand) as the one the prior art studied, so known defects serve as a rediscovery test

Corrected text:

> The earlier version is the one the prior art cites ("release tag earlgrey_1.0.0, commit 5f6c2406", its reference [13]; verified), so known defects serve as a rediscovery test

**3.2 Line 43 (P3).**

Current text:

> | P3 | Every figure and quotation from arXiv:2611.26588 in this repository is secondhand (automated summary of the paper HTML): the escape counts, the tools, the commit studied, and "cannot activate new behavior". | secondhand | SELF_REVIEW_01 U4 |

Corrected text:

> | P3 | The figures from arXiv:2611.26588 (escape counts, tools, commit studied) match the paper text. The quotation "cannot activate new behavior" does not occur in the paper; it came from an automated summary. Do not quote it. The paper also produces off-regression traces (formal counterexamples replayed as directed UVM tests), so it is not confined to regression traces. | verified | `docs/PRIOR_ART_VERIFIED.md` |

**3.3 Line 65 (Q4).**

Current text:

> | Q4 | Do the figures attributed to arXiv:2611.26588 match the paper? | secondhand | Reading the paper PDF. |

Corrected text:

> | Q4 | Do the figures attributed to arXiv:2611.26588 match the paper? | closed: the figures match; one quotation was not in the text | `docs/PRIOR_ART_VERIFIED.md` |

## 4. `docs/SELF_REVIEW_01.md`

**4.1 Line 13 (E1).** C29: the paper does call it a tag; the error is the paper's designation.

Current text:

> | E1 | "The paper used *tag* `earlgrey_1.0.0` (commit 5f6c2406)" | **INCORRECT** | No such tag exists (`gh api .../git/refs/tags/earlgrey_1.0.0` → 404). `earlgrey_1.0.0` is a release *branch*; 5f6c2406 (2026-10-01) is on it, 424 commits behind its head. PROVENANCE.txt rewritten. |

Corrected text:

> | E1 | "The paper used *tag* `earlgrey_1.0.0` (commit 5f6c2406)" | **ACCURATE as a report of the paper; the paper's designation is inexact** | The paper writes "(tag earlgrey_1.0.0)" and, in reference [13], "release tag earlgrey_1.0.0, commit 5f6c2406" (`docs/PRIOR_ART_VERIFIED.md`, C15–C16). No such tag exists (`gh api .../git/refs/tags/earlgrey_1.0.0` → 404). `earlgrey_1.0.0` is a release *branch*; 5f6c2406 (2026-10-01) is on it, 424 commits behind its head. PROVENANCE.txt rewritten. |

**4.2 Line 25 (U4).**

Current text:

> | U4 | Paper numbers (41/68; PWM 15/24; Xcelium; JasperGold 2024.09; "cannot activate new behavior") | **UNVERIFIED** | All of these come from a small-model summary of the arXiv HTML, not from the paper text. Status: secondhand until the PDF is read. |

Corrected text:

> | U4 | Paper numbers (41/68; PWM 15/24; Xcelium; JasperGold 2024.09; "cannot activate new behavior") | **VERIFIED, except the quotation** | 41/68, PWM 15/24, Xcelium and JasperGold 2024.09 are in the paper text. The quotation "cannot activate new behavior" is not; the paper says "Activating a non-activated mutant would require new stimulus, which is outside the scope of this work". Record: `docs/PRIOR_ART_VERIFIED.md`. |

## 5. Outside the four named files (for information)

The same secondhand label appears in `AGENTS.md` line 72, `docs/GLOSSARY.md` line 38 and
`artifacts/opentitan_pwm/PROVENANCE.txt` lines 15–16. The attribution in
`scripts/setup.sh` line 6 and `checker_models/pwm_checker_eg.sv` line 2 is now verified and needs
no change.

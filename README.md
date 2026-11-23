# tapeout-invention

Research: **Active Formal Checker Conformance** — treating a production UVM scoreboard as the
artifact under verification, comparing its accept/reject decisions against an independently
formalised specification, and using formal search to generate traces *outside the regression*
where the checker is unsound (accepts illegal behaviour) or incomplete (rejects legal behaviour).

Primary platform: OpenTitan (PWM first, then SPI Host / CSRNG / PATTGEN).
Secondary case study: FeSens openTPU.

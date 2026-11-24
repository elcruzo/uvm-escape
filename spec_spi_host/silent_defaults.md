# OpenTitan SPI Host: silent defaults (revision 2)

## 1. Purpose

1.1 A silent default is a value the oracle adopts where the documentation is silent or admits
several readings. A deviation sets `silent_viol` and the matching bit of `silent_id`
(`silent_id[i]` corresponds to S-(i+1)). It never sets `spec_viol` unless `STRICT = 1`.

1.2 The default reading. `csb` falls `CMD_LAT_DEF` (default 0) lines after the COMMAND write, or
when the idle time `(CSNIDLE+1)(CLKDIV+1)` has elapsed if that is later. The first leading edge
follows after exactly `(CSNLEAD+1)(CLKDIV+1)` lines; every SCK phase lasts exactly `CLKDIV+1`
lines; `csb` rises exactly `(CSNTRAIL+1)(CLKDIV+1)` lines after the last trailing edge. `sd_o[0]`
changes on the line of the launch edge and holds the last bit until `csb` rises. `sd_en = 0001`
while `csb = 0` and `sd_en[3:1] = 000` always. `sck = cpol` from line 0. `st_active = 1` whenever
`csb = 0`; in master it does not fall between two transactions when the second command was
written before the first transaction ended. `st_txstall = st_rxstall = 0`. With FULLCYC = 1 the
IP captures the value present before the edge one SCK period after the launch. Every command is
executed and every received word is read before `eot`.

1.3 The default reading reproduces every waveform of the documentation that lies in the slice
with no silent deviation (`SELFCHECK.md` section 2). The outputs `exp_csb`, `exp_sck`, `exp_sd0`
give its prediction for the current line; `exp_valid` marks the predicted pins.

1.4 A line records a silent deviation only if the specification layer reports no violation on
that line or earlier. After a specification violation, after `cfg_oob`, and after `eot` the
silent layer stops.

## 2. Defaults

| Id | Default | Why the documentation does not decide | Related | Under `STRICT` |
|----|---------|----------------------------------------|---------|----------------|
| S-01 | `F_j = a_j + CMD_LAT_DEF` when the idle time has elapsed. Reported on the first line on which `csb` should have fallen and did not, or on an earlier fall. | No latency from the COMMAND write to the pins is stated. | REQ-04, A-01 | REQ-04 |
| S-02 | `F_2 = R_1 + IDLEMIN` when the second command is due by then. | *"These settings are all minimum bounds"*. | REQ-07, A-02 | REQ-07 |
| S-03 | `L_0 = F + LEADMIN`. | as S-02 | REQ-05, A-02 | REQ-05 |
| S-04 | `R = T_{N-1} + TRAILMIN`. | as S-02 | REQ-06, A-02 | REQ-06 |
| S-05 | Every phase of the pulse train lasts exactly `CLKDIV + 1` lines. | Stalls are documented, their conditions are *"implementation dependent"*; the design-details text knows no mechanism for Standard mode. | REQ-02, A-04 | REQ-02 |
| S-06 | `sd_o[0]` shows bit `n` from the line of its launch edge to the line before the next launch edge, and the last bit until `R - 1`. Reported on every line of a transaction on which `sd_o[0]` differs from this and REQ-10 does not force it (all lines except `E_n - 1`, `E_n`). | The text names the edge, not the cycle; data may appear late in a lengthened phase; the hold after the last bit is drawn in one figure only. | REQ-10, A-06, A-07 | REQ-09, REQ-10 |
| S-07 | `sd_en[1:0] = 01` on every line with `csb = 0`; `sd_en[3:1] = 000` on every line. With `SD32_CHECK = 0` also `sd_en[3:2] = 00` inside the REQ-11 range. | No sentence gives the extent of the enable window or the enables while idle; `sd[3:2]` rests on figures. | REQ-11, REQ-12, A-09 | REQ-11 |
| S-08 | `cpol = 1`: `sck = 1` on every line from line 0. | The configuration may reach the pin with the first command. | REQ-01, A-05 | REQ-01 |
| S-09 | `cpol = 1`: if `sck` changes before the first transaction, `csb` falls at least `IDLEMIN` lines after the change; in particular `sck` does not change on the line `F_1` itself. | The idle time after a configuration update is stated for the reading in which the update accompanies a command; the other reading gives no time. | REQ-01, A-05, A-15 | REQ-01 |
| S-10 | `st_active = 1` on every line with `csb = 0`. | No sentence aligns `ACTIVE` with the pins. | REQ-18, A-11 | REQ-18 |
| S-11 | master only: if the second COMMAND write precedes `R_1`, `st_active` has no falling edge from the line after that write to `F_2`. | Stated in master without a pin reference; absent in earlgrey_1.0.0. | REQ-18, A-11, D-1 | REQ-18 |
| S-12 | `st_txstall = 0` and `st_rxstall = 0` on every line from the first COMMAND write. | Transient stall indications are implementation dependent. | REQ-17, A-12 | REQ-17 |
| S-13 | FULLCYC = 1: each read bit equals `sd_i[1]` on its sampling edge `E_n` (value `a_n`). | The capture coincides with the edge on which the device changes its output. | REQ-13, A-08, A-18 | REQ-13 |
| S-14 | With `EOT_CHECK = 0` (default): on `eot` every command has been executed, every bidirectional command has been read, and `st_active` has been seen since the last COMMAND write. | No deadline is stated; the end of the test is the harness's. | REQ-08, REQ-16, REQ-18, A-10 | REQ-08, REQ-16, REQ-18 |

## 3. Attribution

3.1 S-01 and S-02 are evaluated together. Let `D = max(a_j + CMD_LAT_DEF, R_{j-1} + IDLEMIN)`
(the second term only for j = 2). A fall before `a_j + CMD_LAT_DEF` is S-01. If `csb` is still
high on line `D`: S-01 when `D = a_j + CMD_LAT_DEF`, S-02 when `D = R_{j-1} + IDLEMIN`, both when
they coincide.

3.2 S-03, S-04 and S-05 are reported on the first line on which the default reading expects the
edge and the pin has not moved. An edge earlier than the default is a specification violation
(REQ-05, REQ-06, REQ-02).

3.3 S-06 covers every line of a transaction on which the default reading defines `sd_o[0]` and
REQ-10 does not force it. S-07 covers every line outside the REQ-11 range.

3.4 S-09 never appears without S-08: a change of `sck` before or on the first fall of `csb`
implies an earlier line with `sck = 0`.

3.5 The ids are sticky and are not individually established: one physical deviation can set
several (for example a late rise of `sck` before the first transaction sets S-08 and S-09).

## 4. Intervals without a default

No default is adopted, and nothing is judged in either layer, for: `sd_o[0]` while `csb = 1`;
`sd_o[0]` from `F` to the first leading edge when `cpha = 1`; `sd_o[3:1]`; `sd_en[0]` while `csb
= 1`; `st_active` while `csb = 1` (except S-11); the pins after the `eot` line.

## 5. Stated blind spots of the default oracle

The default parameters are the safe setting for the governing principle. Each admits behaviour
that a reader of the documentation would call wrong. The silent layer reports every one; a
consumer who ignores the silent layer does not see them.

| # | Default | What is specification-clean although questionable | Silent id | Probe |
|---|---------|---------------------------------------------------|-----------|-------|
| 5.1 | `STRETCH = 1` | A divider that is wrong in the slow direction: `CLKDIV = 0` with every SCK phase 3 lines. RG states the period exactly and the documented pause is one that is signalled. | S-05 on the first lengthened phase | P-A3a |
| 5.2 | `SD_SKEW = 1` | `sd_o[0]` misaligned by one line at `CLKDIV = 1` (early or late), or present only on `E_n - 1` and `E_n`. The figures draw exact alignment. | S-06 | P-S06, P-S06b, P-A1a, P-A1b |
| 5.3 | `EOT_CHECK = 0` | A command never executed, a word never read, `ACTIVE` never seen for the last command, at an admissible `eot`. | S-14 (and `open_id`) | P-A2a, P-S14, P-R08s, P-R18s |
| 5.4 | no latency bound | Any delay from a COMMAND write to the fall of `csb`. | S-01 | P-S01b |
| 5.5 | `RX_AMB = 1` | A read word that mixes the two FULLCYC = 1 instants. | S-13 | P-S13 |
| 5.6 | CPOL = 1 envelope | `sck` reaching its idle level on the line of the first fall of `csb`. | S-08, S-09 | P-A4 |
| 5.7 | none | `csb` or `st_active` never returning: no verdict, no id of either layer except S-04 for `csb`. Visible on `verdict_valid` and `open_id` only. | S-04 | P-A2b, P-A2c |

Review rule for 5.1: an S-05 finding on a trace in which `st_txstall` and `st_rxstall` are 0 on
every line is a candidate specification finding against RG `CONFIGOPTS.CLKDIV` (*"The period of
sck, T(sck) then becomes `2*(CLK_DIV+1)*T(core)`"*) and is to be reviewed as such; `STRETCH = 0`
turns it into REQ-02.

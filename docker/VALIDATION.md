# Validation record

Validation of `tapeout-toolchain:20261123` as built from `docker/Dockerfile`.

## 1. Environment

| Item | Value |
|---|---|
| Date | 2026-11-23 |
| Host | macOS 26.5.1 (25F80), arm64 |
| Docker | Server 29.5.2, linux/arm64, 10 CPUs, 8 GB RAM |
| Image | `tapeout-toolchain:20261123` |
| Image ID | `sha256:9d48837ef5bd59bbb4b4c0e86fbb9cbf95161040a11a003c762a0334f2f9d94f` |
| `docker/Dockerfile` sha256 | `ba03314a95f6332e5754e6364c8c3e170fb9072386a86055399fafc2385f0b07` |
| `docker/prune-suite.sh` sha256 | `44ac1faa79268af8ae70d035b392b5d9c5ee363c9522fb2e309b7c5f0fc81f8a` |

All commands were run from the repository root on the host. Sections 3 to 5 were run
against the image of section 2 with newly created volumes.

## 2. (a) Build from scratch

### 2.1 Commands

```
docker volume rm tapeout-venv-d89e3f9d99a9 tapeout-build-d89e3f9d99a9
docker rmi tapeout-toolchain:20261123 ubuntu:24.04
docker builder prune -af
docker system df
time docker build --no-cache --pull --progress=plain -t tapeout-toolchain:20261123 docker
```

### 2.2 Output

`docker system df` before the build:

```
TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
Images          0         0         0B        0B
Containers      0         0         0B        0B
Local Volumes   1         0         47.85MB   47.85MB (100%)
Build Cache     0         0         0B        0B
```

Build log, final lines and timing:

```
#12 [suite 4/4] RUN mkdir -p /opt  && tar -xzf /tmp/suite.tgz -C /opt  && test "$(cat /opt/oss-cad-suite/VERSION)" = "20261123"  && bash /tmp/prune-suite.sh /opt/oss-cad-suite
#12 25.32 572M	/opt/oss-cad-suite
#12 DONE 25.5s
#13 [stage-1 3/5] COPY --from=suite /opt/oss-cad-suite /opt/oss-cad-suite
#13 DONE 1.7s
#16 exporting manifest list sha256:9d48837ef5bd59bbb4b4c0e86fbb9cbf95161040a11a003c762a0334f2f9d94f done
#16 naming to docker.io/library/tapeout-toolchain:20261123 0.0s done
#16 DONE 27.1s
docker build --no-cache --pull --progress=plain -t tapeout-toolchain:20261123  0.29s user 0.47s system 0% cpu 3:37.64 total
```

`docker images --no-trunc` and `docker image inspect --format '{{.Id}} {{.Size}} {{.Architecture}} {{.Os}}'`:

```
REPOSITORY          TAG        IMAGE ID                                                                  CREATED          SIZE
tapeout-toolchain   20261123   sha256:9d48837ef5bd59bbb4b4c0e86fbb9cbf95161040a11a003c762a0334f2f9d94f   32 seconds ago   1.49GB
sha256:9d48837ef5bd59bbb4b4c0e86fbb9cbf95161040a11a003c762a0334f2f9d94f 391617145 arm64 linux
```

### 2.3 Result

| Check | Result |
|---|---|
| Build exit status | 0 |
| Wall time, empty cache | 3 min 37.64 s |
| Suite archive sha256 verified by `ADD --checksum` | Yes |
| Suite `VERSION` file equals `20261123` | Yes |
| Size unpacked / compressed | 1.49 GB / 391 617 145 bytes |

Tool version output of the built image is listed in `docker/README.md`, section 5.1.

## 3. (b) `scripts/setup.sh` in the container; generated RTL versus host

### 3.1 Commands

```
time docker/run.sh bash scripts/setup.sh
docker/run.sh bash -c 'cd build/ipgen/pwm/rtl && sha256sum pwm_core.sv pwm_chan.sv pwm_reg_pkg.sv'
(cd build/ipgen/pwm/rtl && shasum -a 256 pwm_core.sv pwm_chan.sv pwm_reg_pkg.sv)
docker/run.sh bash -c 'cat build/TOOL_VERSIONS.txt; .venv/bin/pip freeze; .venv/bin/python --version'
```

The second command reads the container volume `tapeout-build-d89e3f9d99a9`. The third
reads the host directory `build/`, which the container cannot access.

### 3.2 Output

`setup.sh` in the container (new, empty volumes; `third_party/opentitan` already present):

```
Wrote IP block 'top_earlgrey_pwm' from template 'pwm' to '../../build/ipgen/pwm'.
setup done
docker/run.sh bash scripts/setup.sh  0.11s user 0.09s system 2% cpu 8.126 total
```

Container:

```
41ca3ec8865cbd21944f1822eb41681bdeab9c055319846fcb136bc060c5e7c9  pwm_core.sv
70cfb47ce60892ddf526da712bf5aa717346edfd8a5ffb129e3e4ade21d3acac  pwm_chan.sv
647aafb792ebac72bedd1de4900fa6aa66bebb6150317305e4d9b7c369247a5c  pwm_reg_pkg.sv
```

Host:

```
41ca3ec8865cbd21944f1822eb41681bdeab9c055319846fcb136bc060c5e7c9  pwm_core.sv
70cfb47ce60892ddf526da712bf5aa717346edfd8a5ffb129e3e4ade21d3acac  pwm_chan.sv
647aafb792ebac72bedd1de4900fa6aa66bebb6150317305e4d9b7c369247a5c  pwm_reg_pkg.sv
```

Container `build/TOOL_VERSIONS.txt`, `pip freeze`, interpreter:

```
Yosys 0.71+77 (git sha1 11d972c20, Release, GNU /usr/bin/aarch64-linux-gnu-g++ 15.2.0)
Verilator 5.055 devel rev v5.054-356-ga53cbcd6f (mod)
Z3 version 4.15.5 - 64 bit
Python 3.12.3
SBY v0.71-7-gb21f778
hjson==3.1.0
Mako==1.4.3
MarkupSafe==3.0.4
pycryptodome==4.6.0
PyYAML==6.0.4
semantic-version==2.10.0
tabulate==0.10.0
Python 3.12.3
```

### 3.3 Result

| File | Host sha256 = container sha256 |
|---|---|
| `build/ipgen/pwm/rtl/pwm_core.sv` | Yes |
| `build/ipgen/pwm/rtl/pwm_chan.sv` | Yes |
| `build/ipgen/pwm/rtl/pwm_reg_pkg.sv` | Yes |

`setup.sh` exits with status 0. The three generated files are byte-identical on host
(Python 3.13.7) and container (Python 3.12.3). The host `.venv` (`pip freeze`) holds the
same seven package versions as the container `.venv`. The host `.venv/` and `build/`
directories were not modified by the container run.

## 4. (c) `run_rtl.py` traces, host versus container

### 4.1 Deviation from the requested command line

The requested option `--chan-wr-at` (values 1 and 17) does not exist in
`rtl_harness/run_rtl.py` at the validated revision. The harness was changed during this
work: the option is now `--en-wr-at` ("cycle at which PWM_EN takes effect in the core
domain (>= 5)", default 5). The validation uses `--en-wr-at 5` (the minimum, PWM_EN
before the `cntr_en` rise at cycle 8) and `--en-wr-at 17` (PWM_EN after the `cntr_en`
rise). `docker/compare_traces.sh` takes the option name and values from the environment
variables `WR_FLAG` and `WR_VALUES`.

Harness sources at validation time (sha256):

```
9022a6513b8847f2345e7c8b9c5e5c16e7589806b75b35d430ac69bdddd8fec5  rtl_harness/run_rtl.py
cdd81f54842b70e337096ba274a53d18744cdd8626c6c027808bde06bd6b41e0  rtl_harness/pwm_rtl_wrap.sv
c0317e17a3b2dbcfbc166c54afe267db1edfea5e75a537fc907fff277b31eb5b  rtl_harness/trace_tb.sv
6798ff8f9118f34dc62e85ce90e9cd6a48cb9c761afddf51550e9fa6d64681af  tools/trace.py
```

### 4.2 Commands

```
docker/compare_traces.sh /tmp/tapeout-val
```

The script runs, for each of the 12 cases, on the host

```
python3 rtl_harness/run_rtl.py --out <dir>/host/<case>.txt --variant <v> --n-cycles 2000 --en-wr-at <w> <cfg>
```

and in the container (through `docker/run.sh`, with `<dir>/container` mounted at `/out`)

```
python3 rtl_harness/run_rtl.py --out /out/<case>.txt --variant <v> --n-cycles 2000 --en-wr-at <w> <cfg>
```

then compares each pair of trace files and each pair of standard outputs with `cmp`.

| Configuration | `<cfg>` |
|---|---|
| default | (none; `tools/trace.py` defaults) |
| blink | `blink_en=1 dc_a=0x2000 dc_b=0xa000 blink_x=3 blink_y=2` |
| heartbeat | `clk_div=1 dc_resn=2 invert=1 phase_delay=0x4000 blink_en=1 htbt_en=1 dc_a=0x1000 dc_b=0xc000 blink_x=1 blink_y=0x800` |

Simulator on the host: the existing `build/rtl_master/trace_tb` and
`build/rtl_eg/trace_tb` (Verilator 5.050, Apple clang 21.0.0); both were newer than
their sources and were not rebuilt. Simulator in the container: built by this run in the
container volume (Verilator 5.055 devel, g++ 13.3.0).

### 4.3 Output

```
trace                  result    lines  stdout sha256
default_master_wr5     IDENTICAL 2012   same   0859b70d712c07736693c2c7acc31510a89e3560aa9295590a54a8ad207b382b
default_master_wr17    IDENTICAL 2012   same   eb1a5c7ffbfba9708f54577c7bdc6aa165da160f1dc606b1df3458fe03cf9c18
default_eg_wr5         IDENTICAL 2012   same   b16ce73a3dbe430a7387958677868cad1728e1f616e2dab3f75458dd45976078
default_eg_wr17        IDENTICAL 2012   same   f5b41eda98caad35ef1113520d6869f3814fae899ccd69e9b97ae8cd24a91eb0
blink_master_wr5       IDENTICAL 2012   same   4717478cbcbdb784369560351172ddc591958fc505554e3226e1d6aac643e72d
blink_master_wr17      IDENTICAL 2012   same   2c70a22937b4d83ad44a997da4ab17a5bd9e171e0ab1315b3083af8e5d81de26
blink_eg_wr5           IDENTICAL 2012   same   e54b5b3452229b81c40ade297fdba7fea3f9ca6d611e7416a090b1747d71ee58
blink_eg_wr17          IDENTICAL 2012   same   42df3f8f0f713aac0010481a26a20a1e7425620415e0c3c2f286639e01b73d83
heartbeat_master_wr5   IDENTICAL 2012   same   614220e1917c8770ab6d2afd4a473a4cfc8232d27d1cd2590b6f2eb52a05915a
heartbeat_master_wr17  IDENTICAL 2012   same   2b785d4206b7c2650acc18adfc216d97d8fe36ea3e36f3264b788ce08716fc9d
heartbeat_eg_wr5       IDENTICAL 2012   same   318ea804a9024c983b7b3171c718f50f0e53c7b7c0782d5dc9510f425a940593
heartbeat_eg_wr17      IDENTICAL 2012   same   8aeb6767374af23a68b745176168cab78a32f4e6bd9a729e78f23127ce512855
output directory: /tmp/tapeout-val
docker/compare_traces.sh /tmp/tapeout-val  0.66s user 0.31s system 7% cpu 12.445 total
```

The usage example of the task, run in the container:

```
$ docker/run.sh python3 rtl_harness/run_rtl.py --out /tmp/t.txt --n-cycles 100
cntr_en 0000000011111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111
start   0000000010000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000
pwm     0000001111111111110000000011111111000000001111111100000000111111110000000011111111000000001111111100
en      0000011111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111
```

### 4.4 Result

| Check | Result |
|---|---|
| Trace pairs compared | 12 (3 configurations x 2 variants x 2 write times) |
| Byte-identical trace pairs | 12 |
| Identical `run_rtl.py` standard output pairs | 12 |
| Distinct trace hashes among the 12 cases | 12 |
| Lines per trace | 2012 (11 configuration lines, 1 separator, 2000 cycles) |
| Host/container simulation differences | None |

The 12 cases are not degenerate: the 12 hashes are pairwise distinct, and `pwm` toggles
in the traces inspected (default_master_wr5: 249 transitions; blink_eg_wr17: 247;
heartbeat_master_wr17: 230; each over 2000 cycles).

The comparison covers Verilator 5.050 with clang on macOS against Verilator 5.055 devel
with g++ on Linux. It covers the two-state behaviour of the 12 listed stimuli only.

## 5. (d) SBY smoke jobs

### 5.1 Commands

```
docker/run.sh bash docker/smoke/run_smoke.sh
```

`counter.sby` is a BMC job of depth 30 on `docker/smoke/counter.sv` (assertion
`q <= 9`, expected PASS). `counter_fail.sby` is the negative control: the same design
with `LIMIT` set to 8 and `expect fail`; `sby` exits with status 0 only when the engine
reports FAIL. Each job has one task per solver, engine `smtbmc <solver>`.

### 5.2 Output

```
job                engine     exit/status    wall_s
counter            z3         exit0/PASS     0.417
counter            yices      exit0/PASS     0.383
counter            bitwuzla   exit0/PASS     0.353
counter            boolector  exit0/PASS     0.402
counter_fail       z3         exit0/FAIL     0.355
counter_fail       yices      exit0/FAIL     0.334
counter_fail       bitwuzla   exit0/FAIL     0.416
counter_fail       boolector  exit0/FAIL     0.336
```

Log excerpts (repeat run on the same image with `SMOKE_OUT=/tmp/s`; `counter_z3.log` and
`counter_fail_bitwuzla.log`):

```
SBY  0:07:38 [/tmp/s/counter_z3] engine_0: Status returned by engine: pass
SBY  0:07:38 [/tmp/s/counter_z3] summary: engine_0 (smtbmc z3) returned pass
SBY  0:07:38 [/tmp/s/counter_z3] DONE (PASS, rc=0)
SBY  0:07:41 [/tmp/s/counter_fail_bitwuzla] engine_0: Status returned by engine: FAIL
SBY  0:07:41 [/tmp/s/counter_fail_bitwuzla] summary: engine_0 (smtbmc bitwuzla) returned FAIL
SBY  0:07:41 [/tmp/s/counter_fail_bitwuzla] summary: counterexample trace: /tmp/s/counter_fail_bitwuzla/engine_0/trace.vcd
SBY  0:07:41 [/tmp/s/counter_fail_bitwuzla] summary:   failed assertion counter._witness_.check_counter_sv_10_assert_14 at counter.sv:10.15-10.34 step 9
SBY  0:07:41 [/tmp/s/counter_fail_bitwuzla] DONE (FAIL, rc=0)
```

### 5.3 Result

| Solver | BMC depth 30, expected PASS | Wall time (s) | Negative control, expected FAIL at step 9 | Wall time (s) |
|---|---|---|---|---|
| z3 4.15.5 | PASS | 0.417 | FAIL | 0.355 |
| yices 2.8.0 | PASS | 0.383 | FAIL | 0.334 |
| bitwuzla 0.9.1 | PASS | 0.353 | FAIL | 0.416 |
| boolector 3.2.4 | PASS | 0.402 | FAIL | 0.336 |

Wall time is the duration of the whole `sby` process (Yosys elaboration, SMT-LIB
generation and solving) inside an already running container. A second run gave times
between 0.327 s and 0.406 s. The times do not rank the solvers; the job is too small.

### 5.4 Supplementary check of other engines

The pruning step removes shared libraries by link closure. The engines below were run
once on the same design to confirm that the retained binaries start and solve.

| Engine line | Mode | Status | Wall time (ms) |
|---|---|---|---|
| `abc pdr` | prove | PASS | 346 |
| `btor btormc` | bmc | PASS | 255 |
| `btor pono` | bmc | PASS | 287 |
| `smtbmc cvc5` | bmc | PASS | 640 |
| `smtbmc cvc4` | bmc | PASS | 579 |
| `aiger avy` | prove | PASS | 403 |
| `aiger rIC3` | prove | PASS | 348 |
| `smtbmc yices` (k-induction) | prove | PASS | 411 |

## 6. Summary

| Item | Result |
|---|---|
| (a) Image builds from an empty cache | Pass, 3 min 38 s, 1.49 GB unpacked |
| (b) `setup.sh` completes; 3 generated RTL files byte-identical to host | Pass |
| (c) 12 `run_rtl.py` traces byte-identical to host | Pass, with `--en-wr-at 5/17` in place of the removed `--chan-wr-at 1/17` |
| (d) SBY BMC passes with z3, yices, bitwuzla, boolector | Pass, 0.35 s to 0.42 s each |
| Host/container differences in results | None observed |

## 7. Limitations of this record

1. `rtl_harness/` and `tools/trace.py` were being edited by other contributors during
   validation. The result of section 4 applies to the file hashes listed in section 4.1.
2. The host has no yices, bitwuzla or boolector. Section 5 has no host counterpart.
3. The host `sby` prints no version string. Host and container SBY revisions cannot be
   compared from version output.

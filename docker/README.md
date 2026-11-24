# Pinned Docker toolchain

This directory defines a Linux container image that holds the complete tool set of this
repository (Yosys, SymbiYosys, SMT solvers, Verilator, Icarus Verilog, Python, a C++
toolchain) at fixed versions, and a wrapper that runs repository commands inside it.

## 1. Contents

| File | Purpose |
|---|---|
| `Dockerfile` | Image definition. Two stages: `suite` (download, verify, prune the OSS CAD Suite) and the runtime stage. |
| `prune-suite.sh` | Removes out-of-scope suite components during the build (section 6). |
| `run.sh` | Runs a command in the image with the repository mounted at `/work`. |
| `compare_traces.sh` | Host/container simulation equivalence check (VALIDATION.md, section 4). |
| `smoke/` | SBY smoke jobs: `counter.sv`, `counter.sby` (expected PASS), `counter_fail.sby` (expected FAIL), `run_smoke.sh`. |
| `VALIDATION.md` | Recorded evidence that the image builds and reproduces host results. |

## 2. Pins

| Input | Pin |
|---|---|
| Base image | `ubuntu:24.04` (noble), `ubuntu@sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b` |
| apt packages | `https://snapshot.ubuntu.com/ubuntu/20261120T000000Z/` (all four noble suites) |
| OSS CAD Suite | Release `2026-11-23`, `linux-arm64` |
| Suite URL | `https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-11-23/oss-cad-suite-linux-arm64-20261123.tgz` |
| Suite sha256 | `f600855a01988dcba5add714e3afa8b3c4813dfa492b4e2e687739b1626c6f53` (691 683 491 bytes) |
| Image tag | `tapeout-toolchain:20261123` |

The Dockerfile verifies the suite archive with `ADD --checksum`; a mismatch fails the build.
Verilator is taken from the suite (5.055 devel, which satisfies the `>= 5.0` requirement of
`scripts/setup.sh`); no separate Verilator build is performed.

## 3. Build

```
docker build -t tapeout-toolchain:20261123 docker
```

| Property | Value |
|---|---|
| Platform | `linux/arm64` |
| Build time from an empty cache | 3 min 38 s (10 CPUs, 8 GB RAM; dominated by the 692 MB download) |
| Image size, unpacked (`docker images`) | 1.49 GB |
| Image size, compressed layers (`docker image inspect --format '{{.Size}}'`) | 391 617 145 bytes (392 MB) |
| Layer: Ubuntu base | 110 MB |
| Layer: apt packages (g++, make, git, python3, python3-venv, ca-certificates) | 392 MB |
| Layer: pruned OSS CAD Suite | 599 MB (unpruned suite: 2.3 GB) |
| Default user | `tool` (UID 1000, GID 1000), non-root |

## 4. Usage

### 4.1 Commands

```
docker/run.sh bash scripts/setup.sh
docker/run.sh python3 rtl_harness/run_rtl.py --out /tmp/t.txt --n-cycles 100
docker/run.sh bash docker/smoke/run_smoke.sh
docker/run.sh                      # interactive shell in /work
```

`run.sh` executes the command with working directory `/work`, the UID and GID of the
caller, and `HOME=/tmp`. Its exit status is the exit status of the command.

| Variable | Effect | Default |
|---|---|---|
| `TAPEOUT_IMAGE` | Image reference | `tapeout-toolchain:20261123` |
| `TAPEOUT_DOCKER_ARGS` | Extra `docker run` arguments, word-split | empty |

### 4.2 Mount layout

| Container path | Source | Shared with host |
|---|---|---|
| `/work` | Repository root, bind mount, read-write | Yes |
| `/work/.venv` | Named volume `tapeout-venv-<key>` | No |
| `/work/build` | Named volume `tapeout-build-<key>` | No |
| `/work/third_party` | Part of the repository bind mount | Yes |
| `/tmp` | Container filesystem | No; discarded when the command exits |

`<key>` is the first 12 hexadecimal digits of the SHA-256 of the absolute repository path.
Each checkout therefore has its own pair of volumes. Both volumes carry the label
`tapeout.repo=<absolute repository path>`.

### 4.3 Rationale for the mount layout

1. `scripts/setup.sh` and `rtl_harness/run_rtl.py` resolve `.venv`, `build/` and
   `third_party/` relative to the repository root. They are not modified.
2. A virtualenv contains absolute interpreter paths and platform-specific wheels
   (`pycryptodome`, `PyYAML`, `MarkupSafe`). A macOS `.venv` does not run on Linux and a
   Linux `.venv` does not run on macOS.
3. `build/rtl_<variant>/` holds Verilator object files and the `trace_tb` executable.
   `run_rtl.py` reuses that executable when it is newer than its sources, so a shared
   `build/` would make each platform attempt to execute the other platform's binary.
4. The two named volumes shadow `/work/.venv` and `/work/build`. The host directories
   `.venv/` and `build/` are neither read nor written by the container, and the container's
   copies are neither read nor written by the host.
5. `third_party/` contains sources only and is shared. `scripts/setup.sh` clones
   `third_party/opentitan` on whichever side runs first; the other side reuses the clone.
6. Named volumes reside on the Docker VM's native filesystem. Verilator builds and
   virtualenv access do not cross the macOS file-sharing layer.

### 4.4 Behaviour of `run.sh` that follows from this layout

1. On first use `run.sh` creates both volumes and changes the owner of each volume root
   to the caller's UID and GID (one `docker run --user 0:0 ... chown`).
2. `scripts/setup.sh` runs `python3 -m venv .venv` only when the directory `.venv` is
   absent. The volume mount makes `/work/.venv` exist as an empty directory. `run.sh`
   therefore runs `python3 -m venv /work/.venv` before the requested command whenever
   `/work/.venv/bin/python` is missing. This is the same command `setup.sh` uses.
3. Docker creates the directories `.venv/` and `build/` in the host repository when they
   do not exist, because a volume mount point inside a bind mount requires them. `run.sh`
   removes, on exit, each of these directories that it caused to be created, using `rmdir`
   (which removes empty directories only). Host content is never deleted.
4. Files written under `/tmp` in the container are discarded. To keep an output file,
   write it under `/work` (outside `.venv` and `build`) or mount a host directory:
   `TAPEOUT_DOCKER_ARGS="-v /host/dir:/out" docker/run.sh ... --out /out/t.txt`.

### 4.5 Volume management

```
docker volume ls --filter label=tapeout.repo                 # list
docker volume rm tapeout-venv-<key> tapeout-build-<key>      # reset container .venv and build/
```

## 5. Tool versions

### 5.1 Version output inside the image

Each line below is the first line printed by the command in `tapeout-toolchain:20261123`.

| Command | Output |
|---|---|
| `yosys --version` | `Yosys 0.71+77 (git sha1 11d972c20, Release, GNU /usr/bin/aarch64-linux-gnu-g++ 15.2.0)` |
| `sby --version` | `SBY v0.71-7-gb21f778` |
| `yosys-smtbmc` | No version option; shipped with Yosys 0.71+77 |
| `yosys-abc -q version` | `UC Berkeley, ABC 1.01 (compiled Nov 21 2026 08:46:14)` |
| `z3 --version` | `Z3 version 4.15.5 - 64 bit` |
| `yices --version` | `Yices 2.8.0` |
| `yices-smt2 --version` | `Yices 2.8.0` |
| `bitwuzla --version` | `0.9.1` |
| `boolector --version` | `3.2.4` |
| `btormc --version` | `3.2.4` |
| `cvc5 --version` | `This is cvc5 version 1.0.1-dev.2.77d0bec48 [git 77d0bec48 on branch main with local modifications]` |
| `cvc4 --version` | `This is CVC4 version 1.9-prerelease [git main 3dda54ba (with modifications)]` |
| `rIC3 --version` | `rIC3 1.5.2` |
| `pono`, `avy` | No version option |
| `verilator --version` | `Verilator 5.055 devel rev v5.054-356-ga53cbcd6f (mod)` |
| `iverilog -V` | `Icarus Verilog version 14.0 (devel) (s20260301-1280-g587c03399-dirty)` |
| `vvp -V` | `Icarus Verilog runtime version 14.0 (devel) (s20260301-1280-g587c03399-dirty)` |
| `eqy --version` | `EQY v0.71-3-gd35005d` |
| `slang --version` | `slang version 12.1.0+42710c788` |
| `python3 --version` | `Python 3.12.3` |
| `tabbypy3 --version` (suite-private interpreter that runs `sby`) | `Python 3.11.6` |
| `git --version` | `git version 2.43.0` |
| `make --version` | `GNU Make 4.3` |
| `g++ --version` | `g++ (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0` |
| `perl -e 'print $^V'` | `v5.38.2` |

All nine tools named in the task (yosys, sby, yosys-smtbmc, z3, yices, bitwuzla,
boolector, verilator, iverilog) are present in the pinned release.

### 5.2 Host and container versions

Host: macOS 26.5.1 (25F80), arm64, Homebrew packages.

| Tool | Host version | Container version |
|---|---|---|
| yosys | 0.71+post (git sha1 5628c13240f6, AppleClang 21.0.0; Homebrew `yosys 0.71`) | 0.71+77 (git sha1 11d972c20, GNU g++ 15.2.0) |
| sby | Prints `SBY` with no version string | v0.71-7-gb21f778 |
| verilator | 5.050 2026-07-01 | 5.055 devel rev v5.054-356-ga53cbcd6f |
| iverilog | 13.0 (stable) (v13_0) | 14.0 (devel) (s20260301-1280-g587c03399) |
| z3 | 4.16.0 | 4.15.5 |
| yices | Not installed | 2.8.0 |
| bitwuzla | Not installed | 0.9.1 |
| boolector | Not installed | 3.2.4 |
| python3 | 3.13.7 | 3.12.3 |
| C++ compiler | Apple clang 21.0.0 (clang-2100.0.123.102) | g++ 13.3.0 |
| make | GNU Make 3.81 | GNU Make 4.3 |
| git | 2.50.1 (Apple Git-155) | 2.43.0 |

### 5.3 Python packages installed by `scripts/setup.sh`

`scripts/setup.sh` installs packages without version constraints. At validation time the
host `.venv` and the container `.venv` held the same versions:
hjson 3.1.0, Mako 1.4.3, MarkupSafe 3.0.4, pycryptodome 4.6.0, PyYAML 6.0.4,
semantic-version 2.10.0, tabulate 0.10.0.

## 6. Suite components removed from the image

`prune-suite.sh` reduces the unpacked suite from 2.3 GB to 572 MB.

| Category | Removed |
|---|---|
| FPGA place-and-route and bitstream tools | nextpnr-*, prjoxide, Project Trellis (ecp*), IceStorm (ice*), Apicula (gowin_*), their chip databases |
| Device programmers | openFPGALoader, openocd, dfu-util, fujprog, iceprog, ecpprog, lsftdi, lsusb |
| GUI programs and their libraries | gtkwave, twinwave, rtlbrowse, xdot, dot, sby-gui, mcy-gui, mcy-dash, Qt 6, GTK, Mesa, LLVM |
| Python 2.7 and its only user | super_prove (`suprove`) |
| Suite Python 3.11 extras | test suite, tkinter, idlelib, pip, setuptools, cocotb, amaranth, migen, pygments, pytest |
| Debug builds | verilator_bin_dbg, verilator_coverage_bin_dbg |
| Shared libraries | Every `lib/*.so*` that no remaining ELF object links against |

Retained beyond the nine required tools: yosys-abc, yosys-witness, yosys-config, cvc4,
cvc5, pono, btormc, btorsim, avy, rIC3, the AIGER utilities, eqy, mcy, scy, slang and the
Yosys slang plugin, the VCD/FST converters.

## 7. Limitations

1. The image is `linux/arm64` only. The pinned archive is the arm64 build of the suite;
   an x86-64 image requires the `linux-x64` archive and its own sha256.
2. The build is input-pinned, not bit-reproducible. Two builds from the same Dockerfile
   contain the same package versions and the same suite files but have different image
   IDs, because layer timestamps differ.
3. The build requires network access to `github.com`, `snapshot.ubuntu.com` and Docker
   Hub. The suite archive is a dated nightly release asset; `docker save
   tapeout-toolchain:20261123` produces an archive that does not depend on its availability.
4. Verilator and Icarus Verilog in the suite are development snapshots (5.055 devel,
   14.0 devel), not tagged releases. Their revisions are fixed by the suite release date.
5. The Python packages installed by `scripts/setup.sh` are not pinned (section 5.3). A
   later run of `setup.sh` against a fresh volume can install newer versions.
6. The `ca-certificates` package is downloaded with TLS peer verification disabled,
   because the base image contains no CA store. apt verifies the package against the
   Ubuntu archive signing key. All other downloads use verified TLS.
7. `third_party/regtool-venv` in the host tree is a macOS virtualenv. It is visible in the
   container and does not run there. `scripts/setup.sh` does not use it.
8. Host and container hold independent `build/` trees. A result produced on one side is
   not visible on the other without an explicit copy.

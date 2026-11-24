# syntax=docker/dockerfile:1.7
#
# Pinned toolchain image for formal verification of hardware checkers.
# Target platform: linux/arm64 (the pinned OSS CAD Suite archive is the linux-arm64 build).
#
# Pins (change all of them together, then re-run docker/VALIDATION.md):
#   Base image    ubuntu:24.04 (noble) by manifest-list digest, UBUNTU_DIGEST below
#   apt archive   snapshot.ubuntu.com at APT_SNAPSHOT below
#   OSS CAD Suite release 2026-11-23, linux-arm64
#     URL    https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-11-23/oss-cad-suite-linux-arm64-20261123.tgz
#     sha256 f600855a01988dcba5add714e3afa8b3c4813dfa492b4e2e687739b1626c6f53
#     size   691683491 bytes

ARG UBUNTU_DIGEST=sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b

# ---------------------------------------------------------------------------
# Stage 1: download, verify, unpack and prune the OSS CAD Suite.
# ---------------------------------------------------------------------------
FROM ubuntu@${UBUNTU_DIGEST} AS suite
ARG SUITE_DATE=2026-11-23
ARG SUITE_STAMP=20261123
ARG SUITE_SHA256=f600855a01988dcba5add714e3afa8b3c4813dfa492b4e2e687739b1626c6f53
# ADD --checksum fails the build if the downloaded archive does not match SUITE_SHA256.
ADD --checksum=sha256:${SUITE_SHA256} \
    https://github.com/YosysHQ/oss-cad-suite-build/releases/download/${SUITE_DATE}/oss-cad-suite-linux-arm64-${SUITE_STAMP}.tgz \
    /tmp/suite.tgz
COPY prune-suite.sh /tmp/prune-suite.sh
RUN mkdir -p /opt \
 && tar -xzf /tmp/suite.tgz -C /opt \
 && test "$(cat /opt/oss-cad-suite/VERSION)" = "${SUITE_STAMP}" \
 && bash /tmp/prune-suite.sh /opt/oss-cad-suite

# ---------------------------------------------------------------------------
# Stage 2: runtime image.
# ---------------------------------------------------------------------------
FROM ubuntu@${UBUNTU_DIGEST}
ARG APT_SNAPSHOT=20261120T000000Z
ARG DEBIAN_FRONTEND=noninteractive

# All packages come from the dated archive snapshot. The base image has no CA
# certificates, so ca-certificates itself is fetched with TLS peer verification
# disabled; package integrity for that step is still enforced by the apt
# signature check against /usr/share/keyrings/ubuntu-archive-keyring.gpg.
# Every later apt operation verifies TLS.
#   g++ / make : Verilator compiles the generated C++ model with them
#   perl-base  : (already in the base image) runs the verilator wrapper script
#   python3 + python3-venv : scripts/setup.sh creates .venv with them
#   git + ca-certificates  : scripts/setup.sh clones third_party/opentitan
RUN sed -i "s|http://ports.ubuntu.com/ubuntu-ports/|https://snapshot.ubuntu.com/ubuntu/${APT_SNAPSHOT}/|" \
        /etc/apt/sources.list.d/ubuntu.sources \
 && apt-get -o Acquire::https::Verify-Peer=false update \
 && apt-get -o Acquire::https::Verify-Peer=false install -y --no-install-recommends ca-certificates \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
        g++ make git python3 python3-venv \
 && apt-get clean \
 && rm -rf /var/lib/apt/lists/* /var/log/apt /var/log/dpkg.log /var/cache/debconf/*-old

COPY --from=suite /opt/oss-cad-suite /opt/oss-cad-suite

# The suite's bin/ is appended, not prepended: system python3, git, make and g++
# take precedence. The suite's private Python 3.11 (bin/tabbypy3, used by sby) is
# not exposed as "python3".
ENV PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/opt/oss-cad-suite/bin \
    VERILATOR_ROOT=/opt/oss-cad-suite/share/verilator \
    LANG=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1

# Non-root default user. docker/run.sh overrides the UID/GID with the caller's.
# /work is the mount point for the repository. /work/.venv and /work/build are
# deliberately absent from the image: a directory present in the image at a volume
# mount path is copied, with its ownership, into an empty named volume on first use,
# which would override the ownership docker/run.sh assigns to its volumes.
RUN userdel -r ubuntu 2>/dev/null || true \
 && groupadd --gid 1000 tool \
 && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash tool \
 && mkdir -p /work \
 && chown tool:tool /work

LABEL org.opencontainers.image.title="tapeout-toolchain" \
      org.opencontainers.image.description="Yosys, SymbiYosys, SMT solvers, Verilator, Icarus Verilog, Python" \
      oss-cad-suite.release="2026-11-23" \
      oss-cad-suite.sha256="f600855a01988dcba5add714e3afa8b3c4813dfa492b4e2e687739b1626c6f53" \
      ubuntu.apt-snapshot="20261120T000000Z"

USER tool
WORKDIR /work
CMD ["bash"]

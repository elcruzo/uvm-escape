#!/usr/bin/env bash
# Removes OSS CAD Suite components that are outside the scope of this toolchain
# (FPGA place-and-route, device programmers, GUI programs, Python 2, bundled test
# suites), then removes every bundled shared library that no remaining ELF object
# links against. Invoked by docker/Dockerfile in the "suite" stage.
set -euo pipefail
S=${1:-/opt/oss-cad-suite}
cd "$S"

# 1. Programs (wrapper in bin/, payload in libexec/).
for pat in 'nextpnr-*' prjoxide 'ecp*' 'ice*' 'gowin_*' gmpack gmunpack 'dfu-*' fujprog \
           openFPGALoader openocd lsftdi lsusb gtkwave twinwave rtlbrowse xdot dot \
           '*-gui' mcy-dash 'glycin-*' gdk-pixbuf-query-loaders amaranth-rpc cocotb-config \
           find_libpython verilator_bin_dbg verilator_coverage_bin_dbg suprove bwrap \
           'idle3*' '2to3*' 'pydoc3*' 'pip3*' tabbyadm tabbypip; do
  # shellcheck disable=SC2086
  rm -rf bin/$pat libexec/$pat
done

# 2. Data and library directories.
rm -rf share/nextpnr share/trellis share/icebox share/openocd share/openFPGALoader \
       share/gtkwave3 share/fonts share/icons share/mime share/glib-2.0 share/man \
       lib/dri lib/gdk-pixbuf-2.0 lib/girepository-1.0 lib/qt6 lib/python2.7 lib/tk8.6 \
       lib/pkgconfig examples super_prove py3bin environment.fish
P=lib/python3.11
rm -rf $P/test $P/idlelib $P/tkinter $P/turtledemo $P/ensurepip
( cd $P/site-packages && rm -rf apycula* cocotb* amaranth* migen* PyGObject* pygments* \
    _pytest* pytest* pip* setuptools* pkg_resources* )
find . -name __pycache__ -type d -prune -exec rm -rf {} +

# 3. Shared-library closure: keep only libraries required by a remaining ELF object.
# The suite's own loader for this architecture. Without it the closure below is empty and every library would be deleted,
# so a missing loader stops the build (the x64 sandbox image lost all of lib/ to a hardcoded arm64 path).
case "$(uname -m)" in
  aarch64|arm64) LD="$S/lib/ld-linux-aarch64.so.1" ;;
  x86_64)        LD="$S/lib/ld-linux-x86-64.so.2" ;;
  *)             echo "prune-suite.sh: unsupported architecture $(uname -m)" >&2; exit 1 ;;
esac
[ -x "$LD" ] || { echo "prune-suite.sh: loader $LD missing" >&2; exit 1; }
is_elf() { [ "$(head -c 4 "$1" 2>/dev/null | od -An -c | tr -d ' ')" = '177ELF' ]; }
needed=$(mktemp)
find libexec lib/python3.11 lib/ivl lib/yosys-abc share -type f | while read -r f; do
  is_elf "$f" || continue
  "$LD" --inhibit-cache --library-path "$S/lib" --list "$f" 2>/dev/null \
    | awk '$2 == "=>" && $3 ~ /^\// { print $3 }' || true
done | sort -u > "$needed"
[ -s "$needed" ] || { echo "prune-suite.sh: no library is needed by any ELF object; refusing to delete them all" >&2; exit 1; }
# Resolve symlinks so that both the link name and its target are retained.
keep=$(mktemp)
while read -r p; do echo "$p"; readlink -f "$p"; done < "$needed" | sort -u > "$keep"
echo "$LD" >> "$keep"; readlink -f "$LD" >> "$keep"
find "$S/lib" -maxdepth 1 \( -type f -o -type l \) -name '*.so*' | while read -r lib; do
  if ! grep -qxF "$lib" "$keep" && ! grep -qxF "$(readlink -f "$lib")" "$keep"; then
    rm -f "$lib"
  fi
done
# Remove dangling symlinks left in bin/ and lib/.
find bin lib -xtype l -delete
rm -f "$needed" "$keep"
du -sh "$S"

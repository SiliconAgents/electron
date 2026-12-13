#!/bin/bash
# Build the yosys-slang plugin hier_synthesis elaborates with: upstream at a
# pinned revision, plus the patches beside this script.
#
#     build_plugin.sh [<out dir>]        default: this directory
#
# Writes <out dir>/slang.so.  Run it inside the image (make slang-plugin does),
# because the plugin has to be compiled against the yosys it is loaded into --
# the image's OSS CAD Suite 0.64, not the 0.9 that apt left in /usr/bin.
#
# Why not the plugin the OSS CAD Suite ships.  That build predates two things
# real RTL needs, and every one of them was a patched copy of somebody's RTL:
#
#   $clog2 of a procedural variable     upstream since 2026-05-05 ("Add clog2
#                                       system call lowering"), a day too late
#                                       for the suite release in the image
#   an escaped instance name            module-name-escape.patch, below; not
#                                       upstream
#
# module-name-escape.patch: with --keep-hierarchy the plugin names each
# per-instance module after the instance's hierarchical path, and slang writes
# that path the way SystemVerilog source would -- an escaped segment as
# "\name ", terminating space included.  yosys then refuses the module name
# for containing a space.  The patch takes the escape syntax back out; an
# escaped name cannot contain whitespace, so the first space is exactly its
# terminator.
#
# case-coverage-set.patch: the latch check on a plain always @(...) asks, per
# case statement, which selector values the items leave unclaimed, and the
# plugin answered with Yosys's BitPatternPool, which keeps them as cubes and
# splits a cube per free bit for every constant taken out.  Generated
# interconnect RTL decodes its registers as one-hot cases -- a 608-bit
# selector, 608 constant items and a default -- and one file with a few dozen
# of those took the plugin ~9 hours and 38 GB.  The patch keeps the values
# taken in a set while every item is a fully defined constant, which answers
# exactly what the pool would, and hands over to a real BitPatternPool at the
# first item with an x/z/? bit.  The same block of interconnect RTL: 7 s and
# 1 GB.  The netlist is byte-identical to the unpatched plugin's on latch and
# no-latch cases of every shape (full, partial, duplicate items, casez
# wildcards, constants then a wildcard, constant selector bits, nested).
#
# ternary-async-load.patch: an asynchronous reset written as an assignment of
# a ?: expression,
#
#     always_ff @(posedge clk or negedge rst_n) q <= !rst_n ? '0 : d;
#
# was refused ("simple if-else pattern expected in modeling an asynchronous
# load"), and the only way past it was a rewrite of the RTL.  The plugin
# recognises an async load only as one if/else statement; upstream still does
# (checked at 14669ea, 2026-12-08).  The patch builds that if/else from the
# assignment -- the ?:'s left operand under its condition, the right under
# else -- for one assignment, or a list of them that all test the same signal
# with the same polarity; a nested ?: becomes the next load.  It runs only
# where the plugin would otherwise have raised that error, so a design that
# elaborated before elaborates exactly as before.  Proven equivalent to the
# hand-written if/else (yosys sat -tempinduct on the elaborated flops) for a
# single assignment, a width-extended reset value, a list of three under one
# reset, and positive-polarity resets on part selects; a list that tests two
# different resets is still refused.
#
# elab-system-task.patch: an elaboration-time $info or $warning at module item
# level -- a generate-if that reports which configuration it took -- stopped
# elaboration with "Feature unimplemented ... AST kind ElabSystemTask": the
# netlist builder has no handler for the symbol and falls through to its
# catch-all.  slang has already evaluated the task and printed the message (a
# note for $info, a warning for $warning), so the patch drops those two and
# nothing else; the netlist is byte-identical to the same RTL without the task
# lines.  $error and $fatal are left alone: slang reports them as errors and
# the build fails before the netlist is built ("Build failed: 1 error"), and an
# untaken generate branch's $fatal is never elaborated.  Upstream has no
# handler either (checked at 14669ea, 2026-12-08).
#
# One upstream change is NOT backwards compatible: --ignore-unknown-modules is
# gone, and an instantiated module with no definition is an error.
# hier_synthesis probes for that and stops passing it.
#
# The pin is deliberate.  A rebuild must give the same plugin, and upstream
# moves fast.  Move REV on purpose, rebuild, and rerun a design you know.
set -euo pipefail

REV=988b9c6fec796ea3b4656d439757959161f8db26     # 2026-10-07, slang v12.0
URL=https://github.com/povik/yosys-slang.git

here=$(cd "$(dirname "$0")" && pwd)
out=$(mkdir -p "${1:-$here}" && cd "${1:-$here}" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# The suite's yosys-config, so the plugin is built against 0.64.
export PATH=/opt/oss-cad-suite/bin:$PATH
yosys-config --cxxflags | grep -q 'YOSYS_MINOR=64' || {
  echo "build_plugin: yosys-config is not the OSS CAD Suite 0.64 one; run this in the image" >&2
  exit 1
}

git clone -q "$URL" "$work/src"
cd "$work/src"
git checkout -q "$REV"
git submodule update -q --init --recursive
for p in "$here"/*.patch; do
  git apply "$p"
  echo "build_plugin: applied $(basename "$p")"
done

# The plugin wants CMake 3.28; ubuntu 22.04 has 3.22.  pip's wheel is a
# self-contained binary, so it goes in the scratch directory and nowhere else.
cmake=cmake
if ! cmake --version 2>/dev/null | awk 'NR==1{split($3,v,"."); exit !(v[1]>3 || (v[1]==3 && v[2]>=28))}'; then
  python3 -m pip install -q --target "$work/pycmake" 'cmake>=3.28,<4'
  cmake="$work/pycmake/cmake/data/bin/cmake"
fi

# g++, not the clang++ yosys-config names: the image has no clang, and the
# suite's yosys links the system libstdc++, so the ABI matches.
"$cmake" -S . -B build -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_CXX_COMPILER=g++ -DCMAKE_C_COMPILER=gcc > "$work/cmake.log" 2>&1 \
  || { cat "$work/cmake.log"; exit 1; }
make -C build -j"$(nproc)" > "$work/build.log" 2>&1 \
  || { tail -40 "$work/build.log"; exit 1; }

# Loads, elaborates, and is the plugin it claims to be: the escaped instance
# name is the one thing the suite's plugin cannot do.
cat > "$work/probe.sv" <<'EOF'
module leaf (input a, output y); assign y = ~a; endmodule
module top (input a, output y); leaf \u_leaf[0] (.a(a), .y(y)); endmodule
EOF
yosys -q -m build/slang.so -p "read_slang $work/probe.sv --top top --keep-hierarchy" \
  || { echo "build_plugin: the plugin built but failed its smoke test" >&2; exit 1; }
# ...and an async reset written as ?: elaborates to an async-load flop.
cat > "$work/aload.sv" <<'EOF'
module top (input clk, rst_n, input [3:0] d, output logic [3:0] q);
  always_ff @(posedge clk or negedge rst_n) q <= !rst_n ? '0 : d;
endmodule
EOF
yosys -q -m build/slang.so -p "read_slang $work/aload.sv --top top; proc; select -assert-count 1 t:\$aldff t:\$adff" \
  || { echo "build_plugin: the plugin built but cannot elaborate a ?: async reset" >&2; exit 1; }
# ...and a wide one-hot case decodes in seconds.  The unpatched latch check
# takes 172 s on this 384-bit one (28 s at 256 bits, over 15 minutes at 608); patched,
# under a second.
python3 - "$work/onehot.sv" <<'EOF'
import sys
n = 384
items = "\n".join(f"    {n}'d1 << {i} : y = 9'd{i};" for i in range(n))
open(sys.argv[1], "w").write(f"module top (input [{n-1}:0] s, output reg [8:0] y);\n"
    f"  always @(s) case (s)\n{items}\n    default : y = 9'd0;\n  endcase\nendmodule\n")
EOF
timeout 60 yosys -q -m build/slang.so -p "read_slang $work/onehot.sv --top top" \
  || { echo "build_plugin: the plugin built but a 384-way one-hot case took over a minute" >&2; exit 1; }

# ...and an elaboration-time $info in a generate-if is a message, not an error.
cat > "$work/elabtask.sv" <<'EOF'
module top #(parameter W = 4) (input [W-1:0] a, output [W-1:0] y);
  if (W > 2) begin : g $info("W=%0d", W); end
  assign y = ~a;
endmodule
EOF
yosys -q -m build/slang.so -p "read_slang $work/elabtask.sv --top top" \
  || { echo "build_plugin: the plugin built but refuses an elaboration-time \$info" >&2; exit 1; }

cp build/slang.so "$out/slang.so.part"
mv "$out/slang.so.part" "$out/slang.so"
echo "build_plugin: $out/slang.so (yosys-slang $(git rev-parse --short HEAD) + $(ls "$here"/*.patch | wc -l) patch(es))"

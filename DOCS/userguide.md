# Electron User Guide

**Electron** is an open-source ASIC place-and-route suite for hierarchical
designs. It is licensed under AGPL-3.0, runs in a reproducible container, and
is built around the idea that a large design's module hierarchy is a physical
design asset — not an obstacle to be flattened away.

**Maintained by Rajeev Srivastava** — rajeev.srivastava@gmail.com
Contributions and bug reports are welcome via the GitHub issue tracker.

---

## Contents

1. [What electron does](#1-what-electron-does)
2. [How it differs from other open-source PnR tools](#2-how-it-differs-from-other-open-source-pnr-tools)
3. [Architecture overview](#3-architecture-overview)
4. [Getting started](#4-getting-started)
5. [The flat flow](#5-the-flat-flow)
6. [The hierarchical flow](#6-the-hierarchical-flow)
7. [Synthesis — flat and hierarchical](#7-synthesis--flat-and-hierarchical)
8. [Legalization](#8-legalization)
9. [Timing and analytics — Photon STA](#9-timing-and-analytics--photon-sta)
10. [Clock Tree Synthesis — CTS *(coming soon)*](#10-clock-tree-synthesis--cts-coming-soon)
11. [Prism — interactive timing debugger *(coming soon)*](#11-prism--interactive-timing-debugger-coming-soon)
12. [Exploration and learning tools](#12-exploration-and-learning-tools)
13. [Command reference](#13-command-reference)
14. [3RDBIN utility reference](#14-3rdbin-utility-reference)

---

## 1. What electron does

Electron takes a gate-level Verilog netlist and a technology library (LEF + liberty)
and produces a placed, legalized design written as DEF. It can drive qrouter for
detail routing. The same suite also drives synthesis via yosys-slang, so the
complete RTL-to-routed-DEF flow runs from inside one tool.

Three executables are built from the same source:

| executable | purpose |
|---|---|
| `electron` | flat flow — one design, all cells at once |
| `electron_hier` | hierarchical flow — places blocks into their parent |
| `electron_proto` | prototyping flow — rapid exploration without full detail |

All three accept Tcl scripts, have an interactive prompt, and optionally open a
Tk GUI. All three run identically inside the container.

---

## 2. How it differs from other open-source PnR tools

### The hierarchy problem

Modern designs are hierarchical by necessity. A 2 million-cell block is built
from hundreds of named sub-blocks; the physical design intent lives in those
names and boundaries. A tool that flattens to a sea of cells discards that
information and forces the placer to rediscover structure it already had.

Electron keeps the hierarchy. `hier_place` arranges sub-blocks inside their
parent's floorplan, then descends. The placer works with blocks of understandable
size at every level of the tree; it never sees the full 2 million cells at once.

### Comparison with OpenROAD

OpenROAD (via the OpenROAD-flow-scripts) is the most widely used open-source PnR
flow. It is excellent at what it was designed for: pushing a fully-flattened
netlist through a mature optimization pipeline (RePlAce → OpenDP → TritonCTS →
FastRoute → TritonRoute). Electron does something different.

| capability | OpenROAD | electron |
|---|---|---|
| Placement model | Flat (RePlAce / global + OpenDP / detail) | Hierarchical first, flat legalization after |
| Hierarchy in placement | Not preserved | First-class: `hier_place` arranges blocks into parent |
| Synthesis for PnR | Flattened by default | `hier_synthesis` preserves hierarchy for `hier_place` |
| Latch mapping | Manual (no native liberty latch map) | `liberty_latchmap` auto-generates from liberty's `latch()` groups |
| Long add-chain rebalancing | Not present | Auto-detected; compressor-tree insertion (depth: 1,900 → 97 stages) |
| Knowledge base | Not present | `plan_place`, `synth_trials`, `synth_features` KB |
| PPA beam search | Not present | `ppa_booster` — multi-stage beam search with user-editable strategies |
| Analytics integration | Separate Python scripts | Photon STA + pyspark Spark analytics, arc store, `wiremodel.sca` |
| Container / reproducibility | Build-from-source (complex) | Pre-built `.sif`, single `apptainer exec` to run anything |
| License | BSD-3 (mixed) | AGPL-3.0 |

### Why hierarchy changes everything for large designs

A single yosys run on a design with 119,351 module instances does not finish —
it optimises the same one-cell wrapper 35,968 times. Those 119,351 instances are
111 distinct structures. `hier_synthesis` extracts the distinct levels, synthesises
each once (deepest first), and reads each level's children as blackboxes:
2,441,344 cells in 258 seconds where the flat run would not terminate.

After that synthesis, `hier_place` can place the design block by block, using
the hierarchy that survived synthesis as the unit of physical planning.
OpenROAD's yosys front-end flattens the same design before placement begins.

### Legalization

Electron's `legalize_flat` is a Perl implementation of the Abacus algorithm.
It produces **zero overlaps** and handles multi-row cells correctly by placing
tall cells first and cutting the rows around them. An independent external DEF
sweep confirms this every time the test suite runs.

### Determinism and reproducibility

Electron pins hash randomization (`PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0`) for
comparison runs and documents exactly where nondeterminism lives and where it
does not. `hier_place_all` and `legalize_flat` are deterministic. The flat
placer upstream of legalization is not (mean legalization displacement varies
~0.1 µm between runs); that is documented and mitigated, not hidden.

---

## 3. Architecture overview

```
RTL (SystemVerilog / Verilog)
  │
  ▼  hier_synthesis
Hierarchical netlist (.v.gz)
  │
  ▼  read_verilog, elaborate
   ┌─────────────────────────────────────────────┐
   │  electron_hier                              │
   │                                             │
   │  edit_module → hier_place → commit_module  │
   │  (top down, one level at a time)            │
   │                       │                     │
   │                   hier2flat                 │
   └─────────────────────────────────────────────┘
  │
  ▼  place_flat_design
Global placement (force-directed + scipy)
  │
  ▼  legalize_flat
Abacus legalization — zero overlaps
  │
  ▼  improve_congestion
Congestion-aware refinement
  │
  ▼  write_def → qrouter → routed DEF
  │
  ▼  Photon STA (pyspark)
Timing, power, path analysis
```

### Three tool modes

```
electron       --nogui --cleanlog --nolog -f flat_flow.tcl
electron_hier  --nogui --cleanlog --nolog -f hier_flow.tcl
electron_proto --nogui --cleanlog --nolog -f proto_flow.tcl
```

### The container

Everything — synthesis, placement, legalization, checking — runs in one
Apptainer image (`INSTALL/podman/pysparkpp.sif`). The image carries:

- yosys 0.64 (OSS CAD Suite 2026-05-05) with the slang plugin
- qrouter for detail routing
- spark-shell and photon.jar for analytics
- Python 3.10 with scipy, numpy for the placers

```bash
apptainer exec \
  --bind /tech:/tech --bind /proj_pd:/proj_pd \
  --bind /home/$USER:/home/$USER \
  INSTALL/podman/pysparkpp.sif \
  bash -c 'cd <workarea> && PATH=/usr/bin:$PATH <repo>/electron --nogui --cleanlog --nolog -f run.tcl'
```

**Use `bash -c`, not `bash -lc`.** A login shell sources `~/.bashrc` through
the bound home directory; that can shadow `/usr/bin/python3` with a miniconda
build that has no scipy, killing the placers silently.

---

## 4. Getting started

### Prerequisites

- Apptainer (formerly Singularity) on the host
- The `.sif` image at `INSTALL/podman/pysparkpp.sif`

### Build

```bash
git clone <repo> electron
cd electron
git config core.hooksPath INSTALL/hooks   # enable pre-push check
make                                        # builds electron, electron_hier, electron_proto
make check                                  # check-load + check-host (~15 seconds)
```

`make check-load` loads all three tools inside the container and reports which
file fails if any does. `make app` opens an interactive shell in the image.

### A minimal flat run

```tcl
# run.tcl
read_config_file -config /efs/pdk/library.config \
    -foundry nangate -technode 45nm -layer 10
read_verilog -v design.vg
set TOP_MODULE design
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 70
set_floorplan
place_flat_design
legalize_flat
write_def -output placed.def --overwrite
```

```bash
apptainer exec INSTALL/podman/pysparkpp.sif \
  bash -c 'cd /work && PATH=/usr/bin:$PATH electron/electron --nogui --nolog -f run.tcl'
```

---

## 5. The flat flow

The flat flow places all cells in one pass. It is the right choice for designs
under ~200k cells, quick experiments, and designs without meaningful hierarchy.

### Key commands

| step | command |
|---|---|
| Load PDK | `read_config_file -config <config> -foundry <f> -technode <n> -layer <l>` |
| Load netlist | `read_verilog -v design.vg` |
| Elaborate | `elaborate` |
| Floorplan | `set_floorplan_parameters -ASPECT_RATIO <r> -UTILIZATION <pct>` then `set_floorplan` |
| Power grid | `add_power_grid` |
| Placement | `place_flat_design` |
| Legalization | `legalize_flat` |
| Congestion | `improve_congestion` |
| Write | `write_def -output design.def --overwrite` |

### Cell families

When the PDK has more than one cell family (different site heights, different
track pitches), specify which family to use at load time:

```tcl
read_config_file -config library.config -foundry <fab> -technode <node> \
    -layer <n> -cell_family <name>
```

Without `-cell_family`, electron derives row height from the smallest CORE site
across all loaded LEFs. With multiple families that is wrong in a way that makes
`legalize_flat` 30× slower and leaves thousands of overlapping cells.

---

## 6. The hierarchical flow

The hierarchical flow is electron's distinguishing feature. It places
sub-blocks into their parent context, one level at a time, top down. The
result is a placed hierarchy that reflects the design's functional structure.

### The loop

```
edit_module --top      ← open the top-level pseudo model
hier_place ...         ← arrange sub-blocks (force-directed)
commit_module --physical_only  ← write placement back to flat database
↓  (repeat for each child, in dependency order)
hier2flat --physical   ← expand hierarchy to flat cells when done
place_flat_design      ← place any remaining unplaced standard cells
legalize_flat          ← Abacus
```

`hier_place_all` drives this loop automatically:

```tcl
read_config_file -config library.config -foundry <fab> -technode <node> -layer <n>
read_verilog -v design.vg
set TOP_MODULE design
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 70
set_floorplan
hier_place_all
write_def -output placed.def --overwrite
```

### Why the order matters

`dbfTstgenEditModule(M)` deletes the pseudo model of M **and all hierarchical
children of M** before reloading. A child's size comes from its parent's
committed floorplan. The order is therefore strict:

1. Open parent with `edit_module`
2. Place it with `hier_place`
3. Commit it with `commit_module --physical_only`
4. Only then open a child

Reopening an ancestor mid-walk loses all children below it.

### Port placement

Ports are placed alongside blocks. `hier_place -kinds INST,PORT` places both.
Port locations on the pseudo boundary feed through `commit_module` →
`hier2flat` → `PORTS_ALREADY` for the flat flow's `write_def`.

### Block arrangement exploration

`3RDBIN/hier_place_sweep` sweeps the seed and other control axes and reports
the Pareto front (overlap vs. HPWL). `hier_place` is deterministic for a given
seed; a sweep of four seeds on a 16-block tile showed a 2.5× range in overlap
and 8% in HPWL, with the two trading against each other.

### Timing-driven block layout: `-block_pairs`

```
# on the Photon server of a placed design:
blockpairs <prefix>.blockpairs.tsv
# then:
hier_place_all ... --legalize_blocks -block_pairs <prefix>.blockpairs.tsv
```

Photon's `blockpairs` charges every failing endpoint's TNS to the place its
registers' hierarchies part: per parent, the pair of children holding the two
ends (or the parent's own logic `*`, a port, or registers beyond it,
`(out)`), with the registers' weighted centres. `-block_pairs` hands each
module's rows to `3RDBIN/block_legalize` as `PAIR` and `PULL` lines (it
implies `--legalize_blocks`):

- two children: the distance between their centres is priced in the
  legalizer's linear program, weighted by the TNS between them;
- a child and the parent's own logic: a pair with the own-logic region if the
  module keeps one (`*` in `-block_targets`), else a pull toward those
  registers; a port or `(out)`: a pull toward them, the point moved into the
  module's own frame;
- the weights are scaled to `--pair_weight` (default 4) times the blocks'
  target weights, so the block pass's positions, or a plan's, only break
  ties;
- the search changes a relation the program prices highest, and swaps a timed
  block with one near its partner (two blocks across a ring cannot meet one
  relation at a time), keeping a change only if the price falls.

The legalizer's summary ends `timing: <pairs>, <pulls>, weighted distance
<at the targets> -> <after>`. On a 2 x 2 of multipliers a heavy diagonal pair
ends side by side (88 um -> 36 um apart); a module with no rows, and a run
without `-block_pairs`, are laid out as before, byte for byte. The pulls'
points come from the placement the table was timed on: re-time after a large
change.

`blockpairs -through` (a Photon that has it) adds the pairs a path *crosses*
between, not only its two registers' blocks: under the deepest module holding
every logic cell of the path, each hop from one child to another is charged
its share of the path's wire delay. A path that starts and ends in block A
but runs through block B on the way -- a decode across the die and back -- is
invisible to the register pairs (A to A) and is an A-B row here. Such rows
carry `kind` = `through` (the others `regs`); `-block_pairs` treats both
alike and INFO 142 reports the weight of each kind.

---

## 7. Synthesis — flat and hierarchical

### Flat synthesis

```tcl
read_library_config -config library.config -foundry <fab> -technode <node> -layer <n>
get_std_cell_libs -vt rvt -corner tt --first --set
synthesize -rtl design.sv -top design -out design.vg
```

`synthesize` calls yosys with `--keep-hierarchy` disabled. One yosys run, one
flat netlist. Right for a small design or when hierarchy does not matter.

### Hierarchical synthesis

`hier_synthesis` is the front end for `hier_place`. It keeps hierarchy, deduplicates
instances, and synthesises each distinct module once:

```tcl
hier_synthesis \
    -rtl design.sv -top design \
    -config library.config -foundry <fab> -technode <node> -layer <n> \
    -out synth/ -netlist design.vg.gz --read \
    -flatten_below 2000 -jobs 10
```

**What it does internally:**

1. Reads the RTL with the slang plugin under `--keep-hierarchy`, producing one
   module per instance.
2. Deduplicates: 119,351 instances → 111 distinct structures.
3. Ranks by depth (leaves first).
4. Synthesises each distinct module once, with its children read as blackboxes
   (`read_verilog -lib`), so the result is a hierarchical netlist.
5. Verifies each mapped module with yosys's `equiv` pass.

**`-flatten_below <cells>`:** A module boundary is a wall abc cannot optimise
across. Modules with fewer than `<cells>` in their subtree are absorbed into
their parent before synthesis. The measured trade:

- Absorbing a 180-cell wrapper on a critical path → 0.4 ns timing improvement
- Absorbing a wide, shallow module with 1,600 cells → 1.6% cell reduction (inside noise)
- Setting `-flatten_below 2000` on an 111-module design: 2,441,344 cells in 258 s

### The slang plugin

`hier_synthesis` uses electron's own slang build, not the OSS CAD Suite default.
Electron's build includes patches for constructs the upstream plugin cannot handle:

- `$clog2` of a procedural variable
- Escaped instance names under `--keep-hierarchy`
- Async resets written as ternary expressions (lowered to `if/else`)
- One-hot case-coverage check in quartic time (replaced with a set — seconds
  instead of hours on a 608-bit one-hot decode)

Build the plugin: `make slang-plugin` (about 3 minutes, inside the container).

### Latch mapping

Yosys has no native latch equivalent of `dfflibmap`. A latch in the RTL becomes
`$_DLATCH_`, which dfflibmap ignores, abc ignores, and yosys writes to the
netlist as a yosys internal cell — every pass reports success while the netlist
is unmappable.

`3RDBIN/liberty_latchmap` reads the liberty's `latch()` groups and builds a
yosys techmap that maps `$_DLATCH_` to real library cells. `hier_synthesis`
runs it automatically.

### Long add-chain rebalancing

A popcount written as a loop unrolls into one adder per iteration, chained:
a 2,048-bit popcount came out 1,900 gate levels deep. abc does not rebalance
it. `yosys_bottom_up` probes each module for chains of 8 or more addends and
merges them into a compressor tree: 1,900 levels → 97, with no change to
modules that have no chain.

### RTL patching

RTL that the slang plugin still cannot read goes through `hier_synthesis -patch
<rules.py>` (`3RDBIN/rtl_patch`): rewrites in copies, never the original RTL.
A rule that no longer matches is an error, not a silent no-op.

---

## 8. Legalization

`legalize_flat` is an implementation of the Abacus algorithm. It produces
**zero overlaps** in every configuration, including designs with multi-row cells.

```tcl
legalize_flat                   # basic: legal placement, minimum displacement
legalize_flat --pin_spread      # pad cells in dense tiles before legalizing
```

### Zero overlaps, guaranteed

Multi-row cells are placed first; the rows above each one are cut before
single-height cells fill in. An independent 2D rectangle sweep of the written
DEF confirms zero overlaps after every test run. Check in integer DBU, not
microns — a float comparison against the row boundary invents a phantom overlap
at every row.

### `--pin_spread`: the routability flag

When the problem is routability (too many signal pins in one tile), not legality:

- Counts signal pins per 5 µm tile on the legal placement
- Pads cells in tiles above a threshold, opening routing channels
- Runs Abacus a second time on the padded placement
- Falls back to the unpadded result if any cell is left without a row

On the Nangate testcase: worst tile 111 → 94 pins (−15%) for 3.1% extra
wirelength. On a 4×4 matrix block: two-thirds of the tiles over 80 pins
eliminated for 4.9% wirelength. These numbers come from an independent DEF
sweep, not from the command's own report.

### Stray cells: `place_stray_cells`, before legalizing

`hier_place_all` places a module's cells inside the module's box. A cell
whose driver and loads are all outside the module ends up somewhere between
the module's pins, which can be far from the route its net takes. Feedthrough
assign buffers (`bt_assign_buf_N`, the ones `merge_assign_nets` keeps because
they join two ports) are the common case. place_opt then builds repeaters
around such a cell, and after that nothing moves it back.

Run `place_stray_cells` between `hier_place_all` and `legalize_flat`:

```tcl
hier_place_all ...
place_stray_cells -min_um 40 -report stray.tsv   # move the strays back onto their route
legalize_flat
place_stray_cells -min_um 40 --report_only       # the off-route count after legalizing
```

- **Where a cell belongs:** for each of the cell's nets, take the box of the
  net's other pins. The cell's region runs between the medians of those
  boxes' edges, in x and in y.
- **What counts as a stray:** a combinational cell `-min_um` or more from that
  region. Flops and latches only with `-flops`.
- **The move:** to the nearest point of the region. A target inside a macro is
  pushed to the macro's edge.
- **Later rounds** catch the neighbours a move left off route.
- **The report:** how many cells are off route, how many of those are assign
  buffers, the wire, and the ten worst.

On vedic_16x16, 59 cells were 5 µm or more off route, the worst 44 µm, and all
59 were back on route after it. After `legalize_flat`: 188 strays against the
control's 206, and 27.1 against 27.4 mm of wire. `legalize_flat` makes strays of
its own as it removes overlaps, which is why the count after it is worth
printing.

### `--spread`: use with caution

The density spread pass retargets cells to neighboring bins. On the Nangate
testcase it triples unrouted nets (77–98 → 523–544) with no area or timing
benefit, because a move here sends a cell to the centre of a neighboring bin
with no knowledge of what that cell drives. Enable it only when pass 2 of
legalization reports cells with no row at all.

---

## 9. Timing and analytics — Photon STA

> **Note:** Photon STA and the pyspark analytics stack are **not yet open
> source**. They are under active development and will be published when
> production-ready. The interfaces described here — arc store format,
> `library.config` keys, `modscore` TSV — are stable and are what the open
> electron tools already consume.

Photon is electron's static timing analysis engine. It runs in pyspark (Apache
Spark + Scala), reads a compact arc store generated from the liberty files, and
analyses the placed design's timing graph. Because it runs on Spark, it scales
from a laptop to a cluster without code changes — the same analysis that takes
20 minutes on a workstation runs in 90 seconds on a 16-node cluster.

### How Photon relates to electron

Electron handles the physical database — LEF/DEF, floorplan, placement,
legalization, the netlist. Photon handles timing: it reads the placed design's
wires and cells, models delay from the arc store and wire RC, and returns
analysis results that drive electron's optimization commands.

The two communicate through:

- **sgraph** — a timing graph written by electron's `write_sgraph`, consumed
  by Photon's server
- **modscore TSV** — per-module timing rolled up through the hierarchy, written
  by Photon and read by `synth_trials`, `plan_place`, and `ppa_booster`
- **ECO TSV** — placement and connectivity changes written by Photon (sizing,
  repeater insertion, CTS), read back by electron's `apply_eco`

### Arc store setup

The arc store is generated once per PDK and reused across all designs:

```bash
# Generate from library.config — Spark-parallel over all liberty files
# Runs in the container; writes Parquet to sta-arc-store in library.config
spark-shell --jars photon.jar -i run_arcs.sca
```

`run_arcs.sca` calls `pathsFromConfig(config, foundry, node, layer)` to read
liberty paths from `library.config`, then `convert(paths, outDir)` to write
the arc store. The result is partitioned Parquet — fast random access by cell
name and corner, readable by any Spark or pandas session.

### Key Photon analysis engines

| engine | what it does |
|---|---|
| `place_opt` | Pre-route timing estimate: predicts where repeaters will be needed and what sizing the router will require. The placement-driven prediction uses the wire RC model and the arc store to estimate WNS and TNS without routing. |
| `modscore` | Per-module timing scorecard: WNS, TNS, failing endpoints, cells on failing paths, wire demand/supply, and the percentage of routing tiles over track capacity. Rolled up through the hierarchy — a module's score includes everything below it. |
| `analyze` | Root-cause analysis of failing modules: classifies each failure as logic-limited (fails even with zero wire) or wire-limited (placement is the problem), and names the actions (dissolve, grow, re-place) that have historically helped. |
| `blame` | Charges failing TNS to the module whose wire caused it. Separates placement debt (long wires through congested tiles) from logic debt (gates on the critical path with no wire). |
| `size` | Gate sizing on the timing graph: picks cell drive strengths to close timing, respecting the arc store's available sizes and the placement's congestion map. |
| `repeat` | Repeater insertion: places buffer trees for long nets, writes the insertion as an ECO TSV that `apply_eco` reads back into the DEF. |
| `wireplan` | Wire planning: estimates the routing demand of a hierarchical placement before routing, identifies congestion hotspots, and feeds back to `improve_congestion`. |
| `wiremodel` | RC wire model: computes resistance and capacitance per net from the arc store and the wire geometry, using per-layer values from `library.config`. |

### Using modscore for synthesis decisions

Each synthesis variant is judged by what `place_opt` and congestion make of it,
not by the synthesis log — the synthesis log reports cells, not slack.
`3RDBIN/synth_trials` records before/after modscore for each tried method and
fits decision stumps from the accumulated data: "this method helps when
`rtl_pmux_bits > 500`".

### Wire model

`wiremodel.sca` computes RC for each net from the arc store and the placement.
Wire resistance and capacitance are configured per PDK in `library.config`:

```json
"wire_resistance_per_micron": 0.1063,
"wire_capacitance_per_micron": 6.63e-16
```

### SLEF and SLIB

Pyspark loads the cell library in two compact formats:

- **SLEF**: one line per cell with function classification (INV, BUF, DFF, LATCH,
  ICG, DECAP, FILLER, …) — generated by `python/lef2slef.py`
- **SLIB**: compressed timing summary — generated by `python/final_liberty_to_slib.py`

Both are configured in `library.config` under `std-cell-slefs` and `std-cell-slibs`.

---

## 10. Clock Tree Synthesis — CTS *(coming soon)*

> **CTS is not yet open source.** It is under active development and will be
> published as part of the pyspark release. The description below reflects the
> design and interface that the open electron tools are already built to consume.

### What it does

CTS builds a balanced, hierarchy-aware clock buffer tree for a placed design
and delivers it back to electron as an ECO — no re-placement, no manual
buffer insertion. It is designed to work directly with the sgraph and DEF that
electron's existing commands already produce.

### Algorithm

CTS operates in three levels, matching electron's own hierarchy:

1. **Outer tile level** — groups all flip-flop clock sinks by their containing
   top-level block. Inserts a root buffer per block, targeting equal wire load
   to each.

2. **Inner tile level** — within each block, groups sinks by sub-module. Builds
   a balanced M-ary tree per module, using the module's placed bounding box as
   the geometric guide.

3. **Leaf level** — within each module, applies recursive geometric bisection:
   sort sinks along the longer bounding-box axis, split into groups of at most
   `max_fanout`, recurse until each group fits one buffer.

Drive strengths are assigned from the liberty's available clock buffer cells
based on actual fanout at each node.

### Input and output

**Input:** a placed sgraph (from `write_sgraph`) and the placed DEF.

**Output:** an ECO TSV with three record types:

| record | meaning |
|---|---|
| `BUF` | create a buffer instance and its output net |
| `CONN input` | connect the buffer's input to its parent net |
| `CONN pin` | reconnect each FF/clock pin from the original net to the leaf net |

Electron's `apply_eco` reads this TSV and updates the DEF and netlist in one
pass — no re-elaboration required.

### Post-ECO skew measurement

After `apply_eco`, Photon STA measures skew at each register group and reports:

- clock arrival at each leaf buffer output
- skew between the earliest and latest arrival in each clock domain
- the worst-case path from clock root to register clock pin

### Integration into the full flow

```tcl
# After placement and legalization:
write_sgraph -out placed.sgraph

# CTS (runs in pyspark / Photon):
# spark-shell --jars photon.jar -i cts_run.sca
#   cts_run.sca: build tree, write eco.tsv

# Back in electron:
apply_eco -eco eco.tsv
write_def -output post_cts.def --overwrite
```

---

## 11. Prism — interactive timing debugger *(coming soon)*

> **Prism is not yet open source.** It is under active development and will be
> published as part of the pyspark / Photon release.

### What it does

Prism is a desktop GUI (PyQt5) that connects to a live Photon server and gives
an engineer an interactive window into the timing of a placed design. It is the
human-facing layer on top of Photon's analysis engines — the same information
that `modscore` and `analyze` report in TSV form, made navigable.

### Key views

**Failing endpoints panel**

Failing endpoints grouped by the registers they start and end on. Each group
shows aggregate TNS, the number of paths, and the dominant failure cause
(logic vs. wire). Click a group to expand to individual paths.

**Path detail**

A selected path shown stage by stage: each cell and net on the path, with its
own arrival time, required time, and slack. Clicking a cell opens its fan-in
and fan-out, its available drive-strength candidates from the liberty, and a
what-if resize: "if I upsize this cell, what does the path slack become?"

**Keep / undo / write ECO**

Changes made in the what-if panel (resizes, manual buffer insertions) can be
kept or discarded. When accepted, Prism writes them as an ECO TSV that
`apply_eco` in electron reads back into the DEF — the same format CTS uses.

**Whole-die heat maps**

Three overlapping views of the entire die:

| view | shows |
|---|---|
| `j_heat` | worst slack per tile — where timing is failing, spatially |
| `j_util` | placement utilization per tile — where cells are packed |
| `j_ep` | failing endpoints per tile — where the density of failures is |

**Module tree**

The design hierarchy with per-module statistics: cell count, area, bounding
box, worst slack, and failing endpoints. Selecting a module highlights it on
the die view. Search by cell name, net name, or module name — the result is
drawn on the die.

**Detour analysis**

For a selected cell, Prism shows its "detour": nets whose logical driver or
sink is far from the cell's placed location. High detour cells are candidates
for a re-place or a dissolve in `plan_place`.

### How it connects to electron

Prism communicates with Photon over the same client protocol that
`photon_debug.py` uses — every request goes through `photon_client` on a worker
thread, never on the UI thread. A newer request of the same kind (another path,
another bin size for the heat map) supersedes one still pending, so the UI
stays responsive while analyses run.

The placed sgraph written by electron's `write_sgraph` is the input. Prism
opens it, starts a Photon server, and is ready.

---

## 12. Exploration and learning tools

### `plan_place` — placement planning and knowledge base

`plan_place` is electron's planning and learning engine for hierarchical placement.
It opens a live electron session, runs Photon beside it, and explores changes
(module dissolves, block growth, port moves) on the live placement.

```bash
# Start a planning session
plan_place start <plan_dir> \
    --load run.tcl --netlist design.vg.gz --top design \
    --spec floorplan.spec --kb <knowledge_base_dir>

# Try dissolving a child module into its parent
plan_place try <plan_dir> ungroup parent_module child_module

# Explore changes automatically (finds the ones that beat the noise)
plan_place explore <plan_dir> --modules 2 --target 0.9

# Record good changes into the KB
plan_place save <plan_dir>

# Apply a KB to a new netlist (same tile, new RTL revision)
plan_place apply --kb <kb_dir> --netlist new.vg --top design --out <out_dir>
```

The KB (`place_actions.jsonl`, `place_plans.tsv`) is keyed by module fingerprint
— the same structural module on a different RTL revision gets the same plan
applied automatically. Changes that beat the measurement noise are kept; the
rest are discarded. The noise is measured with a control re-place of the
unchanged configuration.

**`plan_place level`** — the level-by-level walk:

```bash
plan_place start <plan_dir> ... --no_place --graph synth_opt.sgraph
plan_place level <plan_dir> top              # place and size the top level
plan_place level <plan_dir> sub_block        # then each child
plan_place save <plan_dir>                   # adopt the plans into the KB
```

Each `level` call records the timing impact of placing that module, with the
Photon server moved alongside it (`moveby`). Re-doing a level marks all levels
below it stale.

**`plan_place audit`** — blocks moved where the failing paths pull them:

```bash
plan_place audit <plan_dir> --level 3 --rounds 3 --per_round 2 --frac 0.5 \
    --min_coherence 0.5 --min_pull 10 [--skip '<glob>,<glob>'] [--screen_only]
```

Each round asks the Photon server for its placement audit of the design as it
stands, repeaters out: every failing path is *logic* (fails with no wire),
*far* (its ends too far apart), *compact* or *detour*, and every block cut at
`--level` has a **pull** (where its cells on failing paths want it, um) and a
**coherence** (0..1, how much those cells agree). A coherent block with a pull
of at least `--min_pull` um is moved `--frac` of the way, clamped inside its
parent, as a `-block_targets` patch line; a block's own-logic row moves its
`*` region. Each move is screened rigidly on the server (seconds), and the
best screened ones are tried with `try targets`: placed again, sized, kept only
past the control's noise. Torn blocks (low coherence) are listed in `status`
to reshape or split, never moved. The tables of every round stay in
`<plan_dir>/audit/`. Needs a session started with `-block_targets` (block
layouts); `--screen_only` audits, picks and screens without re-placing.
`--skip` leaves out startpoints the user rules out of scope; reset is not
skipped by default — time it through a multicycle in the SDC instead.

**`plan_place walk`** — every level planned, top down, a depth at a time:

```bash
plan_place start <plan_dir> ... --no_place --graph synth_opt.sgraph
plan_place walk <plan_dir> [--per_module 2] [--min_cells 20000] [--min_share 0.01] \
    [--wns_paths 50] [--wns_tol 0.002] [--screen N] [--hours H] [--skip '<glob>']
plan_place status <plan_dir>
```

`level` keeps the order `hier_place_all` needs — a parent placed and
committed before its children, since placing a module again re-places
everything under it — but decides nothing; `audit` decides, but at one cut of
the hierarchy. `walk` puts the two together:

0. Once, first: the top is placed twice with nothing changed. The two must
   give the same layout and the same timing, or the walk stops — a re-place
   that is not deterministic is a bug to find, not noise to measure. There is
   no control run after that.
1. A wave is every module whose parents are all done; the modules of a wave
   sit in different subtrees. Their levels are placed in one session command
   and timed once.
2. The wave's placement is diagnosed before anything moves. `blame` splits
   its TNS into logic — what fails with no wire at all, synthesis's to fix —
   and placement, and charges each wire to its owner: a pair of blocks in a
   module (`arrangement`), a block against the module's own logic
   (`own-vs-block`), or the cells of one region (`cells`). The
   `--wns_paths` worst endpoints' paths are followed stage by stage through
   the blocks. Both go into `walk/w<n>.diagnosis.json`.
3. The audit is cut one level below each module (one audit per depth), and
   only the moves of each module's own layout are kept — its child blocks
   and its own `*` region; a move the plan already holds is not offered
   again. A move whose block blame charges nothing, and that no worst path
   goes through, is dropped: its failing paths are not wire it owns. The rest
   are ranked by blame's charge (every copy of the module counted), the
   ones on worst paths first.
4. Every one is screened rigidly on the server (seconds each; `--screen N`
   caps it), and a screen counts if TNS improves, or if WNS does and TNS
   does not get worse. The best `--per_module` of each module are written
   into the targets together and the changed modules placed again — one
   re-place and one timing for the whole wave.
5. Each move is judged on the failing paths it was meant to fix: the audit's
   deficit on its block, in every copy, before and after. It is kept if that
   fell — or, for a move screened for WNS alone, if the die's WNS improved
   and those paths are no worse. If the wave left the die's TNS worse, or its
   WNS worse by more than `--wns_tol` ns, nothing is kept. A move not kept
   has its targets line put back and its module placed once more.
6. Each module's children are queued by the audit's deficit under them. A
   leaf, a child under `--min_cells` cells or under `--min_share` of the
   deficit keeps the placer's own arrangement and is listed in `status` as
   not walked.

A level is placed with the session's `--place_args` less `--unshare`
(`hier_place_all` refuses it with `-only`): the copies of a module share its
layout, as its targets lines do. `walk` stops at `--hours` and goes on from
there when run again. It tries no ungroups: a dissolve that loses cannot be
undone in the session. Each module is judged while the blocks below it are
still unplaced, so confirm a walked plan with a real place_opt before calling
it better — `verify`.

**`plan_place blocks`** — the block arrangement driven by Photon's timing,
pass after pass, from a placement:

```
plan_place blocks <plan_dir> [--passes 3] [--depth 8] [--blend 0.5] [--through] [--min_um 40] [--no_strays]
```

Each pass asks the server for `blockpairs` (timed on the placement as it
stands), places the whole hierarchy again with `--legalize_blocks -block_pairs
<that table>` (see *Timing-driven block layout*; module shapes kept, the
session's `--slice_blocks` dropped), runs `place_stray_cells`, and moves the
server to what electron placed (`write_moves -all`, then the moved cells
sized). Judged on Photon's TNS right after placement; it stops at the first
pass that does not improve it and names the best pass's table, which `make
place` takes as `-block_pairs`. The session and server are left at the last
pass, not the best.

`--blend` (default 0.5) gives each pass its own table plus that fraction of
the table the pass before used. A pass fixes the pairs it is shown, and the
next table, timed on the result, no longer lists them; on its own that table
lets them drift apart again and the passes swing (a 540k-cell tile: +22%, then
-4.9%). Blended, the fixed pairs keep part of their weight (+8.8% and +3.1%
after it). `--blend 0` is the pass's own table alone. `--through` asks for
`blockpairs -through` (above); rows are blended by kind, so a through row and
a regs row of the same two blocks stay two rows.

**`plan_place loop`** — the fast pass: plan from a placement, and pay for one
electron placement a pass:

```bash
plan_place start <plan_dir> ... --from <tile>/workarea/place
plan_place loop <plan_dir> [--screen 10] [--per_module 2] [--min_cells 20000] \
    [--min_share 0.01] [--wns_paths 50] [--wns_tol 0.002] [--congest_tol 0.05] \
    [--waves N] [--no_strays] [--min_um 40] [--skip '<glob>']
plan_place verify <plan_dir> --tile <tile dir> --base_from <the tile's place_opt LSF .out>
```

`walk` re-places every wave in the session, places a losing move back, and
places the top twice before it starts; on a 3.28M-cell tile that is an hour
before the first wave and about half an hour a wave, while everything Photon
does takes seconds. `loop` moves the waves onto the server:

1. Each module, top down, is **diagnosed** on the server: `diagnose -scope`
   traces the failing paths through its blocks once and runs every engine on
   that trace — the audit's pulls, blame's logic/placement split and charges,
   detour, block pairs, congestion, stray cells and glue — giving one ranked
   list of actions per block (`move` to fx, fy; `reshape`; `split`; `cells`).
2. The best `--screen` rows are **screened**: each applied as a moveby,
   timed, the congestion of the tiles it touches read, and undone.
3. The rows that gain TNS — or WNS without losing TNS — and do not push their
   tiles over `max(before, 1.0) + --congest_tol` are **applied**, best first,
   each kept only if the die got better with the ones before it in (a move
   may cost up to `--wns_tol` ns of WNS). At most `--per_module` block moves
   a module; `split` rows are listed, never moved. A `move` becomes the
   module's `-block_targets` line for that child; a `reshape` is reported
   (no targets column takes a stretch yet).
4. A child with `--min_share` of the die's placement blame (and
   `--min_cells` cells, and children of its own) is diagnosed in the next
   wave, against its moved parent.
5. **One placement**: the changed modules are placed again in one session
   command, parents first (`hier2flat` once, after the last), then
   `place_stray_cells` (unless `--no_strays`), and the server takes the
   placement as electron made it (`write_moves -all`).

The log reads start → predicted (the server's rigid moves) → placed. No
control run, no put-back: a move the placement does not bear out shows in the
placed number and in the next loop's diagnosis. `verify --base_from` takes the
tile's own `make place place_opt sta` output as the base and runs only the
plan, so a loop costs its waves (minutes), one placement and one place_opt.

**`plan_place verify`** — the plan judged by the flow, not the predictor:

```bash
plan_place verify <plan_dir> --tile <tile dir> [--base_targets <tsv> | --base_from <LSF .out>] [--make 'PLACE_JOBS=16']
plan_place verify <plan_dir> --report
plan_place stop <plan_dir> --verify <tile dir>      # the same, after stop
```

Every decision a plan makes rests on Photon's prediction: ideal repeaters,
sizing in a room place_opt does not have, and in a walk the blocks below each
module not placed yet. A plan once predicted +6.8% came out −0.7% through the
real place_opt. `verify` runs the plan's block targets, and the targets it
started from, each through the tile's own `make place place_opt sta`, as two
sibling tiles under `<plan_dir>/verify/{base,plan}`:

- the tile's `Makefile` (its includes made absolute) and `scripts/` are copied,
  and `workarea/synth` (and `floorplan`) linked — the same netlist, no
  synthesis;
- `BLOCK_TARGETS` is the only difference; both use the session's electron and
  Photon (`--tile_tools` for the tile's own);
- both go to LSF (`--queue`, `--cores`, `--mem`; an hour or more each on a
  large tile).

`--report` reads the two final Photon summaries and writes
`verify/verify.report`: WNS and TNS of each, the plan's TNS change through
place_opt against the change the session predicted, and whether the
prediction had the sign right. Under `--min_gain` (0.5%) it is no real
difference. A plan that dissolves instances or changes the floorplan spec is
refused, since `make place` takes neither as a knob. The baseline targets are
the file `start` was given; a plan started before that was recorded needs
`--base_targets`.

### `synth_trials` — learning synthesis methods

```bash
synth_trials record --kb <kb> --features <synth_features.tsv> \
    --module <m> --method area+pmux+areamap \
    --base base.modscore.tsv --trial trial.modscore.tsv \
    --control control.modscore.tsv
synth_trials rules --kb <kb> --metric tns
```

Each trial records the module's RTL features (register count, arithmetic bits,
mux structure) alongside the before/after modscore. `rules` fits decision stumps
from the accumulated data: "this method helps when `rtl_pmux_bits > 500`".

### `synth_features` — RTL characterization

```bash
synth_features --hs <synth_work>/hs --liberty slim.lib --out features.tsv
```

Characterizes each synthesised module: RTL structure (arithmetic, registers,
muxes, latches, port widths) and mapped netlist (cells, area, function class
distribution). The features are the input to `synth_trials` learning.

### `ppa_booster` — PPA beam search

`ppa_booster` explores the PPA space for a block by beam-searching through
synthesis variants, floorplan shapes, hierarchical arrangements, and placement
parameters, then iterating on failing paths.

```bash
ppa_booster init <workdir> \
    --rtl design.sv --top design \
    --config library.config --foundry <fab> --technode <node> --layer <n> \
    --objective "80/15/5"      # freq / power / area weights
    --beam 4 --jobs 4

ppa_booster run <workdir>      # all stages
ppa_booster status <workdir>   # Pareto front + ranked results
ppa_booster teach <workdir> --strategy adjacent_hot_pair \
    --note "placing hot pairs with shared edge saved 0.2 ns on this tile"
ppa_booster rules <workdir> --metric timing
```

Strategies live in `<workdir>/strategies.py` (copied from
`CONFIG/ppa_strategies.py` at init time). Each strategy is a plain Python dict
with a trigger lambda and a description. Add new heuristics by editing the file.
`rules` ranks them by their observed correlation with PPA improvement.

### `hier_place_sweep` — block arrangement sweep

```bash
hier_place_sweep \
    --nodefile top.pseudo.nodefile \
    --edges top.pseudo.txt \
    --axis seed=1,2,3,4 \
    --axis settle=0,400 \
    --jobs 8
```

`hier_place` is deterministic for a given seed, so one run per configuration
is the whole cost. The sweep reports the Pareto front of overlap vs. HPWL.
Four seeds on a 16-block design showed a 2.5× range in overlap and 8% in HPWL.

---

## 13. Command reference

Every command takes `-h` for its own help. This table is a map, not a manual.

### I/O and setup

| command | description |
|---|---|
| `read_config_file` | load PDK: tech LEF, cell LEFs, row setup |
| `read_library_config` | record liberty paths (for synthesis) |
| `get_std_cell_libs` | pick liberty by VT and corner; set for synthesis |
| `read_verilog` | read a gate-level netlist |
| `elaborate` | build the design databases from the loaded netlist |
| `read_def` | read a placed DEF into the flat database |
| `write_def` | write the flat design as DEF |
| `write_verilog` | write the netlist back to Verilog |
| `write_sdc` | write timing constraints |

### Floorplan

| command | description |
|---|---|
| `set_floorplan_parameters` | aspect ratio, utilization |
| `set_floorplan` | create the die area and placement rows |
| `add_power_grid` | power and ground stripes and rings |
| `create_rows` | create rows explicitly |
| `update_hier_floorplan_loc` | move a module's floorplan location |

### Hierarchical flow

| command | description |
|---|---|
| `edit_module` | open a module's pseudo model |
| `hier_place` | place sub-blocks and ports (force-directed, batch mode) |
| `hier_place_all` | automatic top-down walk |
| `commit_module` | write placement back to the flat database |
| `hier2flat` | expand the full hierarchy to flat cells |
| `down_hier` / `up_hier` | navigate the hierarchy interactively |
| `ungroup` | dissolve a child into its parent |
| `uniquify_module` | make a shared module unique before editing |

### Placement and legalization

| command | description |
|---|---|
| `place_flat_design` | global flat placement (force-directed + scipy) |
| `legalize_flat` | Abacus legalization; zero overlaps |
| `improve_congestion` | congestion-aware cell spreading |
| `compact_place` | reduce whitespace in an already-legal placement |
| `arrange_macros` | place hard macros before standard cells |
| `do_place` | low-level placer interface |

### Synthesis

| command | description |
|---|---|
| `synthesize` | flat synthesis via yosys-slang |
| `hier_synthesis` | hierarchical synthesis; preserves hierarchy for `hier_place` |
| `read_library_config` | set liberty paths from library.config |
| `get_std_cell_libs` | pick the liberty for synthesis |

### Timing and analysis

| command | description |
|---|---|
| `build_timing_graph` | build the timing graph from the placed design |
| `write_sgraph` | write the timing graph (Photon input) |
| `write_flat_graph` / `write_pseudo_graph` | write placement graphs |
| `do_analyze` | run connectivity and timing analysis |
| `trace_clock_roots` | identify clock sources |
| `trace_clock_domain` | trace all clocks through the design |
| `check_const_logic` | find constant-driven logic |
| `check_dead_logic` | find logic with no fanout |

### Physical verification

| command | description |
|---|---|
| `boundary_checker` | check instances are inside their block boundary |
| `check_cell_on_grid` | verify cells are on manufacturing grid |
| `check_connection` | connectivity checker |
| `verify_block_halo` | check halo clearances around blocks |
| `clone_check` | check for identical sub-block structures |

### DEF and GDS output

| command | description |
|---|---|
| `write_def` | standard DEF output |
| `def2gds` | convert DEF to GDS |
| `write_gds_pin_coords` | write pin coordinates for GDS |
| `create_flat_image` / `create_hier_image` | layout images |

---

## 14. 3RDBIN utility reference

These are host-side Python scripts (run outside the container, except where
noted as container-only).

### Synthesis pipeline

| tool | purpose |
|---|---|
| `yosys_bottom_up` | drive per-level yosys synthesis with deduplication |
| `rtlil_bottom_up` | analyse an RTLIL file: tree, level extraction |
| `liberty_latchmap` | build a yosys techmap for latch cells from liberty |
| `liberty_slim` | strip CCS/LVF tables from a large liberty (yosys can then parse it) |
| `lef_blackbox` | generate standard-cell blackbox stubs from LEF |
| `yosys_dedup` | deduplicate modules within a single process (not across levels) |
| `rtl_patch` | rewrite RTL constructs the slang plugin cannot handle |
| `rtlil_liveness` | liveness analysis on RTLIL |
| `rtlil_leaf_wrappers` | generate leaf-module wrappers for interface reading |
| `netlist_flatten_below` | flatten hierarchy below a cell-count threshold |
| `netlist_regroup` | re-group modules by structure |
| `netlist_strip_buffers` | remove buffer chains from a netlist |

### Placement utilities

| tool | purpose |
|---|---|
| `hier_place` | the hierarchical block placer (Python, force-directed) |
| `hier_place_sweep` | parameter sweep; Pareto front of overlap vs. HPWL |
| `hier_place_qa` | quality assessment for one `hier_place` result |
| `hier_place_qp` | quality-guided placement (connectivity-aware) |
| `plan_place` | placement planning, KB, and live Photon-guided exploration |
| `plan_kb` | knowledge-base utilities |
| `placement_kb` | placement knowledge base management |
| `placement_gif` | animated GIF of a hierarchical placement flow |
| `eplacer` | electrostatic global placer |
| `flat_graph_placer` | graph-based flat placer |
| `mincut_placer` | min-cut partitioning placer |
| `seed_placer` | seeded initial placement |
| `block_legalize` | legalize block-level placement |
| `array_anchor` | anchor array instances to grid positions |
| `glue_anchor` | snap floating instances to anchor points |
| `opt_area_demand` | optimize floorplan to reduce area demand |
| `macro_arranger` | arrange hard macros before standard-cell placement |

### Synthesis learning

| tool | purpose |
|---|---|
| `synth_features` | characterize each module's RTL and mapped structure |
| `synth_trials` | record synthesis experiments; learn trigger rules |
| `ppa_booster` | beam-search PPA; user-editable strategy knowledge base |

### Physical verification

| tool | purpose |
|---|---|
| `def_check_legal` | independent DEF legality checker (integer DBU sweep) |
| `def_raster` | rasterize a DEF for visual inspection |
| `def_fill` | fill whitespace with filler cells |
| `module_equiv` | check equivalence between two module versions |
| `fc_compare` | compare functional cell counts between two netlists |

### Analysis

| tool | purpose |
|---|---|
| `arc_store` | arc store management utilities |
| `sta_libs` | liberty analysis and STA library utilities |
| `sgraph_spef` | convert a timing graph to SPEF |
| `liberty_sizing` | gate sizing from liberty data |
| `verify_clock_roots` | verify clock root assignments |

---

## Appendix A — library.config format

`library.config` is the single point of configuration for all PDK data.
Both electron and pyspark read it.

```json
{
  "sky130": {
    "node": [{
      "type": "130nm",
      "wire_resistance_per_micron": 0.8929,
      "wire_capacitance_per_micron": 7.789e-17,
      "files": [{
        "layer": "5",
        "tech":           "/efs/pdk/sky130A/.../sky130_fd_sc_hd__nom.tlef",
        "std-cell-lefs":  ["/efs/pdk/sky130A/.../sky130_fd_sc_hd.lef"],
        "std-cell-libs":  ["/efs/pdk/sky130A/.../sky130_fd_sc_hd__tt_025C_1v80.lib"],
        "std-cell-slefs": ["/efs/pdk/sky130A/lef_data/sky130_fd_sc_hd.slef"],
        "std-cell-slibs": ["/efs/pdk/sky130A/slib_data"],
        "cell-func-map":  ["/efs/pdk/sky130A/cell_func.map"],
        "sta-arc-store":  "/efs/pdk/sky130A/sta_arcs"
      }]
    }]
  }
}
```

**Loading in electron:**

```tcl
read_config_file -config /efs/pdk/library.config \
    -foundry sky130 -technode 130nm -layer 5
```

**Loading in pyspark:**

```scala
load_config("/efs/pdk/library.config")
load_library("sky130")
```

---

## Appendix B — running the test suite

```bash
cd TESTS
make -k nangate_all       # all tests for the flat and hierarchical flows
make -k nangate_flat      # flat flow only
make -k nangate_hier      # hierarchical flow only
make -k nangate_addchain  # add-chain synthesis test
```

Tests run inside the container. Each test writes a DEF, checks it
independently with an external sweep, and diffs against a golden result. A
test that also passes without the fix it was written for is not a valid test —
the golden result is checked against the unmodified release build as a control.

---

## Appendix C — reproducibility notes

| situation | recommendation |
|---|---|
| Comparing two builds | `PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0` |
| Checking for regressions | Always run a control (unchanged build, same input) |
| Verifying legalization | Integer DBU sweep of written DEF — not microns, not the command's summary |
| Routing experiments | Pin `PERL_HASH_SEED=0` before `write_def`; without it the same DEF gives different routing results |

`hier_place_all` and `legalize_flat` are deterministic. `place_flat_design`
(the global placer) is not: mean legalization displacement varies ~0.1 µm
between runs of the same build. This is documented and accounted for in the
test suite; it is not a bug.

---

*Electron is AGPL-3.0. Contributions copyright their respective authors.
Modifications and additions copyright 2025–2026 Tenstorrent AI ULC, licensed
AGPL-3.0.*

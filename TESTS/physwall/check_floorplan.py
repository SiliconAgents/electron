#!/usr/bin/env python3
"""A floorplan electron wrote, checked against the cell family's floorplan
rules without electron.  usage:
  check_floorplan.py <def> <config> <family> <site> <lef>...

Reads the DIEAREA, the ROWs of <site>, the components and the LEF sizes, and
the family's "floorplan" (and "physical-cells") entry from the config.  All
in integer DBU:
  - the die on die-grid-um;
  - the core (the rows' bounding box) at core-margin-um from the die, a
    margin grown only by whole margin-step-um (right and top);
  - the core core-min-um + n x core-grid-um in both directions;
  - the rows contiguous, one per row height, the same x and length, an even
    number of them with row-pair, the bottom one first-row, alternating;
  - every block (a LEF CLASS BLOCK component): the core around it -- the
    nearest boundary cell in the rows beside it and in the columns above and
    below it -- at least macro-spacing-um away (x, y), an SRAM ("sram-match")
    at least its sram-enclosure-um; the rows over it start on first-row and
    those under it end on the other orientation, so every row region is
    whole pairs.
"""
import fnmatch, gzip, json, re, sys

dfile, cfg, fam, site = sys.argv[1:5]
lefs = sys.argv[5:]
def die(m): print("check_floorplan: FAIL: " + m); sys.exit(1)

size, klass = {}, {}
for f in lefs:
    m = None
    for l in open(f):
        s = l.split()
        if not s: continue
        if s[0] == "MACRO": m = s[1]
        elif m and s[0] == "SIZE": size[m] = (float(s[1]), float(s[3]))
        elif m and s[0] == "CLASS": klass[m] = s[1].rstrip(";")
        elif m and s[0] == "END" and len(s) > 1 and s[1] == m: m = None

def find(o):
    if isinstance(o, dict):
        if isinstance(o.get("cell-families"), dict) and fam in o["cell-families"]: return o["cell-families"][fam]
        for v in o.values():
            r = find(v)
            if r: return r
    elif isinstance(o, list):
        for v in o:
            r = find(v)
            if r: return r
    return None
F = find(json.load(open(cfg)))
if not F or "floorplan" not in F: die("no floorplan rules for family %s in %s" % (fam, cfg))
R = F["floorplan"]
B = F.get("physical-cells", {}).get("boundary", {})

txt = (gzip.open(dfile, "rt") if dfile.endswith(".gz") else open(dfile)).read()
dbu = int(re.search(r"UNITS DISTANCE MICRONS (\d+)", txt).group(1))
I = lambda v: int(round(float(v) * dbu))
def xy(k, a, d=0.0):
    v = R.get(k)
    return I(v.get(a, d)) if isinstance(v, dict) else (I(v) if v is not None else I(d))
dx = [int(v) for v in re.search(r"DIEAREA\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)", txt).groups()]
rows = []
for m in re.finditer(r"^ROW\s+\S+\s+(\S+)\s+(-?\d+)\s+(-?\d+)\s+(\S+)\s+DO\s+(\d+)\s+BY\s+\d+\s+STEP\s+(\d+)", txt, re.M):
    if m.group(1) == site: rows.append((int(m.group(3)), int(m.group(2)), m.group(4), int(m.group(5)), int(m.group(6))))
if not rows: die("no rows of site %s" % site)
rows.sort()
# rows cut around a block's enclosure: per y its segments, one orientation
seg = {}
for y, x0, o, do, st in rows:
    seg.setdefault(y, []).append((x0, x0 + do * st, o, st))
for y in seg:
    if len({t[2] for t in seg[y]}) != 1: die("row y %d has segments of two orientations" % y)
nSeg = len(rows)
rows = [(y, min(t[0] for t in v), v[0][2], (max(t[1] for t in v) - min(t[0] for t in v)) // v[0][3], v[0][3]) for y, v in sorted(seg.items())]
comps = []
for n, c, x, y, o in re.findall(r"^-\s+(\S+)\s+(\S+)\s*(?:\+\s*SOURCE \S+ )?\+\s*(?:FIXED|PLACED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)", txt, re.M):
    if c not in size: continue
    w, h = I(size[c][0]), I(size[c][1])
    if o in ("E", "W", "FE", "FW"): w, h = h, w
    comps.append((n, c, int(x), int(y), int(x) + w, int(y) + h))

out = []
# the die
W, H = dx[2] - dx[0], dx[3] - dx[1]
gx, gy = xy("die-grid-um", "x"), xy("die-grid-um", "y")
if gx and W % gx: die("die width %d not a multiple of die-grid x %d" % (W, gx))
if gy and H % gy: die("die height %d not a multiple of die-grid y %d" % (H, gy))
out.append("die %.4f x %.4f um on the %.4f x %.4f grid" % (W / dbu, H / dbu, gx / dbu, gy / dbu))
# the rows and the core
rowH = rows[1][0] - rows[0][0] if len(rows) > 1 else 0
x0s, dos = {r[1] for r in rows}, {(r[3], r[4]) for r in rows}
if len(x0s) != 1 or len(dos) != 1: die("rows of different x or length: %s %s" % (x0s, dos))
for i in range(1, len(rows)):
    if rows[i][0] - rows[i - 1][0] != rowH: die("rows not contiguous at y %d" % rows[i][0])
first = R.get("first-row", "N"); other = "FS" if first == "N" else "N"
for i, r in enumerate(rows):
    if r[2] != (first if i % 2 == 0 else other): die("row %d at y %d is %s" % (i, r[0], r[2]))
if R.get("row-pair") and len(rows) % 2: die("%d rows: not whole pairs" % len(rows))
cx0, cy0 = rows[0][1], rows[0][0]
cx1, cy1 = cx0 + rows[0][3] * rows[0][4], rows[-1][0] + rowH
out.append("%d rows (%d ROW lines), %s at the bottom, %s at the top, contiguous" % (len(rows), nSeg, rows[0][2], rows[-1][2]))
cw, ch = cx1 - cx0, cy1 - cy0
for a, v in (("x", cw), ("y", ch)):
    mn, g = xy("core-min-um", a), xy("core-grid-um", a)
    if v < mn or (g and (v - mn) % g): die("core %s size %d is not %d + n x %d" % (a, v, mn, g))
out.append("core %.4f x %.4f um = min + n x grid" % (cw / dbu, ch / dbu))
M = R.get("core-margin-um", {})
got = {"left": cx0 - dx[0], "right": dx[2] - cx1, "bottom": cy0 - dx[1], "top": dx[3] - cy1}
for side in ("left", "right", "bottom", "top"):
    want = I(M.get(side, 0))
    step = xy("margin-step-um", "x" if side in ("left", "right") else "y")
    g = got[side]
    if side in ("left", "bottom"):
        if g != want: die("%s margin %d, the rule says %d" % (side, g, want))
    elif g < want or (step and (g - want) % step) or (not step and g != want):
        die("%s margin %d, not %d + n x %d" % (side, g, want, step))
out.append("margins " + ", ".join("%s %.4f" % (s, got[s] / dbu) for s in ("left", "right", "bottom", "top")) + " um")
# the blocks
sp = (xy("macro-spacing-um", "x"), xy("macro-spacing-um", "y"))
se = B.get("sram-enclosure-um", {})
sramE = (I(se.get("x", 0)), I(se.get("y", 0))) if isinstance(se, dict) else (0, 0)
pats = B.get("sram-match", [])
orient = {r[0]: r[2] for r in rows}
cells = [c for c in comps if klass.get(c[1]) != "BLOCK"]
for b in comps:
    if klass.get(b[1]) != "BLOCK": continue
    n, c, bx0, by0, bx1, by1 = b
    sram = any(fnmatch.fnmatchcase(c, p) for p in pats)
    need = sramE if sram else sp
    left = max([k[4] for k in cells if k[3] < by1 and k[5] > by0 and k[4] <= bx0] or [None], key=lambda v: -1e18 if v is None else v)
    right = min([k[2] for k in cells if k[3] < by1 and k[5] > by0 and k[2] >= bx1] or [None], key=lambda v: 1e18 if v is None else v)
    below = max([k[5] for k in cells if k[2] < bx1 and k[4] > bx0 and k[5] <= by0] or [None], key=lambda v: -1e18 if v is None else v)
    above = min([k[3] for k in cells if k[2] < bx1 and k[4] > bx0 and k[3] >= by1] or [None], key=lambda v: 1e18 if v is None else v)
    gaps = {"left": None if left is None else bx0 - left, "right": None if right is None else right - bx1,
            "below": None if below is None else by0 - below, "above": None if above is None else above - by1}
    for s, g in gaps.items():
        if g is None: continue
        m = need[0] if s in ("left", "right") else need[1]
        if g < m: die("block %s: core %.4f um %s it, under the %.4f um %s" % (n, g / dbu, s, m / dbu, "SRAM enclosure" if sram else "macro spacing"))
    # the core from the ROW lines themselves: the nearest row segment end
    # beside the block, and the nearest rows over and under it that run
    # beneath its x span -- what a floorplan checker measures
    rl = [b2 for y, v in seg.items() if y < by1 and y + rowH > by0 for a2, b2, o2, s2 in v if b2 <= bx0]
    rr = [a2 for y, v in seg.items() if y < by1 and y + rowH > by0 for a2, b2, o2, s2 in v if a2 >= bx1]
    over = [y for y, v in seg.items() if y >= by1 and any(a2 < bx1 and b2 > bx0 for a2, b2, o2, s2 in v)]
    under = [y + rowH for y, v in seg.items() if y + rowH <= by0 and any(a2 < bx1 and b2 > bx0 for a2, b2, o2, s2 in v)]
    under_in = [y for y, v in seg.items() if y < by1 and y + rowH > by0 and any(a2 < bx1 and b2 > bx0 for a2, b2, o2, s2 in v)]
    if under_in: die("block %s: a row runs under it (y %d): the rows are not cut" % (n, under_in[0]))
    rg = {"left": bx0 - max(rl) if rl else None, "right": min(rr) - bx1 if rr else None,
          "below": by0 - max(under) if under else None, "above": min(over) - by1 if over else None}
    for s_, g in rg.items():
        if g is None: continue
        m = need[0] if s_ in ("left", "right") else need[1]
        if g < m: die("block %s: rows %.4f um %s it, under the %.4f um rule" % (n, g / dbu, s_, m / dbu))
    if over and orient.get(min(over)) != first: die("block %s: the rows over it start on %s" % (n, orient.get(min(over))))
    if under and orient.get(max(under) - rowH) != other: die("block %s: the rows under it end on %s" % (n, orient.get(max(under) - rowH)))
    out.append("block %s: rows cut around it, %s um away" % (n, ", ".join("%s %.4f" % (k_, g / dbu) for k_, g in rg.items() if g is not None)))
    if above is not None and orient.get(above) != first: die("block %s: the rows over it start on %s" % (n, orient.get(above)))
    if below is not None and orient.get(below - rowH) != other: die("block %s: the rows under it end on %s" % (n, orient.get(below - rowH)))
    out.append("block %s (%s): core %s um away; rows over it from %s, under it to %s" % (
        n, "SRAM rule" if sram else "macro spacing",
        ", ".join("%s %.4f" % (s, g / dbu) for s, g in gaps.items() if g is not None), first, other))
# rows of a "flipped-site-rows" site: on every base row segment, the same
# x and extent, the orientation flipped
allrows = re.findall(r"^ROW\s+\S+\s+(\S+)\s+(-?\d+)\s+(-?\d+)\s+(\S+)\s+DO\s+(\d+)\s+BY\s+\d+\s+STEP\s+(\d+)", txt, re.M)
flip = {"N": "FS", "FS": "N"}
for fs in R.get("flipped-site-rows") or []:
    want = sorted((int(y), int(x), flip[o], int(d) * int(st)) for st_, x, y, o, d, st in allrows if st_ == site)
    got = sorted((int(y), int(x), o, int(d) * int(st)) for st_, x, y, o, d, st in allrows if st_ == fs)
    if want != got: die("rows of site %s: %d, not one flipped row on each of the %d base row segments" % (fs, len(got), len(want)))
    out.append("%d %s rows, one on each base row segment, orientation flipped" % (len(got), fs))
# tracks: "tracks" {layer: offset-um | {period-um, pattern-um {mask: [offsets]}}},
# from the core's edge along the track axis
for lay, off in (R.get("tracks") or {}).items():
    if isinstance(off, dict) and "pattern-um" in off:
        lines = re.findall(r"^TRACKS\s+([XY])\s+(-?\d+)\s+DO\s+\d+\s+STEP\s+(\d+)\s+MASK\s+(\d+)\s+LAYER\s+%s\s*;" % re.escape(lay), txt, re.M)
        per = I(off["period-um"]); seen = set()
        for ax, st0, stp, mk in lines:
            if int(stp) != per: die("%s tracks step %s, not the %d period" % (lay, stp, per))
            seen.add((mk, (int(st0) - (cx0 if ax == "X" else cy0)) % per))
        want = {(mk, I(o) % per) for mk, offs in off["pattern-um"].items() for o in offs}
        if seen != want: die("%s tracks %s, the pattern says %s" % (lay, sorted(seen), sorted(want)))
        out.append("%s tracks: the %d-track pattern by mask, every %.4f um from the core edge" % (lay, len(want), per / dbu))
        continue
    if isinstance(off, dict): off = off.get("offset-um", 0)
    m = re.search(r"^TRACKS\s+([XY])\s+(-?\d+)\s+DO\s+\d+\s+STEP\s+(\d+)(?:\s+MASK\s+\d+(?:\s+SAMEMASK)?)?\s+LAYER\s+%s\s*;" % re.escape(lay), txt, re.M)
    if not m: die("no TRACKS for %s" % lay)
    ax, st0, stp = m.group(1), int(m.group(2)), int(m.group(3))
    edge = cx0 if ax == "X" else cy0
    if (st0 - edge - I(off)) % stp: die("%s tracks start %d: not the core edge %d + %d + n x %d" % (lay, st0, edge, I(off), stp))
    out.append("%s %s tracks at the core edge + %.4f + n x %.4f um" % (lay, ax, off, stp / dbu))
for l in out: print("check_floorplan: " + l)
print("check_floorplan: PASS")

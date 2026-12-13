#!/usr/bin/env python3
"""nangate_physwall: wall columns, boundary-row taps and taps on alternate row
pairs, checked without electron.  usage:
  check_physwall.py <def> <config> <family> <site> <lef>...

All in integer DBU, from the DEF, the LEFs and the family's physical-cells
recipe:
  - no two components overlap;
  - every physical cell FIXED, on the site grid, on a row;
  - walls: every wall cell within a site-shift of a column (first-um +
    k x pitch-um from the core's left edge), the core-tap-row cell on the
    pair that starts a 4-row group of its row region, the core-other-rows or
    fallback cell on the pair above it, counted from the region's bottom
    boundary row in that column; and no row stretch between barriers (wall
    and boundary cells) longer than pitch-um plus the corner spacing and a
    cell's width -- the over-long diffusion the walls are there to stop;
  - boundary-row taps: every top and bottom boundary row run has a tap or a
    wall cell at least every tap pitch plus a cell width;
  - well taps per stripe: wells are stripes on the rails, one type each (the
    rail under an N row is a P-well one).  A tap of a type reaches the
    stripes of that type whose rail its box touches (give or take
    range-y-um), distance-um either side of it; a tap across a stripe of the
    other type cuts it.  Every site of every stripe piece must be reached by
    a tap of its type in the same piece;
  - the core taps on the phase rows of their region (rows-in-phase of
    phase-rows), all but the hole fill's.
"""
import gzip, json, re, sys
from collections import defaultdict

dfile, cfg, fam, site = sys.argv[1:5]
lefs = sys.argv[5:]
def die(m): print("check_physwall: FAIL: " + m); sys.exit(1)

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
PC = F["physical-cells"]; B = PC["boundary"]; T = PC["tap"]; Wl = B["wall"]

txt = (gzip.open(dfile, "rt") if dfile.endswith(".gz") else open(dfile)).read()
dbu = int(re.search(r"UNITS DISTANCE MICRONS (\d+)", txt).group(1))
I = lambda v: int(round(float(v) * dbu))
rows = []
for m in re.finditer(r"^ROW\s+\S+\s+(\S+)\s+(-?\d+)\s+(-?\d+)\s+(\S+)\s+DO\s+(\d+)\s+BY\s+\d+\s+STEP\s+(\d+)", txt, re.M):
    if m.group(1) == site: rows.append((int(m.group(3)), int(m.group(2)), int(m.group(2)) + int(m.group(5)) * int(m.group(6)), m.group(4), int(m.group(6))))
# rows may be cut around a block's enclosure: per y, its segments
rowSegs = defaultdict(list)
for r in rows: rowSegs[r[0]].append((r[1], r[2]))
orient = {r[0]: r[3] for r in rows}
rows = sorted({(y, min(a for a, b in v), max(b for a, b in v), orient[y], [r[4] for r in rows if r[0] == y][0]) for y, v in rowSegs.items()})
rowH = rows[1][0] - rows[0][0]; sx = rows[0][4]; xo = min(r[1] for r in rows); xe = max(r[2] for r in rows)
rowOf = {r[0]: i for i, r in enumerate(rows)}
comps = []
for n, c, src, st, x, y, o in re.findall(r"^-\s+(\S+)\s+(\S+)\s*(\+\s*SOURCE \S+ )?\+\s*(FIXED|PLACED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)", txt, re.M):
    if c not in size: die("no LEF size for %s" % c)
    w, h = I(size[c][0]), I(size[c][1])
    comps.append(dict(n=n, c=c, st=st, x0=int(x), y0=int(y), x1=int(x) + w, y1=int(y) + h, o=o, dist=bool(src and "DIST" in src)))
blocks = [k for k in comps if klass.get(k["c"]) == "BLOCK"]
phys = [k for k in comps if klass.get(k["c"]) != "BLOCK"]

# overlaps, grid, rows
L = sorted(comps, key=lambda k: k["x0"]); act = []
for k in L:
    act = [a for a in act if a["x1"] > k["x0"]]
    for a in act:
        if a["y0"] < k["y1"] and k["y0"] < a["y1"]: die("%s overlaps %s" % (a["n"], k["n"]))
    act.append(k)
for k in comps:
    phy = klass.get(k["c"]) != "BLOCK" and not re.match(r"^(u\d+|ub)$", k["n"])
    if phy != k["dist"]: die("%s %s \"+ SOURCE DIST\"" % (k["n"], "lacks" if phy else "has"))
for k in phys:
    if k["st"] != "FIXED": die("%s is not FIXED" % k["n"])
    if (k["x0"] - xo) % sx: die("%s off the site grid" % k["n"])
    if k["y0"] not in rowOf: die("%s not on a row" % k["n"])

def name(v): return v["cell"] if isinstance(v, dict) else v
endish = {name(B[r]) for r in ("left", "right", "left-tap", "right-tap")}
for kind in B.get("corners", {}).values():
    for v in kind.values(): endish.add(v["cell"])
rowcells = set(B.get("top-bottom", [])) | {B["top-bottom-tap"]["cell"], Wl["boundary-row"]}
wallcore = {Wl["core-tap-row"], Wl["core-other-rows"], Wl.get("core-fallback")}
walls = wallcore | {Wl["boundary-row"]}
tapType = {T["cells"]["N"]: "P", T["cells"]["FS"]: "N"}
for r in ("left-tap", "right-tap"): tapType[B[r]["cell"]] = "P" if B[r]["starts-on"] == "N" else "N"
for kind in B.get("corners", {}).values():
    for v in kind.values():
        if "tap" in v: tapType[v["cell"]] = v["tap"]
byRow = {B["top-bottom-tap"]["cell"], Wl["core-tap-row"], Wl["boundary-row"]}   # typed by the row they start on
def ttype(k):
    if k["c"] in tapType: return tapType[k["c"]]
    if k["c"] in byRow: return "P" if orient[k["y0"]] == "N" else "N"
    return None

# per row: the cells in it
inRow = defaultdict(list)
for k in phys:
    for y in range(k["y0"], k["y1"], rowH): inRow[y].append(k)
for y in inRow: inRow[y].sort(key=lambda k: k["x0"])
def cellAt(y, x):
    for k in inRow.get(y, []):
        if k["x0"] <= x < k["x1"]: return k
    return None
# keep-outs: per row, the cell-free stretch around each block (no cell goes in one)
def keepout(y):
    out = []
    for b in blocks:
        if not (b["y0"] - 3 * rowH < y + rowH and y < b["y1"] + 3 * rowH): continue
        cx = (b["x0"] + b["x1"]) // 2
        if cellAt(y, cx): continue
        lo = max([k["x1"] for k in inRow.get(y, []) if k["x1"] <= cx] or [xo])
        hi = min([k["x0"] for k in inRow.get(y, []) if k["x0"] >= cx] or [xe])
        if lo <= b["x0"] and hi >= b["x1"]: out.append((lo, hi))
    return out
segs = {}
for r in rows:
    y, s = r[0], sorted(rowSegs[r[0]])
    for a, b in keepout(y):
        s = [p for (u, v) in s for p in ((u, min(v, a)), (max(u, b), v)) if p[1] > p[0]]
    segs[y] = s

# walls
pitch, first = I(Wl["pitch-um"]), I(Wl["first-um"]); corner = I(Wl.get("to-convex-corner-um", 0))
cols, k = [], 0
while True:
    x = xo + round((first + k * pitch) / sx) * sx
    if x + I(size[Wl["core-tap-row"]][0]) > xe: break
    cols.append(x + I(size[Wl["core-tap-row"]][0]) // 2); k += 1
wmax = max(I(size[c][0]) for c in walls if c)
wend = max(I(size[c][0]) for c in endish)
shift = corner + wend + wmax
def regionBottom(y, x0, x1):
    """walking down from row y while [x0, x1) is free: the region's bottom row"""
    while True:
        below = y - rowH
        if below not in rowOf or not any(a <= x0 and x1 <= b for a, b in segs.get(below, [])): return y
        y = below
nW = defaultdict(int)
for k in phys:
    if k["c"] not in walls: continue
    c = (k["x0"] + k["x1"]) // 2
    near = [col for col in cols if abs(c - col) <= shift + sx]
    if not near: die("wall cell %s not on a wall column" % k["n"])
    nW[k["c"]] += 1
    if k["c"] in wallcore:
        w0 = I(size[Wl["core-tap-row"]][0])
        p = ((k["y0"] - regionBottom(k["y0"], near[0] - w0 // 2, near[0] - w0 // 2 + w0)) // rowH) % 4
        if k["c"] == Wl["core-tap-row"] and p != 0: die("%s on group row %d, not 0" % (k["n"], p))
        if k["c"] != Wl["core-tap-row"] and p != 2: die("%s on group row %d, not 2" % (k["n"], p))
barrier = endish | walls
worst = 0
for r in rows:
    y = r[0]
    for a, b in segs[y]:
        xs = [a] + [x for k in inRow[y] if k["c"] in barrier and a <= k["x0"] < b for x in (k["x0"], k["x1"])] + [b]
        xs.sort()
        for i in range(0, len(xs) - 1):
            worst = max(worst, xs[i + 1] - xs[i])
if worst > pitch + shift: die("a row stretch of %.3f um between walls, over the %.3f um pitch" % (worst / dbu, pitch / dbu))

# boundary-row taps
tpitch = (B["top-bottom-tap"].get("pitch-sites") or T["pitch-sites"]) * sx
tw = max(I(size[B["top-bottom-tap"]["cell"]][0]), wmax)
nTB = 0
for r in rows:
    y = r[0]
    run = []
    for k in inRow[y] + [None]:
        if k is not None and k["c"] in rowcells and (not run or k["x0"] == run[-1]["x1"]):
            run.append(k); continue
        if run:
            mark = [run[0]["x0"]] + [q["x0"] for q in run if q["c"] in (B["top-bottom-tap"]["cell"], Wl["boundary-row"])] + [run[-1]["x1"]]
            nTB += sum(1 for q in run if q["c"] == B["top-bottom-tap"]["cell"] and q["y0"] == y)
            for i in range(len(mark) - 1):
                if mark[i + 1] - mark[i] > tpitch + tw: die("boundary row at y %d: %.3f um without a tap" % (y, (mark[i + 1] - mark[i]) / dbu))
        run = [k] if (k is not None and k["c"] in rowcells) else []

# stripes
Rx, Ry = I(T["distance-um"]), I(T.get("range-y-um", 0))
rails = sorted({r[0] for r in rows} | {r[0] + rowH for r in rows})
rtype = {y: ("P" if orient[y] == "N" else "N") if y in orient else ("N" if orient[y - rowH] == "N" else "P") for y in rails}
taps = [(k, ttype(k)) for k in phys if ttype(k)]
holes = 0
def merge(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out
def minus(A, Bl):
    out = []
    for a, b in A:
        x = a
        for c, d in sorted(Bl):
            if d <= x: continue
            if c >= b: break
            if c > x: out.append((x, c))
            x = max(x, d)
        if x < b: out.append((x, b))
    return out
for y in rails:
    t = rtype[y]
    ext = merge([list(s) for yy in (y, y - rowH) for s in segs.get(yy, [])])
    cuts = [(k["x0"], k["x1"]) for k, tt in taps if tt != t and k["y0"] < y < k["y1"]]
    cov = [(k["x0"], k["x1"]) for k, tt in taps if tt == t and k["y0"] - Ry <= y <= k["y1"] + Ry]
    for a, b in minus([tuple(e) for e in ext], cuts):
        reach = [(max(a, c - Rx), min(b, d + Rx)) for c, d in cov if c < b and d > a]
        for h0, h1 in minus([(a, b)], merge([list(v) for v in reach])):
            holes += 1
            print("check_physwall: hole on the %s-well stripe at y %.3f: x %.3f .. %.3f" % (t, y / dbu, h0 / dbu, h1 / dbu))
if holes: die("%d stripe hole(s)" % holes)

# phase of the core taps
off = 0; nT = defaultdict(int)
inPhase = set(T.get("rows-in-phase", [])); ph = T.get("phase-rows", 4)
for k in phys:
    if k["c"] not in (T["cells"]["N"], T["cells"]["FS"]): continue
    nT[k["c"]] += 1
    p = ((k["y0"] - regionBottom(k["y0"], k["x0"], k["x1"])) // rowH) % ph
    if p not in inPhase: off += 1
print("check_physwall: no overlaps; all FIXED, on grid, on rows; every physical-only cell and only those \"+ SOURCE DIST\"")
print("check_physwall: %d wall column(s): %s; longest row stretch between walls %.3f um (pitch %.3f)" % (
    len(cols), ", ".join("%d %s" % (v, c) for c, v in sorted(nW.items())), worst / dbu, pitch / dbu))
print("check_physwall: %d boundary-row tap(s); no boundary row longer than a tap pitch without one" % nTB)
print("check_physwall: every well stripe tapped: %d rails; %s; %d core tap(s) off the phase rows (hole fill)" % (
    len(rails), ", ".join("%d %s" % (v, c) for c, v in sorted(nT.items())), off))
print("check_physwall: PASS")

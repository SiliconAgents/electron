#!/usr/bin/env python3
"""nangate_physcells: electron's boundary cells and well taps, checked without
electron.  usage: check_physcells.py <def> <config> <blockage x0,y0,x1,y1 um> <lef>...

Reads the rows (base site), the components and the LEF sizes, and the cell
family's physical-cells recipe from the config.  Checks, all in integer DBU:
  - every boundary and tap cell FIXED, on the site grid, on a row, in its
    row's orientation (taps: the recipe's), two-row cells starting on their
    site's orientation;
  - no two cells overlap and none overlaps the blockage;
  - both ends of every row segment (the rows less the blockage) are closed by
    a boundary cell flush with the end, a two-row tap cell closing the row
    above too;
  - no empty space at the boundary: every site of a segment whose row below
    or above is not free there (the die's edge, the blockage) is under a
    top/bottom boundary row cell or a corner;
  - the tap rule: every standard-cell site (a segment's sites not under a
    boundary row cell or corner) has a P-well and an N-well tap within
    distance-um horizontally and range-y-um vertically (the recipe's two tap
    cells, and the boundary cells that tap: left-tap N-well, right-tap P-well).
"""
import gzip, json, re, sys
dfile, cfg, blk = sys.argv[1], sys.argv[2], [float(v) for v in sys.argv[3].split(",")]
lefs = sys.argv[4:]
def die(m): print("check_physcells: " + m); sys.exit(1)

size, site = {}, {}
for f in lefs:
    m = None
    for l in open(f):
        s = l.split()
        if not s: continue
        if s[0] == "MACRO": m = s[1]
        elif m and s[0] == "SIZE": size[m] = (float(s[1]), float(s[3]))
        elif m and s[0] == "SITE": site[m] = s[1].rstrip(";")
        elif m and s[0] == "END" and len(s) > 1 and s[1] == m: m = None
c = json.load(open(cfg))
pc = c["nangate"]["node"][0]["files"][0]["cell-families"]["ng45"]["physical-cells"]
rs = c["nangate"]["node"][0]["files"][0]["cell-families"]["ng45"]["row-start"]
B, T = pc["boundary"], pc["tap"]
role = {B["left"]: "left", B["right"]: "right", B["left-tap"]["cell"]: "left-tap", B["right-tap"]["cell"]: "right-tap",
        T["cells"]["N"]: "tap", T["cells"]["FS"]: "tap"}
for b in B.get("top-bottom", []): role[b] = "row"
corient = {}
for kind in ("outer", "inner"):
    for pos, v in B.get("corners", {}).get(kind, {}).items():
        role[v["cell"]] = "corner"; corient.setdefault(v["cell"], set()).add(v["orient"])
ptap = {T["cells"]["N"], B["right-tap"]["cell"]}     # P-well taps
ntap = {T["cells"]["FS"], B["left-tap"]["cell"]}     # N-well taps

dbu, rows, comps, sec, buf = 1000, {}, [], None, ""
for l in (gzip.open(dfile, "rt") if dfile.endswith(".gz") else open(dfile)):
    if sec is None:
        if l.startswith("UNITS"): dbu = int(l.split()[3])
        elif l.startswith("ROW "):
            s = l.split()
            if s[2] == "NCSU_FreePDK_45nm": rows[int(s[4])] = (int(s[3]), int(s[3]) + int(s[7]) * int(s[11]), s[5], int(s[11]))
        elif l.startswith("COMPONENTS"): sec = "C"
        continue
    if l.startswith("END COMPONENTS"): break
    buf += l
    if ";" not in l: continue
    s = buf.split(); buf = ""
    if len(s) < 3 or s[0] != "-": continue
    for kw in ("FIXED", "PLACED"):
        if kw in s:
            i = s.index(kw); comps.append((s[1], s[2], kw, int(s[i + 2]), int(s[i + 3]), s[i + 5])); break
ys = sorted(rows); rowH = ys[1] - ys[0]; sx = rows[ys[0]][3]; xo = min(r[0] for r in rows.values())
D = lambda um: int(round(um * dbu))
bx = [D(v) for v in blk]
box = lambda c: (c[3], c[4], c[3] + D(size[c[1]][0]), c[4] + D(size[c[1]][1]))
phys = [c for c in comps if c[1] in role]
if not phys: die("no boundary or tap cells in the DEF")
for c in phys:
    n, ref, st, x, y, o = c
    if st != "FIXED": die(f"{n} is {st}, not FIXED")
    if (x - xo) % sx: die(f"{n} is off the site grid")
    if y not in rows: die(f"{n} is not on a row")
    if role[ref] == "corner":
        if o not in corient[ref]: die(f"{n} is {o}, the recipe gives {sorted(corient[ref])}")
    else:
        want = T.get("orient") if role[ref] == "tap" else rows[y][2]
        if o != want: die(f"{n} is {o}, its place wants {want}")
    if site.get(ref) in rs and rows[y][2] != rs[site[ref]]: die(f"{n} ({ref}) starts on a {rows[y][2]} row")
# overlaps: a sweep per row over every cell's row span, and the blockage
occ = {}
for c in comps:
    if c[1] not in size: continue
    x0, y0, x1, y1 = box(c)
    if c[1] in role and x0 < bx[2] and bx[0] < x1 and y0 < bx[3] and bx[1] < y1: die(f"{c[0]} overlaps the blockage")
    for y in ys:
        if y0 <= y < y1: occ.setdefault(y, []).append((x0, x1, c[0]))
for y, L in occ.items():
    L.sort()
    for a, b in zip(L, L[1:]):
        if b[0] < a[1]: die(f"{a[2]} and {b[2]} overlap on row y={y}")
# segments and their ends
def segs(y):
    a, b, _, _ = rows[y]
    if bx[1] < y + rowH and y < bx[3] and bx[0] < b and a < bx[2]:
        s = [(a, max(a, bx[0])), (min(b, bx[2]), b)]
    else: s = [(a, b)]
    return [(xo + -(-(p - xo) // sx) * sx, xo + ((q - xo) // sx) * sx) for p, q in s if q > p]
cover = {}       # (y, x) -> cell, every row a cell spans, at its x0 and x1
for c in phys:
    x0, y0, x1, y1 = box(c)
    for y in ys:
        if y0 <= y < y1: cover.setdefault(y, []).append((x0, x1, c[1]))
nseg = 0
for y in ys:
    for p, q in segs(y):
        nseg += 1
        L = cover.get(y, [])
        if not any(a == p and role[r] in ("left", "left-tap", "corner") for a, b, r in L): die(f"row y={y}: segment [{p},{q}) has no left boundary cell at its start")
        if not any(b == q and role[r] in ("right", "right-tap", "corner") for a, b, r in L): die(f"row y={y}: segment [{p},{q}) has no right boundary cell at its end")
# no empty space at the boundary
def freeat(y, x):
    return y in rows and any(p <= x < q for p, q in segs(y))
nedge = 0
for y in ys:
    L = cover.get(y, [])
    for p, q in segs(y):
        for x in range(p, q, sx):
            if freeat(y - rowH, x) and freeat(y + rowH, x): continue
            nedge += 1
            if not any(a <= x < b and role[r] in ("row", "corner") for a, b, r in L):
                die(f"row y={y}: site x={x} touches the boundary and is not under a boundary row cell or corner")
# the tap rule
Rx, Ry = D(T["distance-um"]), D(T["range-y-um"])
taps = {"P": [], "N": []}
for c in phys:
    if c[1] in ptap or c[1] in ntap:
        x0, y0, x1, y1 = box(c)
        taps["P" if c[1] in ptap else "N"].append((x0, y0, x1, y1))
worst = {"P": 0, "N": 0}
for y in ys:
    L = cover.get(y, [])
    for p, q in segs(y):
        for x in range(p, q, sx):
            if any(a <= x < b and role[r] in ("row", "corner") for a, b, r in L): continue
            cx, cy = x + sx // 2, y + rowH // 2
            for k in ("P", "N"):
                d = min([max(0, a - cx, cx - b) for a, yy0, b, yy1 in taps[k]
                         if max(0, yy0 - cy, cy - yy1) <= Ry] or [10 ** 12])
                worst[k] = max(worst[k], d)
for k in ("P", "N"):
    if worst[k] > Rx: die(f"a site is {worst[k] / dbu:.3f} um from the nearest {k}-well tap (rule {Rx / dbu} um)")
n = lambda r: sum(1 for c in phys if role[c[1]] == r)
print(f"check_physcells: {len(ys)} rows, {nseg} segments, each closed at both ends "
      f"({n('left')} left, {n('left-tap')} left-tap, {n('right')} right, {n('right-tap')} right-tap); "
      f"{nedge} boundary sites all under {n('row')} row cells / {n('corner')} corners; "
      f"{n('tap')} taps; nearest P-/N-well tap at most {worst['P'] / dbu:.3f} / {worst['N'] / dbu:.3f} um "
      f"(rule {Rx / dbu} um within {Ry / dbu} um); FIXED, on grid, in their rows' orientation, no overlaps")

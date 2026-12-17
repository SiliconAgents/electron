#!/usr/bin/env python3
"""check_keepout.py <def> [--ref <def>] [--halo <sites> <rows>] [--blockage x0 y0 x1 y1]...
                   [--max_disp <um>] [--max_in <n>]

An independent check of a placement against its keep-outs, all in integer DBU from the DEF and
the test LEFs, never from the tool's own report:

  - every hard macro (LEF CLASS not CORE) held as its set_macro_halo halo -- its box snapped
    outward to the site and the row from the rows' origin, then widened by <sites> and <rows> --
    and every --blockage (microns) as a keep-out;
  - how many CORE cells reach into one (fails over --max_in, default 0);
  - with --ref, how far every CORE cell moved from where the reference DEF had it (fails over
    --max_disp um);
  - overlapping cell pairs, unless --no_overlap_check (a placement not yet legalized overlaps).

Prints one line and exits 1 on any failure."""
import sys, re, math, collections, os
a = sys.argv[1:]
d = a.pop(0); ref = None; halo = (0, 0); blk = []; maxDisp = None; maxIn = 0; ovl = True
while a:
    o = a.pop(0)
    if o == "--ref": ref = a.pop(0)
    elif o == "--halo": halo = (int(a.pop(0)), int(a.pop(0)))
    elif o == "--blockage": blk.append([float(a.pop(0)) for _ in range(4)])
    elif o == "--max_disp": maxDisp = float(a.pop(0))
    elif o == "--max_in": maxIn = int(a.pop(0))
    elif o == "--no_overlap_check": ovl = False
here = os.path.dirname(os.path.abspath(__file__))
size, cls = {}, {}
for lf in (f"{here}/library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef", f"{here}/fixed_fp/testram.lef"):
    cur = None
    for l in open(lf):
        t = l.split()
        if len(t) >= 2 and t[0] == "MACRO": cur = t[1]
        elif cur and t[:1] == ["CLASS"]: cls[cur] = t[1].upper()
        elif cur and len(t) >= 4 and t[0] == "SIZE": size[cur] = (float(t[1]), float(t[3]))
        elif cur and t[:2] == ["END", cur]: cur = None
def readdef(f):
    dbu = 1000; comps = {}; rows = []; sec = None; cur = None
    for l in open(f):
        if l.startswith("UNITS DISTANCE MICRONS"): dbu = int(l.split()[3])
        if l.startswith("ROW "):
            t = l.split(); rows.append((int(t[3]), int(t[4]), int(t[11])))
        if l.startswith("COMPONENTS"): sec = "C"; continue
        if l.startswith("END COMPONENTS"): sec = None; continue
        if sec == "C":
            m = re.match(r"\s*-\s+(\S+)\s+(\S+)", l)
            if m: cur = (m.group(1), m.group(2))
            m = re.search(r"\+\s*(PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\S+)", l)
            if m and cur: comps[cur[0]] = (cur[1], int(m.group(2)), int(m.group(3)), m.group(4)); cur = None
    return dbu, comps, rows
dbu, comps, rows = readdef(d)
def box(r, x, y, o):
    w, h = round(size[r][0] * dbu), round(size[r][1] * dbu)
    if o in ("E", "W", "FE", "FW"): w, h = h, w
    return (x, y, x + w, y + h)
xo = min(r[0] for r in rows); yo = min(r[1] for r in rows)
ys = sorted(set(r[1] for r in rows)); rowH = ys[1] - ys[0]; siteX = rows[0][2]
keep, cells = [], {}
for n, (r, x, y, o) in comps.items():
    b = box(r, x, y, o)
    if cls.get(r, "CORE") == "CORE": cells[n] = b; continue
    s, k = halo
    keep.append((xo + math.floor((b[0] - xo) / siteX) * siteX - s * siteX, yo + math.floor((b[1] - yo) / rowH) * rowH - k * rowH,
                 xo + math.ceil((b[2] - xo) / siteX) * siteX + s * siteX, yo + math.ceil((b[3] - yo) / rowH) * rowH + k * rowH))
keep += [tuple(round(v * dbu) for v in b) for b in blk]
hit = lambda p, q: min(p[2], q[2]) > max(p[0], q[0]) and min(p[3], q[3]) > max(p[1], q[1])
inside = sorted(n for n, b in cells.items() if any(hit(b, k) for k in keep))
pairs = 0
if ovl:
    G = 10 * rowH; grid = collections.defaultdict(list)
    for n, b in cells.items():
        for gx in range(b[0] // G, (b[2] - 1) // G + 1):
            for gy in range(b[1] // G, (b[3] - 1) // G + 1): grid[(gx, gy)].append(n)
    seen = set()
    for v in grid.values():
        for i in range(len(v)):
            for j in range(i + 1, len(v)):
                if hit(cells[v[i]], cells[v[j]]): seen.add((min(v[i], v[j]), max(v[i], v[j])))
    pairs = len(seen)
bad = []
out = f"check_keepout: {os.path.basename(d)}: {len(cells)} cells, {len(keep)} keep-out(s), {len(inside)} cell(s) in one"
if len(inside) > maxIn: bad.append(f"{len(inside)} cell(s) in a keep-out, e.g. {inside[0]}")
if ovl:
    out += f", {pairs} overlapping pair(s)"
    if pairs: bad.append(f"{pairs} overlapping pair(s)")
if ref:
    _, rc, _ = readdef(ref)
    ds = sorted((abs(comps[n][1] - rc[n][1]) + abs(comps[n][2] - rc[n][2]), n) for n in cells if n in rc)
    worst = ds[-1][0] / dbu
    out += ", moved mean %.3f um, worst %.3f um (%s)" % (sum(t[0] for t in ds) / len(ds) / dbu, worst, ds[-1][1])
    if maxDisp is not None and worst > maxDisp: bad.append(f"a cell moved {worst:.3f} um, more than {maxDisp} um")
print(out + (": ok" if not bad else ": FAIL " + "; ".join(bad)))
sys.exit(1 if bad else 0)

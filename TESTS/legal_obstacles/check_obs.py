#!/usr/bin/env python3
"""check_obs.py <legalized def> <input def>

An independent check of nangate_legal_obstacles' result, in integer DBU from
the DEFs and the Nangate LEF, never from legalize_flat's own report:

  - every component sits on a ROW's y, on its site grid, inside the row;
  - every FIXED component is exactly where the input DEF held it;
  - no two components overlap -- cells against cells and against the fixed
    boundary and tap cells.  Every component of this design is one row tall
    and on a row (checked first), so a sweep per row is the whole check.

Prints one line and exits 1 on any failure."""
import sys, re, os, collections
here = os.path.dirname(os.path.abspath(__file__))
size = {}
cur = None
for l in open(f"{here}/../library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef"):
    t = l.split()
    if len(t) >= 2 and t[0] == "MACRO": cur = t[1]
    elif cur and len(t) >= 4 and t[0] == "SIZE": size[cur] = (float(t[1]), float(t[3]))
    elif cur and t[:2] == ["END", cur]: cur = None
def readdef(f):
    dbu = None; comps = {}; rows = {}; sec = False; cur = None
    for l in open(f):
        if l.startswith("UNITS DISTANCE MICRONS"): dbu = int(l.split()[3])
        if l.startswith("ROW "):
            t = l.split(); x0, y, n, sx = int(t[3]), int(t[4]), int(t[7]), int(t[11])
            rows[y] = (x0, x0 + n * sx, sx)
        if l.startswith("COMPONENTS"): sec = True; continue
        if l.startswith("END COMPONENTS"): sec = False; continue
        if sec:
            m = re.match(r"\s*-\s+(\S+)\s+(\S+)", l)
            if m: cur = (m.group(1), m.group(2))
            m = re.search(r"\+\s*(PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\S+)", l)
            if m and cur: comps[cur[0]] = (cur[1], m.group(1), int(m.group(2)), int(m.group(3))); cur = None
    return dbu, comps, rows
dbu, comps, rows = readdef(sys.argv[1])
_, src, _ = readdef(sys.argv[2])
bad = []
offRow = offGrid = 0
byRow = collections.defaultdict(list)
for n, (m, st, x, y) in comps.items():
    w = round(size[m][0] * dbu)
    if y not in rows: offRow += 1; continue
    x0, x1, sx = rows[y]
    if (x - x0) % sx or x < x0 or x + w > x1: offGrid += 1
    byRow[y].append((x, x + w, n))
if offRow: bad.append(f"{offRow} component(s) off every row")
if offGrid: bad.append(f"{offGrid} component(s) off the site grid or outside their row")
moved = sum(1 for n, c in src.items() if c[1] == "FIXED" and (n not in comps or comps[n][1:] != c[1:]))
if moved: bad.append(f"{moved} FIXED component(s) not where the input held them")
pairs = 0
for y, L in byRow.items():
    L.sort()
    end = None
    for a, b, n in L:
        if end is not None and a < end: pairs += 1
        end = b if end is None or b > end else end
if pairs: bad.append(f"{pairs} overlap(s)")
nFix = sum(1 for c in comps.values() if c[1] == "FIXED")
out = f"check_obs: {os.path.basename(sys.argv[1])}: {len(comps) - nFix} cells, {nFix} fixed, {len(rows)} rows, {pairs} overlap(s)"
print(out + (": ok" if not bad else ": FAIL " + "; ".join(bad)))
sys.exit(1 if bad else 0)

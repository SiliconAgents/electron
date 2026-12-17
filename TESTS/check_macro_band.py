#!/usr/bin/env python3
"""check_macro_band.py <def> <instance prefix> --lef a.lef [--lef b.lef ...]

The hard macros (LEF CLASS not CORE) whose names start with the prefix ("mw0/"),
read from a written DEF in integer DBU -- never from the tool's own report:

  macros: N
  band: <w> x <h> um          the bounding box of their footprints
  rows: R                     distinct bottom edges
  overlaps: K                 macro pairs whose footprints overlap
  gap x: <um>                 the smallest edge-to-edge distance between two
                              of them side by side (y spans overlap), "none"
  gap y: <um>                 the same one above the other (x spans overlap)
  outside die: K              macros not inside DIEAREA
  with --ref <def> (the same design before legalize_flat):
  moved: K, worst <um>        macros not where the reference has them
  outside ref band: K         macros reaching past the reference's band

Written apart from electron on purpose: a check that shares the code shares its
mistakes."""
import argparse, re, sys

ap = argparse.ArgumentParser()
ap.add_argument("deff")
ap.add_argument("prefix")
ap.add_argument("--lef", action="append", default=[])
ap.add_argument("--ref")
A = ap.parse_args()

size, cls, cur = {}, {}, None
for p in A.lef:
    for l in open(p):
        t = l.split()
        if not t: continue
        if t[0] == "MACRO": cur = t[1]
        elif cur and t[0] == "CLASS": cls[cur] = t[1]
        elif cur and t[0] == "SIZE": size[cur] = (float(t[1]), float(t[3]))
        elif cur and t[0] == "END" and len(t) > 1 and t[1] == cur: cur = None

def read(path):
    dbu, die, M = None, None, {}
    inC, name, ref = False, None, None
    for l in open(path):
        if l.startswith("UNITS DISTANCE MICRONS"): dbu = int(l.split()[3])
        if l.startswith("DIEAREA"):
            v = [int(x) for x in re.findall(r"-?\d+", l)]; die = (v[0], v[1], v[2], v[3])
        if l.startswith("COMPONENTS"): inC = True; continue
        if l.startswith("END COMPONENTS"): break
        if not inC: continue
        s = l.strip()
        if s.startswith("- "):
            t = s.split(); name, ref = t[1].replace("\\", ""), t[2]
        m = re.search(r"\+\s*(?:PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\w+)", l)
        if m and name is not None:
            if name.startswith(A.prefix) and ref in size and not cls.get(ref, "CORE").startswith("CORE"):
                w, h = (round(size[ref][0] * dbu), round(size[ref][1] * dbu))
                if m.group(3) in ("E", "W", "FE", "FW"): w, h = h, w
                x, y = int(m.group(1)), int(m.group(2))
                M[name] = (x, y, x + w, y + h)
            name = None
    return dbu, die, M


dbu, die, MM = read(A.deff)
M = [MM[k] for k in sorted(MM)]
if not M: sys.exit(f"check_macro_band: no hard macro under {A.prefix} in {A.deff}")

x0 = min(b[0] for b in M); y0 = min(b[1] for b in M); x1 = max(b[2] for b in M); y1 = max(b[3] for b in M)
ov, gx, gy = 0, None, None
for i in range(len(M)):
    for j in range(i + 1, len(M)):
        a, b = M[i], M[j]
        dx = max(a[0], b[0]) - min(a[2], b[2])
        dy = max(a[1], b[1]) - min(a[3], b[3])
        if dx < 0 and dy < 0: ov += 1
        elif dy < 0: gx = dx if gx is None or dx < gx else gx
        elif dx < 0: gy = dy if gy is None or dy < gy else gy
out = sum(1 for b in M if b[0] < die[0] or b[1] < die[1] or b[2] > die[2] or b[3] > die[3])
fmt = lambda g: "none" if g is None else f"{g / dbu:.3f}"
print(f"macros: {len(M)}")
print(f"band: {(x1 - x0) / dbu:.2f} x {(y1 - y0) / dbu:.2f} um")
print(f"rows: {len(set(b[1] for b in M))}")
print(f"overlaps: {ov}")
print(f"gap x: {fmt(gx)}")
print(f"gap y: {fmt(gy)}")
print(f"outside die: {out}")
if A.ref:
    _, _, R = read(A.ref)
    mv = [max(abs(MM[k][0] - R[k][0]), abs(MM[k][1] - R[k][1])) for k in sorted(MM) if k in R and MM[k] != R[k]]
    print(f"moved: {len(mv)}, worst {(max(mv) if mv else 0) / dbu:.3f} um")
    b = (min(r[0] for r in R.values()), min(r[1] for r in R.values()), max(r[2] for r in R.values()), max(r[3] for r in R.values()))
    print(f"outside ref band: {sum(1 for r in M if r[0] < b[0] or r[1] < b[1] or r[2] > b[2] or r[3] > b[3])}")

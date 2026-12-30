#!/usr/bin/env python3
"""nangate_stray_cells: an independent read of a written DEF.

For every combinational cell (not a flop or latch, by its LEF name), its
distance to the optimal region of its nets -- per net the box of the net's
other cells and pins, the region between the middle two of those boxes'
low and high edges, in x and y -- from cell centres and pin locations, as
place_stray_cells measures it but from the DEF, not from the session.

Prints: strays <n> assign <n> hpwl_um <f> overlaps <n> components <md5 of
the sorted component records> and, with --cell,
off <name> <um> for each named cell.  Overlaps are counted in integer DBU,
for a legalized DEF.
"""
import argparse, hashlib, re, sys

ap = argparse.ArgumentParser()
ap.add_argument("def_file"); ap.add_argument("lef")
ap.add_argument("--min_um", type=float, default=40.0)
ap.add_argument("--fanout_limit", type=int, default=100)
ap.add_argument("--cell", action="append", default=[])
a = ap.parse_args()

size = {}
cur = None
for l in open(a.lef):
    m = re.match(r"\s*MACRO\s+(\S+)", l)
    if m:
        cur = m.group(1)
    m = re.match(r"\s*SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", l)
    if m and cur:
        size[cur] = (float(m.group(1)), float(m.group(2)))

txt = open(a.def_file).read()
dbu = int(re.search(r"UNITS\s+DISTANCE\s+MICRONS\s+(\d+)", txt).group(1))
comps = {}
sec = re.search(r"\nCOMPONENTS.*?\nEND COMPONENTS", txt, re.S).group(0)
for m in re.finditer(r"-\s+(\S+)\s+(\S+)\s*\+\s*(PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\S+)", sec):
    n, ref, st, x, y, o = m.groups()
    w, h = size.get(ref, (0.0, 0.0))
    if o in ("E", "W", "FE", "FW"):
        w, h = h, w
    W, H = int(round(w * dbu)), int(round(h * dbu))
    comps[n] = (ref, st, int(x), int(y), W, H)
pins = {}
psec = re.search(r"\nPINS.*?\nEND PINS", txt, re.S)
if psec:
    for m in re.finditer(r"-\s+(\S+)\s+\+\s+NET\s+(\S+).*?PLACED\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)", psec.group(0), re.S):
        pins[m.group(1)] = (int(m.group(3)), int(m.group(4)))
nets = []
nsec = re.search(r"\nNETS.*?\nEND NETS", txt, re.S).group(0)
for blk in nsec.split("\n  - ")[1:]:
    pts = set()
    for m in re.finditer(r"\(\s*(\S+)\s+(\S+)\s*\)", blk):
        i, p = m.groups()
        if i == "PIN" and p in pins:
            pts.add(("P", p))
        elif i in comps:
            pts.add(("C", i))
    if len(pts) >= 2:
        nets.append(sorted(pts))

def xy(k):
    if k[0] == "P":
        return pins[k[1]]
    ref, st, x, y, w, h = comps[k[1]]
    return (x + w / 2.0, y + h / 2.0)

hpwl = 0.0
of = {}
for e, pts in enumerate(nets):
    c = [xy(k) for k in pts]
    hpwl += max(p[0] for p in c) - min(p[0] for p in c) + max(p[1] for p in c) - min(p[1] for p in c)
    if len(pts) < a.fanout_limit:
        for k in pts:
            if k[0] == "C":
                of.setdefault(k[1], []).append(e)

seq = re.compile(r"^(S?DFF|DL[HL]|SDFF|TLAT)")
strays, asg, off = 0, 0, {}
for n, es in of.items():
    ref = comps[n][0]
    if comps[n][1] != "PLACED" or seq.match(ref):
        continue
    ex, ey = [], []
    for e in es:
        c = [xy(k) for k in nets[e] if k != ("C", n)]
        ex += [min(p[0] for p in c), max(p[0] for p in c)]
        ey += [min(p[1] for p in c), max(p[1] for p in c)]
    ex.sort(); ey.sort(); k = len(ex) // 2
    x, y = xy(("C", n))
    d = max(0.0, ex[k - 1] - x, x - ex[k]) + max(0.0, ey[k - 1] - y, y - ey[k])
    off[n] = d / dbu
    if off[n] >= a.min_um:
        strays += 1
        asg += 1 if re.search(r"(^|/)bt_assign_buf_\d+$", n) else 0

# overlaps among placed cells, integer DBU, a sweep in x
boxes = sorted((x, y, x + w, y + h) for (ref, st, x, y, w, h) in comps.values() if w and h)
ov, act = 0, []
for b in boxes:
    act = [o for o in act if o[2] > b[0]]
    ov += sum(1 for o in act if o[1] < b[3] and b[1] < o[3])
    act.append(b)
dig = hashlib.md5("\n".join(f"{n} {c[0]} {c[1]} {c[2]} {c[3]}" for n, c in sorted(comps.items())).encode()).hexdigest()
print(f"strays {strays} assign {asg} hpwl_um {hpwl / dbu:.1f} overlaps {ov} components {dig}")
for n in a.cell:
    print(f"off {n} {off.get(n, -1):.1f}")

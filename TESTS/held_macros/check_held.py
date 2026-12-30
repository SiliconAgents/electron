#!/usr/bin/env python3
"""check_held.py <placed.def> [--between]: where block A3's cells went in
nangate_held_macros, and whether its two macros are where the floorplan held
them (A3/ram0 FIXED at 1.9,46.2 N; A3/ram1 FIXED at 95,80 FN).

Prints A3's cells: how many, their centre and the box holding 90% of them
(5th to 95th percentile), um.  --between: fails unless that centre lies
between the two macros in x -- the block was pulled toward both."""
import re
import sys

f = sys.argv[1]
dbu, comps, sec, stmt = 1000, {}, None, ""
for l in open(f):
    if l.startswith("UNITS DISTANCE MICRONS"):
        dbu = int(l.split()[3])
    if l.startswith("COMPONENTS"):
        sec = "C"; continue
    if l.startswith("END COMPONENTS"):
        break
    if sec != "C":
        continue
    stmt += " " + l.strip()
    if not stmt.rstrip().endswith(";"):
        continue
    m = re.match(r"\s*-\s+(\S+)\s+(\S+).*\+\s+(PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)", stmt)
    if m:
        comps[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)) / dbu, int(m.group(5)) / dbu, m.group(6))
    stmt = ""
want = {"A3/ram0": ("FIXED", 1.9, 46.2, "N"), "A3/ram1": ("FIXED", 95.0, 80.0, "FN")}
bad = 0
for n, (st, x, y, o) in want.items():
    c = comps.get(n)
    if not c or c[1] != st or abs(c[2] - x) > 1e-6 or abs(c[3] - y) > 1e-6 or c[4] != o:
        print(f"check_held: {n} is {c}, not {st} at {x} {y} {o}")
        bad += 1
xs = sorted(c[2] for n, c in comps.items() if n.startswith("A3/") and c[0] != "TESTRAM")
ys = sorted(c[3] for n, c in comps.items() if n.startswith("A3/") and c[0] != "TESTRAM")
if not xs:
    print("check_held: no cells of A3"); sys.exit(1)
cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
p = lambda v, q: v[int(q * (len(v) - 1))]
print(f"check_held: A3: {len(xs)} cells, centre {cx:.1f},{cy:.1f} um, 90% of them in "
      f"x {p(xs, 0.05):.1f}..{p(xs, 0.95):.1f} y {p(ys, 0.05):.1f}..{p(ys, 0.95):.1f}")
if "--between" in sys.argv and not (1.9 + 9.88 < cx < 95.0):
    print(f"check_held: A3's centre x {cx:.1f} is not between its macros (11.8 .. 95.0)")
    bad += 1
sys.exit(1 if bad else 0)

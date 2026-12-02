#!/usr/bin/env python3
"""nangate_multirow_rows: the ROW lines of electron's DEFs, checked without
electron.  usage: check_multirow.py <legal.def> [<other.def> ...] [--strip out.def]

In the first DEF: the base site's rows alternate N/FS a row height apart; each
row-start site (tallStartN on N, tallStartFS on FS) has one row on every base
row of its orientation with a base row above it, same x and y, no wider than
the base row, step = the site width; no row name twice.  Every other DEF must
have exactly the same set of ROW lines (names included).  --strip writes the
first DEF with its site rows taken out."""
import re, sys
args = sys.argv[1:]; strip = None
if "--strip" in args:
    i = args.index("--strip"); strip = args[i + 1]; del args[i:i + 2]
def rows(f):
    out = []
    for l in open(f):
        if l.startswith("ROW "):
            s = l.split(); out.append((s[1], s[2], int(s[3]), int(s[4]), s[5], int(s[7]), int(s[9]), int(s[11]), int(s[12])))
    return out
def die(m): print("check_multirow: " + m); sys.exit(1)
R = rows(args[0])
names = [r[0] for r in R]
if len(names) != len(set(names)): die("a row name is written twice in " + args[0])
base = sorted([r for r in R if r[1] == "NCSU_FreePDK_45nm"], key=lambda r: r[3])
if len(base) < 4: die("too few base rows")
h = base[1][3] - base[0][3]
for a, b in zip(base, base[1:]):
    if b[3] - a[3] != h or a[4] == b[4]: die("base rows do not alternate a row apart")
ys = {r[3]: r for r in base}
for site, o in (("tallStartN", "N"), ("tallStartFS", "FS")):
    got = sorted([r for r in R if r[1] == site], key=lambda r: r[3])
    want = [r for r in base if r[4] == o and r[3] + h in ys]
    if [r[3] for r in got] != [r[3] for r in want]: die(f"{site}: rows at {len(got)} y's, want {len(want)}")
    for g, w in zip(got, want):
        if g[4] != o or g[2] != w[2] or g[5] * g[7] > w[5] * w[7] or g[7] != w[7]:
            die(f"{site} row {g[0]} does not sit on its base row {w[0]}")
print(f"check_multirow: {args[0]}: {len(base)} base rows, " +
      ", ".join(f"{s} {sum(1 for r in R if r[1] == s)}" for s in ("tallStartN", "tallStartFS")))
for f in args[1:]:
    if sorted(rows(f)) != sorted(R): die(f"{f}: ROW lines differ from {args[0]} ({len(rows(f))} vs {len(R)})")
    print(f"check_multirow: {f}: the same {len(R)} ROW lines")
if strip:
    with open(strip, "w") as o:
        for l in open(args[0]):
            if l.startswith("ROW ") and l.split()[2] in ("tallStartN", "tallStartFS"): continue
            o.write(l)

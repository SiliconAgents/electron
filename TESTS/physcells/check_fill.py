#!/usr/bin/env python3
"""nangate_fill: def_fill's DEF, checked without def_fill.
usage: check_fill.py <input def> <filled def[.gz]> <site> <prefix> <lef>...

A site-count bitmap per row (difference arrays and a running sum), not
def_fill's sorted intervals.  Checks:
  - every filler is on the site grid and a whole number of sites wide
    (another cell, a macro, may not be: every site it touches is its own);
  - every row site outside the hard placement blockages is covered, and no
    filler overlaps anything (another filler, a cell, a blockage);
    sites two input cells share are reported, not failed;
  - every filler is FIXED, one row tall, at a row's y in its orientation;
  - every component of the input is in the output, unchanged, and the
    COMPONENTS count matches the records.
Seconds on a 4M-cell tile; the time is reading the two DEFs.
"""
import gzip, re, sys, time
import numpy as np

inp, outp, SITE, PRE = sys.argv[1:5]
lefs = sys.argv[5:]
t0 = time.time()


def die(m):
    print("check_fill: " + m)
    sys.exit(1)


def text(f):
    return (gzip.open(f, "rt") if f.endswith(".gz") else open(f)).read()


size = {}
for f in lefs:
    m = None
    for l in open(f):
        s = l.split()
        if not s:
            continue
        if s[0] == "MACRO":
            m = s[1]
        elif m and s[0] == "SIZE":
            size[m] = (float(s[1]), float(s[3]))
        elif m and s[0] == "END" and len(s) > 1 and s[1] == m:
            m = None

REC = re.compile(r"^\s*-\s+(\S+)\s+(\S+)([^;]*);", re.M)
PLACE = re.compile(r"\+\s*(PLACED|FIXED|COVER)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\S+)")


def read(f):
    t = text(f)
    dbu = int(re.search(r"UNITS DISTANCE MICRONS\s+(\d+)", t).group(1))
    rows = [l.split() for l in re.findall(r"^ROW .*$", t, re.M)]
    a = t.index("\nCOMPONENTS ")
    b = t.index("\nEND COMPONENTS", a)
    header = int(t[a:a + 40].split()[1])
    recs = REC.findall(t, a, b)
    # hard placement blockages: the sites they touch must hold no filler
    blk = []
    a = t.find("\nBLOCKAGES ")
    if a >= 0:
        for s in t[a:t.index("\nEND BLOCKAGES", a)].split(";"):
            s = s.strip()
            if s.startswith("- PLACEMENT") and "+ SOFT" not in s and "+ PARTIAL" not in s:
                for q in re.findall(r"RECT\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)", s):
                    x1, y1, x2, y2 = map(int, q)
                    blk.append((min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))
    return dbu, rows, recs, header, blk


_, _, rin, _, _ = read(inp)
dbu, rows, rout, header, blks = read(outp)
if header != len(rout):
    die("COMPONENTS says %d, %d records" % (header, len(rout)))
norm = lambda r: hash((r[0], r[1], " ".join(r[2].split())))
h_in = np.sort(np.array([norm(r) for r in rin if not r[0].startswith(PRE)], dtype=np.int64))
h_out = np.sort(np.array([norm(r) for r in rout if not r[0].startswith(PRE)], dtype=np.int64))
if not np.array_equal(h_in, h_out):
    die("the input's components are not all in the output unchanged")
nfill = sum(1 for r in rout if r[0].startswith(PRE))
if not nfill:
    die("no filler named %s*" % PRE)

rows = [r for r in rows if r[2] == SITE]
sw = min(int(r[11]) for r in rows if int(r[7]) > 1)
x0 = min(int(r[3]) for r in rows)
ys = np.array(sorted(set(int(r[4]) for r in rows)), dtype=np.int64)
H = int(np.min(np.diff(ys)))
li = {int(y): i for i, y in enumerate(ys)}
orient = {}
seg = []
for r in rows:
    x, y, nx = int(r[3]), int(r[4]), int(r[7])
    if (x - x0) % sw:
        die("row off the site grid")
    orient.setdefault(int(y), r[5])
    seg.append((li[y], (x - x0) // sw, (x - x0) // sw + nx))
W = max(s[2] for s in seg)
NL = len(ys)

# components: x, y, w, h (DBU), filler flag
cell_ix, cw, ch = {}, [], []
X, Y, C, F, ROT = [], [], [], [], []
for name, cell, rest in rout:
    m = PLACE.search(rest)
    if not m:
        continue
    c = cell_ix.get(cell)
    if c is None:
        if cell not in size:
            die("%s is in no LEF given" % cell)
        c = cell_ix[cell] = len(cw)
        cw.append(round(size[cell][0] * dbu))
        ch.append(round(size[cell][1] * dbu))
    X.append(int(m.group(2))); Y.append(int(m.group(3))); C.append(c)
    o = m.group(4)
    ROT.append(o in ("E", "W", "FE", "FW"))
    if name.startswith(PRE):
        if m.group(1) != "FIXED" or int(m.group(3)) not in orient or orient[int(m.group(3))] != o:
            die("filler %s not FIXED on a row in its orientation" % name)
        F.append(True)
    else:
        F.append(False)
X, Y, C = np.array(X), np.array(Y), np.array(C)
F, ROT = np.array(F), np.array(ROT)
cw, ch = np.array(cw, dtype=np.int64), np.array(ch, dtype=np.int64)
w = np.where(ROT, ch[C], cw[C])
h = np.where(ROT, cw[C], ch[C])
bad = F & (((X - x0) % sw != 0) | (w % sw != 0) | (h != H))
if bad.any():
    die("%d filler(s) off the site grid or not one row tall" % int(bad.sum()))

# rows each component touches, sites rounded outward
r0 = np.searchsorted(ys + H, Y, side="right")
r1 = np.searchsorted(ys, Y + h, side="left") - 1
n = np.maximum(r1 - r0 + 1, 0)
it = np.repeat(np.arange(len(n)), n)
row = r0[it] + (np.arange(len(it)) - (np.cumsum(n) - n)[it])
s0 = np.clip((X[it] - x0) // sw, 0, W)
s1 = np.clip(-((x0 - X[it] - w[it]) // sw), 0, W)
ok = s1 > s0
stride = W + 1


def bitmap(sel):
    d = np.bincount(row[sel] * stride + s0[sel], minlength=NL * stride) \
      - np.bincount(row[sel] * stride + s1[sel], minlength=NL * stride)
    return np.cumsum(d.reshape(NL, stride), axis=1)[:, :W]


count = bitmap(ok)                  # everything
fcount = bitmap(ok & F[it])         # fillers alone

inrow = np.zeros((NL, W + 1), dtype=np.int8)
for (l, a, b) in seg:
    inrow[l, a] += 1
    inrow[l, b] -= 1
inrow = np.cumsum(inrow, axis=1)[:, :W] > 0

# the hard placement blockages, every site they touch
blocked = np.zeros((NL, W), dtype=bool)
for (bx0, by0, bx1, by1) in blks:
    a0, a1 = np.searchsorted(ys + H, by0, side="right"), np.searchsorted(ys, by1, side="left") - 1
    c0, c1 = max((bx0 - x0) // sw, 0), min(-((x0 - bx1) // sw), W)
    if a1 >= a0 and c1 > c0:
        blocked[a0:a1 + 1, c0:c1] = True

# an error is a filler on anything (another filler, a cell, a blockage) or an
# empty site outside the blockages.  Two of the input's own cells sharing a
# site is not the fill's doing: two macros stacked with their edges off the
# row grid each touch half of the row between them, abutting, and a
# whole-site bitmap counts it twice -- reported, not failed.
over_m = inrow & (fcount >= 1) & ((count >= 2) | blocked)
hole_m = inrow & (count == 0) & ~blocked
bad = over_m | hole_m
if bad.any():
    l, s = np.nonzero(bad)
    die("%d site(s) where a filler overlaps something or a blockage, %d left empty; first at x %d y %d"
        % (int(over_m.sum()), int(hole_m.sum()), x0 + s[0] * sw, ys[l[0]]))
shared = int(np.count_nonzero(inrow & (fcount == 0) & (count >= 2)))
nblk = int(np.count_nonzero(inrow & blocked & (count == 0)))
print("check_fill: %d filler(s); every one of %d row site(s) covered, no filler overlapping anything; "
      "the input's %d component(s) unchanged (%.0fs)" % (nfill, int(inrow.sum()) - nblk, len(h_in), time.time() - t0))
if blks:
    print("check_fill: %d placement blockage(s): %d site(s) inside left empty, no filler in one" % (len(blks), nblk))
if shared:
    print("check_fill: %d site(s) shared by two of the input's own cells (macros abutting off the row grid, "
          "or an overlap already in the input) -- no filler there" % shared)

#!/usr/bin/env python3
"""check_dissolve.py <original.v> <top> <placed.def>: a dissolved netlist, placed.

Independent of electron: the placed DEF holds exactly the leaf instances of the
ORIGINAL netlist, flattened by netlist_flatten_below's own reader, each of the
same cell; and no two of them overlap, checked as rectangles in integer DBU
(a float check invents overlaps at row boundaries).  Electron keeps the
backslash of an escaped instance name in the flat name (\\V1/_04_ inside
V10/V5 comes out V10/V5/\\V1/_04_), so it is taken out before comparing.
The buffers elaborate puts on assigns (bt_assign_buf_N) are not in the
netlist; they are counted and reported, and overlap-checked with the rest."""
import importlib.machinery
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
nfb = importlib.machinery.SourceFileLoader(
    'nfb', os.path.join(here, '..', '3RDBIN', 'netlist_flatten_below')).load_module()
orig, top, deff = sys.argv[1:4]
sys.setrecursionlimit(100000)
_, cells = nfb.pin_nets(orig, top)

size = {}
m = None
for line in open(os.path.join(here, 'library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef')):
    t = line.split()
    if len(t) >= 2 and t[0] == 'MACRO':
        m = t[1]
    elif m and len(t) >= 4 and t[0] == 'SIZE':
        size[m] = (t[1], t[3])

dbu, comps, sec, stmt = 1000, {}, False, ''
for line in open(deff):
    if line.startswith('UNITS DISTANCE MICRONS'):
        dbu = int(line.split()[3])
    if line.startswith('COMPONENTS'):
        sec = True
        continue
    if line.startswith('END COMPONENTS'):
        break
    if not sec:
        continue
    stmt += ' ' + line.strip()
    if not stmt.rstrip().endswith(';'):
        continue
    t = stmt.split()
    stmt = ''
    p = re.search(r'\+ (?:PLACED|FIXED) \( (-?\d+) (-?\d+) \) (\w+)', ' '.join(t))
    comps[t[1].replace('\\', '')] = (t[2], p)

bad = 0
want = {p: c for p, c in cells.items()}
got = {n: c for n, (c, _) in comps.items() if not n.rsplit('/', 1)[-1].startswith('bt_assign_buf_')}
abuf = len(comps) - len(got)
if want != got:
    print('instances differ: %d only in the netlist, %d only in the DEF, %d of another cell'
          % (len(set(want) - set(got)), len(set(got) - set(want)),
             sum(1 for k in set(want) & set(got) if want[k] != got[k])))
    bad += 1


def dbu_of(s):
    a, _, b = s.partition('.')
    b = (b + '0000')[:4]
    return (int(a) * 10000 + int(b)) * dbu // 10000


boxes, unplaced = [], 0
for n, (c, p) in comps.items():
    if not p:
        unplaced += 1
        continue
    w, h = (dbu_of(v) for v in size[c])
    if p.group(3) in ('E', 'W', 'FE', 'FW'):
        w, h = h, w
    x, y = int(p.group(1)), int(p.group(2))
    boxes.append((x, x + w, y, y + h, n))
if unplaced:
    print('%d instance(s) not placed' % unplaced)
    bad += 1
boxes.sort()
active, over = [], 0
for b in boxes:
    active = [a for a in active if a[1] > b[0]]
    over += sum(1 for a in active if a[2] < b[3] and b[2] < a[3])
    active.append(b)
if over:
    print('%d overlapping pair(s)' % over)
    bad += 1
print('check_dissolve: %d instances, the netlist\'s %d and %d assign buffers, %d overlaps -- %s'
      % (len(comps), len(cells), abuf, over, 'OK' if not bad else 'FAILED'))
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""Check register clones in a written DEF, independently of electron.

    check_clone.py <pre.def> <post.def> <clones.tsv> <cells.lef>

From the two DEFs and the LEF only (clone_check's own report is not read):
  * every clone is its register's cell, every INPUT pin of the cell on the
    register's net, out_pin on out_net and no other output connected;
  * out_net holds exactly the loads the clones file lists, plus the clone;
  * with every clone undone -- out_net's loads back on reg_net, the clone off
    every net and out of the components -- the pins and instance names are
    the pre-clone DEF's, compared as sorted records;
  * no two cells overlap, in integer DBU.
Prints a summary; exits 1 on any failure.
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apply"))
from check_repeat import read_def, read_lef  # noqa: E402


def overlaps(comps, size, dbu):
    rects = []
    for name, (cell, x, y, _o) in comps.items():
        if x is None or cell not in size:
            continue
        rects.append((x, y, x + round(size[cell][0] * dbu), y + round(size[cell][1] * dbu), name))
    bad = []
    for a in range(len(rects)):
        for b in range(a + 1, len(rects)):
            ra, rb = rects[a], rects[b]
            if ra[0] < rb[2] and rb[0] < ra[2] and ra[1] < rb[3] and rb[1] < ra[3]:
                bad.append((ra[4], rb[4]))
    return bad


def main(pre, post, tsv, lef):
    size, dirs = read_lef(lef)
    _d0, comps0, nets0 = read_def(pre)
    dbu, comps, nets = read_def(post)
    fails = []
    netOf = {}
    for n, pins in nets.items():
        for p in pins:
            netOf[p] = n
    rows = []
    for line in open(tsv):
        if line.startswith("#") or line.startswith("original\t") or not line.strip():
            continue
        f = line.rstrip("\n").split("\t")
        rows.append(dict(reg=f[0], cl=f[1], op=f[6], regnet=f[7], net=f[8],
                         loads=sorted(tuple(x.rsplit("/", 1)) for x in f[10].split()) if len(f) > 10 else []))
    nloads = 0
    for r in rows:
        reg, cl = r["reg"], r["cl"]
        if cl not in comps or reg not in comps:
            fails.append(f"{cl} or {reg} not in {post}")
            continue
        cell = comps[cl][0]
        if cell != comps[reg][0]:
            fails.append(f"{cl} is {cell}, {reg} is {comps[reg][0]}")
        for p, d in dirs.get(cell, {}).items():
            nc, no = netOf.get((cl, p)), netOf.get((reg, p))
            if d == "INPUT" and nc != no:
                fails.append(f"{cl}/{p} on {nc}, {reg}/{p} on {no}")
            if d == "OUTPUT" and p != r["op"] and nc is not None:
                fails.append(f"{cl}/{p} drives {nc}")
        if netOf.get((cl, r["op"])) != r["net"]:
            fails.append(f"{cl}/{r['op']} is not on {r['net']}")
        loads = sorted(p for p in nets.get(r["net"], []) if p[0] != cl)
        if loads != r["loads"]:
            fails.append(f"{r['net']} holds {loads}, the clones file says {r['loads']}")
        nloads += len(loads)

    # undo, on what was read from the post DEF
    undo = {n: list(p) for n, p in nets.items()}
    clones = {r["cl"] for r in rows}
    for r in rows:
        undo.setdefault(r["regnet"], []).extend(p for p in undo.pop(r["net"], []) if p[0] != r["cl"])
    rec = sorted((n, a, b) for n, ps in undo.items() for a, b in ps if a not in clones)
    rec0 = sorted((n, a, b) for n, ps in nets0.items() for a, b in ps)
    if rec != rec0:
        d1 = sorted(set(rec) - set(rec0))
        d0 = sorted(set(rec0) - set(rec))
        fails.append(f"undone: {len(d1)} pin(s) only after, {len(d0)} only before, e.g. {(d1 or d0)[:2]}")
    if sorted(set(comps) - clones) != sorted(comps0):
        fails.append("undone: the instance names are not the pre-clone DEF's")
    if sorted(set(undo) - {r["net"] for r in rows}) != sorted(nets0):
        fails.append("undone: the net names are not the pre-clone DEF's")
    ov = overlaps(comps, size, dbu)
    if ov:
        fails.append(f"{len(ov)} overlapping pair(s), e.g. {ov[0]}")
    print(f"check_clone: {len(rows)} clone(s), {nloads} load(s) on them, {len(rec)} pin(s) equal to the "
          f"pre-clone DEF once undone, {len(ov)} overlap(s)" if not fails else
          f"check_clone: {len(rows)} clone(s), {len(fails)} failure(s)")
    for f in fails[:10]:
        print("check_clone: FAIL: " + f)
    return 1 if fails else 0


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))

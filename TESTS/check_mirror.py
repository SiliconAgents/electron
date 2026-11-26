#!/usr/bin/env python3
"""Check that mirrored children were reflected in their boxes.

  check_mirror.py before.def after.def V10=FN V11=FS V12=S [V9=N ...]
  check_mirror.py --pair placed.def A B=FS [C=FN ...]

--pair: one placement, several instances of one module: A as placed (N), the
others mirrored in their slots by a floorplan spec (inst@FS).  Each must hold
A's internal placement reflected: per axis not mirrored, coordinate_B -
coordinate_A is one constant (their boxes' offset); per axis mirrored,
coordinate_A + coordinate_B is one constant per master.

before.def has every child at N; after.def the same placement with the named
children mirrored (set_hier_orient, then hier2flat).  No cell widths are
needed: mirrored left to right, a cell keeps its y and x_before + x_after is
one constant for every cell of its master (the box's two edges less the cell's
width); top to bottom the same holds for y.  Orientations flip in pairs (FN:
N<->FN, FS<->S; FS: N<->FS, FN<->S; S: N<->S, FN<->FS).  A child at N must not
have moved at all, nor any cell outside the named children.  Exits non-zero,
saying which, if not.
"""
import re
import sys
from collections import defaultdict


def load(path):
    comps, on, buf = {}, False, ""
    for line in open(path):
        if line.startswith("COMPONENTS"):
            on = True
            continue
        if line.startswith("END COMPONENTS"):
            break
        if not on:
            continue
        buf += " " + line.strip()
        if buf.rstrip().endswith(";"):
            m = re.search(r"-\s+(\S+)\s+(\S+).*?\+\s+(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)", buf)
            if m:
                comps[m.group(1)] = (m.group(2), int(m.group(3)), int(m.group(4)), m.group(5))
            buf = ""
    return comps


FLIP = {"FN": {"N": "FN", "FN": "N", "FS": "S", "S": "FS"},
        "FS": {"N": "FS", "FS": "N", "FN": "S", "S": "FN"},
        "S": {"N": "S", "S": "N", "FN": "FS", "FS": "FN"},
        "N": {o: o for o in ("N", "FN", "FS", "S")}}


def pair():
    c = load(sys.argv[2]); ref = sys.argv[3]
    others = dict(x.split("=") for x in sys.argv[4:])

    def under(inst):
        out = {}
        for n, v in c.items():
            parts = n.lstrip("\\").split("/", 1)
            if parts[0] == inst and len(parts) == 2:
                out[parts[1]] = v
        return out
    A = under(ref); bad = []
    if not A:
        print(f"check_mirror: no cells under {ref}"); return 1
    for inst, mode in others.items():
        B = under(inst)
        if set(B) != set(A):
            bad.append(f"{inst} and {ref} hold different cells ({len(B)} and {len(A)})"); continue
        mx, my = mode in ("FN", "S"), mode in ("FS", "S")
        dx, dy = defaultdict(set), defaultdict(set)
        for leaf, (m, xa, ya, oa) in A.items():
            _, xb, yb, ob = B[leaf]
            dx[m if mx else ""].add(xa + xb if mx else xb - xa)
            dy[m if my else ""].add(ya + yb if my else yb - ya)
            if FLIP[mode].get(oa, oa) != ob:
                bad.append(f"{inst}/{leaf}: orientation {oa} in {ref}, {ob} here; {mode} should give {FLIP[mode].get(oa)}")
        for axis, d in (("x", dx), ("y", dy)):
            for m, vals in d.items():
                if max(vals) - min(vals) > 1:
                    bad.append(f"{inst} {axis}{' ' + m if m else ''}: {len(vals)} values ({min(vals)}..{max(vals)}) -- not {ref} {'reflected' if m else 'shifted'}")
        print(f"check_mirror: {inst} ({mode}) against {ref}: {len(A)} cell(s)")
    for l in bad[:20]:
        print("check_mirror: " + l)
    if bad:
        print(f"check_mirror: {len(bad)} problem(s)"); return 1
    print("check_mirror: every mirrored instance holds the reference's placement reflected in its slot")
    return 0


def main():
    if sys.argv[1] == "--pair":
        return pair()
    a, b = load(sys.argv[1]), load(sys.argv[2])
    want = dict(x.split("=") for x in sys.argv[3:])
    bad = []
    if set(a) != set(b):
        bad.append(f"the two DEFs place different cells ({len(a)} and {len(b)})")
    sums = defaultdict(set)      # (child, axis, master) -> {x0 + x1}
    counts = defaultdict(int)
    for n, (m, x0, y0, o0) in a.items():
        if n not in b:
            continue
        _, x1, y1, o1 = b[n]
        child = n.lstrip("\\").split("/")[0]
        mode = want.get(child, "N")
        counts[mode] += 1
        if FLIP[mode].get(o0, o0) != o1:
            bad.append(f"{n}: orientation {o0} -> {o1}, {mode} should give {FLIP[mode].get(o0)}")
        mx, my = mode in ("FN", "S"), mode in ("FS", "S")
        if mx:
            sums[(child, "x", m)].add(x0 + x1)
        elif x0 != x1:
            bad.append(f"{n}: x moved {x0} -> {x1} under {mode}")
        if my:
            sums[(child, "y", m)].add(y0 + y1)
        elif y0 != y1:
            bad.append(f"{n}: y moved {y0} -> {y1} under {mode}")
    for (child, axis, m), s in sums.items():
        if max(s) - min(s) > 1:
            bad.append(f"{child} {m}: {axis}_before + {axis}_after takes {len(s)} values ({min(s)}..{max(s)}): not one reflection")
    for l in bad[:20]:
        print("check_mirror: " + l)
    if bad:
        print(f"check_mirror: {len(bad)} problem(s)")
        return 1
    print("check_mirror: " + ", ".join(f"{k} {v} cell(s)" for k, v in sorted(counts.items())) + " -- every mirrored child reflected in its box, the rest unmoved")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check that mirrored children were reflected in their boxes.

  check_mirror.py before.def after.def V10=FN V11=FS V12=S [V9=N ...]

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


def main():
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

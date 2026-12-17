#!/usr/bin/env python3
"""gen.py <out dir> <rows> <sites per row> <tap pitch in sites> <cells>

A design for legalize_flat with many small fixed obstacles, as boundary and
tap cells make them on a block: every row closed at both ends by a FIXED
two-site cell, and a FIXED one-site tap every <tap pitch> sites, staggered by
half a pitch on alternate rows.  <cells> movable BUF_X1/INV_X1, chained, are
PLACED at scattered points off the row and site grid, so legalize_flat has to
move every one of them around the taps.

Writes <out dir>/legal_obs.v and <out dir>/legal_obs.def (Nangate, 2000 DBU
per um: row 1.4 um, site 0.19 um).  Deterministic: no random module, the same
arguments give the same files."""
import sys, os
out, R, S, P, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
DBU, ROWH, SITE = 2000, 2800, 380
W = {"BUF_X1": 1140, "INV_X1": 760}
taps = []                                     # (name, master, x, y, orient)
for r in range(R):
    y, o = r * ROWH, ("N" if r % 2 == 0 else "FS")
    taps.append((f"bnd_{r}_l", "FILLCELL_X2", 0, y, o))
    taps.append((f"bnd_{r}_r", "FILLCELL_X2", (S - 2) * SITE, y, o))
    s = 2 + P // 2 + (P // 2 if r % 2 else 0)
    k = 0
    while s < S - 3:
        taps.append((f"tap_{r}_{k}", "FILLCELL_X1", s * SITE, y, o))
        s += P; k += 1
cells = []                                    # (name, master, x, y)
seed = 12345
def lcg():
    global seed
    seed = (seed * 1103515245 + 12345) % 2147483648
    return seed
for i in range(N):
    m = "BUF_X1" if i % 2 == 0 else "INV_X1"
    x = lcg() % (S * SITE - W[m])
    y = lcg() % ((R - 1) * ROWH)
    cells.append((f"u{i}", m, x, y))
with open(os.path.join(out, "legal_obs.v"), "w") as f:
    f.write("module legal_obs (a, z);\n  input a;\n  output z;\n")
    for i in range(1, N):
        f.write(f"  wire n{i};\n")
    for i, (n, m, _, _) in enumerate(cells):
        a = "a" if i == 0 else f"n{i}"
        z = "z" if i == N - 1 else f"n{i + 1}"
        f.write(f"  {m} {n} (.A({a}), .{'Z' if m == 'BUF_X1' else 'ZN'}({z}));\n")
    for n, m, _, _, _ in taps:
        f.write(f"  {m} {n} ();\n")
    f.write("endmodule\n")
with open(os.path.join(out, "legal_obs.def"), "w") as f:
    f.write("VERSION 5.7 ;\nDIVIDERCHAR \"/\" ;\nBUSBITCHARS \"[]\" ;\nDESIGN legal_obs ;\n")
    f.write(f"UNITS DISTANCE MICRONS {DBU} ;\n")
    f.write(f"DIEAREA ( 0 0 ) ( {S * SITE} {R * ROWH} ) ;\n")
    for r in range(R):
        f.write(f"ROW ROW_{r} NCSU_FreePDK_45nm 0 {r * ROWH} {'N' if r % 2 == 0 else 'FS'} DO {S} BY 1 STEP {SITE} 0 ;\n")
    f.write(f"COMPONENTS {len(cells) + len(taps)} ;\n")
    for n, m, x, y in cells:
        f.write(f"- {n} {m} + PLACED ( {x} {y} ) N ;\n")
    for n, m, x, y, o in taps:
        f.write(f"- {n} {m} + FIXED ( {x} {y} ) {o} ;\n")
    f.write("END COMPONENTS\nEND DESIGN\n")
print(f"gen.py: {R} rows of {S} sites, {len(taps)} fixed obstacle(s), {N} movable cell(s)")

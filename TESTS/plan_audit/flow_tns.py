#!/usr/bin/env python3
"""nangate_plan_verify's place_opt result: TNS -1000, 100 ns better for
every unit block A's target moves right of 0.20"""
import sys
fx = 0.2
for l in open(sys.argv[1]):
    f = l.rstrip("\n").split("\t")
    if f[:2] == ["top_m", "A"]:
        fx = float(f[2])
t = -1000.0 + 100.0 * (fx - 0.2)
print(f"photon: period 0.3120   WNS -0.5000   TNS {t:.2f}   100 violating endpoint(s) of 200")

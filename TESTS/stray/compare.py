#!/usr/bin/env python3
"""nangate_stray_cells: the legalized DEF with place_stray_cells against the
control's (check_stray.py outputs): no overlaps in either, fewer strays and
less wire with it."""
import sys

def read(p):
    f = open(p).readline().split()
    return dict(zip(f[0::2], f[1::2]))

a, b = read(sys.argv[1]), read(sys.argv[2])
print(f"nangate_stray_cells: legalized, strays {a['strays']} against the control's {b['strays']}; "
      f"wire {a['hpwl_um']} against {b['hpwl_um']} um; overlaps {a['overlaps']} and {b['overlaps']}")
ok = a["overlaps"] == "0" and b["overlaps"] == "0" and int(a["strays"]) < int(b["strays"]) \
    and float(a["hpwl_um"]) < float(b["hpwl_um"])
if not ok:
    print("nangate_stray_cells: the legalized placement is not better than the control's, or overlaps")
sys.exit(0 if ok else 1)

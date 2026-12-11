#!/usr/bin/env python3
"""Write nangate_clone's ECO files from the placed pre-clone DEF.

    make_ecos.py <pre.def> <outdir>

good.eco.tsv     RESIZE r1 (above its CLONE, so r1's clone is the new cell),
                 CLONE r0 and r1 at their registers' own locations (the
                 legalizer has to move them), CONN half of each one's loads
bad_<why>.eco.tsv one refusal each; apply_eco must change nothing
broken.eco.tsv   after the good one: moves r0's clone's D to a wrong net
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apply"))
from check_repeat import read_def  # noqa: E402

HEAD = "# kind\tfields (DBU)\n"


def main(pre, out):
    _dbu, comps, _nets = read_def(pre)
    os.makedirs(out, exist_ok=True)

    def loc(i):
        _c, x, y, o = comps[i]
        return str(x), str(y), o

    def clone(reg, cl, net, pin="Q"):
        x, y, o = loc(reg)
        return "\t".join(["CLONE", reg, cl, x, y, o, net, pin])

    def write(name, lines):
        with open(os.path.join(out, name), "w") as f:
            f.write(HEAD + "\n".join(lines) + "\n")

    good = ["RESIZE\tr1\tDFFR_X1\tDFFR_X2",
            clone("r0", "r0_cl", "q0_cl"),
            clone("r1", "r1_cl", "q1_cl")]
    good += [f"CONN\tq0_cl\ti{k}\tA" for k in (4, 5, 6, 7)]
    good += [f"CONN\tq1_cl\tn{k}\tA1" for k in (3, 4, 5)]
    write("good.eco.tsv", good)

    bad = {
        "noinst": [clone("r0", "x_cl", "x_n").replace("\tr0\t", "\tnosuch\t", 1)],
        "comb": [clone("g0", "g0_cl", "g0_n", "ZN")],
        "latch": [clone("l0", "l0_cl", "l0_n")],
        "icg": [clone("cg0", "cg0_cl", "cg0_n", "GCK")],
        "donttouch": [clone("d0nt_r2", "r2_cl", "r2_n")],
        "name": [clone("r0", "i0", "x_n")],
        "net": [clone("r0", "x_cl", "q1")],
        "outpin": [clone("r0", "x_cl", "x_n", "D")],
        "conn": [clone("r0", "x_cl", "x_n"), "CONN\tx_n\tn0\tA1"],
        "resize": [clone("r0", "x_cl", "x_n"), "RESIZE\tr0\tDFF_X1\tDFF_X2"],
    }
    for why, lines in bad.items():
        write(f"bad_{why}.eco.tsv", lines)
    write("broken.eco.tsv", ["CONN\td1\tr0_cl\tD"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])

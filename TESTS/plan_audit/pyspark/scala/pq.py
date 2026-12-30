#!/usr/bin/env python3
"""A stand-in for the Photon server's query client, for nangate_plan_audit.

  pq.py <endpoint> '<command>'

Answers wns, audit, blame, top, worst, where, moveby (and moveby undo), size and room from the fixtures
beside it, with a timing that is known in advance: TNS starts at -1000 and a
move changes it by the dot product of the move (um) with the weights in
want.tsv --
  SHIFT <path> wx wy    a SHIFT of exactly that path
  OWN <prefix> wx wy    INST lines for the cells directly under the prefix,
                        by their mean move
  WNS <path> wx wy      a SHIFT of that path moves WNS (from -0.5) instead
A test's own want.tsv, worst.tsv or blame.owners.tsv beside the endpoint
(<endpoint>.want.tsv ...) replaces the shared one.
blame writes blame.owners.tsv as its owners table and splits TNS 10% logic,
90% placement; top and worst answer the paths in worst.tsv (endpoint, slack,
the path's pins).
State (TNS, the undo stack, every command) is kept in <endpoint>.fake.json.
"""
import gzip
import json
import os
import shutil
import sys

FIX = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load(ep):
    p = ep + ".fake.json"
    if os.path.isfile(p):
        return json.load(open(p))
    pos = {}
    for l in open(os.path.join(FIX, "cells.tsv")):
        n, x, y = l.split()
        pos[n] = [float(x), float(y)]
    return {"tns": -1000.0, "stack": [], "log": [], "pos": pos, "gain": {}}


def fixture(ep, name):
    """a test's own copy beside the endpoint (<endpoint>.<name>), else the shared one"""
    return ep + "." + name if os.path.isfile(ep + "." + name) else os.path.join(FIX, name)


def want(ep):
    w = {}
    for l in open(fixture(ep, "want.tsv")):
        k, p, x, y = l.split()
        w[(k, p)] = (float(x), float(y))
    return w


def main():
    ep, cmd = sys.argv[1], sys.argv[2]
    st = load(ep)
    st["log"].append(cmd)
    f = cmd.split()
    out = []
    wns = st.get("wns", -0.5)
    if f[0] == "wns":
        out.append(f"WNS {wns:.4f} TNS {st['tns']:.1f} violating 100")
    elif f[0] == "audit":
        prefix = f[1]
        #<!-- a block's deficit falls by what the moves so far gained through
        #     it: the walk judges a move by its own block's rows -->
        with open(os.path.join(FIX, "audit.pairs.tsv"), "rb") as src, gzip.open(f"{prefix}.audit_pairs.tsv.gz", "wb") as dst:
            shutil.copyfileobj(src, dst)
        rows = open(os.path.join(FIX, "audit.blocks.tsv")).read().splitlines()
        col = rows[0].split("\t").index("deficit_ns")
        with gzip.open(f"{prefix}.audit_blocks.tsv.gz", "wt") as dst:
            dst.write(rows[0] + "\n")
            for r in rows[1:]:
                x = r.split("\t")
                x[col] = f"{float(x[col]) - st.get('gain', {}).get(x[0], 0.0):.2f}"
                dst.write("\t".join(x) + "\n")
        t = st["tns"]
        out += [f"audit: 300 failing path(s), TNS {t:.1f} now; 0 left out; wire at 0.44 ps/um, repeaters out",
                "  class        paths        TNS",
                f"  logic            30     {t * 0.1:.1f}", f"  far             150     {t * 0.6:.1f}",
                f"  compact          20     {t * 0.1:.1f}", f"  detour          100     {t * 0.2:.1f}"]
    elif f[0] == "blame":
        shutil.copy(fixture(ep, "blame.owners.tsv"), f"{f[1]}.owners.tsv")
        t = st["tns"]
        out += [f"blame: TNS {t:.1f} now; with no wire 30 endpoint(s) still fail, TNS {t * 0.1:.1f}",
                f"  wires cost {-t * 0.9:.1f} ns, TNS {t * 0.9:.1f}: placement"]
    elif f[0] == "top":
        for l in open(fixture(ep, "worst.tsv")):
            e, sl, _ = l.rstrip("\n").split("\t")
            out.append(f"  arrival 1.0000  slack {sl}  {e}")
    elif f[0] == "worst":
        for l in open(fixture(ep, "worst.tsv")):
            e, sl, pins = l.rstrip("\n").split("\t")
            if e == f[1]:
                out.append(f"path to {e}: slack {sl}")
                out += [f"  {0.1 * i:.4f}  {0.1 * (i + 1):.4f} ^ {p} (CELL_X1)" for i, p in enumerate(pins.split())]
    elif f[0] == "where":
        pre = f[1][:-2] if f[1].endswith("/*") else f[1]
        cells = sorted(n for n in st["pos"] if n.startswith(pre + "/"))
        out.append(f"{len(cells)} cell(s)  box 0 0 1 1  (1 x 1 um)  centre 0 0")
        out += [f"  {st['pos'][n][0]:10.3f} {st['pos'][n][1]:10.3f}  PLACED  CELL_X1  {n}" for n in cells]
    elif f[0] == "size":
        out.append(f"size moved: 0 cell(s) resized; now: WNS {wns:.4f} TNS {st['tns']:.1f} violating 100")
    elif f[0] == "room":
        out.append("room: no overlap")
    elif f[0] == "moveby" and f[1] == "undo":
        if st["stack"]:
            e = st["stack"].pop()
            st["tns"] = e[0]
            if len(e) > 3:
                st["wns"] = e[3]
            st["pos"].update(e[1])
            if len(e) > 2:
                st["gain"] = e[2]
        out.append(f"moveby undo: 0 net(s) re-estimated; {len(st['stack'])} more to undo")
    elif f[0] == "moveby":
        w = want(ep); dbu = 1.0; delta = 0.0; nsh = ncel = 0; old = {}; own = {}
        g0 = dict(st.setdefault("gain", {}))
        for l in open(f[1]):
            x = l.split()
            if x[0] == "DBU":
                dbu = float(x[1])
            elif x[0] == "SHIFT":
                nsh += 1
                wx, wy = w.get(("SHIFT", x[1]), (0.0, 0.0))
                g = (wx * float(x[2]) + wy * float(x[3])) / dbu
                delta += g
                st["gain"][x[1]] = st["gain"].get(x[1], 0.0) + g
                vx, vy = w.get(("WNS", x[1]), (0.0, 0.0))
                st["wns"] = round(st.get("wns", -0.5) + (vx * float(x[2]) + vy * float(x[3])) / dbu, 6)
            elif x[0] == "INST" and x[1] in st["pos"]:
                ncel += 1
                n = x[1]; old[n] = list(st["pos"][n])
                nx, ny = float(x[2]) / dbu, float(x[3]) / dbu
                own.setdefault(n.rsplit("/", 1)[0], []).append((nx - st["pos"][n][0], ny - st["pos"][n][1]))
                st["pos"][n] = [nx, ny]
        for p, mv in own.items():
            wx, wy = w.get(("OWN", p), (0.0, 0.0))
            g = wx * sum(m[0] for m in mv) / len(mv) + wy * sum(m[1] for m in mv) / len(mv)
            delta += g
            st["gain"][p] = st["gain"].get(p, 0.0) + g
        st["stack"].append([st["tns"], old, g0, wns])
        t0 = st["tns"]; st["tns"] = round(t0 + delta, 6)
        out.append(f"moveby {f[1]}: {nsh} block shift(s) moving 0 instance(s), 0 scale(s) moving 0, {ncel} cell(s) placed; "
                   f"0 net(s) re-wired")
        out.append(f"  WNS {wns:.4f} -> {st.get('wns', -0.5):.4f}   TNS {t0:.1f} -> {st['tns']:.1f}   violating 100 -> 100")
    else:
        out.append(f"ERR unknown command {f[0]}")
    json.dump(st, open(ep + ".fake.json", "w"), indent=1)
    print(">>> " + cmd)
    for l in out:
        print(l)
    print("(0.1 ms)")
    print("    [round trip 0.1 ms]")


if __name__ == "__main__":
    main()

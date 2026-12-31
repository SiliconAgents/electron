#!/usr/bin/env python3
"""A stand-in for the Photon server's query client, for nangate_plan_audit.

  pq.py <endpoint> '<command>'

Answers wns, blockpairs (a two-row table), audit, blame, top, worst, where, moveby (and moveby undo), size, room,
diagnose and screen from the fixtures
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
diagnose writes the rows of diagnose.tsv whose scope is asked for (its
moves column is what screen applies, ";" between lines; congest_after what
screen reports for the tiles); screen applies each, reads the change, puts
the state back.  A moves file with an "# ALL" line (write_moves -all) is
every cell where it is now: the timing starts from the fixture's again.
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


def tsv(p):
    rows = [l.rstrip("\n").split("\t") for l in open(p) if l.strip()]
    return [dict(zip(rows[0], r + [""] * (len(rows[0]) - len(r)))) for r in rows[1:]]


def moveby(ep, st, lines):
    """apply electron's moves; an "# ALL" file (write_moves -all) is every
    cell where it now is: the timing starts again from the fixture's"""
    pre = (st["tns"], st.get("wns", -0.5), dict(st.setdefault("gain", {})), {n: list(v) for n, v in st["pos"].items()})
    if any(l.startswith("# ALL") for l in lines):
        base = load(ep + ".none")
        st["tns"], st["wns"], st["pos"], st["gain"] = base["tns"], -0.5, base["pos"], {}
    w = want(ep); dbu = 1.0; delta = 0.0; nsh = ncel = 0; own = {}
    for l in lines:
        x = l.split()
        if not x:
            continue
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
            n = x[1]
            nx, ny = float(x[2]) / dbu, float(x[3]) / dbu
            own.setdefault(n.rsplit("/", 1)[0], []).append((nx - st["pos"][n][0], ny - st["pos"][n][1]))
            st["pos"][n] = [nx, ny]
    for p, mv in own.items():
        wx, wy = w.get(("OWN", p), (0.0, 0.0))
        g = wx * sum(m[0] for m in mv) / len(mv) + wy * sum(m[1] for m in mv) / len(mv)
        delta += g
        st["gain"][p] = st["gain"].get(p, 0.0) + g
    st["stack"].append([pre[0], pre[3], pre[2], pre[1]])
    st["tns"] = round(st["tns"] + delta, 6)
    return nsh, ncel, pre[0], pre[1]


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
        nsh, ncel, t0, w0 = moveby(ep, st, open(f[1]).read().splitlines())
        out.append(f"moveby {f[1]}: {nsh} block shift(s) moving 0 instance(s), 0 scale(s) moving 0, {ncel} cell(s) placed; "
                   f"0 net(s) re-wired")
        out.append(f"  WNS {w0:.4f} -> {st.get('wns', -0.5):.4f}   TNS {t0:.1f} -> {st['tns']:.1f}   violating 100 -> 100")
    elif f[0] == "blockpairs":
        #<!-- a table in Photon's columns: two of top_m's children, and one
        #     child pulled by the top's own logic;
        #     -through adds Photon's kind column and one through row, A-B
        #     again, so a blend must keep the two kinds apart -->
        th = "-through" in f
        k = lambda x: ("\t" + x if th else "")
        open(f[1], "w").write("parent\tstart\tend\tpairs\tweight\tworst_nowire\tsum_nowire\tworst_slack\tsum_slack\tmean_um\tmax_um\tstart_x\tstart_y\tend_x\tend_y" + k("kind") + "\n"
                              "(top)\tA\tB\t10\t20.0\t0.1\t1.0\t-0.3\t-5.0\t40.0\t60.0\t10.0\t10.0\t50.0\t10.0" + k("regs") + "\n"
                              "(top)\tC\t*\t5\t10.0\t0.1\t1.0\t-0.2\t-2.0\t20.0\t30.0\t30.0\t40.0\t25.0\t25.0" + k("regs") + "\n" +
                              ("(top)\tA\tB\t4\t8.0\t0.1\t1.0\t-0.3\t-2.0\t70.0\t90.0\t12.0\t12.0\t48.0\t12.0\tthrough\n" if th else ""))
        out.append(f"regpairs: 100 endpoint(s) with slack worse than 0.0 ns reach 40 start pin(s); 2 pair(s) of groups -- {f[1]}")
        if th:
            out.append("blockpairs: 2 regs row(s), 1 through row(s) of 1 parent(s), weight 30.0 regs / 8.0 through, from 100 failing endpoint(s) (1 ms)")
    elif f[0] == "diagnose":
        prefix = f[1]
        scopes = f[f.index("-scope") + 1].split(",") if "-scope" in f else ["/"]
        rows = [r for r in tsv(fixture(ep, "diagnose.tsv")) if r["scope"] in scopes]
        hd = open(fixture(ep, "diagnose.tsv")).readline().rstrip("\n").split("\t")
        with open(prefix + ".diagnose.tsv", "w") as fh:
            fh.write("\t".join(hd) + "\n")
            for i, r in enumerate(rows):
                r["rank"] = str(i + 1)
                fh.write("\t".join(r[c] for c in hd) + "\n")
        open(prefix + ".diagnose.cells.tsv", "w").write("cell\tscope\tchild\tkind\toff_um\ttarget_x_um\ttarget_y_um\n")
        t = st["tns"]
        json.dump({"scope": scopes, "split": {"logic_tns_ns": round(t * 0.1, 3), "placement_tns_ns": round(t * 0.9, 3)}},
                  open(prefix + ".diagnose.json", "w"))
        out.append(f"diagnose: 300 failing path(s) through {','.join(scopes)}, TNS {t:.1f} (die: 300, TNS {t:.1f}); "
                   f"logic 30 path(s) TNS {t * 0.1:.1f}, wires cost {t * 0.9:.1f}; {len(rows)} action(s)")
    elif f[0] == "screen":
        prefix = f[1][:-len(".diagnose.tsv")]
        top = int(f[f.index("-top") + 1]) if "-top" in f else 10
        res = []
        for r in tsv(f[1]):
            rk = int(r["rank"])
            if rk > top:
                continue
            if r["action"] == "split" or not r.get("moves"):
                res.append([r["rank"], r["scope"], r["child"], r["action"], "-", "-", "-", "-", "-", "0", "0",
                            f"{r['action']} is not screened"])
                continue
            lines = ["DBU 1000"] + r["moves"].split(";")
            open(f"{prefix}.screen.{rk}.moves", "w").write("\n".join(lines) + "\n")
            keep = json.loads(json.dumps(st))
            _, _, t0, w0 = moveby(ep, st, lines)
            dt, dw = st["tns"] - t0, st.get("wns", -0.5) - w0
            st.clear(); st.update(keep)
            res.append([r["rank"], r["scope"], r["child"], r["action"], f"{dw:.4f}", f"{dt:.2f}", "0", "0.800",
                        r.get("congest_after") or "0.800", "1", "0.1", "-"])
        with open(prefix + ".screen.tsv", "w") as fh:
            fh.write("rank\tscope\tchild\taction\td_wns\td_tns\td_violating\tcongest_before\tcongest_after\tcells_moved\tseconds\tskipped\n")
            for x in res:
                fh.write("\t".join(x) + "\n")
        out.append(f"screen: {len(res)} row(s)")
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

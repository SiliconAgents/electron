#!/usr/bin/env python3
"""Check a written DEF against a macro floorplan rules file, without electron.

    check_macro_rules.py --rules rules.json --def x.def --lef a.lef [--lef b.lef ...]
                         [--family <cell family>] [-v]

Everything in integer DBU (the DEF's UNITS): a float comparison against an
exact value invents violations.  Reported, by rule id:

  boundary-enclosure  each macro's distance to the die edges on both sides
                      of the rule's axis (a "grid" rule: the named edge only)
  macro-to-macro      every pair within reach; the rule picked by the pair's
                      case (different masters / same orientation / mirrored
                      about X / mirrored about Y with pin or non-pin edges
                      facing), the pin edge from the LEF pins in R0
  abutment-alignment  a pair at a distance only an "exact" value allows must
                      have equal projections
  macro-to-core       each rule macro's PLACEMENT blockage (the core's edge
                      beside it): every side at an allowed distance
                      ("core-keepout-missing" when there is none), and no
                      standard cell inside one ("cell-in-keepout")
  routing-blockage    each ring strip on its layer, inner edge on the macro
                      edge (or min-space from it), at least min-width wide

Written apart from electron's own code on purpose -- a check that shares the
implementation shares its mistakes.  Prints "violations: N" and one line per
rule id; -v lists each one.
"""
import argparse
import fnmatch
import json
import re
import sys


def lef_macros(paths):
    M = {}
    for p in paths:
        cur = None
        pin = None
        use = None
        for line in open(p):
            t = line.split()
            if not t:
                continue
            if t[0] == "MACRO":
                cur = {"name": t[1], "cls": "", "w": 0.0, "h": 0.0, "pins": []}
                M[t[1]] = cur
            elif cur is None:
                continue
            elif t[0] == "CLASS" and pin is None:
                cur["cls"] = t[1]
            elif t[0] == "SIZE":
                cur["w"], cur["h"] = float(t[1]), float(t[3])
            elif t[0] == "PIN":
                pin, use = t[1], "SIGNAL"
            elif t[0] == "USE" and pin is not None:
                use = t[1].upper()
            elif t[0] == "RECT" and pin is not None and use not in ("POWER", "GROUND"):
                if len(t) > 2 and t[1] == "MASK":
                    t = t[:1] + t[3:]
                x0, y0, x1, y1 = map(float, t[1:5])
                cur["pins"].append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
            elif t[0] == "END" and len(t) > 1:
                if pin is not None and t[1] == pin:
                    pin = None
                elif t[1] == cur["name"]:
                    cur = None
    return M


def pin_edge(m):
    if not m["pins"]:
        return ""
    bx0 = min(r[0] for r in m["pins"]); by0 = min(r[1] for r in m["pins"])
    bx1 = max(r[2] for r in m["pins"]); by1 = max(r[3] for r in m["pins"])
    W, H = m["w"], m["h"]
    if bx1 <= 0.25 * W + 1e-9: return "L"
    if bx0 >= 0.75 * W - 1e-9: return "R"
    if by1 <= 0.25 * H + 1e-9: return "B"
    if by0 >= 0.75 * H - 1e-9: return "T"
    return ""


def read_def(path):
    D = {"comps": [], "die": None, "dbu": None, "place": [], "layer": []}
    txt = open(path).read()
    D["dbu"] = int(re.search(r"UNITS\s+DISTANCE\s+MICRONS\s+(\d+)", txt).group(1))
    d = re.search(r"DIEAREA\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)", txt)
    D["die"] = tuple(int(v) for v in d.groups())
    comp = re.search(r"^COMPONENTS.*?^END COMPONENTS", txt, re.S | re.M)
    for rec in comp.group(0).split(";"):
        m = re.search(r"-\s+(\S+)\s+(\S+).*?\+\s*(PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\S+)", rec, re.S)
        if m:
            D["comps"].append((m.group(1), m.group(2), int(m.group(4)), int(m.group(5)), m.group(6), m.group(3)))
    blk = re.search(r"^BLOCKAGES.*?^END BLOCKAGES", txt, re.S | re.M)
    if blk:
        for rec in blk.group(0).split(";"):
            r = re.search(r"\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)", rec)
            if not r:
                continue
            box = tuple(int(v) for v in r.groups())
            lm = re.search(r"-\s+LAYER\s+(\S+)", rec)
            if lm:
                D["layer"].append((lm.group(1), box))
            elif re.search(r"-\s+PLACEMENT", rec):
                D["place"].append(box)
    return D


# side maps: where an R0 side lands in a placed orientation
FX = {"L": "R", "R": "L", "B": "B", "T": "T"}
FY = {"L": "L", "R": "R", "B": "T", "T": "B"}


def side_of(s, o):
    return {"N": s, "FN": FX[s], "FS": FY[s], "S": FX[FY[s]]}.get(o, s)


def r0_side(placed, o):
    for s in "LRBT":
        if side_of(s, o) == placed:
            return s
    return placed


def when_case(w):
    w = (w or "").strip()
    if not w: return "any"
    if re.search(r"different", w, re.I): return "diff"
    if re.search(r"not\s+mirror", w, re.I): return "same"
    if re.search(r"mirror\w*[\s-]+(about[\s-]+)?x\b", w, re.I): return "mirx"
    if re.search(r"mirror\w*[\s-]+(about[\s-]+)?y\b", w, re.I):
        return "miry_nonpin" if re.search(r"non[\s-]*pin", w, re.I) else "miry_pin"
    if re.search(r"\bsame\b", w, re.I): return "same"
    raise SystemExit("unknown when: " + w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", required=True)
    ap.add_argument("--def", dest="deff", required=True)
    ap.add_argument("--lef", action="append", default=[])
    ap.add_argument("--family", default="")
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    J = json.load(open(a.rules))
    L = lef_macros(a.lef)
    D = read_def(a.deff)
    dbu = D["dbu"]
    U = lambda v: int(round(v * dbu))

    def rule(r):
        g = {"ex": [U(e) for e in r.get("exact", [])],
             "min": U(r["min"]) if "min" in r else None,
             "step": U(r["step"]) if r.get("step") else None,
             "grid": U(r["grid"]) if r.get("grid") else None,
             "prl": U(r.get("prl-gt", 0.0))}
        g.update({k: r.get(k) for k in ("id", "dir", "class", "a", "b", "edge", "when")})
        return g

    def ok(g, d):
        if g["grid"]:
            return d >= 0 and d % g["grid"] == 0
        if d in g["ex"]:
            return True
        if g["min"] is not None:
            return d >= g["min"] and (not g["step"] or (d - g["min"]) % g["step"] == 0)
        return not g["ex"]

    pats, fallback = [], None
    for c, v in sorted(J.get("classes", {}).items()):
        if c.startswith("_") or not isinstance(v, dict):
            continue
        if isinstance(v.get("match"), list):
            ci = "insensitive" in str(v.get("match-case", ""))
            pats.append((c, v["match"], ci))
        else:
            fallback = c

    def cls_of(ref):
        m = L.get(ref)
        if not m or not m["cls"].upper().startswith("BLOCK"):
            return ""
        for c, globs, ci in pats:
            for g in globs:
                if fnmatch.fnmatchcase(ref.lower() if ci else ref, g.lower() if ci else g):
                    return c
        return fallback or ""

    bnd = [rule(r) for r in J.get("boundary-enclosure", []) if isinstance(r, dict) and r.get("dir") and r.get("class")]
    m2m = [rule(r) for r in J.get("macro-to-macro", []) if isinstance(r, dict) and r.get("dir") and r.get("a")]
    for g in m2m:
        g["case"] = when_case(g["when"])
        g["pair"] = tuple(sorted((g["a"], g["b"])))
    align = bool(J.get("abutment-alignment"))
    core = []
    for gname, G in sorted(J.get("macro-to-core", {}).items()):
        if isinstance(G, dict) and a.family.lower() in [f.lower() for f in G.get("families", [])]:
            core = [rule(r) for r in G.get("rules", []) if r.get("dir")]
            break
    rb = J.get("routing-blockage", {}).get("rules", [])

    V = {}
    detail = []

    def bad(rid, what):
        V[rid] = V.get(rid, 0) + 1
        detail.append("%s: %s" % (rid, what))

    macros, cells = [], []
    for inst, ref, x, y, o, st in D["comps"]:
        m = L.get(ref)
        c = cls_of(ref)
        if not m:
            cells.append((inst, ref, x, y, o))
            continue
        w, h = U(m["w"]), U(m["h"])
        if o in ("E", "W", "FE", "FW"):
            w, h = h, w
        if c:
            macros.append({"inst": inst, "ref": ref, "cls": c, "o": o, "x0": x, "y0": y, "x1": x + w, "y1": y + h,
                           "pe": pin_edge(m)})
        else:
            cells.append((inst, ref, x, y, o, x + w, y + h))

    dx0, dy0, dx1, dy1 = D["die"]
    # boundary
    for M in macros:
        for g in bnd:
            if g["class"] != M["cls"]:
                continue
            lo, hi = (M["x0"] - dx0, dx1 - M["x1"]) if g["dir"] == "horizontal" else (M["y0"] - dy0, dy1 - M["y1"])
            sides = [("low", lo), ("high", hi)]
            if g["grid"]:
                sides = [("low", lo)] if g["edge"] in ("bottom", "left") else [("high", hi)]
            for nm, d in sides:
                if not ok(g, d):
                    bad(g["id"], "%s %s side at %d" % (M["inst"], nm, d))

    def case(A, B, d):
        if A["ref"] != B["ref"]:
            return "diff"
        fx = {"N": 0, "FS": 0, "FN": 1, "S": 1}
        fy = {"N": 0, "FN": 0, "FS": 1, "S": 1}
        rel = "same"
        if A["o"] in fx and B["o"] in fx:
            ddx, ddy = fx[A["o"]] ^ fx[B["o"]], fy[A["o"]] ^ fy[B["o"]]
            rel = "miry" if ddx and not ddy else ("mirx" if ddy and not ddx else "same")
        if d == "vertical":
            return "mirx" if rel == "mirx" else "same"
        if rel != "miry":
            return "same"
        if A["pe"] not in ("L", "R"):
            return "diff"
        left = A if A["x0"] <= B["x0"] else B
        return "miry_pin" if r0_side("R", left["o"]) == A["pe"] else "miry_nonpin"

    def pair_rules(A, B, d):
        key = tuple(sorted((A["cls"], B["cls"])))
        mine = [g for g in m2m if g["dir"] == d and g["pair"] == key]
        c = case(A, B, d)
        chain = [c] + (["same"] if c.startswith("mir") else []) + (["diff"] if c != "diff" else []) + ["any"]
        for k in chain:
            rs = [g for g in mine if g["case"] == k]
            if rs:
                return rs
        return []

    for i in range(len(macros)):
        for j in range(i + 1, len(macros)):
            A, B = macros[i], macros[j]
            gx = max(A["x0"], B["x0"]) - min(A["x1"], B["x1"])
            gy = max(A["y0"], B["y0"]) - min(A["y1"], B["y1"])
            if gx < 0 and gy < 0:
                bad("overlap", "%s %s" % (A["inst"], B["inst"]))
                continue
            for d, dist, prl in (("vertical", gy, -gx), ("horizontal", gx, -gy)):
                if dist < 0:
                    continue
                for g in pair_rules(A, B, d):
                    if not prl > g["prl"]:
                        continue
                    if not ok(g, dist):
                        bad(g["id"], "%s %s %s %d" % (A["inst"], B["inst"], d, dist))
                    elif align and g["ex"] and (g["min"] is None or dist < g["min"]):
                        same = (A["x0"], A["x1"]) == (B["x0"], B["x1"]) if d == "vertical" else (A["y0"], A["y1"]) == (B["y0"], B["y1"])
                        if not same:
                            bad("abutment-alignment", "%s %s %s" % (A["inst"], B["inst"], d))

    # macro-to-core: the keep-out (PLACEMENT blockage) around each macro
    pat_names = [p[0] for p in pats]
    if core:
        for M in macros:
            rs = [g for g in core if (not g["class"] and M["cls"] in pat_names) or g["class"] == M["cls"]]
            if not rs:
                continue
            ko = [b for b in D["place"] if b[0] <= M["x0"] and b[1] <= M["y0"] and b[2] >= M["x1"] and b[3] >= M["y1"]]
            if not ko:
                bad("core-keepout-missing", M["inst"])
                continue
            k = min(ko, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            dist = {"horizontal": (M["x0"] - k[0], k[2] - M["x1"]), "vertical": (M["y0"] - k[1], k[3] - M["y1"])}
            for g in rs:
                for d in dist[g["dir"]]:
                    if not ok(g, d):
                        bad(g["id"], "%s keep-out at %d" % (M["inst"], d))
            for c in cells:
                if len(c) < 7:
                    continue
                if c[2] < k[2] and c[5] > k[0] and c[3] < k[3] and c[6] > k[1]:
                    bad("cell-in-keepout", "%s in %s's" % (c[0], M["inst"]))

    # routing blockage ring
    widths = {}
    for r in rb:
        if "min-width" in r:
            widths[r["layer"]] = max(widths.get(r["layer"], 0), r["min-width"])
    for M in macros:
        if M["cls"] not in pat_names:
            continue
        for r in rb:
            for nm in ("top", "bottom", "left", "right"):
                if not re.search(r"\b%s\b" % nm, r["sides"], re.I):
                    continue
                s = {"left": "L", "right": "R", "top": "T", "bottom": "B"}[nm]
                if M["pe"] in ("L", "R") and s in ("L", "R"):
                    s = M["pe"] if s == "R" else ("R" if M["pe"] == "L" else "L")
                ps = side_of(s, M["o"])
                off = U(r.get("min-space", 0)) if "min-space" in r else 0
                wd = U(r["min-width"]) if "min-width" in r else U(widths.get(r["layer"], r["min-space"]))
                found = False
                for lay, b in D["layer"]:
                    if lay != r["layer"]:
                        continue
                    if ps == "L":
                        found = b[2] == M["x0"] - off and b[2] - b[0] >= wd and b[1] <= M["y0"] and b[3] >= M["y1"]
                    elif ps == "R":
                        found = b[0] == M["x1"] + off and b[2] - b[0] >= wd and b[1] <= M["y0"] and b[3] >= M["y1"]
                    elif ps == "B":
                        found = b[3] == M["y0"] - off and b[3] - b[1] >= wd and b[0] <= M["x0"] and b[2] >= M["x1"]
                    else:
                        found = b[1] == M["y1"] + off and b[3] - b[1] >= wd and b[0] <= M["x0"] and b[2] >= M["x1"]
                    if found:
                        break
                if not found:
                    bad(r.get("id", "routing-blockage"), "%s %s side on %s" % (M["inst"], nm, r["layer"]))

    n = sum(V.values())
    print("macros: %d, cells: %d" % (len(macros), len(cells)))
    print("violations: %d" % n)
    for k in sorted(V):
        print("  %s %d" % (k, V[k]))
    if a.v:
        for d in detail:
            print("    " + d)
    return 0


if __name__ == "__main__":
    sys.exit(main())

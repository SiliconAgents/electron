#!/usr/bin/env python3
"""Check a power grid DEF without the engine that wrote it.

  check_pg.py <pg.def[.gz]> <design.def> <spec.json> <macro.lef>...

From the design DEF: the rows and the placed instances whose cell is a macro
(CLASS BLOCK in the LEFs given).  From the spec: nets, rails, the layers cut
around macros, the via stacks.  Checks:
  - every row edge has a rail, of the net the rows' orientation gives, and no
    rail of the other net;
  - nothing on a cut layer comes within the margin of a macro; with macros
    cut "lef", the layers a macro's LEF holds something on (OBS or pins) are
    its cut layers -- nothing within the margin of its box there, nor on the
    LEF's own metal past the box -- and something does run over a macro on a
    layer its LEF leaves free;
  - no two shapes of different nets touch on one layer (a short);
  - every via sits on a shape of its own net on the layers it joins;
  - every crossing of same-net shapes on a via pair's two layers has the
    pair's whole stack, and no stack is there without a crossing -- a
    macro's power pins (USE POWER/GROUND in its LEF, placed and oriented)
    count as shapes of the net whose pins list names them;
  - a swap's net (macros swap: VDDM for VDD over a memory) appears only in
    the macros' regions (a box, or a gap of at most macros gap between two)
    on the swap's layers.
"""
import gzip, json, re, sys
from collections import defaultdict


def die(m):
    sys.exit("check_pg: " + m)


def opn(f):
    return gzip.open(f, "rt") if f.endswith(".gz") else open(f)


pgf, desf, specf, lefs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
spec = json.loads("\n".join(l for l in open(specf) if not l.lstrip().startswith("//")))

# ---- the design: DBU, rows, macros
size, cls = {}, {}
pgpins = defaultdict(list)         # macro -> [(pin, layer, x0, y0, x1, y1)] in microns
lefbox = defaultdict(dict)         # macro -> layer -> [x0, y0, x1, y1]: its OBS and pins there
def grow_box(m, lay, r):
    b = lefbox[m].get(lay)
    lefbox[m][lay] = list(r) if b is None else [min(b[0], r[0]), min(b[1], r[1]), max(b[2], r[2]), max(b[3], r[3])]
for lf in lefs:
    m = pin = lay = None; use = ""; obs = False
    for l in open(lf):
        t = l.split()
        if len(t) >= 2 and t[0] == "MACRO": m = t[1]
        elif m and t[:1] == ["CLASS"] and pin is None: cls[m] = t[1]
        elif m and t[:1] == ["SIZE"]: size[m] = (float(t[1]), float(t[3]))
        elif m and t[:1] == ["PIN"]: pin, use = t[1], ""
        elif m and t[:1] == ["OBS"]: obs = True
        elif obs and t[:1] == ["END"]: obs = False
        elif (pin or obs) and t[:1] == ["USE"]: use = t[1].upper()
        elif (pin or obs) and t[:1] == ["LAYER"]: lay = t[1]
        elif (pin or obs) and t[:1] == ["RECT"]:
            r = [float(v) for v in t[1:] if re.match(r"^-?[\d.]+$", v)][-4:]
            r = (min(r[0], r[2]), min(r[1], r[3]), max(r[0], r[2]), max(r[1], r[3]))
            grow_box(m, lay, r)
            if pin and use in ("POWER", "GROUND"): pgpins[m].append((pin, lay, *r))
        elif pin and t[:2] == ["END", pin]: pin = None
dbu, rows, macros, placed = None, [], [], []
comps, cur = False, None
for l in open(desf):
    t = l.split()
    if t[:3] == ["UNITS", "DISTANCE", "MICRONS"]: dbu = int(t[3])
    elif t[:1] == ["ROW"]:
        x0, y, o, nx, sx = int(t[3]), int(t[4]), t[5], int(t[7]), int(t[11])
        rows.append((y, x0, x0 + nx * sx, o))
    elif t[:1] == ["COMPONENTS"]: comps = True
    elif t[:2] == ["END", "COMPONENTS"]: comps = False
    elif comps and t[:1] == ["-"]:
        cur = t[2] if cls.get(t[2]) == "BLOCK" else None
    if comps and cur:
        m = re.search(r"\+ (?:FIXED|PLACED) \( (-?\d+) (-?\d+) \) (\w+)", l)
        if m:
            w, h = size[cur]
            x, y = int(m.group(1)), int(m.group(2))
            macros.append((x, y, x + round(w * dbu), y + round(h * dbu)))
            placed.append((cur, x, y, m.group(3)))
            cur = None
if not dbu or not rows: die(f"{desf}: no UNITS or ROW lines")
D = lambda um: round(um * dbu)
rowH = min(b[0] - a[0] for a, b in zip(sorted(rows), sorted(rows)[1:]) if b[0] > a[0])

nets = [n["name"] for n in spec["nets"]]
mg = D(spec.get("macros", {}).get("margin", 0))
cutLef = spec.get("macros", {}).get("cut") == "lef"
cutL = set() if cutLef else set(spec.get("macros", {}).get("cut", []))
grown = [(a - mg, b - mg, c + mg, d + mg) for a, b, c, d in macros]

# the macros' power pins on the die, as shapes of their nets
pinNet = {p: n["name"] for n in spec["nets"] for p in n.get("pins", [n["name"]])}
pinsh = defaultdict(list)          # layer -> [(net, x0, y0, x1, y1, "PIN")]
for ref, X, Y, o in placed:
    W, H = size[ref]
    xf = {"N": lambda a, b: (a, b), "S": lambda a, b: (W - a, H - b), "FN": lambda a, b: (W - a, b),
          "FS": lambda a, b: (a, H - b), "W": lambda a, b: (H - b, a), "E": lambda a, b: (b, W - a),
          "FW": lambda a, b: (b, a), "FE": lambda a, b: (H - b, W - a)}[o]
    for pin, lay, a0, b0, a1, b1 in pgpins.get(ref, []):
        if pin not in pinNet: continue
        (p0, q0), (p1, q1) = xf(a0, b0), xf(a1, b1)
        pinsh[lay].append((pinNet[pin], X + D(min(p0, p1)), Y + D(min(q0, q1)), X + D(max(p0, p1)), Y + D(max(q0, q1)), "PIN"))
# "lef": on each layer its LEF holds something on, a macro's box grown by the
# margin and that LEF box itself (placed, oriented); a macro whose LEF holds
# nothing: its grown box on every layer
layerBox = defaultdict(list)
for i, (ref, X, Y, o) in enumerate(placed if cutLef else []):
    W, H = size[ref]
    xf = {"N": lambda a, b: (a, b), "S": lambda a, b: (W - a, H - b), "FN": lambda a, b: (W - a, b),
          "FS": lambda a, b: (a, H - b), "W": lambda a, b: (H - b, a), "E": lambda a, b: (b, W - a),
          "FW": lambda a, b: (b, a), "FE": lambda a, b: (H - b, W - a)}[o]
    if not lefbox.get(ref):
        layerBox["*"].append(grown[i]); continue
    for lay, (a0, b0, a1, b1) in lefbox[ref].items():
        (p0, q0), (p1, q1) = xf(a0, b0), xf(a1, b1)
        layerBox[lay].append(grown[i])
        layerBox[lay].append((X + D(min(p0, p1)), Y + D(min(q0, q1)), X + D(max(p0, p1)), Y + D(max(q0, q1))))
gapum = spec.get("macros", {}).get("gap", 0)
region = list(macros)
for i, a in enumerate(macros):
    for b in macros[i + 1:]:
        if min(a[3], b[3]) > max(a[1], b[1]):
            l_, r_ = (a, b) if a[2] <= b[0] else (b, a)
            if 0 < r_[0] - l_[2] <= D(gapum): region.append((l_[2], max(a[1], b[1]), r_[0], min(a[3], b[3])))
        if min(a[2], b[2]) > max(a[0], b[0]):
            lo_, hi_ = (a, b) if a[3] <= b[1] else (b, a)
            if 0 < hi_[1] - lo_[3] <= D(gapum): region.append((max(a[0], b[0]), lo_[3], min(a[2], b[2]), hi_[1]))

# ---- the power grid
wires = defaultdict(list)          # layer -> [(net, x0, y0, x1, y1, kind)]
vias = defaultdict(set)            # (layer, via) -> {(net, x, y)}
net = None
wre = re.compile(r"^\s*(?:\+ ROUTED|NEW)\s+(\S+)\s+(\d+)\s+\+ SHAPE (\S+)\s+\( (-?\d+) (-?\d+) \)\s*(.*)$")
for l in opn(pgf):
    if l.startswith("- "):
        net = l.split()[1]; continue
    m = wre.match(l)
    if not m: continue
    lay, w, shp, x, y, rest = m.group(1), int(m.group(2)), m.group(3), int(m.group(4)), int(m.group(5)), m.group(6).strip()
    m2 = re.match(r"^\( (\S+) (\S+) \)", rest)
    if m2:
        x2 = x if m2.group(1) == "*" else int(m2.group(1))
        y2 = y if m2.group(2) == "*" else int(m2.group(2))
        hw = w // 2
        if x == x2: r = (x - hw, min(y, y2), x + hw, max(y, y2))
        else: r = (min(x, x2), y - hw, max(x, x2), y + hw)
        wires[lay].append((net, *r, shp))
    else:
        t = rest.split()
        n, step = 1, 0
        if len(t) >= 7 and t[1] == "DO": n, step = int(t[2]), int(t[6])
        for k in range(n): vias[(lay, t[0])].add((net, x + k * step, y))
nw = sum(len(v) for v in wires.values()); nv = sum(len(v) for v in vias.values())
if nw == 0: die(f"{pgf}: no wires")

# ---- rails
rs = spec["rails"]; RL = rs["layer"]
want = {}
for y, x0, x1, o in rows:
    flip = o in ("FS", "S")
    bot, top = (rs["N-top"], rs["N-bottom"]) if flip else (rs["N-bottom"], rs["N-top"])
    for yy, nn in ((y, bot), (y + rowH, top)):
        if want.setdefault(yy, nn) != nn: die(f"rows disagree on the rail net at y={yy}")
have = defaultdict(set)
for n, x0, y0, x1, y1, shp in wires[RL]:
    if shp == "FOLLOWPIN": have[(y0 + y1) // 2].add(n)
for y, n in want.items():
    if have.get(y) != {n}:
        # a rail the macros cut away entirely is right to be missing
        x0s = [r for r in rows if r[0] == y or r[0] + rowH == y]
        cover = (layerBox.get(RL, []) + layerBox.get("*", [])) if cutLef else grown
        covered = all(any(g[1] < y < g[3] and g[0] <= a[1] and a[2] <= g[2] for g in cover) for a in x0s)
        if not (have.get(y) is None and covered):
            die(f"rail at y={y}: nets {sorted(have.get(y, []))}, the rows want {n}")

# ---- macros: nothing on a cut layer within the margin
for lay in cutL:
    for n, x0, y0, x1, y1, shp in wires.get(lay, []):
        for g in grown:
            if x0 < g[2] and g[0] < x1 and y0 < g[3] and g[1] < y1:
                die(f"{n} {lay} [{x0},{y0} {x1},{y1}] is within the margin of the macro at {g}")

# ---- "lef": nothing within the margin of a macro's own box on each layer;
#      and the mode shows -- something runs over a macro on a free layer
over = 0
if cutLef:
    for lay, ws in wires.items():
        bs = layerBox.get(lay, []) + layerBox.get("*", [])
        for n, x0, y0, x1, y1, shp in ws:
            for g in bs:
                if x0 < g[2] and g[0] < x1 and y0 < g[3] and g[1] < y1:
                    die(f"{n} {lay} [{x0},{y0} {x1},{y1}] is on a layer a macro's LEF holds, inside {g}")
            if any(x0 < m[2] and m[0] < x1 and y0 < m[3] and m[1] < y1 for m in macros): over += 1
    if over == 0: die("macros cut \"lef\", yet nothing runs over a macro on a layer its LEF leaves free")

# ---- shorts: different nets touching on one layer
for lay, ws in wires.items():
    ws = sorted(ws, key=lambda r: r[1])
    act = []
    for r in ws:
        act = [a for a in act if a[3] >= r[1]]
        for a in act:
            if a[0] != r[0] and a[2] <= r[4] and r[2] <= a[4]:
                die(f"short on {lay}: {a[0]} {a[1:5]} and {r[0]} {r[1:5]}")
        act.append(r)

# ---- a swap's net only in the macros' regions, on its layers
nswap = 0
for w in spec.get("macros", {}).get("swap", []):
    for lay in w["layers"]:
        for n, x0, y0, x1, y1, shp in wires.get(lay, []):
            if n != w["to"]: continue
            nswap += 1
            if not any(g[0] <= x0 and x1 <= g[2] and g[1] <= y0 and y1 <= g[3] for g in region):
                die(f"{n} {lay} [{x0},{y0} {x1},{y1}] is outside every macro's region")

# ---- stacks complete where same-net shapes cross, and only there
import bisect
dirOf = {RL: "H"}
dirOf.update({s["layer"]: s["dir"].upper() for s in spec["shapes"]})
allowed = defaultdict(set)
for v in spec["vias"]:
    lo, up = v["lower"], v["upper"]
    Hl, Vl = (lo, up) if dirOf[lo] == "H" else (up, lo)
    byx = defaultdict(list)
    for w in wires.get(Vl, []) + pinsh.get(Vl, []): byx[(w[1] + w[3]) // 2].append(w)
    xs = sorted(byx)
    cross = set()
    for h in wires.get(Hl, []) + pinsh.get(Hl, []):
        y = (h[2] + h[4]) // 2
        for x in xs[bisect.bisect_left(xs, h[1]):bisect.bisect_right(xs, h[3])]:
            for w in byx[x]:
                if w[0] == h[0] and w[2] <= y <= w[4]: cross.add((h[0], x, y))
    for nm in v["vias"]:
        allowed[nm] |= cross
        pts = set()
        for (l, n2), s2 in vias.items():
            if n2 == nm: pts |= s2
        missing = cross - pts
        if missing:
            die(f"{lo}-{up}: {len(missing)} crossing(s) of same-net shapes without {nm}, e.g. {sorted(missing)[:3]}")
    print(f"check_pg: {lo}-{up}: {len(cross)} crossing(s), each with its {len(v['vias'])}-via stack")
for (lay, nm), pts in vias.items():
    extra = pts - allowed[nm]
    if extra: die(f"{len(extra)} {nm} via(s) on {lay} where no same-net shapes cross, e.g. {sorted(extra)[:3]}")

print(f"check_pg: {nw} wire(s), {nv} via(s) on {len(nets)} net(s); every row edge has its rail, "
      + (f"nothing within {spec.get('macros', {}).get('margin', 0)} um of the {len(macros)} macro(s) on the layers their LEF holds "
         f"({over} shape(s) over them on layers left free), " if cutLef else
         f"nothing within {spec.get('macros', {}).get('margin', 0)} um of the {len(macros)} macro(s) on {', '.join(sorted(cutL))}, ")
      + f"no shorts, every via on its own net's shapes; {sum(len(v) for v in pinsh.values())} macro power pin(s) connected"
      + (f"; {nswap} swapped shape(s), all over macros" if nswap else ""))

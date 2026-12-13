#!/usr/bin/env python3
"""nangate_klayout: write_klayout's files, checked without electron or KLayout.
usage: check_klayout.py <lyt> <lyp> <overlay.gds> <def[.gz]> <config> <family>
                        <tile.lyt> <extra lef> <lef>...

  .lyt  XML; LEF macros read as LEF geometry (macro-resolution-mode
        always-lef); every LEF given is in its lef-files; its DBU a divisor of the DEF's;
        the layer map numbers every LEF layer by its place in the LEF order
        (1..n, read here from the LEFs) with KLayout's default purpose
        datatypes (routing 0, LABEL 1, PIN 2, OBS 3, BLK 4, FILL 5) and LEF
        pins / labels moved to LEFPIN 6 / LEFLABEL 7 (the reader set to those
        suffixes), and OUTLINE / PLACEMENT_BLK / REGIONS at 9000-9002; it and
        the .lyp are the ones the config's family "klayout" key names.
  tile  the node .lyt, byte for byte, but for its name and the extra LEF
        added after the node's LEFs.
  .lyp  XML; every @1 source is a layer the map makes, every layer the
        overlay GDS has is an @2 source; the die outline hollow (I1), the
        placement blockage hatched (neither solid nor hollow); no group node
        sets a colour or a pattern (KLayout would paint its members alike);
        the first ten metals in ten different colours; boundary, corner, tap
        and wall solid, transparent, in four colours; the config's display
        block applied: *.LABEL hidden, metal1 / via1 / metal2 in group "lower";
        cell interiors hidden (.OBS, .LEFPIN, .LEFLABEL), the DEF's routing,
        pins and blockages visible; a track entry for every routing layer.
  GDS   parsed here, record by record: its DBU the DEF's; every placed
        component's box (DEF location + LEF size, in DBU) on the layer of its
        role -- the cell family's physical-cells section that names it
        (corners and wall their own), else its LEF class -- and nothing else
        there; every ROW record a box (family site: 9120/0 N or FN, 9120/1 FS
        or S; other sites 9122/0) and an orientation mark per family-site row;
        one zero-width path per track, on 9130/<routing index>.
"""
import gzip, json, os, re, struct, sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

lyt, lyp, gds, dfile, cfg, family, tile, extra = sys.argv[1:9]
lefs = sys.argv[9:]
errors = []
def err(m):
    errors.append(m)

# ---- LEFs: layer order, macro sizes and classes, site sizes -------------
layers, ltype, size, mclass, sites = [], {}, {}, {}, {}
for f in lefs:
    m, lay, site = None, None, None
    for l in open(f):
        s = l.split()
        if not s: continue
        if s[0] == "LAYER" and m is None and len(s) == 2:
            lay = s[1]
            if lay not in ltype: layers.append(lay); ltype[lay] = ""
        elif s[0] == "TYPE" and lay and m is None: ltype[lay] = s[1].rstrip(";")
        elif s[0] == "SITE" and m is None and len(s) == 2: site = s[1]
        elif s[0] == "SIZE" and site and m is None: sites[site] = (float(s[1]), float(s[3]))
        elif s[0] == "MACRO": m = s[1]; lay = None
        elif m and s[0] == "SIZE": size[m] = (float(s[1]), float(s[3]))
        elif m and s[0] == "CLASS": mclass[m] = " ".join(x.rstrip(";") for x in s[1:] if x != ";").upper()
        elif s[0] == "END" and len(s) > 1:
            if m and s[1] == m: m = None
            elif lay and s[1] == lay: lay = None
            elif site and s[1] == site: site = None
num = {l: i + 1 for i, l in enumerate(layers)}
routing = [l for l in layers if ltype[l] == "ROUTING"]
ridx = {l: i for i, l in enumerate(routing)}
PDT = {"": 0, ".LABEL": 1, ".PIN": 2, ".OBS": 3, ".BLK": 4, ".FILL": 5, ".LEFPIN": 6, ".LEFLABEL": 7}
DEFONLY = {"OUTLINE": 9000, "PLACEMENT_BLK": 9001, "REGIONS": 9002}

# ---- DEF ----------------------------------------------------------------
units, rows, tracks, comps = 0, [], [], []
op = gzip.open if dfile.endswith(".gz") else open
sec, buf = None, ""
for l in op(dfile, "rt"):
    if sec is None:
        if l.startswith("UNITS"): units = int(l.split()[3])
        elif l.startswith("DIEAREA"): die = [int(v) for v in re.findall(r"-?\d+", l)]
        elif l.startswith("ROW "): rows.append(l.split())
        elif l.startswith("TRACKS"): tracks.append(l)
        elif l.startswith("COMPONENTS"): sec = "C"
        continue
    if l.startswith("END COMPONENTS"): break
    buf += l
for st in buf.split(";"):
    m = re.match(r"\s*-\s+(\S+)\s+(\S+)", st)
    p = re.search(r"\+\s*(?:PLACED|FIXED|COVER)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\S+)", st)
    if m and p: comps.append((m.group(2), int(p.group(1)), int(p.group(2)), p.group(3)))
if not comps: err("DEF has no placed components")

# ---- roles from the recipe ----------------------------------------------
c = json.load(open(cfg))
group = c["nangate"]["node"][0]["files"][0]
fam = group["cell-families"][family]
pc = fam["physical-cells"]
suffix = pc.get("name-suffix", "") + pc.get("vt", "")
def strings(n):
    if isinstance(n, str): return [n]
    if isinstance(n, list): return [s for x in n for s in strings(x)]
    if isinstance(n, dict): return [s for k in sorted(n) for s in strings(n[k])]
    return []
B = pc.get("boundary", {})
sections = [("fill", [pc.get("fill")]),
            ("boundary", [B[k] for k in B if k not in ("corners", "wall")]),
            ("tap", [pc.get("tap")]), ("wall", [B.get("wall")]), ("corner", [B.get("corners")])]
role = {}
for r, nodes in sections:
    for s in strings(nodes):
        for name in (s, s + suffix):
            if name in size: role[name] = r; break
def role_of(ref):
    if ref in role: return role[ref]
    cl = mclass.get(ref, "")
    if "WELLTAP" in cl: return "tap"
    if "ENDCAP" in cl: return "boundary"
    if "SPACER" in cl: return "fill"
    return "stdcell" if cl.startswith("CORE") else "block"
OV = {"stdcell": (9100, 0), "block": (9101, 0), "boundary": (9110, 0), "corner": (9111, 0),
      "tap": (9112, 0), "wall": (9113, 0), "fill": (9114, 0)}

# ---- .lyt ---------------------------------------------------------------
t = ET.parse(lyt).getroot()
ld = t.find("reader-options/lefdef")
if ld is None: err("lyt: no reader-options/lefdef")
else:
    if (ld.findtext("macro-resolution-mode") or "") != "always-lef": err("lyt: macro-resolution-mode is not always-lef")
    for tag, v in (("lef_pins-suffix-string", ".LEFPIN"), ("lef_pins-datatype-string", "6"),
                   ("lef-labels-suffix", ".LEFLABEL"), ("lef-labels-datatype", "7")):
        if ld.findtext(tag) != v: err("lyt: %s is %r, want %r" % (tag, ld.findtext(tag), v))
    lf = [os.path.realpath(e.text) for e in ld.findall("lef-files")]
    for f in lefs:
        if os.path.realpath(f) not in lf: err("lyt: lef-files lacks " + f)
    if len(lf) != len(set(lf)): err("lyt: a LEF listed twice")
    # node files come before any DEF: their DBU must hold the DEF's grid
    q = 1 / float(ld.findtext("dbu")) / units
    if abs(q - round(q)) > 1e-9 or round(q) < 1: err("lyt: lefdef dbu %s does not hold 1/%d um" % (ld.findtext("dbu"), units))
    lm = ld.findtext("layer-map") or ""
    targets = {}
    for src, name, a, b in re.findall(r"'([^':]+?) : (\S+) \((\d+)/(\d+)\)'", lm):
        if src != name: err("lyt: map renames %s to %s" % (src, name))
        targets[src] = (int(a), int(b))
    for l in layers:
        for p, d in PDT.items():
            if targets.get(l + p) != (num[l], d): err("lyt: %s%s mapped to %s, want %s" % (l, p, targets.get(l + p), (num[l], d)))
    for n, v in DEFONLY.items():
        if targets.get(n) != (v, 0): err("lyt: %s mapped to %s" % (n, targets.get(n)))
    lypf = t.findtext("layer-properties_file") or ""
    if os.path.realpath(lypf) != os.path.realpath(lyp): err("lyt: layer-properties_file is %s" % lypf)
mapped = set(targets.values()) if ld is not None else set()
kl = fam.get("klayout", {})
if os.path.realpath(kl.get("lyt", "").replace("$ELECTRON_HOME", os.environ.get("ELECTRON_HOME", ""))) != os.path.realpath(lyt) or \
   os.path.realpath(kl.get("lyp", "").replace("$ELECTRON_HOME", os.environ.get("ELECTRON_HOME", ""))) != os.path.realpath(lyp):
    err("config: the family's klayout key %s does not name %s / %s" % (kl, lyt, lyp))
nt, tt = open(lyt).read(), open(tile).read()
add = "   <lef-files>%s</lef-files>\n" % os.path.realpath(extra)
last = nt.rfind("</lef-files>\n") + len("</lef-files>\n")
want_t = re.sub(r"<name>[^<]*</name>", "<name>%s</name>" % os.path.basename(tile)[:-4], nt[:last] + add + nt[last:], count=1)
if tt != want_t: err("tile lyt: not the node lyt plus %s" % extra)

# ---- GDS, parsed here ---------------------------------------------------
def real8(b):
    if not any(b): return 0.0
    sgn = -1 if b[0] & 0x80 else 1
    e = (b[0] & 0x7f) - 64
    m = int.from_bytes(b[1:8], "big") / float(1 << 56)
    return sgn * m * 16 ** e
data = open(gds, "rb").read()
i, shapes, paths, el, gdbu = 0, defaultdict(Counter), Counter(), None, None
while i < len(data):
    n, code = struct.unpack(">HH", data[i:i + 4]); body = data[i + 4:i + n]; i += n
    if n < 4: err("gds: bad record"); break
    if code == 0x0305: gdbu = real8(body[0:8]); meters = real8(body[8:16])
    elif code in (0x0800, 0x0900): el = {"kind": code}
    elif code == 0x0D02 and el is not None: el["l"] = struct.unpack(">h", body)[0]
    elif code == 0x0E02 and el is not None: el["d"] = struct.unpack(">h", body)[0]
    elif code == 0x0F03 and el is not None: el["w"] = struct.unpack(">i", body)[0]
    elif code == 0x1003 and el is not None: el["xy"] = struct.unpack(">%di" % (len(body) // 4), body)
    elif code == 0x1100 and el is not None:
        xy = el["xy"]; xs, ys = xy[0::2], xy[1::2]
        if el["kind"] == 0x0800:
            if (xy[0], xy[1]) != (xy[-2], xy[-1]): err("gds: boundary not closed")
            shapes[(el["l"], el["d"])][(min(xs), min(ys), max(xs), max(ys), len(xs))] += 1
        else:
            if el.get("w", None) != 0: err("gds: track path width %s" % el.get("w"))
            paths[(el["l"], el["d"])] += 1
        el = None
    elif code == 0x0400: break
if gdbu is None or abs(gdbu * units - 1) > 1e-12 or abs(meters / 1e-6 * units - 1) > 1e-12:
    err("gds: units %s / %s, not 1/%d um" % (gdbu, meters, units))

want = defaultdict(Counter)
for ref, x, y, o in comps:
    if ref not in size: err("no LEF size for " + ref); continue
    w, h = size[ref]
    if o in ("E", "W", "FE", "FW"): w, h = h, w
    want[OV[role_of(ref)]][(x, y, x + round(w * units), y + round(h * units), 5)] += 1
fsite = fam["site"]
nmain = 0
for r in rows:
    site, x, y, o = r[2], int(r[3]), int(r[4]), r[5]
    nx, ny, sx, sy = int(r[7]), int(r[9]), int(r[11]), int(r[12])
    sw, sh = (round(v * units) for v in sites[site])
    w = (nx - 1) * sx + sw if nx > 1 else sw
    h = (ny - 1) * sy + sh if ny > 1 else sh
    k = (9122, 0) if site != fsite else ((9120, 0) if o in ("N", "FN") else (9120, 1))
    want[k][(x, y, x + w, y + h, 5)] += 1
    nmain += site == fsite
for k in sorted(set(want) | set(OV.values()) | {(9120, 0), (9120, 1), (9122, 0)}):
    if shapes.get(k, Counter()) != want.get(k, Counter()):
        miss = want.get(k, Counter()) - shapes.get(k, Counter()); extra = shapes.get(k, Counter()) - want.get(k, Counter())
        err("gds %d/%d: %d box(es) missing, %d extra, e.g. %s" % (k[0], k[1], sum(miss.values()), sum(extra.values()), list((miss or extra))[:2]))
marks = shapes.get((9121, 0), Counter())
if sum(marks.values()) != nmain or any(key[4] != 4 for key in marks): err("gds: %d orientation marks (triangles) for %d family-site rows" % (sum(marks.values()), nmain))
wt = Counter()
for l in tracks:
    m = re.search(r"TRACKS\s+[XY]\s+-?\d+\s+DO\s+(\d+)\s+STEP\s+\d+.*?LAYER\s+([^;]*)", l)
    for lay in m.group(2).split():
        wt[(9130, ridx[lay])] += int(m.group(1))
if Counter(dict(paths)) != wt: err("gds tracks: %s, want %s" % (dict(paths), dict(wt)))
known = set(shapes) | set(paths)
for k in known:
    if not (9100 <= k[0] <= 9130): err("gds: unexpected layer %d/%d" % k)

# ---- .lyp ---------------------------------------------------------------
P = ET.parse(lyp).getroot()
leaves, groups = [], {}
for p in P.findall("properties"):
    mem = p.findall("group-members")
    if mem:
        groups[p.findtext("name")] = [g.findtext("name") for g in mem]
        for tag in ("frame-color", "fill-color", "dither-pattern", "width"):
            if (p.findtext(tag) or "") != "": err("lyp: group %s sets %s" % (p.findtext("name"), tag))
        leaves += mem
    else:
        leaves.append(p)
src = {}
for e in leaves:
    s = e.findtext("source") or ""
    m = re.match(r"^(\d+)/(\d+)@([12])$", s)
    if not m: err("lyp: entry %s has source %r" % (e.findtext("name"), s)); continue
    ld_ = (int(m.group(1)), int(m.group(2)))
    if m.group(3) == "1" and ld_ not in mapped: err("lyp: %s is %s@1, a layer the map does not make" % (e.findtext("name"), s))
    src[(ld_, m.group(3))] = e
for k in known:
    if (k, "2") not in src: err("lyp: overlay layer %d/%d not named" % k)
die_e = src.get(((9000, 0), "1")); blk_e = src.get(((9001, 0), "1"))
if die_e is None or die_e.findtext("dither-pattern") != "I1": err("lyp: die outline not hollow")
if blk_e is None or blk_e.findtext("dither-pattern") in ("I0", "I1"): err("lyp: placement blockage not hatched")
cols = [src[((num[l], 0), "1")].findtext("frame-color") for l in routing[:10]]
if len(set(cols)) != len(cols): err("lyp: metal colours repeat within the first ten: %s" % cols)
for e in leaves:
    n = e.findtext("name")
    if n.endswith(".LABEL") and e.findtext("visible") != "false": err("lyp: %s not hidden by the display block" % n)
if not {"metal1", "via1", "metal2"} <= set(groups.get("lower", [])): err("lyp: group lower lacks metal1/via1/metal2: %s" % groups.get("lower"))
for e in leaves:
    n, vis = e.findtext("name"), e.findtext("visible")
    inner = n.endswith((".OBS", ".LEFPIN", ".LEFLABEL"))
    shown = n.endswith((".PIN", ".BLK")) or n in routing or n in ("die and cell outlines", "placement blockage")
    if inner and vis != "false": err("lyp: cell interior %s visible" % n)
    if shown and vis != "true": err("lyp: %s hidden" % n)
# physical-cell roles: solid and transparent, each its own colour
rc = {}
for k in ("boundary", "corner", "tap", "wall"):
    e = src.get((OV[k], "2"))
    if e is None or e.findtext("dither-pattern") != "I0" or e.findtext("transparent") != "true":
        err("lyp: role %s is not solid and transparent" % k)
    else:
        rc[k] = e.findtext("frame-color")
if len(set(rc.values())) != len(rc): err("lyp: two physical-cell roles share a colour: %s" % rc)
for i, l in enumerate(routing):
    if ((9130, i), "2") not in src: err("lyp: no track entry for %s" % l)

byrole = Counter(role_of(r) for r, *_ in comps)
if errors:
    print("check_klayout: %d problem(s)" % len(errors))
    for e in errors[:20]: print("  " + e)
    sys.exit(1)
print("check_klayout: ok -- %d layers mapped, %d lyp entries; overlay %s, %d rows, %d tracks; all boxes match the DEF" % (
    len(mapped), len(leaves), ", ".join("%d %s" % (byrole[r], r) for r in OV if byrole[r]), len(rows), sum(wt.values())))

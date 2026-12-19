#!/usr/bin/env python3
"""nangate_def_names: do the DEF and the flat netlist name the same things?

  check_def_names.py <legal.def> <flat.v> <readback.def>

A flat name is a hierarchical path whose elements may be escaped Verilog
names (g_x[0].u).  Checked independently of electron:
  - no component or net name in the DEF carries a backslash;
  - the DEF's components are exactly the flat netlist's instances, and its
    nets exactly the netlist's nets, comparing the netlist's identifiers as
    Verilog defines them (an escaped identifier without its backslash and
    trailing space);
  - read back onto a freshly elaborated netlist and written again, the DEF
    has the same components at the same places, all PLACED.
"""
import re
import sys


def def_records(path):
    comps, nets = {}, set()
    sect = None
    stmt = ""
    for line in open(path):
        s = line.strip()
        if re.match(r"^COMPONENTS\b", s):
            sect = "C"
            continue
        if re.match(r"^NETS\b", s):
            sect = "N"
            continue
        if s.startswith("END "):
            sect = None
            stmt = ""
            continue
        if sect is None:
            continue
        stmt += " " + s
        if not stmt.rstrip().endswith(";"):
            continue
        t = stmt.split()
        stmt = ""
        if not t or t[0] != "-":
            continue
        if sect == "C":
            m = re.search(r"\+\s*(PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\S+)", " ".join(t))
            comps[t[1]] = (t[2], m.groups() if m else None)
        else:
            nets.add(t[1])
    return comps, nets


IDENT = r"(?:\\\S+\s|[A-Za-z_][A-Za-z0-9_$]*)"


def vname(tok):
    tok = tok.strip()
    return tok[1:] if tok.startswith("\\") else tok


def verilog_flat(path):
    text = re.sub(r"//[^\n]*", "", open(path).read())
    insts, nets = set(), set()
    for st in text.split(";"):
        st = re.sub(r"^(\s*endmodule\b)+", "", st).strip()
        if not st or re.match(r"^(module|input|output|inout|assign)\b", st):
            continue
        if re.match(r"^wire\b", st):
            for w in re.findall(IDENT, st[4:]):
                nets.add(vname(w))
            continue
        m = re.match(r"^(" + IDENT + r")\s*(" + IDENT + r")\s*\(", st)
        if not m:
            continue
        insts.add(vname(m.group(2)))
        for conn in re.findall(r"\.\s*\w+\s*\(\s*(" + IDENT + r"(?:\s*\[\d+\])?)\s*\)", st):
            nets.add(re.sub(r"\s+", "", vname(conn)) if not conn.startswith("\\") else vname(conn))
    return insts, nets


def main():
    legal, flat, rb = sys.argv[1:4]
    comps, dnets = def_records(legal)
    insts, vnets = verilog_flat(flat)
    rcomps, _ = def_records(rb)
    bad = []

    esc_c = [c for c in comps if "\\" in c]
    esc_n = [n for n in dnets if "\\" in n]
    if esc_c or esc_n:
        bad.append(f"{len(esc_c)} component(s) and {len(esc_n)} net(s) with a backslash in the DEF, e.g. "
                   f"{(esc_c + esc_n)[0]}")
    deep = [c for c in comps if re.search(r"g_x\[\d\]\.u/", c)]
    if not deep:
        bad.append("no component under g_x[*].u -- the test no longer tests anything")

    only_def = set(comps) - insts
    only_v = insts - set(comps)
    if only_def or only_v:
        bad.append(f"{len(only_def)} component(s) not in the netlist (e.g. {sorted(only_def)[:2]}), "
                   f"{len(only_v)} instance(s) not in the DEF (e.g. {sorted(only_v)[:2]})")

    nd = dnets - vnets
    if nd:
        bad.append(f"{len(nd)} DEF net(s) not in the netlist, e.g. {sorted(nd)[:3]}")

    unplaced = [c for c, (_, p) in comps.items() if p is None]
    if unplaced:
        bad.append(f"{len(unplaced)} component(s) not placed in the legal DEF")
    moved = [c for c in comps if c not in rcomps or rcomps[c][1] != comps[c][1]]
    extra = set(rcomps) - set(comps)
    if moved or extra:
        bad.append(f"read back: {len(moved)} component(s) lost or moved (e.g. {moved[:2]}), {len(extra)} new")

    if bad:
        for b in bad:
            print("check_def_names: " + b)
        print("check_def_names: FAILED")
        sys.exit(1)
    print(f"check_def_names: {len(comps)} components ({len(deep)} under an escaped instance), "
          f"{len(dnets)} nets, same names in DEF and netlist, read back in place -- OK")


if __name__ == "__main__":
    main()

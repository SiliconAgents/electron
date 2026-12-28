#!/usr/bin/env python3
"""nangate_def_pins: does the DEF connect every pin the netlist connects?

  check_def_pins.py <placed.def> <flat.v>

Reads, independently of electron, every (instance, pin) -> net of the flat
netlist and every ( instance pin ) of the DEF's NETS section, and compares
them.  A cell with two pins on one net must show both in the DEF: electron
kept one pin per cell per net and wrote only one of them.
"""
import re
import sys


def def_conns(path):
    conns = {}
    sect, stmt = False, ""
    for line in open(path):
        s = line.strip()
        if re.match(r"^NETS\b", s):
            sect = True
            continue
        if s.startswith("END NETS"):
            break
        if not sect:
            continue
        stmt += " " + s
        if not stmt.rstrip().endswith(";"):
            continue
        m = re.match(r"\s*-\s+(\S+)(.*)", stmt)
        stmt = ""
        if not m:
            continue
        net = m.group(1)
        for inst, pin in re.findall(r"\(\s*(\S+)\s+(\S+)\s*\)", m.group(2)):
            if inst == "PIN":
                continue
            conns[(inst, pin)] = net
    return conns


IDENT = r"(?:\\\S+\s|[A-Za-z_][A-Za-z0-9_$]*)"


def vname(tok):
    tok = tok.strip()
    return tok[1:] if tok.startswith("\\") else re.sub(r"\s+", "", tok)


def verilog_conns(path):
    text = re.sub(r"//[^\n]*", "", open(path).read())
    conns = {}
    for st in text.split(";"):
        st = re.sub(r"^(\s*endmodule\b)+", "", st).strip()
        if not st or re.match(r"^(module|input|output|inout|assign|wire)\b", st):
            continue
        m = re.match(r"^(" + IDENT + r")\s*(" + IDENT + r")\s*\(", st)
        if not m:
            continue
        inst = vname(m.group(2))
        for pin, net in re.findall(r"\.\s*(\w+)\s*\(\s*(" + IDENT + r"(?:\s*\[\d+\])?)?\s*\)", st):
            if net:
                conns[(inst, pin)] = vname(net)
    return conns


def main():
    d, v = def_conns(sys.argv[1]), verilog_conns(sys.argv[2])
    multi = {}
    for (inst, pin), net in v.items():
        multi.setdefault((inst, net), []).append(pin)
    shared = sum(1 for p in multi.values() if len(p) > 1)
    missing = sorted(k for k in v if k not in d)
    wrong = sorted(k for k in v if k in d and d[k] != v[k])
    extra = sorted(k for k in d if k not in v)
    if missing or wrong or extra:
        print(f"check_def_pins: {len(missing)} netlist pin(s) not in the DEF's NETS (e.g. {missing[:4]}), "
              f"{len(wrong)} on another net, {len(extra)} DEF pin(s) not in the netlist")
        print("check_def_pins: FAILED")
        sys.exit(1)
    print(f"check_def_pins: {len(v)} pin connection(s), {shared} cell(s) with several pins on one net, "
          f"all in the DEF on the same net -- OK")


if __name__ == "__main__":
    main()

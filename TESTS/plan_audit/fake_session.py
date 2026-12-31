#!/usr/bin/env python3
"""A stand-in for plan_place's electron session, for nangate_plan_walk.

  fake_session.py <plan dir> <fixture dir>

Follows <plan dir>/cmd as the real session does (one `source <tcl>` a line)
and answers the three things a level asks of it:
  hier_place_all ... -block_pairs <f>  (plan_place blocks) the k-th such
      placement moves what line k of <plan dir>/blocks_shifts.tsv says (a
      SHIFT or INST line), and checks <f> is a blockpairs table
  hier_place_all -only M | -depth 0 (M = the top) ... -block_targets <f>
      compares M's lines in <f> (a block with no line: where it started)
      with what it last placed and moves the difference: a child block by a SHIFT of each of its instances, M's own
      region ("*") by INST lines for the cells directly under each instance
      of M (positions from cells.tsv), fraction x M's box from M.blocks.tsv
  write_moves [-all] -output <f>      the moves since the last write_moves;
                                      -all: every move since the start,
                                      marked "# ALL" (absolute, as electron's)
  place_stray_cells ...               two PL_STRAY lines into session.log
  shell echo DONE_<tag>               the line, into <plan dir>/session.log
`exit`, or a minute with nothing to do, ends it.

Two files in <plan dir> make it misbehave, for the walk's checks:
  session_skew.tsv   <module> <child> <dfx> <dfy>: a block placed somewhere
                     other than its line asks for (a line that is not where
                     the block started), so a move the screen liked is placed
                     wrong and makes its paths worse
  session_drift      every placement of the top moves block C 1 um more: a
                     re-place that is not deterministic
"""
import os
import re
import sys
import time

d, fix = sys.argv[1], sys.argv[2]
DBU = 1000


def read_blocks(m):
    box, kids = None, {}
    p = os.path.join(fix, f"{m}.blocks.tsv")
    if not os.path.isfile(p):
        return None, {}
    for l in open(p):
        f = l.rstrip("\n").split("\t")
        if f[0] == "BOX":
            box = (float(f[1]), float(f[2]))
        elif f[0] == "BLOCK" and f[1] != "__own__":
            kids[f[1]] = f[8]
    return box, kids


# instance paths of every module, from the top's block files
paths, todo = {"top_m": [""]}, ["top_m"]
while todo:
    m = todo.pop()
    for q in paths[m]:
        for inst, cm in read_blocks(m)[1].items():
            paths.setdefault(cm, []).append((q + "/" if q else "") + inst)
            if cm not in todo:
                todo.append(cm)
# what was last placed: the fixture's targets, an own region at its placed centre
last = {}
for l in open(os.path.join(fix, "block_targets.tsv")):
    f = l.rstrip("\n").split("\t")
    last[(f[0], f[1])] = (float(f[2]), float(f[3]))
for m in paths:
    box, _ = read_blocks(m)
    pl = os.path.join(fix, f"{m}.blocks.placed.tsv")
    if box and os.path.isfile(pl):
        for l in open(pl):
            f = l.split()
            if f[1] == "__own__":
                last.setdefault((m, "*"), ((float(f[2]) + float(f[4]) / 2) / box[0], (float(f[3]) + float(f[5]) / 2) / box[1]))
first = dict(last)          # where a block goes when its line is taken out again
pos = {}
for l in open(os.path.join(fix, "cells.tsv")):
    n, x, y = l.split()
    pos[n] = [float(x), float(y)]
pending = []
done = []
npairs = 0
skew = {}
if os.path.isfile(os.path.join(d, "session_skew.tsv")):
    for l in open(os.path.join(d, "session_skew.tsv")):
        f = l.split()
        skew[(f[0], f[1])] = (float(f[2]), float(f[3]))


def place(m, targets):
    box, _ = read_blocks(m)
    want = {}
    for l in open(targets):
        f = l.rstrip("\n").split("\t")
        if not l.startswith("#") and len(f) >= 4 and f[0] == m:
            want[f[1]] = (float(f[2]), float(f[3]))
    for (mm, c), xy in first.items():
        if mm == m and c not in want:
            want[c] = xy                  # no line: the placer's own place, as at the start
    for c, xy in list(want.items()):
        k = skew.get((m, c))
        if k and xy != first.get((m, c)):
            want[c] = (xy[0] + k[0], xy[1] + k[1])
    if m == "top_m" and os.path.isfile(os.path.join(d, "session_drift")):
        pending.append(f"SHIFT C {DBU} 0")
    for child, new in sorted(want.items()):
        f = [m, child]
        old = last.get((m, f[1]), new)
        dx, dy = (new[0] - old[0]) * box[0], (new[1] - old[1]) * box[1]
        last[(m, f[1])] = new
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            continue
        for q in paths[m]:
            if f[1] == "*":
                for n in sorted(pos):
                    if n.startswith(q + "/") and "/" not in n[len(q) + 1:]:
                        pos[n] = [pos[n][0] + dx, pos[n][1] + dy]
                        pending.append(f"INST {n} {int(round(pos[n][0] * DBU))} {int(round(pos[n][1] * DBU))}")
            else:
                pending.append(f"SHIFT {(q + '/') if q else ''}{f[1]} {int(round(dx * DBU))} {int(round(dy * DBU))}")


def absolute(lines):
    """every move since the start as one line a block or cell: where it is now"""
    sh, cells, order = {}, {}, []
    for l in lines:
        x = l.split()
        if x[0] == "SHIFT":
            if x[1] not in sh:
                order.append(("S", x[1])); sh[x[1]] = [0, 0]
            sh[x[1]][0] += int(x[2]); sh[x[1]][1] += int(x[3])
        elif x[0] == "INST":
            if x[1] not in cells:
                order.append(("I", x[1]))
            cells[x[1]] = (x[2], x[3])
    return [f"SHIFT {n} {sh[n][0]} {sh[n][1]}" if k == "S" else f"INST {n} {cells[n][0]} {cells[n][1]}" for k, n in order]


def run(tcl):
    global pending, npairs
    for l in open(tcl):
        f = l.split()
        if not f:
            continue
        if f[0] == "hier_place_all" and "-block_pairs" in f:
            bp = f[f.index("-block_pairs") + 1]
            if not open(bp).readline().startswith("parent\tstart\tend"):
                with open(os.path.join(d, "session.log"), "a") as fh:
                    fh.write("ERR-TST-HR_PL_ALL : 141 : -block_pairs %s has no column parent: not a blockpairs table\n" % bp)
                continue
            sh = os.path.join(d, "blocks_shifts.tsv")
            rows = open(sh).read().splitlines() if os.path.isfile(sh) else []
            if npairs < len(rows):
                pending.append(rows[npairs])
            npairs += 1
            with open(os.path.join(d, "session.log"), "a") as fh:
                fh.write("INFO-TST-HR_PL_ALL : 142 : -block_pairs: 2 block pair(s) of 1 parent(s), weight 30.0, from %s\n" % bp)
        elif f[0] == "hier_place_all":
            m = f[f.index("-only") + 1] if "-only" in f else "top_m"
            place(m, f[f.index("-block_targets") + 1])
        elif f[0] == "write_moves":
            done.extend(pending)
            #<!-- -all: every cell where it is now, as electron writes it --
            #     here every move since the fixture's placement, marked so
            #     the stand-in server starts from the fixture's timing -->
            mv = (["# ALL"] + absolute(done)) if "-all" in f else pending
            open(f[f.index("-output") + 1], "w").write(f"DBU {DBU}\n" + "".join(x + "\n" for x in mv))
            pending = []
        elif f[0] == "place_stray_cells":
            with open(os.path.join(d, "session.log"), "a") as fh:
                fh.write("INFO-ALG-PL_STRAY : 005 : 2 of 12 movable cell(s) 40 um or more off route (0.1 mm off in all); assign buffers: 0 of 0\n"
                         "INFO-ALG-PL_STRAY : 009 : 2 cell(s) moved; their nets 0.1 -> 0.0 mm, the design 1.0 -> 0.9 mm (-10.00%)\n")
        elif f[:2] == ["shell", "echo"]:
            with open(os.path.join(d, "session.log"), "a") as fh:
                fh.write(" ".join(f[2:]) + "\n")


seen, idle = 0, time.time()
while time.time() - idle < 60:
    lines = open(os.path.join(d, "cmd")).read().splitlines()
    for l in lines[seen:]:
        if l.strip() == "exit":
            sys.exit(0)
        m = re.match(r"source (\S+)", l)
        if m:
            run(m.group(1))
        idle = time.time()
    seen = len(lines)
    time.sleep(0.2)

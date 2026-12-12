#!/usr/bin/env python3
"""Compare two DEFs of one design, before and after read_hier_state -replace
auto placed again only what changed, and check nothing else moved.

  check_replace_auto.py before.def after.def <regex> [--min_moved N]

<regex> matches the instance names allowed to differ (the subtrees placed
again).  Every other component must have the same record -- cell, status,
location, orient, as the text of the DEF has it -- in both, and be in both.
--min_moved: at least N of the matched ones must differ (the subtree was
really placed again, not loaded).  Prints one line and exits non-zero on a
failure.
"""
import re
import sys


def load(path):
    comps, in_comps, rec = {}, False, []
    for line in open(path):
        if line.startswith("COMPONENTS"):
            in_comps = True
            continue
        if line.startswith("END COMPONENTS"):
            break
        if not in_comps:
            continue
        rec.extend(line.split())
        if rec and rec[-1] == ";":
            comps[rec[1]] = " ".join(rec[2:])
            rec = []
    return comps


def main():
    args = sys.argv[1:]
    min_moved = 0
    if "--min_moved" in args:
        i = args.index("--min_moved")
        min_moved = int(args[i + 1])
        del args[i:i + 2]
    before, after, pat = load(args[0]), load(args[1]), re.compile(args[2])
    inside = [n for n in set(before) | set(after) if pat.search(n)]
    outside = [n for n in set(before) | set(after) if not pat.search(n)]
    bad = sorted(n for n in outside if before.get(n) != after.get(n))
    moved = sum(1 for n in inside if before.get(n) != after.get(n))
    print("check_replace_auto: %d component(s) outside the subtrees, %d differ; %d inside, %d differ"
          % (len(outside), len(bad), len(inside), moved))
    if bad:
        for n in bad[:5]:
            print("  %s: %s  ->  %s" % (n, before.get(n), after.get(n)))
        sys.exit(1)
    if not inside:
        print("check_replace_auto: nothing matches %s" % args[2])
        sys.exit(1)
    if moved < min_moved:
        print("check_replace_auto: only %d placed again, expected at least %d" % (moved, min_moved))
        sys.exit(1)


if __name__ == "__main__":
    main()

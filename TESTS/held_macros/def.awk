# held_macros/def.awk: nangate_fixed_fp's legalized DEF as a floorplan for
# nangate_held_macros: the two TESTRAMs are A3's now, FIXED far apart -- ram0
# at the left edge, ram1 at the right, 85 um apart on a 110 um die.  -v
# shared=1: the right one is V9/ramv (see ramadd.awk).
/^- ram0 TESTRAM/ { print "- A3/ram0 TESTRAM"; getline; print "+ FIXED ( 7600 184800 ) N ;"; next }
/^- ram1 TESTRAM/ { print (shared ? "- V9/ramv TESTRAM" : "- A3/ram1 TESTRAM"); getline; print "+ FIXED ( 380000 320000 ) FN ;"; next }
{ print }

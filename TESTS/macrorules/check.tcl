# nangate_macro_rules, the check: hand-placed macros (check_fixed.def), FIXED so
# nothing moves them, and every outcome known -- three pairs legal (stacked and
# mirrored about X, back to back at the exact value, a macro pair on the
# grid) and eight violations: T.S.7, T.S.4, T.S.2, T.EN.6, T.EN.1 x2, T.S.9 and
# one abutment-alignment.  check_placed.tcl is the same placement PLACED, which
# legalize_flat must make legal.
read_config_file -config ../../macrorules/mr.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../../macrorules/macros.lef
read_verilog -v ../../macrorules/check.v
set TOP_MODULE mrcheck
elaborate
read_def -def ../../macrorules/check_fixed.def --components
set_floorplan_parameters -WIDTH 110 -HEIGHT 110
set_floorplan --force
legalize_flat
write_def -output mr_fixed.def --overwrite
exit

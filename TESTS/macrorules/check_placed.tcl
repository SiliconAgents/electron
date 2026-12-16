# nangate_macro_rules: check.tcl's placement, PLACED: legalize_flat moves the macros to where the rules allow
read_config_file -config ../../macrorules/mr.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../../macrorules/macros.lef
read_verilog -v ../../macrorules/check.v
set TOP_MODULE mrcheck
elaborate
read_def -def ../../macrorules/check_placed.def --components
set_floorplan_parameters -WIDTH 110 -HEIGHT 110
set_floorplan --force
legalize_flat
write_def -output mr_placed.def --overwrite
exit

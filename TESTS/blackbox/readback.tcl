# nangate_blackbox: the --hier netlist read back
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v bb_top.hier.v
set TOP_MODULE bb_top
elaborate
report_design
check_dead_logic
exit

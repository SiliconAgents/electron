# nangate_blackbox: see TESTS/Makefile for what is checked
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../rtls/blackbox/bbox_params.v
set TOP_MODULE bb_top
elaborate
report_design
check_dead_logic
write_verilog -output bb_top.flat.v --flat --overwrite
write_verilog -output bb_top.hier.v --hier --overwrite
exit

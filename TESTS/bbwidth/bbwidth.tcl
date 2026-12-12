# nangate_bbwidth: see TESTS/Makefile for what is checked
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../rtls/bbwidth/bbwidth.v
set TOP_MODULE bw_top
elaborate
write_verilog -output bw_top.hier.v --hier --overwrite
exit

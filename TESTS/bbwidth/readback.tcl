# nangate_bbwidth: the --hier netlist read back and the 1-bit ports' child dissolved
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v bw_top.hier.v
set TOP_MODULE bw_top
elaborate
ungroup -module bw_top -inst u_rx
write_verilog -output bw_top.ug.v --hier --overwrite
exit

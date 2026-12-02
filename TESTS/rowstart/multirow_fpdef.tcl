# nangate_multirow_rows, part 3: the same DEF as a floorplan
# (read_floorplan_def), once with its site rows and once with them stripped:
# kept as they are in the first case, made again in the second.
read_config_file -config ../rowstart/rowstart.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_verilog -v ../rowstart/rowstart.v
set TOP_MODULE rowstart
elaborate
read_floorplan_def -def multirow.legal.def -write_nodes multirow.fpdef.nodes
write_def -output multirow.fpdef.def --overwrite
read_floorplan_def -def multirow.nosite.def -write_nodes multirow.fpmade.nodes
write_def -output multirow.fpmade.def --overwrite
exit

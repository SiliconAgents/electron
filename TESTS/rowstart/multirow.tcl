# nangate_multirow_rows, part 1: rows made by set_floorplan.  The config's
# cell family names tall.lef's two double-height sites as row-start sites, so
# the floorplan holds their rows beside the base rows; write_def writes both,
# and legalize_flat (which never sees them) places as nangate_rowstart does.
read_config_file -config ../rowstart/rowstart.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_verilog -v ../rowstart/rowstart.v
set TOP_MODULE rowstart
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
place_flat_design
legalize_flat
write_def -output multirow.legal.def --overwrite
write_sgraph -output multirow.sgraph
exit

# nangate_replace_auto, a later session: the netlist @NET@ (one module
# resynthesised, or not at all), the saved placement loaded with -replace
# @REPLACE@, and only what changed placed again.  The Makefile writes a copy
# with @NET@, @STATE@, @REPLACE@ and @OUT@ filled in.
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v @NET@
read_verilog -v ../unshare_lanes.v
set TOP_MODULE two_lanes
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
read_hier_state -input @STATE@ -replace @REPLACE@
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --legalize_blocks --keep_shapes -replace @REPLACE@
write_def -output @OUT@.def --overwrite
legalize_flat
exit

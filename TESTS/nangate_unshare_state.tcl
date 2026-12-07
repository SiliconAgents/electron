# nangate_unshare's saved hierarchy -- placed with --unshare, so it names the
# copies (<module>__us1) -- read back in a new session that has only the
# netlist: the copies must be made again, every cell land where the --unshare
# session left it (us1.def), and a copy re-placed alone with -only.
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v vedic_filter.vg
read_verilog -v ../unshare_lanes.v
set TOP_MODULE two_lanes
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
read_hier_state -input us1.state.gz
write_def -output us1_state.def --overwrite
hier_place_all -only vedic_8x8__us1 --keep_shapes -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --legalize_blocks
exit

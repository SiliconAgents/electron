# nangate_replace_auto, the placement every later session starts from: the two
# lanes sharing a vedic_8x8 (unshare_lanes.v), placed with --unshare so every
# module under the multiplier has a copy, and its committed floorplans saved.
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v vedic_filter.vg
read_verilog -v ../unshare_lanes.v
set TOP_MODULE two_lanes
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --legalize_blocks --unshare
write_def -output ra0.def --overwrite
write_hier_state -output ra0.state.gz
exit

# nangate_mirror_spec's saved hierarchy (three of four vedic_8x8 instances
# mirrored) read back in a new session: every cell must land where that
# session left it (mirror_only_full.def), mirrors included.
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v vedic_filter.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
read_hier_state -input mirror.state.gz
write_def -output mirror_state.def --overwrite
exit

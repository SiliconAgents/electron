# nangate_block_pairs (pairs): vedic_16x16 with every module's blocks laid out by
# --legalize_blocks, timed by -block_pairs (a blockpairs table in the
# timing engine's format)
read_config_file -config ../../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../vedic_filter.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --legalize_blocks -block_pairs ../../../block_pairs/vedic.blockpairs.tsv
write_def -output pairs.def --overwrite
exit

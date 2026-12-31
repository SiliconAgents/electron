# nangate_block_pairs (pw0): the same table at -pair_weight 0 -- laid out as without it
# --legalize_blocks, timed by -block_pairs (a blockpairs table in the
# timing engine's format)
read_config_file -config ../../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../vedic_filter.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --legalize_blocks -block_pairs ../../../block_pairs/vedic.blockpairs.tsv -pair_weight 0
write_def -output pw0.def --overwrite
exit

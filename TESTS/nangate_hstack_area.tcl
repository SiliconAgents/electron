# nangate_hstack_area: see the Makefile target.  hstack_area: heights by area
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v vedic_filter.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --legalize_blocks -block_targets ../../hstack_area.targets
shell cp vedic_16x16.blocks.placed.tsv hstack_area.placed.tsv
exit

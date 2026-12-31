# nangate_stray_cells: vedic_16x16 placed as nangate_recurse_qp places it,
# then @STRAY@ (place_stray_cells, or nothing for the control), legalized.
# See TESTS/Makefile.
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../vedic_filter.vg
set TOP_MODULE vedic_16x16
merge_assign_nets
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4
edit_module -module vedic_16x16
write_def -output @TAG@.hier.def --overwrite
@STRAY@
write_def -output @TAG@.def --overwrite
legalize_flat
write_def -output @TAG@.legal.def --overwrite
exit

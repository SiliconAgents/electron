# Mirrored children: one module (vedic_8x8) placed four times; V10 mirrored left
# to right, V11 top to bottom, V12 both, V9 left as it is.  hier2flat must
# reflect each mirrored child's cells inside its box (check_mirror.py), and
# putting them back to N must give the first placement again, to the record.
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v vedic_filter.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --slice_blocks
hier2flat --physical
write_def -output mirror0.def --overwrite
set_hier_orient -module vedic_16x16 -inst V10 -orient FN
set_hier_orient -module vedic_16x16 -inst V11 -orient FS -force
set_hier_orient -module vedic_16x16 -inst V12 -orient S -force
set_hier_orient -module vedic_16x16 -inst V9 -orient E
hier2flat --physical
write_def -output mirror1.def --overwrite
set_hier_orient -module vedic_16x16 -inst V10 -orient N
set_hier_orient -module vedic_16x16 -inst V11 -orient N
set_hier_orient -module vedic_16x16 -inst V12 -orient N
hier2flat --physical
write_def -output mirror2.def --overwrite
exit

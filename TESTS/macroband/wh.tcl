# nangate_macro_band, case wh: see TESTS/Makefile
read_config_file -config ../../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_lef -lef ../../../fixed_fp/testram.lef
read_verilog -v vedic_macros.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -WIDTH 110 -HEIGHT 110
set_floorplan
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget -block_targets ../../../macroband/wh.targets
edit_module -module vedic_16x16
write_def -output band_wh.def --overwrite
set_macro_halo -sites 4 -rows 1
legalize_flat
write_def -output band_wh.legal.def --overwrite
exit

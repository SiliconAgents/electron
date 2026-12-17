# nangate_macro_band, case rules: see TESTS/Makefile
read_config_file -config ../../../macrorules/mr.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../../../macrorules/macros.lef
read_verilog -v vedic_mr.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -WIDTH 110 -HEIGHT 110
set_floorplan
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget -block_targets ../../../macroband/w.targets
edit_module -module vedic_16x16
write_def -output band_rules.def --overwrite
set_macro_halo -sites 4 -rows 1
legalize_flat
write_def -output band_rules.legal.def --overwrite
exit

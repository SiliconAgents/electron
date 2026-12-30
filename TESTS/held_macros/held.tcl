# nangate_held_macros: vedic_16x16 with block A3 holding two macros the
# floorplan DEF fixes far apart.  @KEEP@ is --keep_blocks or nothing (the
# control: the block dissolved, as before).
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_lef -lef ../fixed_fp/testram.lef
read_verilog -v held_@NET@.vg
set TOP_MODULE vedic_16x16
elaborate
read_floorplan_def -def held_@NET@.def -write_nodes held_@TAG@.nodes @KEEP@
edit_module --top
read_pseudo_nodefile -module vedic_16x16 -input held_@TAG@.nodes
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget -mixed_whitespace 20
edit_module -module vedic_16x16
write_def -output held_@TAG@.def --overwrite
set_macro_halo -sites 4 -rows 1
legalize_flat
write_def -output held_@TAG@.legal.def --overwrite
exit

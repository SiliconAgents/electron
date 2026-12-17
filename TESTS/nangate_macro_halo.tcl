# nangate_macro_halo: nangate_fixed_fp's floorplan -- two hard macros held mid-left, a corner of
# the die blocked -- with set_macro_halo given BEFORE hier_place_all, so the blocks are laid out
# around the macros' halos and the cell pass keeps out of them.  hier_place_all used to ignore
# the halo and leave legalize_flat to move what it had put there.
#
#   cd TESTS && make nangate_macro_halo
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_lef -lef ../fixed_fp/testram.lef
read_verilog -v vedic_fixed.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -WIDTH 110 -HEIGHT 110
set_floorplan
set_placement_blockage -rect 98 47 110 63
set_macro_halo -sites 4 -rows 1
edit_module --top
read_pseudo_nodefile -module vedic_16x16 -input ../fixed_fp/fixed_fp.nodes
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget -mixed_whitespace 20 -block_targets ../legalize_blocks.targets
edit_module -module vedic_16x16
write_def -output mh.def --overwrite
legalize_flat
write_def -output mh.legal.def --overwrite
exit

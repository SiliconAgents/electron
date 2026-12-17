# nangate_macro_rules, the flow: nangate_macro_legal's design with a wrapper of
# ten mixed macros (four XRAMA, two XRAMB, two XRAMC, two HBLK), placed by
# hier_place_all's packing -- abutted, against the die edge -- then
# legalize_flat under the node's macro rules (mr.config's "macro-rules").
# The released tools read the same config and ignore the key: the control.
read_config_file -config ../../macrorules/mr.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../../macrorules/macros.lef
read_verilog -v vedic_mr.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -WIDTH 110 -HEIGHT 110
set_floorplan
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --slice_blocks
edit_module -module vedic_16x16
set_macro_halo -sites 4 -rows 1
legalize_flat
write_def -output mr_legal.def --overwrite
exit

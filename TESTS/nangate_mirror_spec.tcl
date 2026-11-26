# Orientation from the floorplan spec: vedic_16x16 placed with mirror_spec.spec,
# where three of the four vedic_8x8 instances face another way (inst@FS, @S,
# @FN).  The placer sets each child's orientation in its slot, commit carries it
# into the floorplan and hier2flat reflects the shared module's cells in each
# mirrored slot (check_mirror.py --pair against V10, left as placed).
# Then the orientations must survive what comes after a placement:
#   mirror_d0.def    the top re-placed alone (--keep_shapes -depth 0, no spec):
#                    reopening the top must not reset its children to N
#   mirror_only.def  vedic_8x8 re-placed with -only: its children move in all
#                    four copies, the opposite way in the mirrored ones; the
#                    rigid shift hier2flat makes must equal mirror_only_full.def,
#                    every location rebuilt
#   mirror.state.gz  write_hier_state, read back by nangate_mirror_state.tcl
# and the result legalizes.
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v vedic_filter.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget --slice_blocks -floorplan_spec ../mirror_spec.spec
hier2flat --physical
write_def -output mirror_spec.def --overwrite
hier_place_all -depth 0 --keep_shapes -sizing budget --slice_blocks -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4
write_def -output mirror_d0.def --overwrite
hier_place_all -only vedic_8x8 --keep_shapes -sizing budget --slice_blocks -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -floorplan_spec ../keep_shapes_only.spec
write_def -output mirror_only.def --overwrite
write_hier_state -output mirror.state.gz
hier2flat --physical
write_def -output mirror_only_full.def --overwrite
legalize_flat
write_def -output mirror_spec_legal.def --overwrite
exit

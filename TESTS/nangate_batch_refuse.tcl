# nangate_batch_refuse: hier_place_all refuses -block_targets naming a module
# not in the design (ERR-TST-HR_PL_ALL 057) and places nothing.  Run with -f
# and --nogui it must stop the tool with exit 1 before legalize_flat; fed on
# stdin, as at the prompt, it must return and the script go on as before.
#
#   cd TESTS && make nangate_batch_refuse    (runs in workarea/batch_refuse)
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v vedic_filter.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300 -cells_placer qp --free_flops -args --array,4 -sizing budget -block_targets ../../batch_refuse.targets
legalize_flat
exit

# nangate_merge_assigns: with merge_assign_nets.  See TESTS/Makefile.
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../assigns/assigns.v
set TOP_MODULE asg_top
merge_assign_nets -report as_merge.report
elaborate
write_verilog -output as_merge_hier.v --hier --overwrite
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 30
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300
edit_module -module asg_top
legalize_flat
write_def -output as_merge.def --overwrite
set_write_assign_as_buffer
write_verilog -output as_merge_flat.v --flat --overwrite
exit

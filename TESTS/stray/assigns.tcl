# nangate_stray_cells: the feedthrough assign buffers merge_assign_nets keeps
# (see assigns/assigns.v); one of them, and a logic cell, put in a far corner
# of the die, then place_stray_cells.  See TESTS/Makefile.
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../assigns/assigns.v
set TOP_MODULE asg_top
merge_assign_nets
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 2
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300
edit_module -module asg_top
set_instance_location -instance {u1/bt_assign_buf_2,u0/g2} -loc {@FAR@,@FAR@,@FAR@,@FAR@} -status {PLACED,PLACED}
write_def -output asg_far.def --overwrite
place_stray_cells -min_um 10 -report asg.stray.tsv
write_def -output asg_back.def --overwrite
legalize_flat
write_def -output asg_back.legal.def --overwrite
exit

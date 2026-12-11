# nangate_clone, step 1: place and legalize the design, the pre-clone DEF
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../clone/clone_t.v
set TOP_MODULE clone_t
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 30
set_floorplan
place_flat_design
legalize_flat
write_def -output pre.def --overwrite
exit

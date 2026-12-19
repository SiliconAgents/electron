# nangate_def_names: place a netlist with escaped instance names, write the
# DEF and the flat netlist.  See TESTS/Makefile.
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../escaped/def_names.v
set TOP_MODULE def_top
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300
edit_module -module def_top
legalize_flat
write_def -output dn_legal.def --overwrite
set_write_assign_as_buffer
write_verilog -output dn_flat.v --flat --overwrite
exit

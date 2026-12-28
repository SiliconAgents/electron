# nangate_def_pins: place a netlist whose cells have several pins on one net,
# write the DEF and the flat netlist.  See TESTS/Makefile.
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../defpins/def_pins.v
set TOP_MODULE def_pins
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 30
set_floorplan
edit_module --top
hier_place_all -batch 300 -cells_batch 300
edit_module -module def_pins
legalize_flat
write_def -output dp_legal.def --overwrite
write_verilog -output dp_flat.v --flat --overwrite
exit

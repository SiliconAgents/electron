# hier_place_all on a netlist with one hierarchy level dissolved.
#
#   cd TESTS && make nangate_dissolve
#
# vedic_dissolved.v is vedic_16x16 after
#
#   netlist_flatten_below vedic_noattr.vg vedic_dissolved.v --top vedic_16x16 --dissolve vedic_2x2
#
# vedic_2x2 held eight cells of its own and two halfAdder blocks.  Dissolved,
# each vedic_4x4 holds those cells as \V1/_04_ ... and the halfAdders as blocks
# \V1/H0, \V1/H1 ... beside its adders: ten modules to place where there were
# eleven, and every one of the 4233 cells still there under its flat name.
# The rest is nangate_recurse.tcl as it is.

read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6

read_verilog -v vedic_dissolved.v
set TOP_MODULE vedic_16x16
elaborate
report_design

set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan

edit_module --top
hier_place_all -batch 300 -cells_batch 300

legalize_flat
write_def -output vedic_16x16.dissolve.legal.def --overwrite

exit

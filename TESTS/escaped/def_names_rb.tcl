# nangate_def_names: the DEF read back onto a freshly elaborated netlist --
# every component must find its instance -- and written again.
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../escaped/def_names.v
set TOP_MODULE def_top
elaborate
read_def -def dn_legal.def --floorplan --components --pins
write_def -output dn_rb.def --overwrite
exit

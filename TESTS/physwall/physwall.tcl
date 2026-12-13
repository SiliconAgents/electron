# nangate_physwall: electron makes the floorplan by the family's rules (die and
# core grids, margins, row pairs, track offsets) around a hard block, then the
# boundary cells with wall columns and boundary-row taps, and well taps on
# alternate row pairs.  check_floorplan.py and check_physwall.py check the
# DEFs without electron; physwall_rt.tcl reads the floorplan back.
read_config_file -config ../physwall/physwall.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_lef -lef ../physcells/phys.lef
read_lef -lef ../physwall/wall.lef
read_verilog -v ../physwall/physwall.v
set TOP_MODULE physwall
elaborate
read_def -def ../physwall/block.def --components
set_floorplan_parameters -WIDTH 60.1 -HEIGHT 40
set_floorplan --force
add_endcap
add_wellties
write_def -output physwall.fp.def --floorplan_only --overwrite
write_def -output physwall.def --overwrite
exit

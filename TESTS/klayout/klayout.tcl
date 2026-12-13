# nangate_klayout: write_klayout on nangate_physwall's floorplan -- a family
# with every physical-cell role (boundary, corner, tap, wall, fill), rows cut
# around a hard block, tracks -- and a "display" block in the config
# (workarea/klayout.config: physwall.config plus the block, made by the
# Makefile).  This writes the placed DEF; 3RDBIN/def_fill fills it;
# klayout_node.tcl writes the node .lyt and .lyp, klayout_view.tcl the
# overlay for the filled DEF.  check_klayout.py checks them against
# the DEF, the LEFs and the recipe, without electron.
read_config_file -config klayout.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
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
place_flat_design
legalize_flat
write_def -output klayout.def --overwrite
exit

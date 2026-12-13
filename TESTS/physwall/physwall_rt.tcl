# nangate_physwall, read back: the floorplan DEF read_def'd into a fresh
# session and written again -- the physical-only cells keep "+ SOURCE DIST"
# and the cut rows come back as they were written
read_config_file -config ../physwall/physwall.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_lef -lef ../physcells/phys.lef
read_lef -lef ../physwall/wall.lef
read_verilog -v ../physwall/physwall.v
set TOP_MODULE physwall
elaborate
read_def -def physwall.fp.def --floorplan --components
write_def -output physwall.rt.def --floorplan_only --overwrite
exit

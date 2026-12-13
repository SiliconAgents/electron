# nangate_klayout: a design's overlay against node files made earlier -- no
# -lyt/-lyp, so the config's "klayout" key gives them -- and a tile .lyt
# that adds the tile's macro LEF to the node's.  No netlist, no floorplan.
read_config_file -config klayout.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_lef -lef ../physcells/phys.lef
read_lef -lef ../physwall/wall.lef
write_klayout -def klayout.filled.def.gz -overlay klayout.overlay.gds --tracks -extra_lef ../fixed_fp/testram.lef,../physwall/wall.lef -tile_lyt klayout.tile.lyt
exit

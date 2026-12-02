# nangate_pg: the physical summary the power grid engine reads --
# write_sgraph --physical_only on nangate_l_die's placement: rows, the two
# fixed macros, every placed instance, the routing layers; no timing graph.
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_lef -lef ../pg/testram_pg.lef
read_verilog -v vedic_fixed.vg
set TOP_MODULE vedic_16x16
elaborate
read_def -def l_die.legal.def --floorplan --components --pins
write_sgraph -output pg.phys.sgraph --physical_only
exit

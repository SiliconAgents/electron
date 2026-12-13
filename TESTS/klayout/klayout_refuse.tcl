# nangate_klayout: a config whose cell family has no "klayout" key, and no
# -lyt/-lyp: write_klayout must refuse, and write nothing.
read_config_file -config ../physwall/physwall.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_lef -lef ../physcells/phys.lef
read_lef -lef ../physwall/wall.lef
write_klayout -def klayout.filled.def.gz -overlay klayout.refused.gds
exit

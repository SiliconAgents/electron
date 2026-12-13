# nangate_klayout: the node files -- the .lyt and .lyp the config's
# "klayout" key names -- from the node's config and LEFs alone, as the
# config's owner makes them once per node and cell family.
read_config_file -config klayout.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_lef -lef ../physcells/phys.lef
read_lef -lef ../physwall/wall.lef
write_klayout -lyt klayout_node/ng45.lyt -lyp klayout_node/ng45.lyp
exit

# nangate_physcells: boundary cells and well taps from the cell family's
# physical-cells recipe (physcells.config, phys.lef's stand-ins), on rows cut by
# a placement blockage; then placed and legalized around them.
# check_physcells.py checks the DEF without electron.
read_config_file -config ../physcells/physcells.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_lef -lef ../physcells/phys.lef
read_verilog -v ../rowstart/rowstart.v
set TOP_MODULE rowstart
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 30
set_floorplan
set_placement_blockage -rect 10 10 20 20
add_endcap
add_wellties
add_wellties
# the floorplan alone, gzipped: rows, the FIXED boundary and tap cells, no nets
write_def -output physcells.fp.def.gz --floorplan_only --overwrite
place_flat_design
legalize_flat
write_def -output physcells.legal.def --overwrite
delete_physical_cells --report
exit

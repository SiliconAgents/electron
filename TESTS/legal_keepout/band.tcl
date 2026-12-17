# nangate_legal_keepout, case 1: nangate_fixed_fp's legalized placement with a placement
# blockage 104 of the die's 110 um wide and 32 um tall laid over it after placement -- 23 rows
# with only a 6 um strip free at one end, more rows than legalize_flat's -rows window.
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_lef -lef ../../fixed_fp/testram.lef
read_verilog -v ../vedic_fixed.vg
set TOP_MODULE vedic_16x16
elaborate
read_def -def band.def --floorplan --components --pins
set_placement_blockage -rect 0 40 104 72
legalize_flat
write_def -output band.legal.def --overwrite
exit

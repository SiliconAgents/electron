# nangate_legal_keepout, case 2: nangate_fixed_fp's legalized placement with its two macros moved
# to the middle of the die and a halo of 100 sites and 3 rows round them -- a keep-out 48 um wide
# with rows either side of it -- and 400 cells put inside it, as a placer that ignored the halo
# would leave them.
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_lef -lef ../../fixed_fp/testram.lef
read_verilog -v ../vedic_fixed.vg
set TOP_MODULE vedic_16x16
elaborate
read_def -def halo.def --floorplan --components --pins
set_macro_halo -sites 100 -rows 3
legalize_flat
write_def -output halo.legal.def --overwrite
exit

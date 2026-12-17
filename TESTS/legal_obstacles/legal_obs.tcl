# nangate_legal_obstacles: legalize_flat on a design whose rows are cut by tens
# of thousands of FIXED boundary and tap cells (gen.py writes legal_obs.v and
# legal_obs.def).
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v legal_obs.v
set TOP_MODULE legal_obs
elaborate
read_def -def legal_obs.def --floorplan --components
legalize_flat
write_def -output legal_obs.legal.def --overwrite
exit

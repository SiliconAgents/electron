# nangate_multirow_rows, part 2: the DEF read back with read_def --floorplan.
# Its site rows go beside the base rows, not among them; written again they
# must come out the same, once.
read_config_file -config ../rowstart/rowstart.config -foundary nangate -technode 45nm -layer 6 -cell_family ng45
read_lef -lef ../rowstart/tall.lef
read_verilog -v ../rowstart/rowstart.v
set TOP_MODULE rowstart
elaborate
read_def -def multirow.legal.def --floorplan --components
legalize_flat --incremental --report_only
write_def -output multirow.reread.def --overwrite
exit

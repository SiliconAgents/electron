# nangate_portline: a module whose ports and wires are declared several to a
# line; the ports must come back as they are declared (write_verilog, write_def)
read_lef -lef ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef
read_verilog -v ../portline/portline.v
set TOP_MODULE portline
elaborate
write_verilog -output portline.out.v --overwrite
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
write_def -output portline.def --overwrite
exit

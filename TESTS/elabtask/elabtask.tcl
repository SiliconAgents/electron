# nangate_elabtask: hier_synthesis on elabtask.sv
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
hier_synthesis -liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib -rtl ../elabtask/elabtask.f -top elabtask -out hs_elabtask -jobs 1 -abc_delay 2000 -netlist elabtask.vg.gz --read
report_design
exit

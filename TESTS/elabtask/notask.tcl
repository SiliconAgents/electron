# nangate_elabtask: hier_synthesis on workarea/notask.sv: elabtask.sv with the task lines blanked by the Makefile
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
hier_synthesis -liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib -rtl ../elabtask/notask.f -top elabtask -out hs_notask -jobs 1 -abc_delay 2000 -netlist notask.vg.gz --read
report_design
exit

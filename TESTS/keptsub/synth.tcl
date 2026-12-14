# nangate_keptsub: see TESTS/Makefile for what is checked
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
hier_synthesis -liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib -rtl ../keptsub/kept.f -top ks_top -out hs_keptsub -jobs 2 -flatten_below 5 -netlist keptsub.vg.gz --read
report_design
exit

# nangate_methods: hier_synthesis plain
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
hier_synthesis -liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib -rtl ../methods/m.f -top m -out hs_m0 -jobs 1 -netlist m0.vg.gz --read
exit

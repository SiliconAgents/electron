# nangate_methods: hier_synthesis with -synth_methods pmux,fa
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
hier_synthesis -liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib -rtl ../methods/m.f -top m -out hs_m1 -jobs 1 -synth_methods pmux,fa -netlist m1.vg.gz --read
exit

# nangate_clockgate: hier_synthesis with -clockgate -- one clock gate for the
# 16 enabled flops, none for the 2 below the minimum
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
hier_synthesis -liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib -rtl ../clockgate/cg.f -top cg -out hs_cg -jobs 1 -clockgate CLKGATETST_X1:E:CK:GCK:SE -clockgate_min 4 -netlist cg.vg.gz --read
report_design
exit

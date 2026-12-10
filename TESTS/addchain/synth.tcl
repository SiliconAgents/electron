# nangate_addchain: hier_synthesis on addchain.sv -- the popcount loop must be
# merged into one adder tree, the 3-operand sum must not
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
hier_synthesis -liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib -rtl ../addchain/addchain.f -top addchain -out hs_addchain -jobs 1 -netlist addchain.vg
exit

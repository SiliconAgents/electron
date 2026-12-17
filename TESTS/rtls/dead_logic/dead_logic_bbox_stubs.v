// yosys's view of the black box with no definition in dead_logic_bbox.v,
// to check the netlist remove_dead_logic -hier writes
(* blackbox *)
module bb_m #(parameter W = 1) (input clk, input [W-1:0] d, output q);
endmodule

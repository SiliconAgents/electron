// yosys's view of the two black boxes, to check electron's netlists parse
(* blackbox *)
module bb_w #(parameter W = 1, parameter MODE = 0) (input clk, input [W-1:0] d, output [W-1:0] q);
endmodule
(* blackbox *)
module bb_c (input [3:0] i, output o);
endmodule

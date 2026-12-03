// nangate_methods: one module with a variable index (64 entries of 8 bits,
// selected by a 6-bit index, registered) and eight full adders written as
// gates (sum = a^b^c, carry = majority).  Synthesised plain and with
// -synth_methods pmux,fa; module_equiv proves the two the same logic.
module m (input clk, input [63:0][7:0] d, input [5:0] i,
          input [7:0] a, input [7:0] b, input [7:0] c,
          output reg [7:0] y, output [7:0] s, output [7:0] co);
  always @(posedge clk) y <= d[i];
  assign s  = a ^ b ^ c;
  assign co = (a & b) | (b & c) | (a & c);
endmodule

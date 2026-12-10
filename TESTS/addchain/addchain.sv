// nangate_addchain: a popcount written as a loop is unrolled into a chain of
// 15 adders, each fed by the last; hier_synthesis must build it as a tree.
// The 3-operand sum beside it is a short chain and must be left alone.
module addchain #(parameter W = 16) (
  input  [W-1:0] a, b,
  input  [7:0]   x, y, z,
  output reg [$clog2(W+1)-1:0] n,
  output [9:0]   s3
);
  wire [W-1:0] d = a ^ b;
  integer i;
  always @(*) begin
    n = 0;
    for (i = 0; i < W; i = i + 1) n = n + d[i];
  end
  assign s3 = x + y + z;
endmodule

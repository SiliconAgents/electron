// Black boxes in a gate netlist, as synthesis writes them: instantiated,
// never defined, no library cell.  Two are parameterised (one with an
// escaped name) and one is fed through a concatenation.  The 4 XORs and
// 4 INVs drive nothing but black-box pins: if a box loses its pins, the dead
// sweep removes them.  TESTS/Makefile nangate_blackbox says what is checked.
module bb_top (clk, a, b, y, z);
  input clk;
  input [3:0] a;
  input [3:0] b;
  output [3:0] y;
  output z;
  wire [3:0] d0;
  wire [3:0] q0;
  wire [3:0] d1;
  XOR2_X1 x0 (.A(a[0]), .B(b[0]), .Z(d0[0]));
  XOR2_X1 x1 (.A(a[1]), .B(b[1]), .Z(d0[1]));
  XOR2_X1 x2 (.A(a[2]), .B(b[2]), .Z(d0[2]));
  XOR2_X1 x3 (.A(a[3]), .B(b[3]), .Z(d0[3]));
  bb_w #(
    .W(32'd4),
    .MODE(32'd1)
  ) u0 (
    .clk(clk),
    .d(d0),
    .q(q0)
  );
  INV_X1 i0 (.A(q0[0]), .ZN(d1[0]));
  INV_X1 i1 (.A(q0[1]), .ZN(d1[1]));
  INV_X1 i2 (.A(q0[2]), .ZN(d1[2]));
  INV_X1 i3 (.A(q0[3]), .ZN(d1[3]));
  bb_w #(.W(32'd4), .MODE(32'd2)) \g[1].u1  (.clk(clk), .d(d1), .q(y));
  bb_c u2 (.i({ b[3:2], d0[1:0] }), .o(z));
endmodule

// remove_dead_logic -hier with black boxes in a submodule instantiated twice.
// bb_e is a black box DEFINED as an empty shell (ports, nothing inside), the
// way a kept memory stand-in comes out of synthesis; bb_m is one with no
// definition at all.  The four ANDs e0-e3 drive nothing but bb_e's input bus,
// and e3 is held at 0 by a constant input; the XORs drive nothing but bb_m's.
// All of them stay.  INV dd drives nothing and is the one cell that goes, in
// both instances.  TESTS/Makefile nangate_bbox_hier says what is checked.
module bb_e (clk, d, q);
  input clk;
  input [3:0] d;
  output q;
endmodule
module bbh_sub (clk, a, b, y, z);
  input clk;
  input [3:0] a;
  input [3:0] b;
  output y, z;
  wire [3:0] d0;
  wire [3:0] d1;
  wire q, qe, nc;
  XOR2_X1 x0 (.A(a[0]), .B(b[0]), .Z(d0[0]));
  XOR2_X1 x1 (.A(a[1]), .B(b[1]), .Z(d0[1]));
  XOR2_X1 x2 (.A(a[2]), .B(b[2]), .Z(d0[2]));
  XOR2_X1 x3 (.A(a[3]), .B(b[3]), .Z(d0[3]));
  bb_m #(.W(32'd4)) u_m (.clk(clk), .d(d0), .q(q));
  INV_X1 i0 (.A(q), .ZN(y));
  AND2_X1 e0 (.A1(a[0]), .A2(b[1]), .ZN(d1[0]));
  AND2_X1 e1 (.A1(a[1]), .A2(b[2]), .ZN(d1[1]));
  AND2_X1 e2 (.A1(a[2]), .A2(b[3]), .ZN(d1[2]));
  AND2_X1 e3 (.A1(1'b0), .A2(b[0]), .ZN(d1[3]));
  bb_e u_e (.clk(clk), .d(d1), .q(qe));
  INV_X1 i1 (.A(qe), .ZN(z));
  INV_X1 dd (.A(a[0]), .ZN(nc));
endmodule
module bbh_top (clk, a, b, y1, y2, z1, z2);
  input clk;
  input [3:0] a;
  input [3:0] b;
  output y1, y2, z1, z2;
  bbh_sub s1 (.clk(clk), .a(a), .b(b), .y(y1), .z(z1));
  bbh_sub s2 (.clk(clk), .a(b), .b(a), .y(y2), .z(z2));
endmodule

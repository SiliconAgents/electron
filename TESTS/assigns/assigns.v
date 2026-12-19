// nangate_merge_assigns: one of each kind of assign.  See TESTS/Makefile.
//   mchild (used twice)  w2 = w1          internal alias       -> merged, w1 survives
//                        o = w3           alias onto a port    -> merged, o survives
//                        p = a            feedthrough          -> kept
//                        q[0], q[1] = w4  one net, two ports   -> kept
//   asg_top              bb[0] = t1       a bus bit; bb goes whole into u3 -> merged, t1
//                        \e.x = w5        escaped alias        -> merged, w5 survives
//                        z = n9           alias onto a port    -> merged, z survives
module mchild ( a, b, o, p, q );
  input a, b;
  output o, p;
  output [1:0] q;
  wire w1, w2, w3, w4;
  NAND2_X1 g1 ( .A1(a), .A2(b), .ZN(w1) );
  assign w2 = w1;
  INV_X1   g2 ( .A(w2), .ZN(w3) );
  assign o = w3;
  assign p = a;
  NOR2_X1  g3 ( .A1(a), .A2(w2), .ZN(w4) );
  assign q[0] = w4;
  assign q[1] = w4;
endmodule
module mleaf2 ( d, y );
  input [1:0] d;
  output y;
  AND2_X1 g ( .A1(d[0]), .A2(d[1]), .ZN(y) );
endmodule
module asg_top ( clk, a, b, c, z, p0, p1, q0, q1, y );
  input clk, a, b, c;
  output z, p0, p1, y;
  output [1:0] q0, q1;
  wire o0, o1, t1, w5, n9;
  wire [1:0] bb;
  wire \e.x ;
  mchild u0 ( .a(a), .b(b), .o(o0), .p(p0), .q(q0) );
  mchild u1 ( .a(o0), .b(c), .o(o1), .p(p1), .q(q1) );
  XOR2_X1 x1 ( .A(o0), .B(o1), .Z(t1) );
  assign bb[0] = t1;
  OR2_X1  x2 ( .A1(o1), .A2(c), .ZN(bb[1]) );
  mleaf2  u3 ( .d(bb), .y(w5) );
  assign \e.x = w5;
  DFF_X1  r1 ( .D(\e.x ), .CK(clk), .Q(n9), .QN() );
  assign z = n9;
  BUF_X1  b1 ( .A(\e.x ), .Z(y) );
endmodule

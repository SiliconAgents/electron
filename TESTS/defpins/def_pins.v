// nangate_def_pins: cells with two or three pins on one net.  See TESTS/Makefile.
module def_pins ( clk, a, b, c, o, q );
  input clk, a, b, c;
  output o, q;
  wire n1, n2, n3, n4, n5;
  AND2_X1  g1 ( .A1(a), .A2(a), .ZN(n1) );
  NAND3_X1 g2 ( .A1(n1), .A2(n1), .A3(n1), .ZN(n2) );
  NOR2_X1  g3 ( .A1(n2), .A2(b), .ZN(n3) );
  XOR2_X1  g4 ( .A(n3), .B(n3), .Z(n4) );
  AOI21_X1 g5 ( .A(n4), .B1(c), .B2(c), .ZN(n5) );
  DFF_X1   r1 ( .D(n5), .CK(clk), .Q(q), .QN() );
  INV_X1   g6 ( .A(q), .ZN(o) );
endmodule

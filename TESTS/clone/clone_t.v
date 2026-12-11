// nangate_clone: registers to clone and registers apply_eco must refuse to.
//   r0       a flop on a gated clock, Q to 8 inverters, QN to an output
//   r1       a flop with a reset, Q to 6 NANDs
//   l0       a latch                      -- refused
//   cg0      the clock gate               -- refused
//   d0nt_r2  a don't-touch flop           -- refused (the default d0nt_ pattern)
//   g0       an AND gate                  -- refused, not sequential
module clone_t (clk, rst_n, en, d0, d1, d2, d3, a, o, p, lo, o_dt, o_qn, ao);
  input clk, rst_n, en, d0, d1, d2, d3;
  input [5:0] a;
  output [7:0] o;
  output [5:0] p;
  output lo, o_dt, o_qn, ao;
  wire gclk, q0, qn0, q1, lq, q2;
  CLKGATE_X1 cg0 ( .CK(clk), .E(en), .GCK(gclk) );
  DFF_X1 r0 ( .D(d0), .CK(gclk), .Q(q0), .QN(qn0) );
  DFFR_X1 r1 ( .D(d1), .RN(rst_n), .CK(clk), .Q(q1) );
  DLH_X1 l0 ( .D(d2), .G(en), .Q(lq) );
  DFF_X1 d0nt_r2 ( .D(d3), .CK(clk), .Q(q2) );
  AND2_X1 g0 ( .A1(d0), .A2(d1), .ZN(ao) );
  INV_X1 i0 ( .A(q0), .ZN(o[0]) );
  INV_X1 i1 ( .A(q0), .ZN(o[1]) );
  INV_X1 i2 ( .A(q0), .ZN(o[2]) );
  INV_X1 i3 ( .A(q0), .ZN(o[3]) );
  INV_X1 i4 ( .A(q0), .ZN(o[4]) );
  INV_X1 i5 ( .A(q0), .ZN(o[5]) );
  INV_X1 i6 ( .A(q0), .ZN(o[6]) );
  INV_X1 i7 ( .A(q0), .ZN(o[7]) );
  NAND2_X1 n0 ( .A1(q1), .A2(a[0]), .ZN(p[0]) );
  NAND2_X1 n1 ( .A1(q1), .A2(a[1]), .ZN(p[1]) );
  NAND2_X1 n2 ( .A1(q1), .A2(a[2]), .ZN(p[2]) );
  NAND2_X1 n3 ( .A1(q1), .A2(a[3]), .ZN(p[3]) );
  NAND2_X1 n4 ( .A1(q1), .A2(a[4]), .ZN(p[4]) );
  NAND2_X1 n5 ( .A1(q1), .A2(a[5]), .ZN(p[5]) );
  BUF_X1 b0 ( .A(lq), .Z(lo) );
  BUF_X1 b1 ( .A(q2), .Z(o_dt) );
  BUF_X1 b2 ( .A(qn0), .Z(o_qn) );
endmodule

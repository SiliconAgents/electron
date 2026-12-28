// nangate_def_names: escaped instance and net names inside a hierarchical path.
// Two generate-style child instances \g_x[0].u and \g_x[1].u, each with an
// escaped net of its own; the top has an escaped net between them.  See TESTS/Makefile.
module lane ( a, b, c, o );
  input [3:0] a, b;
  input c;
  output [3:0] o;
  wire [4:0] \k.cy ;
  wire [3:0] p, g, s;
  BUF_X1 b0 ( .A(c), .Z(\k.cy [0]) );
  XOR2_X1 x0 ( .A(a[0]), .B(b[0]), .Z(p[0]) );
  AND2_X1 n0 ( .A1(a[0]), .A2(b[0]), .ZN(g[0]) );
  XOR2_X1 s0 ( .A(p[0]), .B(\k.cy [0]), .Z(s[0]) );
  AOI21_X1 c0 ( .A(g[0]), .B1(p[0]), .B2(\k.cy [0]), .ZN(\k.cy [1]) );
  INV_X1 o0 ( .A(s[0]), .ZN(o[0]) );
  XOR2_X1 x1 ( .A(a[1]), .B(b[1]), .Z(p[1]) );
  AND2_X1 n1 ( .A1(a[1]), .A2(b[1]), .ZN(g[1]) );
  XOR2_X1 s1 ( .A(p[1]), .B(\k.cy [1]), .Z(s[1]) );
  AOI21_X1 c1 ( .A(g[1]), .B1(p[1]), .B2(\k.cy [1]), .ZN(\k.cy [2]) );
  INV_X1 o1 ( .A(s[1]), .ZN(o[1]) );
  XOR2_X1 x2 ( .A(a[2]), .B(b[2]), .Z(p[2]) );
  AND2_X1 n2 ( .A1(a[2]), .A2(b[2]), .ZN(g[2]) );
  XOR2_X1 s2 ( .A(p[2]), .B(\k.cy [2]), .Z(s[2]) );
  AOI21_X1 c2 ( .A(g[2]), .B1(p[2]), .B2(\k.cy [2]), .ZN(\k.cy [3]) );
  INV_X1 o2 ( .A(s[2]), .ZN(o[2]) );
  XOR2_X1 x3 ( .A(a[3]), .B(b[3]), .Z(p[3]) );
  AND2_X1 n3 ( .A1(a[3]), .A2(b[3]), .ZN(g[3]) );
  XOR2_X1 s3 ( .A(p[3]), .B(\k.cy [3]), .Z(s[3]) );
  AOI21_X1 c3 ( .A(g[3]), .B1(p[3]), .B2(\k.cy [3]), .ZN(\k.cy [4]) );
  INV_X1 o3 ( .A(s[3]), .ZN(o[3]) );
endmodule
module def_top ( a, b, c, o );
  input [3:0] a, b;
  input c;
  output [3:0] o;
  wire [3:0] \m.r ;
  lane \g_x[0].u ( .a(a), .b(b), .c(c), .o(\m.r ) );
  lane \g_x[1].u ( .a(\m.r ), .b(a), .c(c), .o(o) );
endmodule

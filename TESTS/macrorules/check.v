// nangate_macro_rules: hand-placed macros (check.def) and a few cells
module mrcheck (a, z);
  input a;
  output z;
  wire n0;
  wire n1;
  XRAMA a1 (.A(a), .B(n0));
  XRAMA a2 (.A(a), .B(n0));
  XRAMA a4 (.A(a), .B(n0));
  XRAMA a3 (.A(a), .B(n0));
  XRAMA a5 (.A(a), .B(n0));
  XRAMA a6 (.A(a), .B(n0));
  XRAMB b1 (.A(a), .B(n0));
  XRAMB b2 (.A(a), .B(n0));
  XRAMC c1 (.A(a), .B(n0));
  XRAMC c2 (.A(a), .B(n0));
  HBLK h1 (.A(a), .B(n0));
  HBLK h2 (.A(a), .B(n0));
  XRAMA a7 (.A(a), .B(n0));
  XRAMA a8 (.A(a), .B(n0));
  HBLK h3 (.A(a), .B(n0));
  XRAMA a9 (.A(a), .B(n0));
  XRAMA a10 (.A(a), .B(n0));
  INV_X1 u0 (.A(a), .ZN(n0));
  INV_X1 u1 (.A(n0), .ZN(n1));
  INV_X1 u2 (.A(n1), .ZN(z));
endmodule

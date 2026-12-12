// A 1-bit net driven by a black box (instantiated, never defined, no library
// cell) and read by a defined child through 1-bit ports.  The instance before
// it connects a 100-bit port.  TESTS/Makefile nangate_bbwidth says what is
// checked.
module bw_rx (wide, a0, a1, a2, y);
  input [99:0] wide;
  input a0;
  input a1;
  input a2;
  output y;
  wire n0;
  AND2_X1 g0 (.A1(a0), .A2(a1), .ZN(n0));
  AND3_X1 g1 (.A1(n0), .A2(a2), .A3(wide[0]), .ZN(y));
endmodule

module bw_top (w, z);
  input [99:0] w;
  output z;
  wire rdy;
  bw_rx u_rx (.a0(rdy), .a1(rdy), .a2(rdy), .y(z), .wide(w));
  bw_box u_box (.valid(rdy));
endmodule

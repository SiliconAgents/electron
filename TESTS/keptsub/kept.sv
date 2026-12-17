// A stand-in kept with keep_hierarchy, below -flatten_below, used under two
// parents that are boundaries.  Each parent absorbs it and flatten leaves it a
// module of its own, so each parent's netlist holds two modules -- the
// stand-in and the parent -- and the two netlists both define the stand-in.
// TESTS/Makefile nangate_keptsub says what is checked.
(* keep_hierarchy *)
module ks_a_stub (input logic clk, input logic [3:0] a, output logic [3:0] q);
  always_ff @(posedge clk) q <= a ^ {a[2:0], a[3]};
endmodule

module ks_mid1 (input logic clk, input logic [15:0] x, input logic [15:0] y,
                output logic [15:0] s, output logic [3:0] k);
  logic [15:0] r;
  always_ff @(posedge clk) r <= x + y;
  assign s = r ^ (x & y);
  ks_a_stub u_k (.clk(clk), .a(x[3:0]), .q(k));
endmodule

module ks_mid2 (input logic clk, input logic [15:0] p, input logic [15:0] m,
                output logic [15:0] d, output logic [3:0] j);
  logic [15:0] r;
  always_ff @(posedge clk) r <= p - m;
  assign d = r | (p ^ m);
  ks_a_stub u_k (.clk(clk), .a(m[7:4]), .q(j));
endmodule

module ks_top (input logic clk, input logic [15:0] a, input logic [15:0] b,
               output logic [15:0] o1, output logic [15:0] o2, output logic [3:0] k1,
               output logic [3:0] k2);
  ks_mid1 u_m1 (.clk(clk), .x(a), .y(b), .s(o1), .k(k1));
  ks_mid2 u_m2 (.clk(clk), .p(b), .m(a), .d(o2), .j(k2));
endmodule

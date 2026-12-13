// nangate_elabtask: elaboration-time $info and $warning at module item level,
// in a generate-if and nested two deep, and in the top module outside any
// generate.  None of them builds anything: the netlist must be the one
// notask.sv (these lines blanked by the Makefile) gives, and each message
// must be in the elaboration log.  The $fatal in g_never is in a branch that
// is not taken, so it is never elaborated.
module elab_leaf #(parameter W = 4, parameter INV = 1) (
  input  [W-1:0] a, b,
  output [W-1:0] y
);
  if (INV) begin : g_inv
    $info("elab_leaf: W=%0d, inverting", W);
    if (W == 4) begin : g_four
      $warning("elab_leaf: nested warning, W=%0d", W);
    end
    assign y = ~(a ^ b);
  end else begin : g_plain
    $info("elab_leaf: W=%0d, plain", W);
    assign y = a & b;
  end
  if (W > 64) begin : g_never
    $fatal(1, "elab_leaf: W=%0d is too wide", W);
  end
endmodule

module elabtask (
  input  [3:0] a, b,
  input  [5:0] c, d,
  output [3:0] y,
  output [5:0] z
);
  $info("elabtask: top-level info");
  elab_leaf #(.W(4), .INV(1)) u_inv   (.a(a), .b(b), .y(y));
  elab_leaf #(.W(6), .INV(0)) u_plain (.a(c), .b(d), .y(z));
endmodule

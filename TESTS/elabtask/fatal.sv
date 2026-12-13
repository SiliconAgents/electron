// nangate_elabtask, the failing half: a $fatal in a generate branch that IS
// taken, nested two deep.  Elaboration must fail and no netlist be written.
module elab_leaf #(parameter W = 4) (input [W-1:0] a, output [W-1:0] y);
  if (W > 2) begin : g_wide
    if (W == 4) begin : g_four
      $fatal(1, "elab_leaf: W=%0d is refused", W);
    end
  end
  assign y = ~a;
endmodule

module elabfatal (input [3:0] a, output [3:0] y);
  elab_leaf #(.W(4)) u_leaf (.a(a), .y(y));
endmodule

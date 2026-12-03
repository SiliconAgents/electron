// nangate_clockgate: a 16-bit register with a write enable, a 2-bit one with
// another, and a free-running 4-bit counter.  With -clockgate ... -clockgate_min 4
// the 16 bits share one clock gate and lose their hold muxes; the 2 bits are
// below the minimum and keep theirs; the counter has no enable and no gate.
// A 4-bit latch written `if (g) l <= dl` takes dl straight: no AND of g and
// dl ahead of each latch (the x yosys gives a latch's data while it holds is
// a don't-care, opt -mux_undef).
module cg (input clk, input we, input we2, input [15:0] d, input [1:0] d2,
           input g, input [3:0] dl,
           output reg [15:0] q, output reg [1:0] q2, output reg [3:0] cnt,
           output logic [3:0] l);
  always_latch begin
    if (g) l <= dl;
  end
  always @(posedge clk) begin
    if (we)  q  <= d;
    if (we2) q2 <= d2;
    cnt <= cnt + 4'd1;
  end
endmodule

// nangate_portline: ports and wires declared several to a line
module portline (a, b, z, t1, t2, bus);
  input a; input b; output z; inout t1, t2;
  output [3:0] bus; wire n1, n2; wire [1:0] w;
  INV_X1 u1 (.A(a), .ZN(n1));
  NAND2_X1 u2 (.A1(n1), .A2(b), .ZN(n2));
  INV_X1 u3 (.A(n2), .ZN(z));
  INV_X1 u4 (.A(n1), .ZN(bus[0]));
  INV_X1 u5 (.A(n2), .ZN(bus[1]));
  INV_X1 u6 (.A(a), .ZN(bus[2]));
  INV_X1 u7 (.A(b), .ZN(bus[3]));
  INV_X1 u8 (.A(a), .ZN(w[0]));
endmodule

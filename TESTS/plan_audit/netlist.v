module mb1 (a);
  input a;
  CELL_X1 x1 (.A(a));
endmodule
module mb2 (a);
  input a;
  CELL_X1 x2 (.A(a));
endmodule
module mb (a);
  input a;
  mb1 B1 (.a(a));
  mb2 B2 (.a(a));
  CELL_X1 o1 (.A(a));
  CELL_X1 o2 (.A(a));
  CELL_X1 o3 (.A(a));
endmodule
module ma (a);
  input a;
  CELL_X1 a1 (.A(a));
  CELL_X1 a2 (.A(a));
endmodule
module mc (a);
  input a;
  CELL_X1 c1 (.A(a));
endmodule
module md1 (a);
  input a;
  CELL_X1 d1 (.A(a));
  CELL_X1 d2 (.A(a));
endmodule
module md (a);
  input a;
  md1 D1 (.a(a));
endmodule
module me (a);
  input a;
  CELL_X1 e1 (.A(a));
endmodule
module top_m (a);
  input a;
  ma A (.a(a));
  mb B (.a(a));
  mc C (.a(a));
  md D (.a(a));
  me E (.a(a));
  CELL_X1 t1 (.A(a));
endmodule

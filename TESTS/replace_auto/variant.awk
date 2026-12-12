# nangate_replace_auto: the netlist after a resynthesis of one module, adder4.
#   mode=swap  one of its cells becomes another of the same pins and the same
#              count -- a NAND2 a NOR2 -- which a count of cells cannot see
#   mode=grow  six buffers added, ~20% more cell area: too much to trust the
#              old box, so the module above it is placed again too
/^module adder4\(/ { in4 = 1 }
in4 && mode == "swap" && /NAND2_X1 _23_ \(/ { sub(/NAND2_X1/, "NOR2_X1") }
in4 && mode == "grow" && /^endmodule/ {
  for ( i = 0 ; i < 6 ; i++ ) {
    printf("  wire xw%d;\n  BUF_X1 xb%d (\n    .A(a[%d]),\n    .Z(xw%d)\n  );\n", i, i, i % 4, i)
  }
}
/^endmodule/ { in4 = 0 }
{ print }

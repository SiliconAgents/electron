# held_macros/ramadd.awk: vedic_fixed.vg with its two TESTRAMs moved from the
# top into adder16, renamed ramadd (A3 is its one instance) -- a block holding
# logic and two hard macros, for nangate_held_macros.  Renamed, not copied: an
# adder16 nothing instantiates would be a second top.  -v shared=1: ram1 goes
# into vedic_8x8 instead (as ramv), a module with four instances.
/^  TESTRAM ram[01] / { next }
/^module adder16\(/ { sub(/adder16/, "ramadd"); in16 = 1 }
/^module vedic_8x8\(/ { in8 = 1 }
in16 && /^endmodule/ { print "  TESTRAM ram0 (.A(a[0]));"; if (!shared) print "  TESTRAM ram1 (.A(b[0]));"; in16 = 0 }
in8 && /^endmodule/ { if (shared) print "  TESTRAM ramv (.A(a[0]));"; in8 = 0 }
{ sub(/^  adder16 A3 \(/, "  ramadd A3 ("); print }

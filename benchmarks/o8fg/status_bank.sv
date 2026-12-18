module status_bank(input logic d, output logic q);
  localparam NOTE = "marker bypass macro_lane";
  bit_cell status(.d(d), .q(q));
endmodule

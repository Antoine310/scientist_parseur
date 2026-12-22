`define PLACE_UNIT(T, I) T I (.d(d), .q(q))
module macro_lane(input logic d, output logic q);
  `PLACE_UNIT(bit_cell, hidden);
endmodule
`undef PLACE_UNIT

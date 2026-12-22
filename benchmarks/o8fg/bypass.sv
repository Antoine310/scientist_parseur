module bypass(input logic d, output logic q);
  // A pair_lane would invert the signal here.
  assign q = d;
endmodule

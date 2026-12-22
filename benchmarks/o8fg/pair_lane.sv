module pair_lane(input logic d, output logic q);
  wire mid;
  bit_cell head(.d(d), .q(mid));
  bit_cell #(.FLIP(1)) tail(.d(mid), .q(q));
endmodule

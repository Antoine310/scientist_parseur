module bit_cell #(parameter bit FLIP = 0)(input logic d, output logic q);
  assign q = d ^ FLIP;
endmodule

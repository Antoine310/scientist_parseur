module concat_coordinates(input logic clk, input logic [5:0] data,
                          output logic [9:6] q, output logic [2:1] r);
  always_ff @(posedge clk) {q[7:6], r, q[9:8]} <= data;
endmodule

module omitted_selected_sum_pr150 (
  input logic [3:0][17:0] chars_i,
  input logic [1:0][33:0] shorts_i,
  input logic [31:0] c_i,
  output logic [31:0] char_o, refused_o,
  output logic [32:0] short_o
);
  assign char_o = $signed(chars_i[0]) + $signed(chars_i[1]) +
                  $signed(chars_i[2]) + $signed(chars_i[3]) + $signed(c_i);
  assign short_o = $signed(shorts_i[0][31:0]) + $signed(shorts_i[1][31:0]) + $signed(c_i);
  assign refused_o = ($signed(chars_i[0]) - $signed(chars_i[1])) + $signed(c_i);
endmodule

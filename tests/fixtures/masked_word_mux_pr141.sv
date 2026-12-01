module masked_word_mux_pr141 (
  input logic is_clpx_i, clpx_img_i,
  input logic [31:0] dot_short_op_b_ext, dot_op_c_i,
  output logic [31:0] accumulator
);
  assign accumulator = is_clpx_i ? (dot_short_op_b_ext & {32{~clpx_img_i}}) : $signed(dot_op_c_i);
endmodule

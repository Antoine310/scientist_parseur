module omitted_selected_shift_pr149 (
  input logic [32:0] data_i,
  input logic [1:0] shift_i,
  output logic [15:0] result_o, refused_o
);
  assign result_o = $signed(data_i[31:15]) >>> shift_i;
  assign refused_o = $signed({data_i[0], data_i[31:16]}) >>> shift_i;
endmodule

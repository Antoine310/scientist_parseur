module omitted_signed_concat_pr151 (
  input logic choose_i, carry_i, sign_enable_i, msb1_i, msb0_i,
  input logic [31:0] word_i, mac_i,
  input logic [4:0] amount_i,
  output logic [32:0] mux_o,
  output logic [33:0] shift_o, refused_o
);
  assign mux_o = choose_i ? $signed({carry_i, word_i}) : $signed(word_i);
  assign shift_o = $signed({sign_enable_i & msb1_i, sign_enable_i & msb0_i, mac_i[31:0]}) >>> amount_i;
  assign refused_o = $signed({sign_enable_i | msb1_i, sign_enable_i & msb0_i, mac_i[31:0]}) >>> amount_i;
endmodule

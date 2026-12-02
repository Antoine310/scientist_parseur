module omitted_selected_cast_pr148 (
  input logic [31:0] word_i,
  input logic [1:0][16:0] bank_i,
  input logic enable_i,
  output logic [31:0] unsigned_o, signed_o, refused_o
);
  always_comb begin
    unsigned_o = '0;
    if (enable_i) unsigned_o = $unsigned(word_i[4:0]);
  end
  assign signed_o = $signed(bank_i[1]);
  assign refused_o = $unsigned(word_i[4:0]) + 32'd1;
endmodule

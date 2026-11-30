module packed_read_mux_pr137 (
  input logic [31:0][31:0] mem, mem_fp,
  input logic [5:0] raddr_a_i, raddr_b_i, raddr_c_i,
  output logic [31:0] rdata_a_o, rdata_b_o, rdata_c_o
);
  assign rdata_a_o = raddr_a_i[5] ? mem_fp[raddr_a_i[4:0]] : mem[raddr_a_i[4:0]];
  assign rdata_b_o = raddr_b_i[5] ? mem_fp[raddr_b_i[4:0]] : mem[raddr_b_i[4:0]];
  assign rdata_c_o = raddr_c_i[5] ? mem_fp[raddr_c_i[4:0]] : mem[raddr_c_i[4:0]];
endmodule

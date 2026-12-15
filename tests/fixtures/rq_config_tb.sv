module rq_config_tb;
  rtlprep_cva6_compressed_decoder dut(.instr_i(32'b0), .instr_o(), .illegal_instr_o(),
    .is_macro_instr_o(), .is_compressed_o(), .is_zcmt_instr_o());
  localparam int N = $bits(config_pkg::cva6_cfg_t);
  logic [N-1:0] selected, applied;
  initial begin
    selected = dut.SelectedCfg;
    applied = dut.decoder_i.CVA6Cfg;
    for (int i = 0; i < N; i++)
      $display("BIT %0d %b %b", i, selected[i], applied[i]);
    $finish;
  end
endmodule

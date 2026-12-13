module rq_guard_tb;
  rtlprep_cva6_compressed_decoder dut(.instr_i(32'b0), .instr_o(), .illegal_instr_o(),
    .is_macro_instr_o(), .is_compressed_o(), .is_zcmt_instr_o());
  initial begin
    $display("CONFIG %b", {dut.decoder_i.CVA6Cfg.IS_XLEN64, dut.decoder_i.CVA6Cfg.FpPresent,
      dut.decoder_i.CVA6Cfg.RVB, dut.decoder_i.CVA6Cfg.RVZCB, dut.decoder_i.CVA6Cfg.RVZCMP,
      dut.decoder_i.CVA6Cfg.RVZCMT});
    $finish;
  end
endmodule

module apu_transfer_tb;
  logic clk_i, rst_ni, apu_gnt_i;
  logic [1:0] apu_lat_i;
  logic [5:0] apu_waddr_i;
  cv32e40p_apu_disp dut(
    .clk_i, .rst_ni, .enable_i(1'b1), .apu_lat_i, .apu_waddr_i,
    .is_decoding_i('0), .read_regs_i('0), .read_regs_valid_i('0),
    .write_regs_i('0), .write_regs_valid_i('0), .apu_gnt_i, .apu_rvalid_i('0)
  );
  initial begin
    clk_i = 0;
    rst_ni = 1;
    #1; rst_ni = 0; #1;
    for (int n=0; n<64; n++) begin
      for (int k=0; k<5; k++) begin
        clk_i = 0;
        rst_ni = 1;
        apu_gnt_i = k != 0;
        apu_lat_i = k < 2 ? n[1:0] : k == 2 ? 2'b00 : 2'b11;
        apu_waddr_i = k < 2 ? n[5:0] : ~n[5:0];
        #1;
        $write("APU %0d %0d %b %b %b %b %b %b ", n, k, apu_gnt_i, apu_lat_i, apu_waddr_i,
               dut.valid_req, dut.addr_inflight_dn, dut.addr_waiting_dn);
        if (k == 4) rst_ni = 0;
        else clk_i = 1;
        #1;
        $display("%b %b %b %b %b", clk_i, rst_ni, dut.addr_inflight, dut.addr_waiting, dut.apu_lat);
      end
    end
    $finish;
  end
endmodule

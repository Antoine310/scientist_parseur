    always @(negedge clk) begin
        if (reset_n && dut.rvfi_i.rvfi_valid)
            $display("RVFI %0d %0d %08h %08h %08h %0d %0d %0d %08h %08h %08h %08h %08h %08h",
                     cycle, dut.rvfi_i.rvfi_order, dut.rvfi_i.rvfi_pc_rdata, dut.rvfi_i.rvfi_insn,
                     dut.rvfi_i.rvfi_pc_wdata, dut.rvfi_i.rvfi_trap.trap, dut.rvfi_i.rvfi_stop_cycle,
                     dut.rvfi_i.rvfi_rd_addr[0], dut.rvfi_i.rvfi_rd_wdata[0], dut.rvfi_i.rvfi_mem_addr,
                     dut.rvfi_i.rvfi_mem_rmask, dut.rvfi_i.rvfi_mem_wmask, dut.rvfi_i.rvfi_mem_rdata,
                     dut.rvfi_i.rvfi_mem_wdata);
    end

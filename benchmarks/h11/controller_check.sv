// Local H11 checks only. The halt and the final two samples use forced boundaries.
module controller_check;
  localparam config_pkg::cva6_cfg_t Cfg =
      build_config_pkg::build_config(cva6_config_pkg::cva6_cfg);
  typedef struct packed {
    logic valid;
    logic [Cfg.VLEN-1:0] pc, target_address;
    logic is_mispredict, is_taken;
    ariane_pkg::cf_t cf_type;
  } resolve_t;
  resolve_t branch_info;
  logic clk, reset_n, sfence, csr, ret;
  logic halt, tlb, flush_ex, redirect, flush_dc;
  controller #(.CVA6Cfg(Cfg), .bp_resolve_t(resolve_t)) dut (
    .clk_i(clk), .rst_ni(reset_n), .v_i(1'b0), .flush_dcache_ack_i(1'b0),
    .halt_csr_i(1'b0), .halt_acc_i(1'b0), .eret_i(ret), .ex_valid_i(1'b0),
    .set_debug_pc_i(1'b0), .resolved_branch_i(branch_info), .flush_csr_i(csr),
    .fence_i_i(1'b0), .fence_i(1'b0), .sfence_vma_i(sfence),
    .hfence_vvma_i(1'b0), .hfence_gvma_i(1'b0), .flush_commit_i(1'b0),
    .flush_acc_i(1'b0), .halt_o(halt), .flush_tlb_o(tlb),
    .flush_ex_o(flush_ex), .set_pc_commit_o(redirect), .flush_dcache_o(flush_dc)
  );
  initial begin
    clk = 0; reset_n = 0; sfence = 0; csr = 0; ret = 0; branch_info = '0;
    #1; clk = 1; #1; clk = 0; reset_n = 1;
    force dut.fence_active_q = 1'b1;
    #1; if (halt !== 0 || dut.fence_active_q !== 1) $fatal(1, "halt");
    release dut.fence_active_q;
    sfence = 1;
    #1; if (tlb !== 1) $fatal(1, "sfence");
    sfence = 0; branch_info.is_mispredict = 1;
    #1; if (flush_ex !== 0 || dut.flush_if_o !== 1) $fatal(1, "mispredict");
    branch_info = '0; csr = 1;
    #1; if (redirect !== 1) $fatal(1, "control");
    ret = 1;
    #1; if (redirect !== 0) $fatal(1, "priority");
    csr = 0; ret = 0;
    force dut.flush_dcache = 1'b1;
    #1; clk = 1; #1; if (flush_dc !== 1) $fatal(1, "sample one");
    clk = 0; force dut.flush_dcache = 1'b0;
    #1; clk = 1; #1; if (flush_dc !== 0) $fatal(1, "sample two");
    release dut.flush_dcache;
    $display("H11 controller checks passed");
    $finish;
  end
endmodule

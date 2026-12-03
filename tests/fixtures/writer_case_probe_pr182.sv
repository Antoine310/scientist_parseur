// Drive the selector in the pinned controller without changing its source.
// This observes the settled next-state signal with all external inputs zero.
module writer_case_probe_pr182;
  timeunit 1ns;
  timeprecision 1ps;
  logic [4:0] state;
  // Keep the five inputs distinct at elaboration. Verilator 5.040 can
  // otherwise merge the two-state zero literals into overlapping case labels.
  logic [4:0] decoded_controls;
  cv32e40p_controller #(.COREV_CLUSTER(0), .COREV_PULP(0), .FPU(0)) dut (
    .clk('0),
    .clk_ungated_i('0),
    .rst_n('0),
    .fetch_enable_i('0),
    .is_fetch_failed_i('0),
    .illegal_insn_i('0),
    .ecall_insn_i(decoded_controls[0]),
    .mret_insn_i('0),
    .uret_insn_i('0),
    .dret_insn_i('0),
    .mret_dec_i(decoded_controls[2]),
    .uret_dec_i(decoded_controls[3]),
    .dret_dec_i(decoded_controls[4]),
    .wfi_i('0),
    .ebrk_insn_i(decoded_controls[1]),
    .fencei_insn_i('0),
    .csr_status_i('0),
    .instr_valid_i('0),
    .pc_id_i('0),
    .hwlp_start_addr_i('0),
    .hwlp_end_addr_i('0),
    .hwlp_counter_i('0),
    .data_req_ex_i('0),
    .data_we_ex_i('0),
    .data_misaligned_i('0),
    .data_load_event_i('0),
    .data_err_i('0),
    .mult_multicycle_i('0),
    .apu_en_i('0),
    .apu_read_dep_i('0),
    .apu_read_dep_for_jalr_i('0),
    .apu_write_dep_i('0),
    .branch_taken_ex_i('0),
    .ctrl_transfer_insn_in_id_i('0),
    .ctrl_transfer_insn_in_dec_i('0),
    .irq_req_ctrl_i('0),
    .irq_sec_ctrl_i('0),
    .irq_id_ctrl_i('0),
    .irq_wu_ctrl_i('0),
    .current_priv_lvl_i('0),
    .debug_req_i('0),
    .debug_single_step_i('0),
    .debug_ebreakm_i('0),
    .debug_ebreaku_i('0),
    .trigger_match_i('0),
    .regfile_we_id_i('0),
    .regfile_alu_waddr_id_i('0),
    .regfile_we_ex_i('0),
    .regfile_waddr_ex_i('0),
    .regfile_we_wb_i('0),
    .regfile_alu_we_fw_i('0),
    .reg_d_ex_is_reg_a_i('0),
    .reg_d_ex_is_reg_b_i('0),
    .reg_d_ex_is_reg_c_i('0),
    .reg_d_wb_is_reg_a_i('0),
    .reg_d_wb_is_reg_b_i('0),
    .reg_d_wb_is_reg_c_i('0),
    .reg_d_alu_is_reg_a_i('0),
    .reg_d_alu_is_reg_b_i('0),
    .reg_d_alu_is_reg_c_i('0),
    .id_ready_i('0),
    .id_valid_i('0),
    .ex_valid_i('0),
    .wb_ready_i('0)
  );
  initial begin
    decoded_controls = '0;
    if ($value$plusargs("decoded_controls=%b", decoded_controls) && decoded_controls !== '0)
      $fatal(1, "This probe requires zero decoded controls");
    force dut.ctrl_fsm_cs = cv32e40p_pkg::ctrl_state_e'(state);
    for (int i = 0; i < 32; i++) begin
      state = 5'(i);
      #1ns;
      $display("RESULT %0d %0d %0d", i, dut.ctrl_fsm_cs, dut.ctrl_fsm_ns);
    end
    $finish;
  end
endmodule

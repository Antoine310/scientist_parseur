// Drive the selector in the pinned controller without changing its source.
// This observes the settled next-state signal with all external inputs zero.
module writer_case_probe_pr182 #(parameter int CLUSTER = 0, PULP = 0);
  timeunit 1ns;
  timeprecision 1ps;
  logic [4:0] state;
  logic probe_clk, probe_rst_n;
  // Keep the five inputs distinct at elaboration. Verilator 5.040 can
  // otherwise merge the two-state zero literals into overlapping case labels.
  logic [4:0] decoded_controls;
  logic illegal_input;
  logic irq_wakeup, branch_taken, fetch_failed, ex_valid;
  logic trigger, load_event, ebreak_mode, debug_entry;
  logic data_error_latched, illegal_latched;
  logic [7:2] flush_dispatch;
  logic fetch, debug_req, data_err, single_step, debug_mode, instr_valid, id_ready;
  cv32e40p_controller #(.COREV_CLUSTER(CLUSTER), .COREV_PULP(PULP), .FPU(0)) dut (
    .clk(probe_clk),
    .clk_ungated_i(probe_clk),
    .rst_n(probe_rst_n),
    .fetch_enable_i(fetch),
    .is_fetch_failed_i(fetch_failed),
    .illegal_insn_i(illegal_input),
    .ecall_insn_i(decoded_controls[0]),
    .mret_insn_i(flush_dispatch[2]),
    .uret_insn_i(flush_dispatch[3]),
    .dret_insn_i(flush_dispatch[4]),
    .mret_dec_i(decoded_controls[2]),
    .uret_dec_i(decoded_controls[3]),
    .dret_dec_i(decoded_controls[4]),
    .wfi_i(flush_dispatch[6]),
    .ebrk_insn_i(decoded_controls[1]),
    .fencei_insn_i(flush_dispatch[7]),
    .csr_status_i(flush_dispatch[5]),
    .instr_valid_i(instr_valid),
    .pc_id_i('0),
    .hwlp_start_addr_i('0),
    .hwlp_end_addr_i('0),
    .hwlp_counter_i('0),
    .data_req_ex_i('0),
    .data_we_ex_i('0),
    .data_misaligned_i('0),
    .data_load_event_i(load_event),
    .data_err_i(data_err),
    .mult_multicycle_i('0),
    .apu_en_i('0),
    .apu_read_dep_i('0),
    .apu_read_dep_for_jalr_i('0),
    .apu_write_dep_i('0),
    .branch_taken_ex_i(branch_taken),
    .ctrl_transfer_insn_in_id_i('0),
    .ctrl_transfer_insn_in_dec_i('0),
    .irq_req_ctrl_i('0),
    .irq_sec_ctrl_i('0),
    .irq_id_ctrl_i('0),
    .irq_wu_ctrl_i(irq_wakeup),
    .current_priv_lvl_i('0),
    .debug_req_i(debug_req),
    .debug_single_step_i(single_step),
    .debug_ebreakm_i('0),
    .debug_ebreaku_i('0),
    .trigger_match_i(trigger),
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
    .id_ready_i(id_ready),
    .id_valid_i('0),
    .ex_valid_i(ex_valid),
    .wb_ready_i('0)
  );
  task automatic nested_sample(input logic [4:0] selector,
                               input logic f, d, e, s, m);
    state = selector;
    fetch = f;
    debug_req = d;
    data_err = e;
    single_step = s;
    debug_mode = m;
    #1ns;
    $display("NESTED %0d %0d %0d %0d %0d %0d %0d",
             dut.ctrl_fsm_cs, dut.fetch_enable_i, dut.debug_req_pending,
             dut.data_err_i, dut.debug_single_step_i, dut.debug_mode_q, dut.ctrl_fsm_ns);
  endtask
  task automatic parameter_sample(input logic [4:0] selector);
    state = selector;
    #1ns;
    $display("PARAMETER %0d %0d %0d %0d", CLUSTER, PULP, dut.ctrl_fsm_cs, dut.ctrl_fsm_ns);
  endtask
  task automatic chain_sample(input logic [4:0] selector,
                              input logic w, d, b, e, f, x);
    state = selector;
    irq_wakeup = w;
    debug_req = d;
    branch_taken = b;
    data_err = e;
    fetch_failed = f;
    ex_valid = x;
    #1ns;
    $display("CHAIN %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",
             dut.ctrl_fsm_cs, dut.irq_wu_ctrl_i, dut.debug_req_i, dut.branch_taken_ex_i,
             dut.data_err_i, dut.is_fetch_failed_i, dut.ex_valid_i, dut.wake_from_sleep_o,
             dut.debug_req_pending, dut.data_err_ack_o, dut.csr_save_if_o, dut.ctrl_fsm_ns);
  endtask
  task automatic decode_sample(input logic fail, err, branch, valid, ready, step, request,
                               input logic [1:0] instruction);
    fetch_failed = fail;
    data_err = err;
    branch_taken = branch;
    instr_valid = valid;
    id_ready = ready;
    single_step = step;
    debug_req = request;
    decoded_controls[0] = instruction == 1;
    flush_dispatch[2] = instruction == 2;
    flush_dispatch[7] = instruction == 3;
    #1ns;
    $display("DECODE_GUARD %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",
             dut.is_fetch_failed_i, dut.data_err_i, dut.branch_taken_ex_i, dut.instr_valid_i,
             dut.id_ready_i, dut.debug_single_step_i, dut.debug_req_pending,
             dut.fencei_insn_i ? 3 : dut.mret_insn_i ? 2 : dut.ecall_insn_i ? 1 : 0,
             dut.ctrl_fsm_ns, dut.data_err_ack_o);
  endtask
  task automatic initial_decode_sample(input logic illegal, event_load, input logic [1:0] instruction,
                                       input logic mode, ready, step);
    illegal_input = illegal;
    load_event = event_load;
    decoded_controls[0] = instruction == 1;
    decoded_controls[1] = instruction == 2;
    flush_dispatch[5] = instruction == 3;
    debug_mode = mode;
    id_ready = ready;
    single_step = step;
    #1ns;
    $display("DECODE_INITIAL %0d %0d %0d %0d %0d %0d %0d %0d",
             dut.illegal_insn_i, dut.data_load_event_i,
             dut.csr_status_i ? 3 : dut.ebrk_insn_i ? 2 : dut.ecall_insn_i ? 1 : 0,
             dut.debug_mode_q, dut.id_ready_i, dut.debug_single_step_i, dut.ctrl_fsm_ns, dut.illegal_insn_n);
  endtask
  task automatic state_edge_sample;
    logic [4:0] old_q, sampled_d;
    #1ns;
    old_q = dut.ctrl_fsm_cs;
    sampled_d = dut.ctrl_fsm_ns;
    probe_clk = 1;
    #1ns;
    $display("FSM_EDGE %0d %0d %0d %0d", probe_rst_n, old_q, sampled_d, dut.ctrl_fsm_cs);
    probe_clk = 0;
    #1ns;
  endtask
  task automatic state_hold_sample(input logic reset_level);
    logic [4:0] old_q;
    old_q = dut.ctrl_fsm_cs;
    probe_rst_n = reset_level;
    #1ns;
    $display("FSM_HOLD %0d %0d %0d %0d", probe_rst_n, probe_clk, old_q, dut.ctrl_fsm_cs);
  endtask
  function automatic logic [25:0] writer_readings();
    return {
      dut.branch_in_id, dut.branch_taken_ex_i, dut.csr_status_i, dut.data_err_i,
      dut.data_load_event_i, dut.debug_mode_q, dut.debug_req_pending, dut.debug_single_step_i,
      dut.dret_insn_i, dut.ebrk_force_debug_mode, dut.ebrk_insn_i, dut.ecall_insn_i,
      dut.fencei_insn_i, dut.hwlp_end0_eq_pc_plus4, dut.hwlp_end1_eq_pc_plus4, dut.id_ready_i,
      dut.illegal_insn_i, dut.instr_valid_i, dut.irq_req_ctrl_i, dut.is_fetch_failed_i,
      dut.is_hwlp_body, dut.jump_in_dec, dut.mret_insn_i, dut.trigger_match_i, dut.uret_insn_i, dut.wfi_active
    };
  endfunction
  task automatic equal_value_event(input int probe_id, phase, input logic next_clk, next_reset);
    logic old_clk, old_reset;
    logic [4:0] old_q, old_d;
    logic [25:0] controls;
    #1ns;
    old_clk = probe_clk;
    old_reset = probe_rst_n;
    old_q = dut.ctrl_fsm_cs;
    old_d = dut.ctrl_fsm_ns;
    controls = writer_readings();
    probe_clk = next_clk;
    probe_rst_n = next_reset;
    #1ns;
    $display("WRITER_EVENT %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %026b",
             probe_id, phase, old_clk, old_reset, old_q, old_d,
             probe_clk, probe_rst_n, dut.ctrl_fsm_cs, dut.ctrl_fsm_ns, controls);
  endtask
  task automatic writer_nba_sample(input int probe_id);
    logic [4:0] old_q, sampled_d;
    logic [25:0] controls;
    #1ns;
    old_q = dut.ctrl_fsm_cs;
    sampled_d = dut.ctrl_fsm_ns;
    controls = writer_readings();
    probe_clk = 1;
    #1ns;
    $display("WRITER_NBA %0d %0d %0d %0d %0d %026b",
             probe_id, probe_rst_n, old_q, sampled_d, dut.ctrl_fsm_cs, controls);
    probe_clk = 0;
  endtask
  task automatic flush_nba_sample(input int probe_id);
    logic [4:0] old_q, sampled_d;
    logic [7:0] labels;
    logic [5:0] controls;
    #1ns;
    old_q = dut.ctrl_fsm_cs;
    sampled_d = dut.ctrl_fsm_ns;
    labels = {dut.fencei_insn_i, dut.wfi_i, dut.csr_status_i, dut.dret_insn_i,
              dut.uret_insn_i, dut.mret_insn_i, dut.ecall_insn_i, dut.ebrk_insn_i};
    controls = {dut.debug_mode_q, dut.debug_single_step_i, dut.debug_req_pending,
                dut.illegal_insn_q, dut.is_fetch_failed_i, dut.data_err_q};
    probe_clk = 1;
    #1ns;
    $display("FLUSH_NBA %0d %0d %0d %0d %0d %0d %0d",
             probe_id, probe_rst_n, old_q, sampled_d, dut.ctrl_fsm_cs, labels, controls);
    probe_clk = 0;
  endtask
  initial begin
    decoded_controls = '0;
    if ($value$plusargs("decoded_controls=%b", decoded_controls) && decoded_controls !== '0)
      $fatal(1, "This probe requires zero decoded controls");
    probe_clk = 0;
    probe_rst_n = 0;
    if ($test$plusargs("fsm_clock_probe")) begin
      fetch = 0;
      illegal_input = 0;
      data_err = 0;
      single_step = 0;
      debug_req = 0;
      instr_valid = 0;
      id_ready = 0;
      irq_wakeup = 0;
      branch_taken = 0;
      fetch_failed = 0;
      ex_valid = 0;
      trigger = 0;
      load_event = 0;
      flush_dispatch = '0;
      state_edge_sample();
      state_hold_sample(1);
      fetch = 1;
      state_edge_sample();
      state_edge_sample();
      state_edge_sample();
      state_edge_sample();
      instr_valid = 1;
      id_ready = 1;
      single_step = 1;
      flush_dispatch[7] = 1;
      state_hold_sample(1);
      state_edge_sample();
      single_step = 0;
      instr_valid = 0;
      flush_dispatch[7] = 0;
      state_edge_sample();
      state_edge_sample();
      state_hold_sample(0);
      state_hold_sample(1);
      $finish;
    end
    if ($test$plusargs("writer_equal_cycle_probe")) begin
      illegal_input = 0;
      debug_req = 0;
      irq_wakeup = 0;
      branch_taken = 0;
      ex_valid = 0;
      trigger = 0;
      load_event = 0;
      data_err = 0;
      fetch_failed = 0;
      for (int probe_id = 0; probe_id < 4; probe_id++) begin
        probe_clk = 0;
        probe_rst_n = 0;
        fetch = 0;
        instr_valid = 0;
        id_ready = 0;
        single_step = 0;
        flush_dispatch = '0;
        decoded_controls = '0;
        state_edge_sample();
        probe_rst_n = 1;
        fetch = 1;
        state_edge_sample();
        state_edge_sample();
        state_edge_sample();
        instr_valid = 1;
        id_ready = 1;
        single_step = probe_id[0];
        decoded_controls[0] = probe_id < 2;
        flush_dispatch[7] = probe_id >= 2;
        equal_value_event(probe_id, 0, 1, 1);
        equal_value_event(probe_id, 1, 0, 1);
        equal_value_event(probe_id, 2, 0, 0);
        equal_value_event(probe_id, 3, 0, 1);
      end
      $finish;
    end
    if ($test$plusargs("writer_nba_probe")) begin
      illegal_input = 0;
      debug_req = 0;
      irq_wakeup = 0;
      branch_taken = 0;
      ex_valid = 0;
      trigger = 0;
      load_event = 0;
      decoded_controls = '0;
      for (int probe_id = 0; probe_id < 6; probe_id++) begin
        probe_rst_n = 0;
        fetch = 0;
        data_err = 0;
        fetch_failed = 0;
        single_step = 0;
        instr_valid = 0;
        id_ready = 0;
        flush_dispatch = '0;
        state_edge_sample();
        probe_rst_n = 1;
        fetch = 1;
        state_edge_sample();
        state_edge_sample();
        state_edge_sample();
        instr_valid = probe_id != 0 && probe_id != 5;
        id_ready = probe_id != 5;
        single_step = probe_id != 1 && probe_id != 4;
        flush_dispatch[7] = probe_id != 4;
        data_err = probe_id == 3;
        fetch_failed = probe_id == 3;
        decoded_controls[0] = probe_id == 4;
        writer_nba_sample(probe_id);
      end
      $finish;
    end
    if ($test$plusargs("flush_nba_probe")) begin
      irq_wakeup = 0;
      branch_taken = 0;
      trigger = 0;
      load_event = 0;
      for (int probe_id = 0; probe_id < 11; probe_id++) begin
        $display("FLUSH_NBA_BEGIN %0d", probe_id);
        probe_rst_n = 0;
        fetch = 0;
        debug_req = 0;
        illegal_input = 0;
        data_err = 0;
        fetch_failed = 0;
        ex_valid = 0;
        single_step = 0;
        instr_valid = 0;
        id_ready = 0;
        decoded_controls = '0;
        flush_dispatch = '0;
        state_edge_sample();
        probe_rst_n = 1;
        fetch = 1;
        state_edge_sample();
        state_edge_sample();
        state_edge_sample();
        instr_valid = 1;
        id_ready = 1;
        data_err = probe_id == 0;
        fetch_failed = probe_id == 1;
        illegal_input = probe_id == 2;
        single_step = probe_id inside {[2:4]};
        decoded_controls[1] = probe_id == 3;
        decoded_controls[0] = probe_id == 4;
        flush_dispatch[2] = probe_id == 5;
        flush_dispatch[3] = probe_id == 6;
        flush_dispatch[4] = probe_id == 7;
        flush_dispatch[6] = probe_id inside {[8:9]};
        flush_dispatch[7] = probe_id == 10;
        state_edge_sample();
        if (probe_id >= 2) begin
          ex_valid = 1;
          state_edge_sample();
        end
        data_err = 0;
        debug_req = probe_id == 8;
        flush_nba_sample(probe_id);
      end
      $finish;
    end
    force dut.ctrl_fsm_cs = cv32e40p_pkg::ctrl_state_e'(state);
    flush_dispatch = '0;
    illegal_input = 0;
    if ($test$plusargs("decode_initial_probe")) begin
      state = 5'd5;
      fetch = 0;
      data_err = 0;
      branch_taken = 0;
      fetch_failed = 0;
      instr_valid = 1;
      debug_req = 0;
      trigger = 0;
      irq_wakeup = 0;
      ex_valid = 0;
      force dut.debug_mode_q = debug_mode;
      initial_decode_sample(1,0,0,0,0,1);
      initial_decode_sample(1,0,1,0,1,0);
      initial_decode_sample(1,0,1,0,1,1);
      initial_decode_sample(0,0,2,0,1,0);
      initial_decode_sample(0,0,2,0,1,1);
      initial_decode_sample(0,0,2,1,1,1);
      initial_decode_sample(0,0,3,0,0,1);
      initial_decode_sample(0,0,3,0,1,0);
      initial_decode_sample(0,0,3,0,1,1);
      initial_decode_sample(0,1,0,0,0,1);
      initial_decode_sample(0,1,0,0,1,0);
      initial_decode_sample(0,1,0,0,1,1);
      $finish;
    end
    if ($test$plusargs("decode_guard_probe")) begin
      state = 5'd5;
      fetch = 0;
      trigger = 0;
      load_event = 0;
      irq_wakeup = 0;
      ex_valid = 0;
      debug_mode = 0;
      force dut.debug_mode_q = debug_mode;
      decode_sample(0,0,0,1,1,0,0,1);
      decode_sample(0,0,0,1,1,1,0,1);
      decode_sample(0,0,0,1,1,0,0,2);
      decode_sample(0,0,0,1,1,1,0,2);
      decode_sample(0,0,0,1,1,0,0,3);
      decode_sample(0,0,0,1,1,1,0,3);
      decode_sample(0,0,0,1,0,1,0,3);
      decode_sample(0,0,0,1,1,1,1,3);
      decode_sample(1,0,0,1,1,1,0,3);
      decode_sample(1,1,0,1,1,1,0,3);
      decode_sample(1,1,1,1,1,1,0,3);
      decode_sample(0,0,0,0,1,1,0,3);
      $finish;
    end
    if ($test$plusargs("flush_wb_probe")) begin
      state = 5'd9;
      fetch = 0;
      data_err = 0;
      trigger = 0;
      load_event = 0;
      instr_valid = 0;
      id_ready = 0;
      irq_wakeup = 0;
      branch_taken = 0;
      ex_valid = 0;
      force dut.debug_mode_q = debug_mode;
      force dut.data_err_q = data_error_latched;
      force dut.illegal_insn_q = illegal_latched;
      for (int label_index = 0; label_index < 9; label_index++) begin
        logic [7:0] pattern;
        pattern = label_index == 0 ? 8'b0 : 8'(1 << (label_index - 1));
        decoded_controls[1] = pattern[0];
        decoded_controls[0] = pattern[1];
        flush_dispatch = pattern[7:2];
        for (int i = 0; i < 64; i++) begin
          data_error_latched = i[0];
          fetch_failed = i[1];
          illegal_latched = i[2];
          debug_req = i[3];
          single_step = i[4];
          debug_mode = i[5];
          #1ns;
          $display("FLUSH_WB %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",
                   {dut.fencei_insn_i, dut.wfi_i, dut.csr_status_i, dut.dret_insn_i,
                    dut.uret_insn_i, dut.mret_insn_i, dut.ecall_insn_i, dut.ebrk_insn_i},
                   i, dut.ctrl_fsm_cs, dut.data_err_q, dut.is_fetch_failed_i, dut.illegal_insn_q,
                   dut.debug_req_pending, dut.debug_single_step_i, dut.debug_mode_q, dut.ctrl_fsm_ns);
        end
      end
      $finish;
    end
    trigger = 0;
    load_event = 0;
    if ($test$plusargs("composed_if_probe")) begin
      state = 5'd13;
      fetch = 0;
      debug_req = 0;
      single_step = 0;
      instr_valid = 0;
      id_ready = 0;
      irq_wakeup = 0;
      branch_taken = 0;
      fetch_failed = 0;
      ex_valid = 0;
      force dut.debug_mode_q = debug_mode;
      force dut.ebrk_force_debug_mode = ebreak_mode;
      force dut.debug_req_entry_q = debug_entry;
      for (int i = 0; i < 128; i++) begin
        data_err = i[0];
        debug_mode = i[1];
        trigger = i[2];
        ebreak_mode = i[3];
        decoded_controls[1] = i[4];
        load_event = i[5];
        debug_entry = i[6];
        #1ns;
        $display("COMPOSED %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",
                 i, dut.ctrl_fsm_cs, dut.data_err_i, dut.debug_mode_q, dut.trigger_match_i,
                 dut.ebrk_force_debug_mode, dut.ebrk_insn_i, dut.data_load_event_i,
                 dut.debug_req_entry_q, dut.data_err_ack_o, dut.ctrl_fsm_ns);
      end
      $finish;
    end
    irq_wakeup = 0;
    branch_taken = 0;
    fetch_failed = 0;
    ex_valid = 0;
    if ($test$plusargs("if_chain_probe")) begin
      fetch = 0;
      single_step = 0;
      debug_mode = 0;
      instr_valid = 0;
      id_ready = 0;
      force dut.debug_mode_q = debug_mode;
      chain_sample(5'd2, 0, 0, 0, 0, 0, 0);
      chain_sample(5'd2, 1, 0, 0, 0, 0, 0);
      chain_sample(5'd2, 0, 1, 0, 0, 0, 0);
      chain_sample(5'd5, 0, 0, 0, 0, 0, 0);
      chain_sample(5'd5, 0, 0, 1, 1, 1, 0);
      chain_sample(5'd5, 0, 0, 0, 1, 1, 0);
      chain_sample(5'd5, 0, 0, 0, 0, 1, 0);
      chain_sample(5'd8, 0, 0, 0, 0, 0, 0);
      chain_sample(5'd8, 0, 0, 0, 1, 0, 1);
      chain_sample(5'd8, 0, 0, 0, 0, 0, 1);
      $finish;
    end
    instr_valid = 0;
    id_ready = 0;
    if ($test$plusargs("parameter_probe")) begin
      fetch = 0;
      debug_req = 1;
      data_err = 0;
      single_step = 0;
      debug_mode = 0;
      instr_valid = 1;
      id_ready = 1;
      force dut.debug_mode_q = debug_mode;
      parameter_sample(5'd15);
      // The clustered ELW observations use no debug request.
      debug_req = 0;
      parameter_sample(5'd6);
      parameter_sample(5'd7);
      $finish;
    end
    if ($test$plusargs("nested_if_probe")) begin
      force dut.debug_mode_q = debug_mode;
      nested_sample(5'd0,  0, 0, 0, 0, 0);
      nested_sample(5'd0,  1, 0, 0, 0, 0);
      nested_sample(5'd1,  0, 0, 0, 0, 0);
      nested_sample(5'd1,  0, 1, 0, 0, 0);
      nested_sample(5'd8,  0, 0, 0, 0, 0);
      nested_sample(5'd8,  0, 0, 1, 0, 0);
      nested_sample(5'd13, 0, 0, 0, 0, 0);
      nested_sample(5'd13, 0, 0, 1, 0, 0);
      nested_sample(5'd10, 0, 0, 0, 0, 0);
      nested_sample(5'd10, 0, 0, 0, 0, 1);
      nested_sample(5'd10, 0, 0, 0, 1, 0);
      nested_sample(5'd10, 0, 0, 0, 1, 1);
      $finish;
    end
    fetch = 0;
    debug_req = 0;
    data_err = 0;
    single_step = 0;
    debug_mode = 0;
    for (int i = 0; i < 32; i++) begin
      state = 5'(i);
      #1ns;
      $display("RESULT %0d %0d %0d", i, dut.ctrl_fsm_cs, dut.ctrl_fsm_ns);
    end
    $finish;
  end
endmodule

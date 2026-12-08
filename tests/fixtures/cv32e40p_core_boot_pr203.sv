module cv32e40p_core_boot_pr203;
    timeunit 1ns;
    timeprecision 1ps;
    localparam logic [31:0] BOOT = 32'h100;
    logic clk = 0, reset_n = 0, fetch = 0;
    logic stalled, use_data_memory, use_byte_lanes, trap_image, data_waited = 0, terminal_store = 0;
    logic [31:0] terminal_address;
    integer cycle = 0, finish_cycle = -1, irq_cycle = -1;
    int divider_response_delay = 0, load_response_delay = 1, response_at = -1;
    bit trace_divider_wb, trace_divider_regfile, trace_divider_operand, trace_load_waw;
    int split_store_delay = 0;
    int split_first_load_delay = 0, split_second_load_delay = 0;
    bit trace_memory_ex;
    string image;
    logic [31:0] rom [0:127];
    logic [31:0] ram [0:63];
    wire instr_req, data_req, data_we;
    wire [31:0] instr_addr, data_addr, write_data;
    wire [3:0] data_be;
    logic irq_test, irq_masked, wfi_test, id_events, minstret_test, division_test, irq_line = 0;
    wire irq_ack, core_sleep;
    wire [4:0] irq_id;
    logic instr_valid = 0, data_valid = 0;
    logic [31:0] instr_data, instr_pending_addr;
    logic [31:0] read_data, data_pending_addr;
    logic data_pending_write;
    wire instr_grant = fetch && (!stalled || cycle % 4 == 1);
    wire data_grant = response_at < 0 && (!stalled || data_waited);

    cv32e40p_core #(.COREV_PULP(0), .COREV_CLUSTER(0), .FPU(0), .FPU_ADDMUL_LAT(0),
                    .FPU_OTHERS_LAT(0), .ZFINX(0), .NUM_MHPMCOUNTERS(1)) dut (
        .clk_i(clk), .rst_ni(reset_n), .pulp_clock_en_i(1'b1), .scan_cg_en_i(1'b0),
        .boot_addr_i(BOOT), .mtvec_addr_i(32'h200), .dm_halt_addr_i(32'b0),
        .hart_id_i(32'b0), .dm_exception_addr_i(32'b0),
        .instr_req_o(instr_req), .instr_gnt_i(instr_grant), .instr_rvalid_i(instr_valid),
        .instr_addr_o(instr_addr), .instr_rdata_i(instr_data),
        .data_req_o(data_req), .data_gnt_i(data_grant), .data_rvalid_i(data_valid),
        .data_we_o(data_we), .data_be_o(data_be), .data_addr_o(data_addr),
        .data_wdata_o(write_data), .data_rdata_i(read_data),
        .apu_gnt_i(1'b0), .apu_rvalid_i(1'b0), .apu_result_i(32'b0), .apu_flags_i('0),
        .apu_busy_o(), .apu_req_o(), .apu_operands_o(), .apu_op_o(), .apu_flags_o(),
        .irq_i(irq_line ? 32'h800 : 32'b0), .irq_ack_o(irq_ack), .irq_id_o(irq_id), .debug_req_i(1'b0),
        .debug_havereset_o(), .debug_running_o(), .debug_halted_o(),
        .fetch_enable_i(fetch), .core_sleep_o(core_sleep)
    );

    always #5ns clk = !clk;

    always @(posedge clk) begin
        cycle <= cycle + 1;
        if (!reset_n) begin
            instr_valid <= 0;
            data_valid <= 0;
            data_waited <= 0;
            response_at <= -1;
        end else begin
            instr_valid <= instr_req && instr_grant;
            data_valid <= data_req && data_grant;
            if (response_at == cycle) begin
                data_valid <= 1;
                response_at <= -1;
            end
            data_waited <= data_req && !data_grant;
            if (irq_test || wfi_test) begin
                if (wfi_test) begin
                    $display("CPU_WFI_POWER %0d %0d %0d %0d %0d %0d %0d", cycle,
                             core_sleep, irq_line, dut.id_stage_i.int_controller_i.irq_q[11],
                             dut.id_stage_i.int_controller_i.irq_wu_ctrl_o,
                             dut.id_stage_i.irq_req_ctrl, irq_ack);
                    if (core_sleep && irq_cycle < 0)
                        irq_cycle <= cycle + 4;
                    if (irq_line && !irq_masked && cycle == irq_cycle + 5)
                        irq_line <= 0;
                end
                if (cycle == irq_cycle) begin
                    irq_line <= 1;
                    $display("CPU_IRQ_DRIVE %0d", cycle + 1);
                end
                if (irq_line || irq_ack)
                    $display("CPU_IRQ_SAMPLE %0d %0d %0d %0d %0d %0d", cycle, irq_line,
                             dut.id_stage_i.int_controller_i.irq_q[11], dut.id_stage_i.irq_req_ctrl,
                             irq_ack, irq_id);
                if (irq_ack)
                    irq_line <= 0;
                if (irq_masked && irq_cycle >= 0 && cycle == irq_cycle + 21) begin
                    $display("CPU_DONE %0d", cycle);
                    $finish;
                end
            end
            if (!fetch && (instr_req || data_req))
                $fatal(1, "Request before fetch is enabled");
            if (instr_valid)
                $display("CPU_IF_RESPONSE %0d %08h %08h", cycle, instr_pending_addr, instr_data);
            if (instr_req && !instr_grant)
                $display("CPU_IF_WAIT %0d %08h", cycle, instr_addr);
            if (instr_req && instr_grant) begin
                logic [6:0] index;
                if (instr_addr < BOOT || instr_addr >= BOOT + (trap_image ? 512 : 256) || instr_addr[1:0] != 0)
                    $fatal(1, "Instruction address out of fixture memory: %08h", instr_addr);
                index = 7'((instr_addr - BOOT) >> 2);
                instr_pending_addr <= instr_addr;
                instr_data <= rom[index];
                $display("CPU_IF_ACCEPT %0d %08h %08h", cycle, instr_addr, rom[index]);
            end
            if (data_req && !data_grant) begin
                if (data_we)
                    $display("CPU_DATA_WAIT %0d %08h %08h %h", cycle, data_addr, write_data, data_be);
                else
                    $display("CPU_LOAD_WAIT %0d %08h %h", cycle, data_addr, data_be);
            end
            if (data_req && data_grant) begin
                if (data_addr >= 256 || data_be == 0 || (!use_byte_lanes && (data_addr[1:0] != 0 || data_be != 4'hf)))
                    $fatal(1, "Unsupported data access in fixture memory");
                data_pending_addr <= data_addr;
                data_pending_write <= data_we;
                terminal_store <= data_we && (!use_data_memory || data_addr == terminal_address);
                if (data_we) begin
                    if (split_store_delay > 1 && dut.data_misaligned) begin
                        response_at <= cycle + split_store_delay - 1;
                        data_valid <= 0;
                    end else if (divider_response_delay > 1 && data_addr == 32'h40) begin
                        response_at <= cycle + divider_response_delay - 1;
                        data_valid <= 0;
                    end
                    if (irq_test && data_addr == 32'h4c)
                        irq_cycle <= cycle + 12;
                    for (int lane = 0; lane < 4; lane++)
                        if (data_be[lane])
                            ram[data_addr[7:2]][lane * 8 +: 8] <= write_data[lane * 8 +: 8];
                    $display("CPU_STORE %0d %08h %08h %h", cycle, data_addr, write_data, data_be);
                end else begin
                    int latency;
                    if (!use_data_memory)
                        $fatal(1, "Unexpected read in write-signature program");
                    latency = load_response_delay;
                    if (split_first_load_delay > 0 && dut.data_misaligned)
                        latency = split_first_load_delay;
                    if (split_second_load_delay > 0 && dut.data_misaligned_ex)
                        latency = split_second_load_delay;
                    if (latency > 1) begin
                        response_at <= cycle + latency - 1;
                        data_valid <= 0;
                    end
                    read_data <= ram[data_addr[7:2]];
                    $display("CPU_LOAD %0d %08h %08h %h", cycle, data_addr, ram[data_addr[7:2]], data_be);
                end
            end
            if (data_valid) begin
                $display("CPU_DATA_RESPONSE %0d", cycle);
                if (!data_pending_write)
                    $display("CPU_LOAD_RESPONSE %0d %08h %08h", cycle, data_pending_addr, read_data);
                if (terminal_store)
                    finish_cycle <= cycle + 12;
            end
            if (finish_cycle == cycle) begin
                $display("CPU_DONE %0d", cycle);
                $finish;
            end
        end
    end

    always @(posedge dut.clk) begin
        int edge_cycle;
        logic [31:0] low_before, high_before;
        if (reset_n && split_store_delay > 0) begin
            edge_cycle = cycle;
            low_before = ram[16];
            high_before = ram[17];
            #1ns;
            $display("CPU_MEM_VIS %0d %08h %08h %08h %08h", edge_cycle,
                     low_before, high_before, ram[16], ram[17]);
        end
    end

    always @(posedge dut.clk) begin
        if (reset_n && trace_memory_ex && (split_first_load_delay > 0 || split_second_load_delay > 0)) begin
            $display("CPU_MEM_DATA %0d %08h %08h %0d %0d %0d %0d %0d %08h", cycle,
                     dut.load_store_unit_i.rdata_q, dut.lsu_rdata, dut.load_store_unit_i.data_type_q,
                     dut.load_store_unit_i.rdata_offset_q, dut.load_store_unit_i.data_sign_ext_q,
                     dut.ex_stage_i.regfile_we_wb_o, dut.ex_stage_i.regfile_waddr_wb_o,
                     dut.ex_stage_i.regfile_wdata_wb_o);
        end
    end

    always @(posedge dut.clk) begin
        if (reset_n && trace_memory_ex) begin
            $display("CPU_MEM_EX %0d %08h %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %08h %h %08h %08h",
                     cycle, dut.pc_ex, dut.data_req_ex, dut.data_we_ex, dut.data_type_ex,
                     dut.data_misaligned, dut.data_misaligned_ex, dut.ex_valid, dut.ex_ready,
                     dut.load_store_unit_i.cnt_q, dut.load_store_unit_i.trans_valid,
                     dut.load_store_unit_i.trans_ready, {data_req, data_grant, data_valid},
                     data_addr, data_be, write_data, read_data);
        end
    end

    always @(posedge dut.clk) begin
        logic [31:0] old_x3, value_a, value_b;
        logic [5:0] addr_a, addr_b;
        logic write_a, write_b, valid_ex, ready_ex;
        int edge_cycle;
        if (reset_n && trace_divider_regfile) begin
            edge_cycle = cycle;
            if (dut.id_stage_i.id_valid_o && dut.id_stage_i.is_decoding_o)
                $display("CPU_DIV_ID %0d %08h %08h %0d", edge_cycle,
                         dut.id_stage_i.pc_id_i, dut.id_stage_i.instr_rdata_i,
                         dut.id_stage_i.regfile_alu_waddr_id);
            old_x3 = dut.id_stage_i.register_file_i.mem[3];
            write_a = dut.id_stage_i.register_file_i.we_a_i;
            write_b = dut.id_stage_i.register_file_i.we_b_i;
            addr_a = dut.id_stage_i.register_file_i.waddr_a_i;
            addr_b = dut.id_stage_i.register_file_i.waddr_b_i;
            value_a = dut.id_stage_i.register_file_i.wdata_a_i;
            value_b = dut.id_stage_i.register_file_i.wdata_b_i;
            valid_ex = dut.ex_valid;
            ready_ex = dut.ex_ready;
            #1ns;
            $display("CPU_DIV_RF %0d %0d %0d %08h %0d %0d %08h %0d %0d %08h %08h",
                     edge_cycle, write_a, addr_a, value_a, write_b, addr_b, value_b, valid_ex, ready_ex,
                     old_x3, dut.id_stage_i.register_file_i.mem[3]);
        end
    end

    always @(posedge dut.clk) begin
        if (reset_n && trace_load_waw && dut.id_stage_i.instr_valid_i && dut.id_stage_i.is_decoding_o) begin
            $display("CPU_WAW %0d %08h %08h %0d %0d %0d %0d %0d %0d %0d %0d %08h %08h",
                     cycle, dut.id_stage_i.pc_id_i, dut.id_stage_i.instr_rdata_i, dut.id_stage_i.id_valid_o,
                     dut.id_stage_i.load_stall, dut.ex_stage_i.wb_ready_i, dut.id_stage_i.regfile_alu_waddr_id,
                     dut.id_stage_i.regfile_alu_we_dec_id, dut.id_stage_i.regfile_waddr_ex_o,
                     dut.id_stage_i.regfile_alu_we_fw_i, dut.id_stage_i.regfile_we_wb_i,
                     dut.id_stage_i.regfile_alu_wdata_fw_i, dut.id_stage_i.regfile_wdata_wb_i);
        end
    end

    always @(posedge dut.clk) begin
        int edge_cycle;
        logic [31:0] pc, word, raw_a, forwarded_a, forwarded_ex, forwarded_wb;
        logic [5:0] address, ex_dest, wb_dest;
        logic [1:0] selection;
        if (reset_n && trace_divider_operand && dut.id_stage_i.id_valid_o && dut.id_stage_i.is_decoding_o) begin
            edge_cycle = cycle;
            pc = dut.id_stage_i.pc_id_i;
            word = dut.id_stage_i.instr_rdata_i;
            address = dut.id_stage_i.regfile_addr_ra_id;
            selection = dut.id_stage_i.operand_a_fw_mux_sel;
            raw_a = dut.id_stage_i.regfile_data_ra_id;
            forwarded_a = dut.id_stage_i.operand_a_fw_id;
            forwarded_ex = dut.id_stage_i.regfile_alu_wdata_fw_i;
            ex_dest = dut.id_stage_i.regfile_alu_waddr_fw_i;
            forwarded_wb = dut.id_stage_i.regfile_wdata_wb_i;
            wb_dest = dut.id_stage_i.regfile_waddr_wb_i;
            #1ns;
            $display("CPU_FWD %0d %08h %08h %0d %0d %08h %08h %0d %08h %0d %08h %08h",
                     edge_cycle, pc, word, address, selection, raw_a, forwarded_a, ex_dest, forwarded_ex,
                     wb_dest, forwarded_wb, dut.id_stage_i.alu_operand_a_ex_o);
        end
    end

    always @(posedge dut.clk) begin
        logic [4:0] q, d;
        int edge_cycle;
        if (reset_n) begin
            q = dut.id_stage_i.controller_i.ctrl_fsm_cs;
            d = dut.id_stage_i.controller_i.ctrl_fsm_ns;
            edge_cycle = cycle;
            #1ns;
            $display("CPU_STATE %0d %0d %0d %0d", edge_cycle, q, d, dut.id_stage_i.controller_i.ctrl_fsm_cs);
        end
    end

    always @(posedge dut.clk) begin
        logic [1:0] state, operation;
        logic input_valid, output_valid, output_ready;
        logic [31:0] result;
        int edge_cycle;
        if (reset_n && division_test) begin
            edge_cycle = cycle;
            state = dut.ex_stage_i.alu_i.alu_div_i.State_SP;
            operation = dut.ex_stage_i.alu_i.alu_div_i.OpCode_SI;
            input_valid = dut.ex_stage_i.alu_i.alu_div_i.InVld_SI;
            output_valid = dut.ex_stage_i.alu_i.alu_div_i.OutVld_SO;
            output_ready = dut.ex_stage_i.alu_i.alu_div_i.OutRdy_SI;
            result = dut.ex_stage_i.alu_i.alu_div_i.Res_DO;
            if (state != 0 || input_valid) begin
                if (trace_divider_wb)
                    $display("CPU_DIV_WB %0d %0d %0d %0d", edge_cycle,
                             dut.ex_stage_i.wb_ready_i, dut.ex_stage_i.lsu_ready_ex_i, data_valid);
                #1ns;
                $display("CPU_DIV %0d %0d %0d %0d %0d %0d %0d %08h",
                         edge_cycle, state, dut.ex_stage_i.alu_i.alu_div_i.State_SP,
                         operation, input_valid, output_valid, output_ready, result);
            end
        end
    end

    always @(posedge dut.clk) begin
        logic inhibit, event_minstret, csr_write, ex_valid;
        logic [63:0] before_count;
        logic [11:0] csr_addr;
        logic [31:0] csr_read;
        int edge_cycle;
        if (reset_n && minstret_test) begin
            edge_cycle = cycle;
            inhibit = dut.cs_registers_i.mcountinhibit_q[2];
            event_minstret = dut.mhpmevent_minstret;
            before_count = dut.cs_registers_i.mhpmcounter_q[2];
            csr_addr = dut.cs_registers_i.csr_addr_i;
            csr_write = dut.cs_registers_i.csr_we_int;
            csr_read = dut.cs_registers_i.csr_rdata_o;
            ex_valid = dut.ex_valid;
            #1ns;
            $display("CPU_MINSTRET %0d %0d %0d %0d %h %h %h %0d %h %0d",
                     edge_cycle, inhibit, dut.cs_registers_i.mcountinhibit_q[2], event_minstret,
                     before_count, dut.cs_registers_i.mhpmcounter_q[2], csr_addr, csr_write, csr_read, ex_valid);
        end
    end

    always @(posedge dut.clk) begin
        logic [6:0] inputs_at_edge;
        logic [31:0] pc_at_edge, word_at_edge;
        int edge_cycle;
        if (reset_n && id_events) begin
            edge_cycle = cycle;
            pc_at_edge = dut.id_stage_i.pc_id_i;
            word_at_edge = dut.id_stage_i.instr_rdata_i;
            inputs_at_edge = {dut.id_stage_i.id_valid_o, dut.id_stage_i.is_decoding_o,
                              dut.id_stage_i.illegal_insn_dec, dut.id_stage_i.ebrk_insn_dec,
                              dut.id_stage_i.ecall_insn_dec, dut.id_stage_i.mhpmevent_branch_o,
                              dut.id_stage_i.branch_decision_i};
            #1ns;
            $display("CPU_ID_EVENT %0d %08h %08h %02h %02h", edge_cycle, pc_at_edge, word_at_edge,
                     inputs_at_edge, {dut.id_stage_i.mhpmevent_minstret_o, dut.id_stage_i.mhpmevent_load_o,
                                      dut.id_stage_i.mhpmevent_store_o, dut.id_stage_i.mhpmevent_jump_o,
                                      dut.id_stage_i.mhpmevent_branch_o, dut.id_stage_i.mhpmevent_branch_taken_o});
        end
    end

    initial begin
        if (!$value$plusargs("image=%s", image))
            $fatal(1, "Missing program image");
        $readmemh(image, rom);
        foreach (ram[index]) ram[index] = '0;
        read_data = '0;
        stalled = $test$plusargs("stall");
        use_data_memory = $test$plusargs("data_memory");
        use_byte_lanes = $test$plusargs("byte_lanes");
        trap_image = $test$plusargs("trap_image");
        irq_test = $test$plusargs("irq");
        wfi_test = $test$plusargs("wfi");
        id_events = $test$plusargs("id_events");
        minstret_test = $test$plusargs("minstret");
        division_test = $test$plusargs("division");
        trace_divider_wb = $value$plusargs("divider_response_delay=%d", divider_response_delay);
        trace_divider_regfile = $test$plusargs("divider_regfile");
        trace_memory_ex = $test$plusargs("trace_memory_ex");
        trace_divider_operand = $test$plusargs("divider_operand");
        trace_load_waw = $test$plusargs("trace_load_waw");
        void'($value$plusargs("load_response_delay=%d", load_response_delay));
        void'($value$plusargs("split_first_load_delay=%d", split_first_load_delay));
        void'($value$plusargs("split_second_load_delay=%d", split_second_load_delay));
        void'($value$plusargs("split_store_delay=%d", split_store_delay));
        if (minstret_test) begin
            reset_n = 1;
            #1ns;
            reset_n = 0;
        end
        irq_masked = $test$plusargs("irq_masked") || $test$plusargs("wfi_masked");
        if (!$value$plusargs("finish_addr=%h", terminal_address))
            terminal_address = 32'h44;
        repeat (3) @(negedge clk);
        reset_n = 1;
        $display("CPU_RESET_RELEASE %0d", cycle);
        repeat (3) @(negedge clk);
        fetch = 1;
        $display("CPU_FETCH_ENABLE %0d", cycle);
        repeat (division_test ? 600 : 180) @(negedge clk);
        $fatal(1, "No signature in bounded clock run");
    end
endmodule

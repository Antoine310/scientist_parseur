module ibex_boot_signature;
    timeunit 1ns;
    timeprecision 1ps;

    import ibex_pkg::*;
    localparam logic [31:0] ENTRY = 32'h80;
    logic clk = 0, reset_n = 0;
    always #1 clk = ~clk;
    logic instr_req, instr_gnt, instr_rvalid = 0;
    logic [31:0] instr_addr, instr_data;
    logic data_req, data_gnt, data_rvalid, data_we;
    logic [3:0] data_be;
    logic [31:0] data_addr, data_wdata, data_rdata;
    logic dummy_id, dummy_wb, rf_we;
    logic [4:0] rf_ra, rf_rb, rf_wa;
    logic [31:0] rf_a, rf_b, rf_wdata;
    logic [ibex_cheriot_pkg::REGCAP_W-1:0] rf_ca, rf_cb, rf_wc;

    ibex_core dut (
        .clk_i(clk), .rst_ni(reset_n), .boot_addr_i(32'b0), .hart_id_i(32'b0),
        .cheriot_enable_i(IbexMuBiOff),
        .instr_req_o(instr_req), .instr_gnt_i(instr_gnt), .instr_rvalid_i(instr_rvalid),
        .instr_addr_o(instr_addr), .instr_rdata_i(instr_data), .instr_err_i(1'b0),
        .data_req_o(data_req), .data_gnt_i(data_gnt), .data_rvalid_i(data_rvalid),
        .data_we_o(data_we), .data_be_o(data_be), .data_addr_o(data_addr), .data_wdata_o(data_wdata),
        .data_tag_i(1'b0), .data_rdata_i(data_rdata), .data_err_i(1'b0),
        .dummy_instr_id_o(dummy_id), .dummy_instr_wb_o(dummy_wb),
        .rf_raddr_a_o(rf_ra), .rf_raddr_b_o(rf_rb), .rf_waddr_wb_o(rf_wa), .rf_we_wb_o(rf_we),
        .rf_wdata_wb_ecc_o(rf_wdata), .rf_rdata_a_ecc_i(rf_a), .rf_rdata_b_ecc_i(rf_b),
        .rf_wcap_ecc_wb_o(rf_wc), .rf_rcap_a_ecc_i(rf_ca), .rf_rcap_b_ecc_i(rf_cb),
        .ic_tag_rdata_i('{default:'0}), .ic_data_rdata_i('{default:'0}), .ic_scr_key_valid_i(1'b0),
        .irq_software_i(1'b0), .irq_timer_i(1'b0), .irq_external_i(1'b0),
        .irq_fast_i('0), .irq_nm_i(1'b0), .debug_req_i(1'b0),
        .fetch_enable_i(IbexMuBiOn), .mcounteren_writable_i(IbexMuBiOff)
    );

    ibex_register_file_ff registers (
        .clk_i(clk), .rst_ni(reset_n), .test_en_i(1'b0),
        .dummy_instr_id_i(dummy_id), .dummy_instr_wb_i(dummy_wb), .cheriot_enable_i(IbexMuBiOff),
        .raddr_a_i(rf_ra), .rdata_a_o(rf_a), .rcap_a_o(rf_ca),
        .raddr_b_i(rf_rb), .rdata_b_o(rf_b), .rcap_b_o(rf_cb),
        .waddr_a_i(rf_wa), .wdata_a_i(rf_wdata), .wcap_a_i(rf_wc), .we_a_i(rf_we)
    );

    logic [31:0] rom[256];
    logic [31:0] data_mem[64];
    logic pending_data = 0, accepted_we;
    logic [31:0] accepted_data_addr;
    logic [31:0] signature_addr = 32'h40;
    int data_delay = 1, data_due;
    string image;
    logic [31:0] accepted_instr_addr;
    int cycle = 0, terminal = -1;
    assign instr_gnt = reset_n && !instr_rvalid;
    assign data_gnt = reset_n && !pending_data && terminal == -1;
    assign data_rvalid = pending_data && cycle == data_due;

    initial begin
        if (!$value$plusargs("image=%s", image))
            $fatal(1, "Missing program image");
        $readmemh(image, rom);
        if ($value$plusargs("data_delay=%d", data_delay) && (data_delay < 1 || data_delay > 256))
            $fatal(1, "Data response delay outside the directed profile");
        if ($value$plusargs("signature_address=%h", signature_addr) && signature_addr >= 256)
            $fatal(1, "Signature outside the declared memory");
        foreach (data_mem[i])
            data_mem[i] = '0;
        repeat (8) @(negedge clk);
        reset_n = 1;
    end

    always @(posedge clk) begin
        if (reset_n) begin
            cycle <= cycle + 1;
            instr_rvalid <= 0;
            if (instr_req && instr_gnt) begin
                if (instr_addr < ENTRY || instr_addr >= ENTRY + 1024 || instr_addr[1:0] != 0)
                    $fatal(1, "Instruction address outside the declared ROM");
                accepted_instr_addr <= instr_addr;
                instr_data <= rom[(instr_addr - ENTRY) >> 2];
                instr_rvalid <= 1;
                $display("IBEX_IF_ACCEPT %0d %h", cycle, instr_addr);
            end
            if (instr_rvalid)
                $display("IBEX_IF_RESPONSE %0d %h %h", cycle, accepted_instr_addr, instr_data);
            if (data_req && terminal != -1)
                $fatal(1, "Unexpected data request after the terminal store");
            if (data_req && data_gnt) begin
                if (data_addr >= 256 || data_addr[1:0] != 0)
                    $fatal(1, "Data request outside the aligned word memory");
                pending_data <= 1;
                data_due <= cycle + (data_we ? 1 : data_delay);
                accepted_data_addr <= data_addr;
                accepted_we <= data_we;
                if (data_we) begin
                    for (int lane = 0; lane < 4; lane++)
                        if (data_be[lane])
                            data_mem[data_addr[7:2]][8*lane+:8] <= data_wdata[8*lane+:8];
                    $display("IBEX_STORE %0d %h %h %h", cycle, data_addr, data_wdata, data_be);
                end else begin
                    data_rdata <= data_mem[data_addr[7:2]];
                    $display("IBEX_LOAD %0d %h %h", cycle, data_addr, data_be);
                end
            end
            if (data_rvalid) begin
                pending_data <= 0;
                if (accepted_we && accepted_data_addr == signature_addr)
                    terminal <= cycle;
                $display("IBEX_DATA_RESPONSE %0d", cycle);
                if (!accepted_we)
                    $display("IBEX_LOAD_RESPONSE %0d %h %h", cycle, accepted_data_addr, data_rdata);
            end
            if (cycle == terminal + 12 && terminal >= 0) begin
                $display("IBEX_DONE %0d", cycle);
                $finish;
            end
            if (cycle >= 4096)
                $fatal(1, "No signature in the directed boot cycle budget");
        end
    end
endmodule

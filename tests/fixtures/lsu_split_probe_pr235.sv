module lsu_split_probe_pr235 (
    input  logic clk, rst_n, req, second, grant, response,
    input  logic [1:0] size, sign_extension, offset,
    input  logic [31:0] rdata,
    output wire obi_req,
    output wire [31:0] lsu_value, buffered,
    output wire [1:0] pending, saved_size, saved_offset, saved_sign,
    output wire saved_store
);
    cv32e40p_load_store_unit #(.PULP_OBI(0)) dut (
        .clk(clk), .rst_n(rst_n),
        .data_req_o(obi_req), .data_gnt_i(grant), .data_rvalid_i(response),
        .data_err_i(1'b0), .data_err_pmp_i(1'b0), .data_addr_o(),
        .data_we_o(), .data_be_o(), .data_wdata_o(), .data_rdata_i(rdata),
        .data_we_ex_i(1'b0), .data_type_ex_i(size), .data_wdata_ex_i(32'b0),
        .data_reg_offset_ex_i(2'b0), .data_load_event_ex_i(1'b0), .data_sign_ext_ex_i(sign_extension),
        .data_rdata_ex_o(lsu_value), .data_req_ex_i(req), .operand_a_ex_i({30'h10, offset}),
        .operand_b_ex_i(32'b0), .addr_useincr_ex_i(1'b0),
        .data_misaligned_ex_i(second), .data_misaligned_o(), .data_atop_ex_i(6'b0), .data_atop_o(),
        .p_elw_start_o(), .p_elw_finish_o(), .lsu_ready_ex_o(), .lsu_ready_wb_o(), .busy_o()
    );
    assign buffered = dut.rdata_q;
    assign pending = dut.cnt_q;
    assign saved_size = dut.data_type_q;
    assign saved_offset = dut.rdata_offset_q;
    assign saved_sign = dut.data_sign_ext_q;
    assign saved_store = dut.data_we_q;
endmodule

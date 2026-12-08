module lsu_error_boundary_pr239 #(parameter MUTATE_RESPONSE_QUALIFICATION = 0)(
    input  logic [4:0] control,
    output wire [3:0] observed,
    output wire match
);
    wire grant = control[0];
    wire ready_response = control[1];
    wire write = control[2];
    wire external_error = control[3];
    wire pmp_error = control[4];
    cv32e40p_load_store_unit #(.PULP_OBI(0)) dut (
        .clk(1'b0), .rst_n(1'b0), .data_req_o(), .data_gnt_i(grant), .data_rvalid_i(ready_response),
        .data_err_i(external_error), .data_err_pmp_i(pmp_error),
        .data_addr_o(), .data_we_o(), .data_be_o(), .data_wdata_o(), .data_rdata_i(32'b0),
        .data_we_ex_i(write), .data_type_ex_i(2'b0), .data_wdata_ex_i(32'b0),
        .data_reg_offset_ex_i(2'b0), .data_load_event_ex_i(1'b0), .data_sign_ext_ex_i(2'b0),
        .data_rdata_ex_o(), .data_req_ex_i(1'b0), .operand_a_ex_i(32'b0),
        .operand_b_ex_i(32'b0), .addr_useincr_ex_i(1'b0),
        .data_misaligned_ex_i(1'b0), .data_misaligned_o(), .data_atop_ex_i(6'b0), .data_atop_o(),
        .p_elw_start_o(), .p_elw_finish_o(), .lsu_ready_ex_o(), .lsu_ready_wb_o(), .busy_o()
    );
    assign observed = {dut.resp_err, dut.resp_valid, dut.store_err_o, dut.load_err_o};
    wire expected_external = external_error && (!MUTATE_RESPONSE_QUALIFICATION || ready_response);
    wire [1:0] expected_pmp = (grant && pmp_error) ? (2'b01 << write) : 2'b00;
    assign match = observed == {expected_external, ready_response, expected_pmp};
endmodule

module lsu_byte_lanes_pr233 #(parameter MUTATE_SECOND_MASK = 0)(
    input  logic [31:0] base, displacement, data,
    input  logic [7:0] control,
    output wire [3:0] observed_mask,
    output wire match
);
    wire [1:0] size = control[1:0];
    wire second = control[2];
    wire active = control[3];
    wire add_displacement = control[4];
    wire [1:0] register_offset = control[6:5];
    wire write = control[7];
    wire [31:0] bus_address, bus_data;
    wire split, bus_write;

    cv32e40p_load_store_unit #(.PULP_OBI(0)) dut (
        .clk(1'b0), .rst_n(1'b0),
        .data_req_o(), .data_gnt_i(1'b0), .data_rvalid_i(1'b0),
        .data_err_i(1'b0), .data_err_pmp_i(1'b0), .data_addr_o(bus_address),
        .data_we_o(bus_write), .data_be_o(observed_mask), .data_wdata_o(bus_data), .data_rdata_i(32'b0),
        .data_we_ex_i(write), .data_type_ex_i(size), .data_wdata_ex_i(data),
        .data_reg_offset_ex_i(register_offset), .data_load_event_ex_i(1'b0), .data_sign_ext_ex_i(2'b0),
        .data_rdata_ex_o(), .data_req_ex_i(active), .operand_a_ex_i(base),
        .operand_b_ex_i(displacement), .addr_useincr_ex_i(add_displacement),
        .data_misaligned_ex_i(second), .data_misaligned_o(split), .data_atop_ex_i(6'b0), .data_atop_o(),
        .p_elw_start_o(), .p_elw_finish_o(), .lsu_ready_ex_o(), .lsu_ready_wb_o(), .busy_o()
    );

    wire [31:0] address = base + (add_displacement ? displacement : 32'b0);
    wire [2:0] width = 3'd4 >> ((size == 3) ? 2'd2 : size);
    wire [3:0] start_lane = {2'b0, address[1:0]};
    wire [3:0] end_lane = start_lane + {1'b0, width};
    wire crosses = end_lane > 4;
    wire canonical_phase = !second || crosses;
    wire [3:0] expected_mask;
    wire [31:0] expected_data;
    for (genvar n = 0; n < 4; n++) begin : lanes
        localparam logic [3:0] LANE = 4'(n);
        wire [3:0] location = LANE + ((second && !MUTATE_SECOND_MASK) ? 4'd4 : 4'd0);
        wire [1:0] byte_index = LANE[1:0] + register_offset - address[1:0];
        assign expected_mask[n] = location >= start_lane && location < end_lane;
        assign expected_data[8*n +: 8] = data[8*byte_index +: 8];
    end
    assign match = (split == (active && !second && crosses)) && (bus_write == write) &&
                   (!canonical_phase || (observed_mask == expected_mask && bus_data == expected_data &&
                      bus_address == (second ? {address[31:2], 2'b00} : address)));
endmodule

module register_file_probe_pr220 (
    input  logic clk, rst_n, scan,
    input  logic we_a, we_b,
    input  logic [5:0] wa, wb, ra, rb, rc,
    input  logic [31:0] da, db,
    output wire [287:0] reads
);
    for (genvar profile = 0; profile < 3; profile++) begin : profiles
        cv32e40p_register_file #(
            .ADDR_WIDTH(6), .DATA_WIDTH(32), .FPU(profile != 0), .ZFINX(profile == 2)
        ) rf (
            .clk(clk), .rst_n(rst_n), .scan_cg_en_i(scan),
            .raddr_a_i(ra), .rdata_a_o(reads[profile*96 +: 32]),
            .raddr_b_i(rb), .rdata_b_o(reads[profile*96+32 +: 32]),
            .raddr_c_i(rc), .rdata_c_o(reads[profile*96+64 +: 32]),
            .waddr_a_i(wa), .wdata_a_i(da), .we_a_i(we_a),
            .waddr_b_i(wb), .wdata_b_i(db), .we_b_i(we_b)
        );
    end
endmodule

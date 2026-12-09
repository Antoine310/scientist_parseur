module opentitan_arbiter_probe #(
    parameter int N = 3,
    parameter bit Ppc = 0
);
    timeunit 1ns;
    timeprecision 1ps;
    localparam int DW = 8;
    logic clk = 0, reset_n = 1, ready, valid;
    logic [N-1:0] req, grant;
    logic [$clog2(N)-1:0] idx;
    logic [DW-1:0] data_in[N], data_out;
    logic [N*DW-1:0] lanes;

    for (genvar i = 0; i < N; i++) begin : gen_inputs
        assign data_in[i] = lanes[i*DW +: DW];
    end
    if (Ppc) begin : gen_ppc
        prim_arbiter_ppc #(.N(N), .DW(DW)) dut (
            .clk_i(clk), .rst_ni(reset_n), .req_chk_i(1'b1),
            .req_i(req), .data_i(data_in), .gnt_o(grant), .idx_o(idx),
            .valid_o(valid), .data_o(data_out), .ready_i(ready)
        );
    end else begin : gen_fixed
        prim_arbiter_fixed #(.N(N), .DW(DW)) dut (
            .clk_i(clk), .rst_ni(reset_n), .req_i(req), .data_i(data_in),
            .gnt_o(grant), .idx_o(idx), .valid_o(valid), .data_o(data_out), .ready_i(ready)
        );
    end

    string vectors;
    integer file, count, cycle;
    initial begin
        if (!$value$plusargs("vectors=%s", vectors))
            $fatal(1, "Missing arbiter vectors");
        file = $fopen(vectors, "r");
        if (!file)
            $fatal(1, "Cannot read arbiter vectors");
        cycle = 0;
        #1;
        count = $fscanf(file, "%h %h %h %h", reset_n, req, ready, lanes);
        while (count == 4) begin
            #1;
            $display("ARB %0d %h %h %h %h %h %h %h %h",
                     cycle, reset_n, req, ready, lanes, valid, grant, idx, data_out);
            #1 clk = 1;
            #1 clk = 0;
            cycle++;
            count = $fscanf(file, "%h %h %h %h", reset_n, req, ready, lanes);
        end
        if (count != -1)
            $fatal(1, "Partial arbiter vector");
        $display("ARB_DONE %0d", cycle);
        $fclose(file);
        $finish;
    end
endmodule

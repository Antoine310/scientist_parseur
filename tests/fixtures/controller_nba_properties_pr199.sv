module controller_nba_properties_pr199 #(parameter BYPASS_OBSERVED_REGISTER = 1'b0) (
    input wire clk, rst_n, fetch, instruction_valid, ready, fence, step,
    input wire data_error, fetch_error, ecall, irq, debug_req
);
    wire [4:0] d, q;
    wire [4:0] observed_q = BYPASS_OBSERVED_REGISTER ? d : q;
    controller_nba_probe_pr199 dut(clk, rst_n, fetch, instruction_valid, ready, fence, step,
                                  data_error, fetch_error, ecall, irq, debug_req, d, q);

    reg [4:0] last_acquired;
    reg fresh = 0;
    initial assume(!rst_n);
    always @(posedge clk) last_acquired <= d;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) fresh <= 0;
        else fresh <= 1;
    always @(*) begin
        if (!rst_n || !fresh) assert(observed_q == 0);
        else assert(observed_q == last_acquired);
    end

    // Cover a directed relationship from the actual controller's cone, as
    // well as hold with distinct D/Q and asynchronous reset from DECODE.
    reg past_valid = 0;
    always @($global_clock) begin
        past_valid <= 1;
        if (past_valid) begin
            cover($past(rst_n && q == 5 && d == 13 && !clk) && rst_n && clk && q == 13);
            cover($past(rst_n && q == 5 && d != 5 && !clk) && rst_n && !clk && q == 5);
            cover($past(rst_n && q == 5 && !clk) && !rst_n && !clk && q == 0);
        end
    end
endmodule

module controller_nba_properties_pr199_mutant (
    input wire clk, rst_n, fetch, instruction_valid, ready, fence, step,
    input wire data_error, fetch_error, ecall, irq, debug_req
);
    controller_nba_properties_pr199 #(1'b1) properties(
        clk, rst_n, fetch, instruction_valid, ready, fence, step,
        data_error, fetch_error, ecall, irq, debug_req
    );
endmodule

module controller_nba_events_pr202 #(parameter BYPASS_REGISTER = 1'b0) (
    input wire clk, rst_n,
    input wire [4:0] d, q
);
    reg valid_previous_step = 0;
    wire [4:0] checked_q = BYPASS_REGISTER ? d : q;
    initial assume(!rst_n);

    always @($global_clock) begin
        valid_previous_step <= 1;
        if (valid_previous_step) begin
            // Separate clock transitions from reset transitions in this contract.
            if (rst_n != $past(rst_n))
                assume(clk == $past(clk));
            if (!rst_n)
                assert(checked_q == 0);
            else if (clk && !$past(clk))
                assert(checked_q == $past(d));
            else
                assert(checked_q == $past(checked_q));
            cover($past(rst_n && q == 5 && d == 13 && !clk) && rst_n && clk && q == 13);
            cover($past(rst_n && q == 5 && d != 5 && !clk) && rst_n && !clk && q == 5);
            cover($past(rst_n && q == 5 && !clk) && !rst_n && !clk && q == 0);
        end
    end
endmodule

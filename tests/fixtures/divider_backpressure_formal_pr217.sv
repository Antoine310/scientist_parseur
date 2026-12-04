module divider_backpressure_formal_pr217 #(parameter MUTATE_VALID = 0)(
    input wire clk, rst_n, input_valid, ready, zero, sign,
    input wire [31:0] a, b,
    input wire [5:0] shift,
    input wire [1:0] op
);
    wire [1:0] state;
    wire valid;
    wire [31:0] result;
    wire checked_valid = valid && (!MUTATE_VALID || ready);
    divider_backpressure_probe_pr217 dut(
        .clk(clk), .rst_n(rst_n), .input_valid(input_valid), .ready(ready), .zero(zero), .sign(sign),
        .a(a), .b(b), .shift(shift), .op(op), .state(state), .valid(valid), .result(result)
    );

    reg previous = 0;
    initial assume(!rst_n);
    always @($global_clock) begin
        previous <= 1;
        if (previous) begin
            if (rst_n != $past(rst_n))
                assume(clk == $past(clk));
            if (rst_n && $past(rst_n) && $past(state) == 2 && clk && !$past(clk)) begin
                if (!$past(ready)) begin
                    assert(state == 2);
                    assert(checked_valid);
                    assert(result == $past(result));
                end else
                    assert(state == 0);
                cover(!$past(ready) && state == 2 && result != 0 && a != $past(a));
                cover($past(ready) && state == 0);
            end
        end
    end
endmodule

module divider_backpressure_formal_pr217_mutant(
    input wire clk, rst_n, input_valid, ready, zero, sign,
    input wire [31:0] a, b,
    input wire [5:0] shift,
    input wire [1:0] op
);
    divider_backpressure_formal_pr217 #(1) check_mutant(clk, rst_n, input_valid, ready, zero, sign, a, b, shift, op);
endmodule

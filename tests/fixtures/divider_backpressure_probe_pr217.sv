module divider_backpressure_probe_pr217(
    input wire clk, rst_n, input_valid, ready, zero, sign,
    input wire [31:0] a, b,
    input wire [5:0] shift,
    input wire [1:0] op,
    output wire [1:0] state,
    output wire valid,
    output wire [31:0] result
);
    cv32e40p_alu_div dut(
        .Clk_CI(clk), .Rst_RBI(rst_n), .OpA_DI(a), .OpB_DI(b), .OpBShift_DI(shift),
        .OpBIsZero_SI(zero), .OpBSign_SI(sign), .OpCode_SI(op), .InVld_SI(input_valid),
        .OutRdy_SI(ready), .OutVld_SO(valid), .Res_DO(result)
    );
    assign state = dut.State_SP;
endmodule

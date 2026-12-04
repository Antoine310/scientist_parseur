module divider_backpressure_pr217;
    timeunit 1ns;
    timeprecision 1ps;
    logic clk = 0, rst_n = 1, input_valid = 0, ready = 0;
    logic [31:0] a = 0, b = 0;
    logic [5:0] shift = 0;
    logic [1:0] op = 0;
    wire valid;
    wire [31:0] result;
    cv32e40p_alu_div dut(
        .Clk_CI(clk), .Rst_RBI(rst_n), .OpA_DI(a), .OpB_DI(b), .OpBShift_DI(shift),
        .OpBIsZero_SI(1'b0), .OpBSign_SI(1'b0), .OpCode_SI(op), .InVld_SI(input_valid),
        .OutRdy_SI(ready), .OutVld_SO(valid), .Res_DO(result)
    );
    int cycle = 0;
    task automatic tick(input int id);
        logic [1:0] old_state;
        logic old_input, old_valid, old_ready;
        logic [31:0] old_result;
        #1ns;
        old_state = dut.State_SP;
        old_input = input_valid;
        old_valid = valid;
        old_ready = ready;
        old_result = result;
        clk = 1;
        #1ns;
        $display("EDGE %0d %0d %0d %0d %0d %0d %0d %08h %08h %08h",
                 id, cycle++, old_state, dut.State_SP, old_input, old_valid, old_ready, a, old_result, result);
        clk = 0;
    endtask
    task automatic transaction(input int id, input logic [1:0] mode, input logic [31:0] dividend, input int waits);
        a = dividend;
        b = 32'hc0000000;
        shift = 6'd30;
        op = mode;
        input_valid = 1;
        ready = 0;
        $display("VECTOR %0d %0d %08h %08h %0d", id, mode, a, b, shift);
        tick(id);
        input_valid = 0;
        while (dut.State_SP == 1 && cycle < 256)
            tick(id);
        if (dut.State_SP != 2)
            $fatal(1, "Divider timeout");
        for (int i = 0; i < waits; i++) begin
            a = 32'h51c0ffee ^ (32'(i) << 12);
            b = ~b;
            shift++;
            op++;
            tick(id);
        end
        ready = 1;
        tick(id);
    endtask
    initial begin
        #1ns;
        rst_n = 0;
        #1ns;
        rst_n = 1;
        transaction(0, 0, 19, 0);
        transaction(1, 1, -32'd19, 1);
        transaction(2, 2, 19, 7);
        transaction(3, 3, -32'd19, 9);
        $finish;
    end
endmodule

`timescale 1ns/1ps

module rxuart_pr253;
    parameter BAUD = 16;
    parameter CYCLES = 1000;
    logic clk = 0;
    logic rst, rx;
    logic [1:0] pattern [0:CYCLES-1];
    wire valid, brk, parity, framing, synchronized_rx;
    wire [7:0] data_out;

    rxuart #(.INITIAL_SETUP(BAUD)) dut (
        .i_clk(clk), .i_reset(rst), .i_setup(BAUD[30:0]), .i_uart_rx(rx),
        .o_wr(valid), .o_data(data_out), .o_break(brk), .o_parity_err(parity),
        .o_frame_err(framing), .o_ck_uart(synchronized_rx)
    );
    always #5 clk = ~clk;
    initial begin
        $readmemb("stimulus.txt", pattern);
        {rst, rx} = pattern[0];
        for (int cycle = 0; cycle < CYCLES; cycle = cycle + 1) begin
            @(posedge clk);
            #1;
            $display("SAMPLE %0d %0d %0d %0d %0d %0d %0d %0d", cycle, rst, rx,
                     valid, data_out, brk, parity, framing);
            @(negedge clk);
            if (cycle + 1 < CYCLES)
                {rst, rx} = pattern[cycle+1];
        end
        $finish;
    end
endmodule

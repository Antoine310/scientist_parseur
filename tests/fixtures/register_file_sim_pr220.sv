module register_file_sim_pr220;
    timeunit 1ns;
    timeprecision 1ps;
    logic clk = 0, rst_n = 1, scan = 0, we_a = 0, we_b = 0;
    logic [5:0] wa = 0, wb = 0, ra = 0, rb = 0, rc = 0;
    logic [31:0] da = 0, db = 0;
    wire [287:0] reads;
    register_file_probe_pr220 dut(.*);

    task automatic apply(input int phase, input logic [5:0] address, input bit ena, enb, separate);
        logic [287:0] before_edge;
        scan = address[0];
        ra = address;
        rb = address ^ 6'h20;
        rc = address + 6'd1;
        wa = address;
        wb = separate ? rb : wa;
        da = 32'h0123_0000 | {26'h0, address};
        db = 32'h89ab_0000 | {26'h0, address};
        we_a = ena;
        we_b = enb;
        #1ns;
        before_edge = reads;
        clk = 1;
        #1ns;
        $display("RF %0d %0d %0d %0d %0d %0d %0d %0d %0d %08h %08h %072h %072h",
                 phase, scan, ra, rb, rc, we_a, wa, we_b, wb, da, db, before_edge, reads);
        clk = 0;
        #1ns;
    endtask

    task automatic reset_bank;
        #1ns;
        rst_n = 0;
        #1ns;
        $display("RF_RESET %072h", reads);
        rst_n = 1;
        #1ns;
    endtask

    initial begin
        reset_bank();
        for (int i = 0; i < 64; i++) begin
            apply(0, i[5:0], 1, 0, 0);
            apply(1, i[5:0], 0, 1, 0);
            apply(2, i[5:0], 1, 1, 0);
            apply(3, i[5:0], 1, 1, 1);
            apply(4, i[5:0], 0, 0, 0);
        end
        reset_bank();
        for (int i = 0; i < 64; i++)
            apply(5, i[5:0], 0, 0, 0);
        $display("RF_DONE");
        $finish;
    end
endmodule

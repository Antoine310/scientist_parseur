module forwarding_priority_sim_pr223;
    timeunit 1ns;
    timeprecision 1ps;
    logic [9:0] vector = '0;
    wire [5:0] selected;
    forwarding_probe_pr223 dut(.vector(vector), .selected(selected));
    initial begin
        for (int v = 0; v < 1024; v++) begin
            vector = v[9:0];
            #1ns;
            $display("FWD %0d %0d %0d %0d", v, selected[1:0], selected[3:2], selected[5:4]);
        end
        $finish;
    end
endmodule

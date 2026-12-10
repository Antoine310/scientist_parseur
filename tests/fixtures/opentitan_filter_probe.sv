module opentitan_filter_probe #(
    parameter int Cycles = 2
);
    timeunit 1ns;
    timeprecision 1ps;

    bit clk = 0, reset_n = 1, enabled, data;
    logic output_sample;
    bit before_edge;
    prim_filter #(.AsyncOn(0), .Cycles(Cycles)) dut (
        .clk_i(clk), .rst_ni(reset_n), .enable_i(enabled), .filter_i(data), .filter_o(output_sample)
    );

    string vectors;
    int file, count, cycle;
    initial begin
        if (!$value$plusargs("vectors=%s", vectors))
            $fatal(1, "Missing filter vectors");
        file = $fopen(vectors, "r");
        if (!file)
            $fatal(1, "Cannot read filter vectors");
        cycle = 0;
        #1;
        count = $fscanf(file, "%d %d %d", reset_n, enabled, data);
        while (count == 3) begin
            #1 before_edge = output_sample;
            #1 clk = 1;
            #1 $display("FILTER %0d %0d %0d %0d %0d %0d",
                        cycle, reset_n, enabled, data, before_edge, output_sample);
            clk = 0;
            cycle++;
            count = $fscanf(file, "%d %d %d", reset_n, enabled, data);
        end
        if (count != -1)
            $fatal(1, "Partial filter vector");
        $display("FILTER_DONE %0d", cycle);
        $fclose(file);
        $finish;
    end
endmodule

module generated_loop_instances_tb;
    logic [2:0][3:0] data_i;
    wire [2:0][3:0] data_o;
    generated_loop_instances dut (.*);
    initial begin
        for (int i = 0; i < 4096; i++) begin
            data_i = 12'(i);
            #1;
            if (data_o !== (data_i ^ 12'h47e))
                $fatal(1, "wrong iteration assignment for %03h", data_i);
            $display("GENLOOP %03h %03h", data_i, data_o);
        end
        $finish;
    end
endmodule

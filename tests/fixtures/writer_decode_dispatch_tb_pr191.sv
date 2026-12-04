module writer_decode_dispatch_tb_pr191;
    logic [12:0] v;
    logic allowed;
    logic [3:0] first_arm, second_arm;
    int hits [10][5];
    writer_decode_dispatch_pr191 dut(v, allowed, first_arm, second_arm);
    initial begin
        for (int i = 0; i < 8192; i++) begin
            v = 13'(i);
            #1;
            if (allowed) begin
                if (first_arm > 9 || second_arm > 4)
                    $fatal(1, "invalid projected arm");
                hits[first_arm][second_arm[2:0]]++;
            end
        end
        for (int i = 0; i < 10; i++)
            for (int j = 0; j < 5; j++)
                $display("COUNTS %0d %0d %0d", i, j, hits[i][j]);
        $finish;
    end
endmodule

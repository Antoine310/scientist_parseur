module sampled_nba_paths_tb;
    logic clk_i, rst_ni, early, late, first_data, second_data;
    logic q;
    sampled_nba_paths dut (.*);
    function automatic logic [6:0] pins();
        return {clk_i, rst_ni, early, late, first_data, second_data, q};
    endfunction
    task automatic phase_sample(input int id, phase_id, input logic clk, reset_n, input logic [3:0] controls);
        logic [6:0] old;
        #1;
        old = pins();
        clk_i = clk;
        rst_ni = reset_n;
        {early, late, first_data, second_data} = controls;
        #1;
        $display("NBA_PHASE %0d %0d %02h %02h", id, phase_id, old, pins());
    endtask
    initial begin
        for (int id = 0; id < 32; id++) begin
            clk_i = 0;
            rst_ni = 0;
            {early, late, first_data, second_data} = 4'b1010;
            #1;
            rst_ni = 1;
            #1;
            if (id[4]) begin
                clk_i = 1;
                #1;
                clk_i = 0;
            end
            phase_sample(id, 0, 0, 1, id[3:0]);
            phase_sample(id, 1, 1, 1, id[3:0]);
            phase_sample(id, 2, 0, 1, id[3:0]);
            phase_sample(id, 3, 0, 0, id[3:0]);
            phase_sample(id, 4, 0, 1, id[3:0]);
        end
        $finish;
    end
endmodule

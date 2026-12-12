module prim_count_edges_tb;
  logic clk_i, rst_ni, clr_i, set_i, incr_en_i, decr_en_i, commit_i;
  logic [1:0] set_cnt_i, step_i;
  wire [1:0] cnt_o, cnt_after_commit_o;
  wire err_o;
  prim_count dut (.*);
  task automatic sample(input int id, phase, input logic clk, reset_n);
    logic [3:0] before_pins;
    #1;
    before_pins = {clk_i, rst_ni, dut.err_d, err_o};
    clk_i = clk;
    rst_ni = reset_n;
    #1;
    $display("COUNT_EDGE %0d %0d %b %b %b", id, phase, before_pins,
             {clk_i, rst_ni, dut.err_d, err_o}, cnt_o);
  endtask
  initial begin
    clk_i = 0;
    rst_ni = 1;
    {clr_i,set_i,incr_en_i,decr_en_i,commit_i,set_cnt_i,step_i} = '0;
    #1; rst_ni = 0; #1;
    for (int i = 0; i < 16; i++) begin
      set_i = 1;
      set_cnt_i = i[3:2];
      commit_i = 1;
      sample(i, 0, 0, 1);
      sample(i, 1, 1, 1);
      sample(i, 2, 0, 1);
      set_i = 0;
      incr_en_i = 1;
      step_i = i[1:0];
      sample(i, 3, 1, 1);
      incr_en_i = 0;
      sample(i, 4, 1, 0);
      sample(i, 5, 0, 0);
      sample(i, 6, 1, 0);
      sample(i, 7, 0, 0);
    end
    $finish;
  end
endmodule

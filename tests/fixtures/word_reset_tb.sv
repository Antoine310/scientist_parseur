module word_reset_tb;
  logic clk_i, rst_ni;
  logic [1:0] set_cnt_i;
  wire [1:0] cnt_o, cnt_after_commit_o;
  wire err_o;
  prim_count dut(.clk_i, .rst_ni, .set_cnt_i, .cnt_o, .cnt_after_commit_o, .err_o,
                 .set_i(1'b1), .commit_i(1'b1), .clr_i(1'b0), .incr_en_i(1'b0),
                 .decr_en_i(1'b0), .step_i(2'b0));
  task automatic sample(input int n, input logic reset_n);
    logic [1:0] d0, d1;
    clk_i = 0;
    rst_ni = 1;
    #1;
    d0 = dut.gen_cnts[0].u_cnt_flop.d_i;
    d1 = dut.gen_cnts[1].u_cnt_flop.d_i;
    if (reset_n) clk_i = 1;
    else rst_ni = 0;
    #1;
    $display("WORD %0d %b %b %b %b %b", n, reset_n, d0, d1,
             dut.gen_cnts[0].u_cnt_flop.q_o, dut.gen_cnts[1].u_cnt_flop.q_o);
  endtask
  initial begin
    clk_i = 0;
    rst_ni = 1;
    set_cnt_i = 0;
    #1; rst_ni = 0; #1;
    for (int n = 0; n < 4; n++) begin
      set_cnt_i = n[1:0];
      sample(n, 1);
      sample(n, 0);
    end
    $finish;
  end
endmodule

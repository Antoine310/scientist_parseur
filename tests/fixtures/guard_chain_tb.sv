module guard_chain_tb;
  logic clk, enable, allow, override_i, source, alt;
  wire result;
  guard_chain dut (.*);
  task automatic drive(input logic [4:0] pins);
    {enable, allow, override_i, source, alt} = pins;
    #1;
  endtask
  task automatic sample(input int id, phase);
    $display("EDGE %0d %0d %b %b %b", id, phase, clk,
             {enable, allow, override_i, source, alt}, result);
  endtask
  initial begin
    for (int i = 0; i < 64; i++) begin
      clk = 0;
      drive({4'b0010, i[5]});
      clk = 1;
      #1;
      clk = 0;
      #1;
      drive(i[4:0]);
      sample(i, 0);
      clk = 1;
      #1;
      sample(i, 1);
      clk = 0;
      #1;
      sample(i, 2);
      drive(~i[4:0]);
      sample(i, 3);
      clk = 1;
      #1;
      sample(i, 4);
    end
    $finish;
  end
endmodule

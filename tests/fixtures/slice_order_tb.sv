module slice_order_tb;
  logic clk, a, b;
  logic [3:0] x, y;
  logic [9:4] q;
  slice_order dut(.*);
  initial begin
    clk = 0;
    for (int i=0; i<1024; i++) begin
      {a,b,x,y} = {2'b11,4'ha,4'h5};
      #1; clk = 1; #1; clk = 0;
      {a,b,x,y} = i[9:0];
      #1; $write("ORDER %b %b %b %b %b ", a,b,x,y,q);
      clk = 1; #1; $display("%b", q);
      clk = 0;
    end
    $finish;
  end
endmodule

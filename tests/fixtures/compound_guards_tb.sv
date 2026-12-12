module compound_guards_tb;
  logic clk, a, b, c, d;
  wire q, other;
  compound_guards dut (.*);
  initial begin
    for (int i = 0; i < 32; i++) begin
      clk = 0;
      {a,b,c,d} = {3'b001, i[4]};
      #1; clk = 1; #1; clk = 0;
      {a,b,c,d} = i[3:0];
      #1;
      $write("GUARD %0d %b %b ", i, {a,b,c,d}, q);
      clk = 1;
      #1;
      $display("%b %b", q, other);
    end
    $finish;
  end
endmodule

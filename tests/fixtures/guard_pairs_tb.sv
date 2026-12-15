module guard_pairs_tb;
  logic clk, a, b;
  logic [3:0] d, q;
  guard_pairs dut(.*);
  initial begin
    clk = 0;
    for (int i=0; i<64; i++) begin
      {a,b,d} = i[5:0];
      #1; clk = 1; #1;
      $display("GUARD %b %b %b %b", a,b,d,q[2:1]);
      clk = 0;
    end
    $finish;
  end
endmodule

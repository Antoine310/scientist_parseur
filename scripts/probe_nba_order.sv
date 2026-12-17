// Directed, two-state inputs plus one X test. No processor reachability claim.
module probe_nba_order;
  logic clk = 0, a, b;
  logic [3:0] q;
  always_ff @(posedge clk) begin
    if (a) q <= 4'd3;
    if (b) q <= 4'd7;
  end
  task automatic check(input logic x, y, input logic [3:0] expected);
    a=x; b=y; #1; clk=1; #1;
    if (q !== expected) $fatal(1, "q=%d expected %d", q, expected);
    clk=0; #1;
  endtask
  initial begin
    check(1,0,3);
    check(0,0,3);
    check(1,1,7);
    check(0,0,7);
    check(1,1'bx,3);
    check(0,1,7);
    $display("PASS 6 samples");
  end
endmodule

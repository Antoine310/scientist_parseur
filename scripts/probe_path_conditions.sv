// Reduced two-stage pipeline with independent enables and a shared edge.
module probe_path_conditions;
  logic clk = 0, en1, en2, d;
  logic a, b;
  always_ff @(posedge clk) if (en1) a <= d;
  always_ff @(posedge clk) if (en2) b <= a;
  task automatic sample(input logic first, second, value, want_a, want_b);
    en1 = first; en2 = second; d = value;
    #1; clk = 1; #1;
    if (a !== want_a || b !== want_b) $fatal(1, "unexpected stages");
    clk = 0; #1;
  endtask
  initial begin
    sample(1, 1, 0, 0, 1'bx);
    sample(1, 1, 1, 1, 0);
    sample(1, 0, 0, 0, 0);
    sample(0, 1, 1, 0, 0);
    sample(1, 1, 1, 1, 0);
    sample(0, 1, 0, 1, 1);
    $display("PASS 6 samples");
  end
endmodule

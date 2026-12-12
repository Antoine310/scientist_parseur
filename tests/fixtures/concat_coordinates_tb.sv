module concat_coordinates_tb;
  logic clk;
  logic [5:0] data;
  logic [9:6] q;
  logic [2:1] r;
  concat_coordinates dut(.*);
  initial begin
    clk = 0;
    for (int i=0; i<64; i++) begin
      data = i[5:0];
      #1; clk = 1; #1;
      $display("COPY %b %b %b", data, q, r);
      clk = 0;
    end
    $finish;
  end
endmodule

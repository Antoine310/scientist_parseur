module rq_loop_tb;
  logic [31:0] mask;
  prim_packer dut(.mask_i(mask), .clk_i(1'b0), .rst_ni(1'b1), .valid_i(1'b0), .data_i('0),
                  .ready_i(1'b0), .flush_i(1'b0), .ready_o(), .valid_o(), .data_o(),
                  .mask_o(), .flush_done_o(), .err_o());
  task automatic probe(input logic [31:0] x);
    mask = x;
    #1;
    $display("MASK %0d %0d %0d", mask, dut.inmask_ones, dut.lod_idx);
  endtask
  initial begin
    probe('0);
    probe('1);
    for (int i = 0; i < 32; i++) begin
      probe(32'b1 << i);
      for (int j = 0; j < i; j++) probe((32'b1 << i) | (32'b1 << j));
    end
    $finish;
  end
endmodule

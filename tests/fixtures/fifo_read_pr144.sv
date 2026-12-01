module fifo_read_pr144_child #(
  parameter int unsigned DEPTH = 2
)(
  input logic [31:0] data_i,
  input logic [1:0][31:0] mem_q,
  input logic [0:0] read_pointer_q,
  output logic [31:0] data_o
);
  always_comb begin
    data_o = (DEPTH == 0) ? data_i : mem_q[read_pointer_q];
  end
endmodule

module fifo_read_pr144 (
  input logic [31:0] data_i,
  input logic [1:0][31:0] mem_q,
  input logic [0:0] read_pointer_q,
  output logic [31:0] data_o
);
  localparam logic signed [31:0] FIFO_DEPTH = 2;
  fifo_read_pr144_child #(.DEPTH(FIFO_DEPTH)) dut_i (.*);
endmodule

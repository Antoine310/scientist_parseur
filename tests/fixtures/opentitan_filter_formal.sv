module opentitan_filter_formal #(
  parameter int Cycles = 2,
  parameter bit Mutate = 0,
  localparam int CountWidth = $clog2(Cycles + 1)
) (
  input logic clk,
  input logic reset_n,
  input logic enable,
  input logic sample
);
  localparam logic [CountWidth-1:0] Limit = CountWidth'(Cycles);
  logic output_value;
  logic initialized = 0;
  logic candidate, level;
  logic [CountWidth-1:0] count, next_count;
  logic [Cycles-1:0] bypass_train;

  prim_filter #(.AsyncOn(0), .Cycles(Cycles)) dut (
    .clk_i(clk), .rst_ni(reset_n), .enable_i(enable),
    .filter_i(sample), .filter_o(output_value)
  );

  always_comb begin
    next_count = count;
    if (sample != candidate) next_count = 1;
    else if (count < Limit) next_count = count + 1'b1;
  end

  always_ff @(posedge clk or negedge reset_n) begin
    if (!reset_n) begin
      candidate <= 0;
      count <= Limit;
      level <= 0;
      bypass_train <= '0;
    end else begin
      bypass_train <= {bypass_train[Cycles-2:0], !enable && sample};
      if (!Mutate || enable) begin
        candidate <= sample;
        count <= next_count;
        if (next_count == Limit) level <= sample;
      end
    end
  end

  always @(posedge clk) begin
    initialized <= 1;
    if (!initialized) assume (!reset_n);
    if (initialized) begin
      assert (output_value == (enable ? level : sample));
      if (!Mutate) begin
        assert (dut.stored_value_q == level);
        assert (count >= 1 && count <= Limit);
      end
      cover (reset_n && (&bypass_train) && enable && !sample && output_value);
    end
  end

  for (genvar i = 0; i < Cycles; i++) begin : gen_candidate
    always @(posedge clk) begin
      if (initialized && !Mutate) begin
        if (i < count) assert (dut.stored_vector_q[i] == candidate);
        if (i == count) assert (dut.stored_vector_q[i] != candidate);
      end
    end
  end
endmodule

module guard_chain_miter(input wire clk, enable, allow, override_i, source, alt,
                         output wire result, mismatch, mutant_mismatch);
  guard_chain dut(.clk(clk), .enable(enable), .allow(allow), .override_i(override_i),
                  .source(source), .alt(alt), .result(result));
  reg valid = 0;
  reg expected, mutant;
  always @(posedge clk) begin
    valid <= 1;
    expected <= override_i ? alt : (enable && allow ? !source : result);
    mutant <= enable && allow ? !source : (override_i ? alt : result);
  end
  assign mismatch = valid && (expected != result);
  assign mutant_mismatch = valid && (mutant != result);
endmodule

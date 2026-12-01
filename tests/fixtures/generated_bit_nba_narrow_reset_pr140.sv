module generated_bit_nba_narrow_reset_pr140(
  input logic clk, rst_n,
  input logic [31:0] d,
  output logic [31:0] q
);
  for(genvar i=0;i<32;i++) begin : gen_bits
    if(i==0 || i==2 || i==3) begin : gen_implemented
      always_ff @(posedge clk or negedge rst_n)
        if(!rst_n) q[i] <= 1'b1;
        else q[i] <= d[i];
    end else begin : gen_unimplemented
      assign q[i] = 1'b1;
    end
  end
endmodule

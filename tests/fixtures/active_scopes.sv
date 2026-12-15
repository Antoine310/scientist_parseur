module active_scopes(input logic [3:0] d, output wire [3:0] q);
  for (genvar n = 3; n >= 1; n -= 2) begin : odd
    if (1) begin : live
      wire copy = d[n];
      assign q[n] = copy;
    end else begin : dead
      assign q[n] = 0;
    end
  end
  if (1) begin : even
    for (genvar n = 0; n < 4; n += 2) begin : lane
      wire copy = d[n];
      assign q[n] = copy;
    end
  end
endmodule

module selector #(parameter bit TAG = 0)(input logic d, output logic q);
  if (TAG) begin : tagged_path
    marker chosen(.d(d), .q(q));
  end else begin : direct_path
    bypass pass(.d(d), .q(q));
  end
endmodule

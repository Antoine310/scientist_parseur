module fabric #(parameter bit TAG = 0)(input logic d, output wire [5:0] q);
  pair_lane a(.d(d), .q(q[0]));
  pair_lane b(.d(d), .q(q[1]));
  macro_lane c(.d(d), .q(q[2]));
  selector #(.TAG(TAG)) s(.d(d), .q(q[3]));
  status_bank bank(.d(d), .q(q[4]));
  bypass fixed_path(.d(d), .q(q[5]));
endmodule

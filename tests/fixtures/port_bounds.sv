module lane(input logic [3:1] data, input logic flag, output logic valid);
  assign valid = ^data ^ flag;
endmodule
module port_bounds(input logic [5:0] bus, input logic [2:0] sel, output logic [2:0] out);
  lane a(.data(bus[4:2]), .flag(1'b1), .valid());
  lane b(.data(3'b101), .flag(), .valid(out[2]));
  lane c(.data(bus[3:1]), .flag(bus[sel]), .valid(out[0]));
endmodule

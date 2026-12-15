module rq_packed(input logic [6:0] x, input logic k, output int y, output logic [1:0] row);
  localparam logic [1:0] Initial = 2'b00;
  localparam logic [1:0][1:0] Rows = {2'b11 - Initial, Initial};
  assign y = int'(x);
  assign row = Rows[k];
endmodule

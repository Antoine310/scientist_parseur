package prefix_pr139_pkg;
  typedef enum logic [1:0] { U=2'b00, S=2'b01, H=2'b10, M=2'b11 } priv_t;
  localparam logic [4:0] LOAD=5'b00101, STORE=5'b00111;
  localparam logic [4:0] USER_CALL=5'b01000, MACHINE_CALL=5'b01011;
endpackage
module constant_prefix_mux_pr139 (
  input logic [1:0] mode_i,
  input logic write_i, override_i,
  input prefix_pr139_pkg::priv_t priv_i,
  output logic [5:0] cause_o
);
  import prefix_pr139_pkg::*;
  always_comb begin
    cause_o = 6'd0;
    case (mode_i)
      2'd0: cause_o = {1'b0, write_i ? STORE : LOAD};
      2'd1: cause_o = {1'b0, write_i ? STORE : LOAD};
      2'd2: cause_o = {1'b0, write_i ? STORE : LOAD};
      2'd3: cause_o = {1'b0, priv_i == U ? USER_CALL : MACHINE_CALL};
      default: ;
    endcase
    if (override_i) cause_o = 6'd63;
  end
endmodule

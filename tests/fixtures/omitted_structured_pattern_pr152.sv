package pattern_types;
  typedef enum logic [1:0] {U = 2'b00, S = 2'b01, H = 2'b10, M = 2'b11} level_e;
  typedef struct packed {logic uie, mie, upie, mpie; level_e mpp; logic mprv;} status_t;
endpackage

module omitted_structured_pattern_pr152 (
  input logic [31:0] data_i,
  input logic enable_i,
  output logic [6:0] value_o, refused_o
);
  import pattern_types::*;
  localparam UIE = 0, MIE = 3, UPIE = 4, MPIE = 7, MPP_HI = 12, MPP_LO = 11, MPRV = 17;
  status_t value, rejected;
  always_comb begin
    value = '0;
    if (enable_i) value = '{uie: data_i[UIE], mie: data_i[MIE], upie: data_i[UPIE],
                           mpie: data_i[MPIE], mpp: level_e'(data_i[MPP_HI:MPP_LO]), mprv: data_i[MPRV]};
    rejected = '{uie: data_i[0], mie: data_i[MIE], upie: data_i[UPIE],
                 mpie: data_i[MPIE], mpp: level_e'(data_i[MPP_HI:MPP_LO]), mprv: data_i[MPRV]};
  end
  assign value_o = {value.uie, value.mie, value.upie, value.mpie, value.mpp, value.mprv};
  assign refused_o = rejected;
endmodule

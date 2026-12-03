package omitted_mux_types;
  typedef enum logic [6:0] {LOW = 7'd56, HIGH = 7'd57} pack_e;
  typedef enum logic [1:0] {READ = 2'd0, SET = 2'd2, CLEAR = 2'd3} csr_e;
endpackage

module omitted_enum_mux_pr147 (
  input logic [31:0] addr_i, word_i,
  input logic override_i,
  output logic [2:0] state_o,
  output omitted_mux_types::pack_e pack_a_o, pack_b_o,
  output omitted_mux_types::csr_e set_o, clear_o, refused_o
);
  import omitted_mux_types::*;
  enum logic [2:0] {ALIGNED, OTHER1, OTHER2, MISALIGNED, OVERRIDE} next_state;

  always_comb begin
    next_state = addr_i[1] ? MISALIGNED : ALIGNED;
    if (override_i) next_state = OVERRIDE;
    pack_a_o = word_i[25] ? HIGH : LOW;
    pack_b_o = word_i[25] ? HIGH : LOW;
    set_o = word_i[19:15] == 5'b0 ? READ : SET;
    clear_o = word_i[19:15] == 5'b0 ? READ : CLEAR;
    refused_o = word_i[19:15] === 5'b0 ? READ : CLEAR;
  end
  assign state_o = next_state;
endmodule

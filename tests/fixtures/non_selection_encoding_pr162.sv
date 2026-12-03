package pr162_codes;
    typedef enum logic [2:0] {EA = 3'd5, EB = 3'd2} enum_t;
endpackage

module non_selection_encoding_pr162 (
    input logic select_i,
    output logic [2:0] encoded_o,
    output logic [3:0] wider_o
);
    import pr162_codes::*;
    always_comb begin
        if (select_i) encoded_o = EA;
        else encoded_o = EB;
    end
    assign wider_o = 4'(EA);
endmodule

module non_selection_encoding_pr162_proof (
    input logic select_i,
    output logic good,
    output logic mutant
);
    wire [2:0] encoded;
    wire [3:0] wider;
    non_selection_encoding_pr162 dut (select_i, encoded, wider);
    assign good = encoded == (select_i ? 3'b101 : 3'b010);
    assign mutant = encoded == (select_i ? 3'b100 : 3'b010);
endmodule

module non_selection_resize_pr163 (
    input logic [5:0] unsigned_i,
    input logic signed [4:0] signed_i,
    output logic [9:0] zero_o,
    output logic signed [8:0] sign_o,
    output logic [2:0] low_o,
    output logic [7:0] literal_o,
    output logic [8:0] mixed_o
);
    /* verilator lint_off WIDTH */
    assign zero_o = unsigned_i;
    assign sign_o = signed_i;
    assign low_o = unsigned_i;
    assign literal_o = 3'd5;
    assign mixed_o = signed_i;
    /* verilator lint_on WIDTH */
endmodule

module non_selection_resize_pr163_proof (
    input logic [5:0] unsigned_i,
    input logic signed [4:0] signed_i,
    output logic good,
    output logic mutant,
    output logic select_i
);
    wire [9:0] zero_o;
    wire signed [8:0] sign_o;
    wire [2:0] low_o;
    wire [7:0] literal_o;
    wire [8:0] mixed_o;
    non_selection_resize_pr163 dut (unsigned_i, signed_i, zero_o, sign_o, low_o, literal_o, mixed_o);
    assign select_i = signed_i[4];
    assign good = zero_o == {4'b0, unsigned_i} && sign_o == {{4{signed_i[4]}}, signed_i}
                  && low_o == unsigned_i[2:0] && literal_o == 8'd5;
    assign mutant = sign_o == {4'b0, signed_i};
endmodule

module integral_conversion_chains (
    output logic plain,
    output logic[2:0] narrow,
    output logic signed [7:0] sign_wide,
    output logic [7:0] zero_wide,
    output logic [7:0] signed_to_unsigned
);
    assign plain = 1;
    assign narrow = 32'd29;
    assign sign_wide = 8'(4'shf);
    assign zero_wide = 8'(4'hf);
    assign signed_to_unsigned = 4'shf;
endmodule

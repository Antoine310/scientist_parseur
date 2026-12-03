package pr159_constants;
    localparam logic [3:0] FOUR = 4'b1010;
    localparam logic [31:0] WIDE = 32'hfedcba98;
endpackage

module non_selection_package_pr159 (
    input logic enable,
    output logic [3:0] word,
    output logic [31:0] wide,
    output logic [3:0] rejected
);
    localparam logic [3:0] FOUR = 4'b0110;
    assign wide = pr159_constants::WIDE;
    assign rejected = FOUR;
    always_comb begin
        word = 4'b0011;
        if (enable) word = pr159_constants::FOUR;
    end
endmodule

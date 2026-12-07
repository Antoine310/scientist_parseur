/* verilator lint_off LITENDIAN */
package pr174_types;
    typedef struct packed {logic [0:1][5:3] lane;} holder_t;
endpackage

module non_selection_packed_transfer_pr174 (
    input logic clk_i,
    input logic [0:1][5:3] word_i,
    output logic [0:1][5:3] copy_o, filled_o, sampled_o,
    output pr174_types::holder_t holder_o,
    output logic corner_o
);
    assign copy_o = word_i;
    assign filled_o = '1;
    always_ff @(posedge clk_i) sampled_o <= '0;
    assign holder_o.lane = '0;
    assign corner_o = copy_o[0][5];
endmodule

module non_selection_packed_transfer_pr174_proof (
    input logic select_i,
    input logic [0:1][5:3] word_i,
    output logic good, mutant
);
    wire [0:1][5:3] copy_o, filled_o, sampled_o;
    wire [5:0] holder_o;
    wire corner_o;
    non_selection_packed_transfer_pr174 dut(1'b0, word_i, copy_o, filled_o, sampled_o, holder_o, corner_o);
    assign good = copy_o == word_i && filled_o == 6'd63 && corner_o == word_i[0][5];
    assign mutant = corner_o == (word_i[0][5] ^ select_i);
endmodule
/* verilator lint_on LITENDIAN */

module writer_decode_initial_formal_pr193_proof(
    input logic select_i, prefix_i, step_i, ready_i,
    input logic [7:0] first_i,
    input logic [3:0] second_i,
    output logic good, mutant
);
    logic qualifies;
    wire first_valid = $onehot0(first_i);
    wire second_valid = $onehot0(second_i);
    always_comb begin
        qualifies = 1'b0;
        if (prefix_i && step_i && ready_i) begin
            if (select_i)
                qualifies = second_valid;
            else if (first_valid)
                qualifies = second_valid;
        end
    end
    wire earlier_admissible = ((first_i & (first_i - 8'd1)) == 8'd0) | select_i;
    wire late_admissible = (second_i & (second_i - 4'd1)) == 4'd0;
    assign good = qualifies == (prefix_i & step_i & ready_i & earlier_admissible & late_admissible);
    // The reference checks earlier labels only when that case was evaluated.
    assign mutant = qualifies == (prefix_i & step_i & ready_i & first_valid & second_valid);
endmodule

// Binary FLUSH_WB projection. The oracle restricts the inner dispatch to
// at most one true label and leaves multi-label cases outside the proof.
module writer_nested_case_formal_pr189_proof(
    input logic [4:0] state_i,
    input logic [7:0] labels_i,
    input logic select_i, fetch_i, illegal_i, pending_i, step_i, mode_i,
    output logic good, mutant
);
    logic [7:0] paths;
    always_comb begin
        paths = '0;
        if (state_i == 5'd9 && !select_i && !fetch_i) begin
            if (illegal_i) begin
                paths[0] = step_i && !mode_i;
            end else begin
                case (1'b1)
                    labels_i[0]: paths[1] = step_i && !mode_i;
                    labels_i[1]: paths[2] = step_i && !mode_i;
                    labels_i[2]: paths[3] = 1'b1;
                    labels_i[3]: paths[4] = 1'b1;
                    labels_i[4]: paths[5] = 1'b1;
                    labels_i[6]: begin
                        paths[6] = pending_i;
                        paths[7] = !pending_i;
                    end
                    default: ;
                endcase
            end
        end
    end

    wire base = (state_i == 5'd9) & ~(select_i | fetch_i);
    wire plain = base & ~illegal_i;
    wire step = step_i & ~mode_i;
    wire one_hot_zero = (labels_i & (labels_i - 8'd1)) == 8'd0;
    wire [7:0] expected = {
        plain & labels_i[6] & ~pending_i, plain & labels_i[6] & pending_i,
        plain & labels_i[4], plain & labels_i[3], plain & labels_i[2],
        plain & labels_i[1] & step, plain & labels_i[0] & step, base & illegal_i & step
    };
    assign good = !one_hot_zero || (paths == expected);
    assign mutant = paths[0] == ((state_i == 5'd9) & ~fetch_i & illegal_i & step);
endmodule

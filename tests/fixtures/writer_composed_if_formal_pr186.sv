// Binary local projection of the two DBG_FLUSH paths.
module writer_composed_if_formal_pr186_proof(
    input logic [4:0] state_i,
    input logic select_i, mode_i, trigger_i, ebreak_mode_i, ebreak_i, load_i, request_i,
    output logic good, mutant
);
    logic taken_id, taken_if;
    always_comb begin
        taken_id = 1'b0;
        taken_if = 1'b0;
        if (state_i == 5'd13) begin
            if (!select_i) begin
                if (mode_i | trigger_i | (ebreak_mode_i & ebreak_i) | load_i | request_i)
                    taken_id = 1'b1;
                else
                    taken_if = 1'b1;
            end
        end
    end

    wire disable_debug = ~(mode_i | trigger_i | load_i | request_i) & (~ebreak_mode_i | ~ebreak_i);
    wire outer = (state_i == 5'd13) & ~select_i;
    assign good = taken_id == (outer & ~disable_debug)
               && taken_if == (outer & disable_debug)
               && (taken_id ^ taken_if) == outer;
    assign mutant = taken_id == ((state_i == 5'd13) & ~disable_debug);
endmodule

// Blocking-write precedence for an initial writer and two optional writes.
module writer_local_last_formal_pr196_proof(
    input logic select_i, early_i,
    input logic [4:0] initial_i, early_value_i, late_value_i,
    output logic good, mutant
);
    logic [4:0] result;
    always_comb begin
        result = initial_i;
        if (early_i)
            result = early_value_i;
        if (select_i)
            result = late_value_i;
    end
    wire [4:0] pick_late = {5{select_i}};
    wire [4:0] pick_early = {5{early_i && !select_i}};
    wire [4:0] pick_initial = ~(pick_late | pick_early);
    assign good = result == ((pick_late & late_value_i) | (pick_early & early_value_i)
                            | (pick_initial & initial_i));
    assign mutant = result == (early_i ? early_value_i : (select_i ? late_value_i : initial_i));
endmodule

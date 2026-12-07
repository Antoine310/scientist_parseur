// Four local contradictions cover the eight added pair exclusions.
// The ports are fixed abstract values at the represented reads.
module writer_decode_guards_formal_pr192_proof(
    input logic select_i, step_i, mode_i, force_i, ebreak_i, csr_i,
    input logic instruction_i, xret_i, branch_i,
    output logic good, mutant
);
    wire ready = !select_i;
    wire step_gate = step_i && !mode_i && ready;
    wire ebreak_label = ebreak_i && !force_i;
    wire [3:0] labels = {branch_i, xret_i, ebreak_label, instruction_i};
    wire domain = $onehot0(labels);
    wire def = labels == 4'b0000;
    wire early_debug = ebreak_i && mode_i;
    wire early_forced = ebreak_i && !mode_i && force_i;
    wire early_normal = ebreak_i && !mode_i && !force_i;
    wire early_not_ready = csr_i && !ready;
    assign good = !(early_debug && step_gate && (ebreak_label || branch_i || def))
               && !(early_forced && step_gate && ebreak_label)
               && !(early_normal && step_gate && domain && (branch_i || def))
               && !(early_not_ready && step_gate && (branch_i || def));
    assign mutant = !(early_not_ready && step_i && !mode_i && (branch_i || def));
endmodule

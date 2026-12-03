// Binary projection of the five local path conditions, with independent
// values at the control sites. CPU reachability is outside the fixture.
module writer_if_chain_formal_pr185_proof(
    input logic [4:0] state_i,
    input logic select_i, sleep_wake_i, sleep_debug_i, branch_i, fetch_fail_i,
    input logic flush_error_i, ex_valid_i,
    output logic good, mutant
);
    logic [4:0] paths;
    always_comb begin
        paths = '0;
        case (state_i)
            5'd2:
                if (sleep_wake_i)
                    if (sleep_debug_i)
                        paths[0] = 1'b1;
                    else
                        paths[1] = 1'b1;
            5'd5:
                if (!branch_i)
                    if (select_i)
                        paths[2] = 1'b1;
                    else if (fetch_fail_i)
                        paths[3] = 1'b1;
            5'd8:
                if (!flush_error_i && ex_valid_i)
                    paths[4] = 1'b1;
            default: ;
        endcase
    end

    wire [4:0] expected = {
        (state_i == 5'd8) & ~flush_error_i & ex_valid_i,
        (state_i == 5'd5) & ~(branch_i | select_i) & fetch_fail_i,
        (state_i == 5'd5) & ~branch_i & select_i,
        (state_i == 5'd2) & sleep_wake_i & ~sleep_debug_i,
        (state_i == 5'd2) & sleep_wake_i & sleep_debug_i
    };
    assign good = paths == expected && !(paths[0] && paths[1]) && !(paths[2] && paths[3]);
    // The mutant permits the fetch-failure path even when data error wins.
    assign mutant = paths[3] == ((state_i == 5'd5) & ~branch_i & fetch_fail_i);
endmodule

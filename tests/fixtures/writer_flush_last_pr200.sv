module writer_flush_last_pr200_proof (
    input wire select_i, data_error, fetch_error, illegal, pending, step, mode,
    input wire [7:0] labels,
    output wire good, mutant
);
    // Blocking writes deliberately keep the prefix and later assignment distinct.
    function automatic [8:0] ordered_result(input logic data_fault);
        logic [4:0] state;
        logic [3:0] site;
        state = 9;
        site = 0;
        state = 5;
        if (!(data_fault || fetch_error)) begin
            if (illegal) begin
                if (step && !mode) begin site = 1; state = 12; end
            end else case (1'b1)
                labels[0]: if (step && !mode) begin site = 2; state = 12; end
                labels[1]: if (step && !mode) begin site = 3; state = 12; end
                labels[2]: begin site = 4; state = 10; end
                labels[3]: begin site = 5; state = 10; end
                labels[4]: begin site = 6; state = 10; end
                labels[6]: begin
                    site = pending ? 7 : 8;
                    state = pending ? 12 : 3;
                end
                default: ;
            endcase
        end
        ordered_result = {site, state};
    endfunction

    wire [3:0] expected_site = (data_error || fetch_error) ? 0
        : illegal ? ((step && !mode) ? 1 : 0)
        : labels == 8'h01 && step && !mode ? 2
        : labels == 8'h02 && step && !mode ? 3
        : labels == 8'h04 ? 4
        : labels == 8'h08 ? 5
        : labels == 8'h10 ? 6
        : labels == 8'h40 ? (pending ? 7 : 8) : 0;
    wire [4:0] expected_state = expected_site == 0 ? 5
        : expected_site == 8 ? 3 : (expected_site inside {4, 5, 6}) ? 10 : 12;
    wire admissible = data_error || fetch_error || illegal || ((labels & (labels - 8'd1)) == 0);
    assign good = !admissible || ordered_result(data_error) == {expected_site, expected_state};
    assign mutant = !admissible || ordered_result(data_error && !select_i) == {expected_site, expected_state};
endmodule

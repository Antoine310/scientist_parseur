module forwarding_priority_pr223 #(parameter MUTATE_PRIORITY = 0)(
    input wire [9:0] vector,
    output wire [5:0] observed,
    output wire match
);
    forwarding_probe_pr223 dut(.vector(vector), .selected(observed));
    wire [2:0] hit_wb = vector[6:4] & {3{vector[0]}};
    wire [2:0] hit_ex = vector[9:7] & {3{vector[1]}};
    wire [2:0] override_en = {vector[3] && !vector[2], vector[2], vector[2]};
    wire [2:0] select_ex = hit_ex & ~(MUTATE_PRIORITY ? hit_wb : 3'b000);
    wire [2:0] select_wb = hit_wb & ~(MUTATE_PRIORITY ? 3'b000 : hit_ex);
    wire [5:0] reference;
    for (genvar port = 0; port < 3; port++) begin : sources
        assign reference[2*port +: 2] = {(select_wb[port] && !override_en[port]),
                                        ((select_ex[port] && !override_en[port]) ||
                                         (override_en[port] && port != 1))};
    end
    assign match = observed == reference;
endmodule

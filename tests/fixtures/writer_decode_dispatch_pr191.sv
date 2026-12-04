// Binary projection of the two dispatchers. The input values remain fixed.
module writer_decode_dispatch_pr191(
    input logic [12:0] v,
    output logic allowed,
    output logic [3:0] first_arm, second_arm
);
    wire [7:0] first_labels = {v[9], v[8], |v[7:5], v[4:0]};
    wire [3:0] second_labels = {v[12], |v[6:5], ~v[11] & v[1], v[10] | v[3]};
    always_comb begin
        first_arm = 4'd0;  // default
        if (v[10])
            first_arm = 4'd9;  // illegal path bypasses the first case
        else
            case (1'b1)
                first_labels[0]: first_arm = 4'd1;
                first_labels[1]: first_arm = 4'd2;
                first_labels[2]: first_arm = 4'd3;
                first_labels[3]: first_arm = 4'd4;
                first_labels[4]: first_arm = 4'd5;
                first_labels[5]: first_arm = 4'd6;
                first_labels[6]: first_arm = 4'd7;
                first_labels[7]: first_arm = 4'd8;
                default: ;
            endcase
        second_arm = 4'd0;
        case (1'b1)
            second_labels[0]: second_arm = 4'd1;
            second_labels[1]: second_arm = 4'd2;
            second_labels[2]: second_arm = 4'd3;
            second_labels[3]: second_arm = 4'd4;
            default: ;
        endcase
    end
    assign allowed = (v[10] || $onehot0(first_labels)) && $onehot0(second_labels);
endmodule

module writer_decode_dispatch_pr191_proof(
    input logic select_i,
    input logic [11:0] atom,
    output logic good, mutant
);
    wire [12:0] v = {atom[11:3], select_i, atom[2:0]};
    wire blocked_early = atom[9];
    wire [7:0] early = {atom[8:7], |atom[6:4], atom[3], select_i, atom[2:0]};
    wire [3:0] late = {atom[11], atom[5] || atom[4], atom[1] && !atom[10], blocked_early || select_i};
    wire condition = (blocked_early || ((early & (early - 8'd1)) == 8'd0))
                     && ((late & (late - 4'd1)) == 4'd0);
    logic accepted;
    logic [3:0] first_arm, second_arm;
    writer_decode_dispatch_pr191 dut(v, accepted, first_arm, second_arm);
    logic [3:0] expected_first, expected_second;
    always_comb begin
        expected_first = 0;
        for (int i = 0; i < 8; i++)
            if (early[i]) expected_first = 4'(i + 1);
        if (blocked_early) expected_first = 4'd9;
        expected_second = 0;
        for (int i = 0; i < 4; i++)
            if (late[i]) expected_second = 4'(i + 1);
    end
    assign good = accepted == condition
                  && (!condition || (first_arm == expected_first && second_arm == expected_second));
    // Removing ecall from the first label of the second dispatcher is observable.
    assign mutant = !condition || !select_i || blocked_early || second_arm != 4'd1;
endmodule

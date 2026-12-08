module lsu_split_formal_pr235 #(parameter MUTATE_FIRST_BYTE = 0, ALLOW_OVERLAP = 0, ALL_OFFSETS = 0)(
    input wire clk, rst_n, advance, join_beat,
    input wire [31:0] noise
);
    localparam FIRST_GRANT = 3'd0, FIRST_RESPONSE = 3'd1, SECOND_GRANT = 3'd2, SECOND_RESPONSE = 3'd3, FINISH = 3'd4;
    (* anyconst *) reg [31:0] first_word, second_word;
    (* anyconst *) reg [1:0] profile, symbolic_offset;
    wire [1:0] offset = ALL_OFFSETS ? symbolic_offset : 2'd3;
    reg [2:0] phase;
    reg waited, overlapped;
    wire req = phase <= SECOND_GRANT;
    wire second = phase == FIRST_RESPONSE || phase == SECOND_GRANT;
    wire simultaneous = ALLOW_OVERLAP && join_beat && phase == FIRST_RESPONSE && advance;
    wire grant = advance && (phase == FIRST_GRANT || phase == SECOND_GRANT || simultaneous);
    wire response = advance && (phase == FIRST_RESPONSE || phase == SECOND_RESPONSE);
    wire [31:0] rdata = response ? (phase == FIRST_RESPONSE ? first_word : second_word) : noise;
    wire [1:0] size = profile == 0 ? 2'd0 : 2'd1;
    wire [1:0] sign_extension = profile == 2 ? 2'd0 : 2'd1;
    wire obi_req;
    wire [31:0] lsu_value, buffered;
    wire [1:0] pending, saved_size, saved_offset, saved_sign;
    wire saved_store;
    lsu_split_probe_pr235 dut(
        .clk(clk), .rst_n(rst_n), .req(req), .second(second), .grant(grant), .response(response),
        .size(size), .sign_extension(sign_extension), .offset(offset), .rdata(rdata), .obi_req(obi_req),
        .lsu_value(lsu_value), .buffered(buffered), .pending(pending),
        .saved_size(saved_size), .saved_offset(saved_offset), .saved_sign(saved_sign), .saved_store(saved_store)
    );

    wire [63:0] bytes = {second_word, MUTATE_FIRST_BYTE ? second_word : first_word};
    wire [31:0] word_at_offset = bytes[8*offset +: 32];
    wire [15:0] half = word_at_offset[15:0];
    wire [31:0] expected = profile == 0 ? word_at_offset :
                            profile == 1 ? {{16{half[15]}}, half} : {16'b0, half};
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            phase <= FIRST_GRANT;
            waited <= 0;
            overlapped <= 0;
        end else begin
            if (phase < FINISH && advance)
                phase <= simultaneous ? SECOND_RESPONSE : phase + 1'b1;
            if (simultaneous)
                overlapped <= 1;
            if (phase == SECOND_RESPONSE && !advance)
                waited <= 1;
        end
    end

    reg previous = 0;
    initial assume(!rst_n);
    always @($global_clock) begin
        previous <= 1;
        assume(profile < 3);
        assume(offset != 0 && (profile == 0 || offset == 3));
        if (previous && rst_n != $past(rst_n))
            assume(clk == $past(clk));
        if (previous && rst_n) begin
            assert(phase <= FINISH);
            assert(pending == ((phase == FIRST_RESPONSE || phase == SECOND_RESPONSE) ? 2'd1 : 2'd0));
            if (phase != FIRST_GRANT) begin
                assert(saved_size == size && saved_offset == offset && saved_sign == sign_extension && !saved_store);
            end
            if (grant)
                assert(obi_req);
            if (phase == SECOND_GRANT || phase == SECOND_RESPONSE)
                assert(buffered == first_word);
            if (phase == SECOND_RESPONSE && response) begin
                assert(lsu_value == expected);
                cover(profile == 0 && offset == 3 && waited && lsu_value != 0 && (!ALLOW_OVERLAP || overlapped));
                if (ALL_OFFSETS) begin
                    cover(profile == 0 && offset == 1 && waited && lsu_value != 0 && overlapped);
                    cover(profile == 0 && offset == 2 && waited && lsu_value != 0 && overlapped);
                end
                cover(profile == 1 && waited && half[15] && (!ALLOW_OVERLAP || overlapped));
                cover(profile == 2 && waited && half[15] && (!ALLOW_OVERLAP || overlapped));
            end
        end
    end
endmodule

module lsu_split_formal_pr235_mutant(input wire clk, rst_n, advance, input wire [31:0] noise);
    lsu_split_formal_pr235 #(1) altered(.clk(clk), .rst_n(rst_n), .advance(advance), .join_beat(1'b0), .noise(noise));
endmodule

module lsu_split_formal_pr235_overlap #(parameter MUTATE_FIRST_BYTE = 0)(
    input wire clk, rst_n, advance, join_beat,
    input wire [31:0] noise
);
    lsu_split_formal_pr235 #(MUTATE_FIRST_BYTE, 1) properties(
        .clk(clk), .rst_n(rst_n), .advance(advance), .join_beat(join_beat), .noise(noise)
    );
endmodule

module lsu_split_formal_pr235_overlap_mutant(input wire clk, rst_n, advance, input wire [31:0] noise);
    lsu_split_formal_pr235_overlap #(1) altered(
        .clk(clk), .rst_n(rst_n), .advance(advance), .join_beat(1'b1), .noise(noise)
    );
endmodule

module lsu_split_formal_pr235_offsets #(parameter MUTATE_FIRST_BYTE = 0)(
    input wire clk, rst_n, advance, join_beat,
    input wire [31:0] noise
);
    lsu_split_formal_pr235 #(MUTATE_FIRST_BYTE, 1, 1) properties(
        .clk(clk), .rst_n(rst_n), .advance(advance), .join_beat(join_beat), .noise(noise)
    );
endmodule

module lsu_split_formal_pr235_offsets_mutant(input wire clk, rst_n, advance, input wire [31:0] noise);
    lsu_split_formal_pr235_offsets #(1) altered(
        .clk(clk), .rst_n(rst_n), .advance(advance), .join_beat(1'b1), .noise(noise)
    );
endmodule

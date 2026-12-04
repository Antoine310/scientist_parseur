module register_file_formal_pr220 #(parameter MUTATE_PRIORITY = 0)(
    input wire clk, rst_n, scan, we_a, we_b,
    input wire [5:0] wa, wb,
    input wire [31:0] da, db
);
    (* anyconst *) reg [5:0] ra, rb, rc;
    wire [287:0] reads;
    register_file_probe_pr220 dut(
        .clk(clk), .rst_n(rst_n), .scan(scan), .we_a(we_a), .we_b(we_b),
        .wa(wa), .wb(wb), .ra(ra), .rb(rb), .rc(rc), .da(da), .db(db), .reads(reads)
    );

    wire [17:0] addresses = {rc, rb, ra};
    wire [31:0] integer_c = reads[95:64];
    wire [31:0] fp_c = reads[191:160];
    wire [31:0] zfinx_c = reads[287:256];
    reg previous = 0;
    initial assume(!rst_n);
    always @($global_clock) begin
        previous <= 1;
        if (previous) begin
            if (rst_n != $past(rst_n))
                assume(clk == $past(clk));
            if (rst_n && $past(rst_n) && clk && !$past(clk)) begin
                cover($past(we_a && we_b && wa == rc && wb == rc && da != db) &&
                      rc > 0 && rc < 32 && integer_c == $past(db));
                cover($past(we_b && wb == rc && db != 0) && rc == 32 &&
                      fp_c == $past(db) && integer_c == 0 && zfinx_c == 0);
                cover($past(we_a && we_b && wa == 0 && wb == 0 && da != 0 && db != 0) &&
                      rc == 0 && integer_c == 0 && fp_c == 0 && zfinx_c == 0);
            end
        end
    end

    for (genvar profile = 0; profile < 3; profile = profile + 1) begin : profiles
        for (genvar port = 0; port < 3; port = port + 1) begin : ports
            wire [5:0] address = addresses[port*6 +: 6];
            wire accessible = address != 0 && (address < 32 || profile == 1);
            wire hit_a = accessible && we_a && wa == address;
            wire hit_b = accessible && we_b && wb == address;
            wire [31:0] actual = reads[(profile*3+port)*32 +: 32];
            reg [31:0] model;

            // Independent one-word model. In the mutant A wins only on an equal-address collision.
            wire take_a = hit_a && (!hit_b || MUTATE_PRIORITY);
            wire take_b = hit_b && !take_a;
            always @(posedge clk or negedge rst_n) begin
                if (!rst_n)
                    model <= 0;
                else
                    model <= ({32{take_a}} & da) | ({32{take_b}} & db) |
                             ({32{!hit_a && !hit_b}} & model);
            end
            always @($global_clock) begin
                if (previous)
                    assert(actual == (accessible ? model : 0));
            end
        end
    end
endmodule

module register_file_formal_pr220_mutant(
    input wire clk, rst_n, scan, we_a, we_b,
    input wire [5:0] wa, wb,
    input wire [31:0] da, db
);
    register_file_formal_pr220 #(1) check_mutant(
        .clk(clk), .rst_n(rst_n), .scan(scan), .we_a(we_a), .we_b(we_b),
        .wa(wa), .wb(wb), .da(da), .db(db)
    );
endmodule

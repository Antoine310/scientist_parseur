module opentitan_arbiter_formal #(
    parameter int N = 3,
    parameter bit Mutate = 0
) (
    input logic clk,
    input logic reset_n,
    input logic ready,
    input logic [N-1:0] req,
    input logic [7:0] lanes[N]
);
    localparam int IW = $clog2(N);
    logic valid;
    logic [N-1:0] grant;
    logic [IW-1:0] idx;
    logic [7:0] payload;

    prim_arbiter_ppc #(.N(N), .DW(8)) dut (
        .clk_i(clk), .rst_ni(reset_n), .req_chk_i(1'b1),
        .req_i(req), .data_i(lanes), .gnt_o(grant), .idx_o(idx),
        .valid_o(valid), .data_o(payload), .ready_i(ready)
    );

    logic [IW-1:0] cursor;
    logic [IW-1:0] selected;
    logic found;
    logic [N-1:0] suffix;

    always_comb begin
        found = 0;
        selected = '0;
        for (int delta = 0; delta < N; delta++) begin
            int port_num;
            port_num = (int'(cursor) + delta) % N;
            if (!found && req[port_num]) begin
                found = 1;
                selected = IW'(port_num);
            end
        end
        for (int i = 0; i < N; i++)
            suffix[i] = i >= int'(cursor);
    end

    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n)
            cursor <= '0;
        else if (found)
            cursor <= (ready && !Mutate) ? IW'((int'(selected) + 1) % N) : selected;
    end

    logic history = 0;
    always @(posedge clk) begin
        if (!history)
            assume (!reset_n);
        history <= 1;
        if (history && reset_n) begin
            assert (int'(cursor) < N);
            assert (dut.gen_normal_case.mask == suffix ||
                    (cursor == 0 && dut.gen_normal_case.mask == 0));
            assert (valid == found);
            assert (grant == ((found && ready) ? (N'(1) << selected) : N'(0)));
            if (found) begin
                assert (idx == selected);
                assert (payload == lanes[selected]);
            end
            if ($past(reset_n && valid && !ready) && req[$past(idx)]) begin
                assert (valid && idx == $past(idx));
            end
            cover ($past(reset_n && valid && !ready) && ready && idx == $past(idx) &&
                   req[0] && !$past(req[0]) && idx != 0);
        end
    end
endmodule

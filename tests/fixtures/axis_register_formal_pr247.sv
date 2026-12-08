// The FIFO oracle uses only port handshakes and a two-entry queue.
module axis_register_formal_pr247 #(
    parameter CORRUPT_ORACLE = 0
) (
    input wire clk, rst,
    input wire src_valid, sink_ready,
    input wire [15:0] src_data,
    input wire [1:0] src_keep,
    input wire src_last,
    input wire [1:0] src_id, src_dest, src_user
);
    wire src_ready, sink_valid;
    wire [15:0] sink_data;
    wire [1:0] sink_keep;
    wire sink_last;
    wire [1:0] sink_id, sink_dest, sink_user;

    axis_register #(
        .REG_TYPE(2), .DATA_WIDTH(16), .KEEP_ENABLE(1), .KEEP_WIDTH(2),
        .LAST_ENABLE(1), .ID_ENABLE(1), .ID_WIDTH(2),
        .DEST_ENABLE(1), .DEST_WIDTH(2), .USER_ENABLE(1), .USER_WIDTH(2)
    ) dut (
        .clk(clk), .rst(rst),
        .s_axis_tvalid(src_valid), .s_axis_tready(src_ready), .s_axis_tdata(src_data),
        .s_axis_tkeep(src_keep), .s_axis_tlast(src_last), .s_axis_tid(src_id),
        .s_axis_tdest(src_dest), .s_axis_tuser(src_user),
        .m_axis_tvalid(sink_valid), .m_axis_tready(sink_ready), .m_axis_tdata(sink_data),
        .m_axis_tkeep(sink_keep), .m_axis_tlast(sink_last), .m_axis_tid(sink_id),
        .m_axis_tdest(sink_dest), .m_axis_tuser(sink_user)
    );

    wire [24:0] input_beat = {src_data, src_keep, src_last, src_id, src_dest, src_user};
    wire [24:0] output_beat = {sink_data, sink_keep, sink_last, sink_id, sink_dest, sink_user};
    wire [24:0] wanted_beat = input_beat ^ CORRUPT_ORACLE[0];
    wire enqueue = src_ready && src_valid;
    wire dequeue = sink_ready && sink_valid;
    reg [24:0] front, back;
    reg [1:0] occupancy;
    reg started = 0;
    reg was_full = 0;

    always @(posedge clk) begin
        started <= 1;
        if (!started)
            assume(rst);
        if (rst) begin
            occupancy <= 0;
            was_full <= 0;
        end else begin
            if ($past(started && !rst && src_valid && !src_ready)) begin
                assume(src_valid);
                assume(input_beat == $past(input_beat));
            end

            assert(occupancy <= 2);
            assert(sink_valid == (occupancy != 0));
            if (sink_valid)
                assert(output_beat == front);
            if (enqueue && !dequeue)
                assert(occupancy < 2);
            if ($past(started && !rst && sink_valid && !sink_ready)) begin
                assert(sink_valid);
                assert(output_beat == $past(output_beat));
            end

            case ({enqueue, dequeue})
                2'b10: begin
                    occupancy <= occupancy + 1;
                    if (occupancy == 0) front <= wanted_beat;
                    else back <= wanted_beat;
                end
                2'b01: begin
                    occupancy <= occupancy - 1;
                    front <= back;
                end
                2'b11: begin
                    if (occupancy == 1) front <= wanted_beat;
                    else begin
                        front <= back;
                        back <= wanted_beat;
                    end
                end
                default: begin end
            endcase

            was_full <= was_full || occupancy == 2;
            cover(occupancy == 2 && !sink_ready && front != back);
            cover(was_full && occupancy == 0);
            cover(enqueue && dequeue && occupancy == 1 && input_beat != output_beat);
        end
    end
endmodule

module axis_register_bad_oracle_pr247(
    input wire clk, rst, src_valid, sink_ready,
    input wire [15:0] src_data,
    input wire [1:0] src_keep,
    input wire src_last,
    input wire [1:0] src_id, src_dest, src_user
);
    axis_register_formal_pr247 #(.CORRUPT_ORACLE(1)) test (.*);
endmodule

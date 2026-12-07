module cv32e40p_irq_properties_pr209 #(parameter MUTATION = 0) (
    input wire clk, rst_n, irq_sec_i, m_ie_i, u_ie_i,
    input wire [1:0] priv,
    input wire [31:0] irq_i, mie
);
    localparam [31:0] IRQ_MASK = 32'hffff0888;
    wire [31:0] mip;
    wire req, wake, secure;
    wire [4:0] id;
    cv32e40p_irq_probe_pr209 dut (clk, rst_n, irq_sec_i, m_ie_i, u_ie_i, priv,
                                 irq_i, mie, mip, req, wake, secure, id);

    wire [31:0] eligible = mip & mie;
    reg [4:0] highest;
    always @* begin
        highest = 7;
        if (eligible[3]) highest = 3;
        if (eligible[11]) highest = 11;
        for (integer line = 16; line < 32; line = line + 1)
            if (eligible[line]) highest = line[4:0];
    end
    wire checked_req = MUTATION == 1 ? |eligible : req;
    wire [4:0] checked_id = MUTATION == 2 && eligible[3] && eligible[7] && (eligible & ~32'h88) == 0 ? 7 : id;

    reg valid_previous_step = 0;
    initial assume(!rst_n);
    always @($global_clock) begin
        valid_previous_step <= 1;
        if (valid_previous_step) begin
            if (rst_n != $past(rst_n))
                assume(clk == $past(clk));
            if (!rst_n) begin
                assert(mip == 0);
                assert(secure == 0);
            end else if (clk && !$past(clk)) begin
                assert(mip == ($past(irq_i) & IRQ_MASK));
                assert(secure == $past(irq_sec_i));
            end else begin
                assert(mip == $past(mip));
                assert(secure == $past(secure));
            end
            assert((mip & ~IRQ_MASK) == 0);
            assert(checked_req == (m_ie_i && |eligible));
            assert(wake == |(irq_i & mie));
            if (|eligible) assert(checked_id == highest);
            cover(rst_n && eligible[11] && !m_ie_i && !req);
            cover(rst_n && m_ie_i && eligible[11] && eligible[31] && req && id == 31);
            cover(rst_n && !clk && !$past(clk) && mip == 0 && wake && ((irq_i & mie) & IRQ_MASK) == 0);
        end
    end
endmodule

module cv32e40p_irq_properties_pr209_mask (
    input wire clk, rst_n, irq_sec_i, m_ie_i, u_ie_i,
    input wire [1:0] priv,
    input wire [31:0] irq_i, mie
);
    cv32e40p_irq_properties_pr209 #(1) check_mask (clk, rst_n, irq_sec_i, m_ie_i, u_ie_i, priv, irq_i, mie);
endmodule

module cv32e40p_irq_properties_pr209_priority (
    input wire clk, rst_n, irq_sec_i, m_ie_i, u_ie_i,
    input wire [1:0] priv,
    input wire [31:0] irq_i, mie
);
    cv32e40p_irq_properties_pr209 #(2) check_priority (clk, rst_n, irq_sec_i, m_ie_i, u_ie_i, priv, irq_i, mie);
endmodule

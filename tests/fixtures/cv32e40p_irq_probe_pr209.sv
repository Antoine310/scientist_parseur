module cv32e40p_irq_probe_pr209 (
    input wire clk, rst_n, irq_sec_i, m_ie_i, u_ie_i,
    input wire [1:0] priv,
    input wire [31:0] irq_i, mie,
    output wire [31:0] mip,
    output wire req, wake, secure,
    output wire [4:0] id
);
    cv32e40p_int_controller #(.PULP_SECURE(0)) dut (
        .clk(clk), .rst_n(rst_n), .irq_i(irq_i), .irq_sec_i(irq_sec_i),
        .mie_bypass_i(mie), .m_ie_i(m_ie_i), .u_ie_i(u_ie_i),
        .current_priv_lvl_i(cv32e40p_pkg::PrivLvl_t'(priv)),
        .mip_o(mip), .irq_req_ctrl_o(req), .irq_wu_ctrl_o(wake),
        .irq_sec_ctrl_o(secure), .irq_id_ctrl_o(id)
    );
endmodule

`include "axi/typedef.svh"

module cva6_boot_signature;
    timeunit 1ns;
    timeprecision 1ps;

    localparam config_pkg::cva6_cfg_t CFG = build_config_pkg::build_config(cva6_config_pkg::cva6_cfg);
    typedef logic [CFG.AxiAddrWidth-1:0] addr_t;
    typedef logic [CFG.AxiDataWidth-1:0] data_t;
    typedef logic [CFG.AxiIdWidth-1:0] id_t;
    typedef logic [CFG.AxiUserWidth-1:0] user_t;
    typedef logic [CFG.AxiDataWidth/8-1:0] strb_t;
    `AXI_TYPEDEF_ALL(bus, addr_t, id_t, data_t, strb_t, user_t)

    localparam addr_t BOOT = 64'h8000_0000;
    logic clk = 0, reset_n = 0;
    always #1 clk = ~clk;
    bus_req_t req;
    bus_resp_t resp;

    cva6 #(
        .CVA6Cfg(CFG),
        .axi_ar_chan_t(bus_ar_chan_t), .axi_aw_chan_t(bus_aw_chan_t), .axi_w_chan_t(bus_w_chan_t),
        .b_chan_t(bus_b_chan_t), .r_chan_t(bus_r_chan_t), .noc_req_t(bus_req_t), .noc_resp_t(bus_resp_t)
    ) dut (
        .clk_i(clk), .rst_ni(reset_n), .boot_addr_i(BOOT), .hart_id_i('0),
        .irq_i('0), .ipi_i(1'b0), .time_irq_i(1'b0), .debug_req_i(1'b0),
        .rvfi_probes_o(), .cvxif_req_o(), .cvxif_resp_i('0), .noc_req_o(req), .noc_resp_i(resp)
    );

    logic [31:0] rom[256];
    logic [63:0] data_memory[32];
    string image;
    int data_latency = 1, fetch_gap = 0, r_ready_at;
    addr_t signature_address = 64'h40;
    data_t r_payload;
    int cycle = 0, write_cycle = -1;
    logic pending_r = 0, pending_aw = 0, pending_w = 0, pending_b = 0;
    addr_t r_addr, r_origin;
    id_t r_id;
    logic [7:0] r_len, r_index;
    logic [2:0] r_size;
    logic [1:0] r_burst;
    bus_aw_chan_t aw;
    bus_w_chan_t w;

    function automatic data_t read_word(addr_t address);
        addr_t aligned = address & ~64'h7;
        int word_index;
        if (aligned < 256)
            return data_memory[int'(aligned >> 3)];
        if (aligned < BOOT || aligned >= BOOT + 1024)
            return '0;
        word_index = int'((aligned - BOOT) >> 2);
        return {rom[word_index+1], rom[word_index]};
    endfunction

    function automatic addr_t next_read(addr_t address, addr_t origin, logic [7:0] length,
                                        logic [2:0] size, logic [1:0] burst);
        addr_t step_size = 64'd1 << size;
        addr_t mask = ((addr_t'(length) + 1) << size) - 1;
        if (burst == 2'b10)
            return (origin & ~mask) | ((address + step_size) & mask);
        return address + step_size;
    endfunction

    always_comb begin
        resp = '0;
        resp.ar_ready = !pending_r;
        resp.r_valid = pending_r && cycle >= r_ready_at;
        resp.r.id = r_id;
        resp.r.data = r_payload;
        resp.r.last = r_len == r_index;
        resp.aw_ready = !pending_aw && !pending_b;
        resp.w_ready = !pending_w && !pending_b;
        resp.b_valid = pending_b;
        resp.b.id = aw.id;
    end

    initial begin
        if (!$value$plusargs("image=%s", image))
            $fatal(1, "Missing program image");
        $readmemh(image, rom);
        if ($value$plusargs("data_latency=%d", data_latency) && (data_latency < 1 || data_latency > 256))
            $fatal(1, "Data read delay outside bench contract");
        if ($value$plusargs("fetch_gap=%d", fetch_gap) && (fetch_gap < 0 || fetch_gap > 16))
            $fatal(1, "Fetch gap outside bench contract");
        if ($value$plusargs("signature_address=%h", signature_address) && signature_address >= 256)
            $fatal(1, "Signature address outside bench memory");
        foreach (data_memory[i])
            data_memory[i] = '0;
        repeat (8) @(negedge clk);
        reset_n = 1;
    end

    always @(posedge clk) begin
        if (reset_n) begin
            cycle <= cycle + 1;
            if (req.ar_valid && resp.ar_ready) begin
                if (req.ar.burst != 2'b01 && req.ar.burst != 2'b10)
                    $fatal(1, "Read burst outside bench contract");
                if (req.ar.size > 3 || req.ar.len > 15)
                    $fatal(1, "Read size outside bench contract");
                pending_r <= 1;
                r_addr <= req.ar.addr;
                r_payload <= read_word(req.ar.addr);
                r_ready_at <= cycle + (req.ar.addr < 256 ? data_latency : 1);
                r_origin <= req.ar.addr;
                r_id <= req.ar.id;
                r_len <= req.ar.len;
                r_index <= 0;
                r_size <= req.ar.size;
                r_burst <= req.ar.burst;
                $display("BOOT_AR %0d %h %h %h %h %h", cycle, req.ar.addr, req.ar.id,
                         req.ar.len, req.ar.size, req.ar.burst);
            end
            if (resp.r_valid && req.r_ready) begin
                $display("BOOT_R %0d %h %h %h %h", cycle, r_addr, r_id, resp.r.data, resp.r.last);
                if (resp.r.last)
                    pending_r <= 0;
                else begin
                    r_addr <= next_read(r_addr, r_origin, r_len, r_size, r_burst);
                    r_payload <= read_word(next_read(r_addr, r_origin, r_len, r_size, r_burst));
                    r_index <= r_index + 1;
                    r_ready_at <= cycle + 1 + fetch_gap;
                end
            end
            if (req.aw_valid && resp.aw_ready) begin
                aw <= req.aw;
                pending_aw <= 1;
                $display("BOOT_AW %0d %h %h %h %h", cycle, req.aw.addr, req.aw.id, req.aw.len, req.aw.size);
            end
            if (req.w_valid && resp.w_ready) begin
                w <= req.w;
                pending_w <= 1;
                $display("BOOT_W %0d %h %h %h", cycle, req.w.data, req.w.strb, req.w.last);
            end
            if (pending_aw && pending_w && !pending_b) begin
                if (aw.len != 0 || !w.last || aw.addr >= 256)
                    $fatal(1, "Write outside bench contract");
                for (int lane = 0; lane < 8; lane++)
                    if (w.strb[lane])
                        data_memory[int'(aw.addr >> 3)][8*lane +: 8] <= w.data[8*lane +: 8];
                pending_b <= 1;
                pending_aw <= 0;
                pending_w <= 0;
            end
            if (resp.b_valid && req.b_ready) begin
                $display("BOOT_B %0d %h", cycle, resp.b.id);
                if (write_cycle != -1)
                    $fatal(1, "Unexpected store response after terminal signature");
                pending_b <= 0;
                if (aw.addr == signature_address)
                    write_cycle <= cycle;
            end
            if (write_cycle != -1 && cycle == write_cycle + 12) begin
                $display("BOOT_DONE %0d", cycle);
                $finish;
            end
            if (cycle >= 4096)
                $fatal(1, "No signature in the directed boot cycle budget");
        end
    end
endmodule

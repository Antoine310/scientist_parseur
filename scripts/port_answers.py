"""Manual source anchors. Never passed to the message renderer."""

PANEL = {
    "single": [["q[0]", "fabric.sv", 2]],
    "siblings": [["q[0]", "fabric.sv", 2], ["q[1]", "fabric.sv", 3]],
    "internal": [["mid", "pair_lane.sv", 3], ["mid", "pair_lane.sv", 4]],
    "nested": [["q", "pair_lane.sv", 4], ["q[1]", "fabric.sv", 3],
               ["d", "status_bank.sv", 3]],
}

CORE = "rtl/cv32e40p_core.sv"
RV = "core/cva6.sv"
CPU = {
    "cv32e40p": {
        "single": [["data_req_pmp", CORE, 893]],
        "siblings": [["alu_operator_ex", CORE, 581], ["alu_operator_ex", CORE, 760]],
        "mixed": [["clk_i", CORE, 386], ["data_req_pmp", CORE, 893], ["mtvec", CORE, 441]],
    },
    "cva6-rv64": {
        "single": [["halt_ctrl", RV, 1161]],
        "siblings": [["halt_ctrl", RV, 1410], ["halt_ctrl", RV, 1161]],
        "mixed": [["flush_ctrl_if", RV, 1396], ["flush_ctrl_if", RV, 718],
                  ["flush_ctrl_if", RV, 757], ["flush_ctrl_ex", RV, 1008]],
    },
}

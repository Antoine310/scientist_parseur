"""Manual physical assignment starts and generate multiplicities, independent of the index."""

RAW = {
    "clk_i": [], "rst_ni": [], "rs_i": [49]*8 + [70], "rs_fpr_i": [49]*8 + [70],
    "rd_i": [49]*8, "rd_fpr_i": [49]*8, "still_issued_i": [49]*8,
    "issue_pointer_i": [50]*8 + [51]*8, "idx_o": [68], "valid_o": [71],
}

DRIVER = {
    "clk_i": [], "rst_ni": [], "flush_i": [48], "hart_id_i": [50],
    "issue_ready_i": [61], "issue_resp_i": [], "issue_valid_o": [48],
    "issue_req_o": [49, 50, 51], "register_ready_i": [], "register_valid_o": [43],
    "register_o": [44, 45, 52, 53], "commit_valid_o": [61], "commit_o": [62, 63, 64],
    "valid_i": [48], "x_off_instr_i": [49], "x_trans_id_i": [51],
    "register_i": [52], "rs_valid_i": [53],
}


def registers(count: int) -> dict:
    return {"clk_i": [], "rst_ni": [], "test_en_i": [], "raddr_i": [80]*count,
            "rdata_o": [80]*count, "waddr_i": [], "wdata_i": [69], "we_i": [55]}


def obi(stable: bool) -> dict:
    expected = {"clk": [], "rst_n": [], "trans_ready_o": [106 if stable else 201],
                "obi_gnt_i": [106] if stable else []}
    for i, (name, source) in enumerate((("valid", "rvalid"), ("rdata", "rdata"), ("err", "err"))):
        expected[f"resp_{name}_o"] = expected[f"obi_{source}_i"] = [85+i]
    for i, name in enumerate(("req", "addr", "we", "be", "wdata", "atop")):
        expected[f"trans_{'valid' if i == 0 else name}_i"] = [99+i if stable else 156+i]
        expected[f"obi_{name}_o"] = [99+i] if stable else [156+i, 164+i]
    return expected


PARENT = "cva6.issue_stage_i.i_issue_read_operands."
CASES = {
    "cva6-rv64": {
        **{PARENT + f"gen_raw_checks[0].i_rs{i}_last_raw": ("core/raw_checker.sv", RAW)
           for i in (1, 2, 3)},
        PARENT + "float_regfile_gen.gen_asic_fp_regfile.i_ariane_fp_regfile":
            ("core/ariane_regfile_ff.sv", registers(3)),
        PARENT + "gen_asic_regfile.i_ariane_regfile": ("core/ariane_regfile_ff.sv", registers(2)),
        PARENT + "i_cvxif_issue_register_commit_if_driver":
            ("core/cvxif_issue_register_commit_if_driver.sv", DRIVER),
    },
    "cv32e40p": {
        "cv32e40p_core.load_store_unit_i.data_obi_i": ("rtl/cv32e40p_obi_interface.sv", obi(True)),
        "cv32e40p_core.if_stage_i.prefetch_buffer_i.instruction_obi_i":
            ("rtl/cv32e40p_obi_interface.sv", obi(False)),
    },
}


# Additional checks on downstream distances. The OBI return through the register
# is a structural feedback edge, not an instantaneous combinational path.
RECEIVERS = {
    ("i_cvxif_issue_register_commit_if_driver", "valid_i"): {48: 1, 43: 2, 61: 2},
    ("i_cvxif_issue_register_commit_if_driver", "flush_i"): {48: 1, 43: 2, 61: 2},
    ("i_cvxif_issue_register_commit_if_driver", "issue_ready_i"): {61: 1},
    ("instruction_obi_i", "trans_addr_i"): {157: 1, 189: 2, 165: 3},
    ("data_obi_i", "trans_addr_i"): {100: 1},
}

"""Predeclared direct Ibex files and dependency labels at the official commit."""

REVISION = "743aa1ac58a274d569e91814fc1b53e54ff804dd"
EXPECTED = {
    "ibex_pkg": (
        "", "ibex_pkg ibex_cheriot_pkg",
    ),
    "ibex_icache": (
        "lowrisc:prim:secded lowrisc:prim:assert lowrisc:ibex:ibex_pkg",
        "ibex_icache",
    ),
    "ibex_core": (
        "lowrisc:prim:assert lowrisc:prim:clock_gating lowrisc:prim:lfsr lowrisc:prim:mubi "
        "lowrisc:ibex:ibex_pkg lowrisc:ibex:ibex_icache lowrisc:dv:dv_fcov_macros",
        "ibex_cheriot_ex ibex_alu ibex_branch_predict ibex_compressed_decoder ibex_controller "
        "ibex_cs_registers ibex_csr ibex_counter ibex_decoder ibex_ex_block ibex_fetch_fifo "
        "ibex_id_stage ibex_if_stage ibex_load_store_unit ibex_multdiv_fast ibex_multdiv_slow "
        "ibex_prefetch_buffer ibex_pmp ibex_wb_stage ibex_dummy_instr ibex_core",
    ),
}
FILELIST_ONLY = ("rtl/ibex_register_file_ff.sv",)
CAPI_ONLY = (
    "rtl/ibex_cheriot_pkg.sv", "rtl/ibex_icache.sv", "rtl/ibex_cheriot_ex.sv",
    "rtl/ibex_branch_predict.sv", "rtl/ibex_csr.sv", "rtl/ibex_pmp.sv",
    "rtl/ibex_wb_stage.sv", "rtl/ibex_dummy_instr.sv",
)

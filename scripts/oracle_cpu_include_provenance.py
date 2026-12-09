"""Anchor representative active opens, including an include inside a header."""

CVA6_ANCHORS = (
    ("core/cva6.sv", 15, "core/include/rvfi_types.svh"),
    ("core/cva6.sv", 16, "core/include/cvxif_types.svh"),
    ("core/cvfpu/src/fpnew_cast_multi.sv", 16,
     "vendor/pulp-platform/common_cells/include/common_cells/registers.svh"),
)
IBEX_PRIM = "vendor/lowrisc_ip/ip/prim/rtl"
IBEX_ANCHORS = (
    ("rtl/ibex_core.sv", 11, f"{IBEX_PRIM}/prim_assert.sv"),
    (f"{IBEX_PRIM}/prim_assert.sv", 110, f"{IBEX_PRIM}/prim_assert_standard_macros.svh"),
    (f"{IBEX_PRIM}/prim_assert.sv", 187, f"{IBEX_PRIM}/prim_assert_sec_cm.svh"),
)

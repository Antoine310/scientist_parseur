"""Manually annotated joins from the pinned parent RTL to elaborated input endpoints."""

CV32_FILE = "rtl/cv32e40p_core.sv"
CVA6_FILE = "core/cva6.sv"

# Child path, input formal, use line, parent simple name or refusal, declaration line.
CV32 = (
    ("sleep_unit_i", "clk_ungated_i", 386, "clk_i", 43),
    ("sleep_unit_i", "rst_n", 387, "rst_ni", 44),
    ("sleep_unit_i", "clk_gated_o", 388, "not_input", None),
    ("if_stage_i", "clk", 430, "clk", 379),
    ("if_stage_i", "rst_n", 431, "rst_ni", 44),
    ("if_stage_i", "boot_addr_i", 434, "not_scalar", None),
    ("id_stage_i", "clk_ungated_i", 531, "clk_i", 43),
    ("id_stage_i", "rst_n", 532, "rst_ni", 44),
)
CVA6 = (
    ("i_frontend", "clk_i", 713, "clk_i", 324),
    ("i_frontend", "rst_ni", 714, "rst_ni", 326),
    ("i_frontend", "boot_addr_i", 715, "not_scalar", None),
    ("i_frontend", "flush_bp_i", 716, "not_simple_name", None),
    ("id_stage_i", "clk_i", 755, "clk_i", 324),
    ("id_stage_i", "rst_ni", 756, "rst_ni", 326),
    ("ex_stage_i", "clk_i", 1005, "clk_i", 324),
    ("ex_stage_i", "rst_ni", 1006, "rst_ni", 326),
)

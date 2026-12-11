"""Source-reviewed default-parameter OpenTitan arbiter interface anchors."""
REVISION = "fc1fb41c808f8d22a992c6e6240264126e4af788"
PRIM = "hw/ip/prim"
RTL = f"{PRIM}/rtl"
FIXED = "prim_arbiter_fixed"
PPC = "prim_arbiter_ppc"
PORTS = (
    ("clk_i", "In", 1, 28, 38), ("rst_ni", "In", 1, 29, 39),
    ("req_i", "In", 8, 31, 43), ("data_i", "In", None, 32, 44),
    ("gnt_o", "Out", 8, 33, 45), ("idx_o", "Out", 3, 34, 46),
    ("valid_o", "Out", 1, 36, 48), ("data_o", "Out", 32, 37, 49),
    ("ready_i", "In", 1, 38, 50),
)

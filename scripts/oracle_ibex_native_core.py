"""Anchor the default core projection to pinned Ibex source declarations."""

TOP_FILE = "rtl/ibex_core.sv"
PORTS = (
    ("clk_i", "In", 1, 62),
    ("rst_ni", "In", 1, 63),
    ("instr_addr_o", "Out", 32, 73),
    ("data_be_o", "Out", 4, 82),
    ("data_rdata_i", "In", 32, 86),
    ("rf_raddr_a_o", "Out", 5, 93),
    ("fetch_enable_i", "In", 4, 185),
)
CHILDREN = (
    ("if_stage_i", "ibex_if_stage", 544),
    ("id_stage_i", "ibex_id_stage", 670),
    ("load_store_unit_i", "ibex_load_store_unit", 1065),
)


def verify(snapshot, root):
    from pathlib import Path

    instances = {row["path"]: row for row in snapshot["instances"]}
    top = instances.get("ibex_core")
    if top is None or top["parent"] is not None or len(instances) != len(snapshot["instances"]):
        raise ValueError("Ibex top or unique instance identity missing")
    ports = {row["name"]: row for row in top["ports"]}
    for name, direction, width, line in PORTS:
        port = ports.get(name)
        if (port is None or (port["direction"], port["packed_width"], port["source"]["line"])
                != (direction, width, line) or Path(port["source"]["file"]) != root / TOP_FILE):
            raise ValueError(f"Ibex port does not match source and default parameters: {name}")
    for child, module, line in CHILDREN:
        actual = instances.get(f"ibex_core.{child}")
        if (actual is None or (actual["parent"], actual["module"], actual["source"]["line"])
                != ("ibex_core", module, line) or Path(actual["source"]["file"]) != root / TOP_FILE):
            raise ValueError(f"Ibex direct child does not match its pinned source: {child}")
    if any("gen_cheriot" in name for name in instances):
        raise ValueError("An active CHERIoT instance escaped the declared default scope")
    return {"anchored_ports": len(PORTS), "anchored_direct_children": len(CHILDREN)}

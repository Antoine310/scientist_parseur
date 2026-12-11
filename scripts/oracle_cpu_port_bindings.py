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


def verify(rows, root, top, relative, anchors):
    from pathlib import Path
    import re

    file = root / relative
    lines = file.read_text().splitlines()
    actual = {(row["instance"], row["port"]): row for row in rows}
    keys = {(f"{top}.{child}", port) for child, port, *_ in anchors}
    if set(actual) != keys or len(actual) != len(rows):
        raise ValueError(f"{top} binding population differs from the predeclared anchors")

    def verify_location(location, number, name):
        if (location is None or Path(location["file"]) != file or location["line"] != number
                or re.search(rf"\b{re.escape(name)}\b", lines[number - 1]) is None):
            raise ValueError(f"Binding provenance mismatch at {relative}:{number}")

    for child, port, use_line, expected, declaration in anchors:
        row = actual[(f"{top}.{child}", port)]
        status = "bound" if declaration is not None else expected
        if row["status"] != status:
            raise ValueError(f"Binding class mismatch at {child}.{port}")
        verify_location(row["use"], use_line, port)
        if declaration is not None:
            if row["parent_symbol"] != f"{top}.{expected}":
                raise ValueError(f"Bound parent symbol changed at {child}.{port}")
            verify_location(row["declaration"], declaration, expected)
        elif {"parent_symbol", "declaration"} & row.keys():
            raise ValueError(f"Refusal carries a binding at {child}.{port}")
    return {"anchors": len(rows), "bound": sum(row["status"] == "bound" for row in rows),
            "refused": sum(row["status"] != "bound" for row in rows)}

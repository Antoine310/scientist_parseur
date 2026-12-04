"""Replay distinct IRQ cover and negative-control VCD witnesses."""
import re

from scripts.oracle_controller_formal_pr199 import witness_values

TOP = "cv32e40p_irq_properties_pr209"
SUPPORTED = 0xFFFF0888
PINS = ("clk", "rst_n", "irq_i", "mie", "mip", "m_ie_i", "req", "wake", "id")


def source_oracle(package):
    match, = re.findall(r"(?m)parameter IRQ_MASK = 32'h([0-9a-fA-F]+);", package)
    assert int(match, 16) == SUPPORTED
    for symbol, index in (("MEIX", 11), ("MSIX", 3), ("MTIX", 7)):
        assert re.search(rf"parameter int unsigned CSR_{symbol}_BIT = {index};", package)


def cover_case(vcd):
    rows = witness_values(vcd, (TOP,), PINS)
    found = set()
    for prev, row in zip(rows, rows[1:]):
        if not row["rst_n"]:
            continue
        selected = row["mip"] & row["mie"]
        if selected & 0x800 and not row["m_ie_i"] and not row["req"]:
            found.add("pending_global_mask")
        if selected & 0x800 and selected >> 31 and row["m_ie_i"] and row["req"] and row["id"] == 31:
            found.add("custom_over_machine_external")
        if not (prev["clk"] or row["clk"] or row["mip"]) and row["wake"]:
            wake_mask = row["irq_i"] & row["mie"]
            if wake_mask and not wake_mask & SUPPORTED:
                found.add("raw_wakeup_without_sample")
    kind, = found
    return kind


def mutant_case(vcd, name):
    signal = {"mask": "checked_req", "priority": "checked_id"}[name]
    rows = witness_values(vcd, (f"{TOP}_{name}", f"check_{name}"), (*PINS, signal))
    for i, row in enumerate(rows[1:], 1):
        selected = row["mip"] & row["mie"]
        if name == "mask" and selected and (row["m_ie_i"], row["req"], row[signal]) == (0, 0, 1):
            return i
        if name == "priority" and selected == 0x88 and (row["id"], row[signal]) == (3, 7):
            return i
    raise ValueError(f"{name} counterexample does not demonstrate the proposed mutation")

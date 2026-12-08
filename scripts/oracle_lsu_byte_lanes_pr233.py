"""Independently replay an LSU lane witness as addressed byte positions."""
import re


def expected_mask(address, size, second):
    width = (4, 2, 1, 1)[size]
    offset = address % 4
    lanes = {i % 4 for i in range(offset, offset + width) if (i // 4 == int(second))}
    return sum(1 << lane for lane in lanes)


def witness(log):
    assert "SAT proof finished - model found: FAIL!" in log
    pairs = re.findall(r"(?m)^\s*\\(base|displacement|control|observed_mask)\s+[-\d]+\s+[0-9a-f]+\s+([01]+)\s*$", log)
    observed = {key: int(bits, 2) for key, bits in pairs}
    assert len(pairs) == 4 and observed.keys() == {"base", "displacement", "control", "observed_mask"}
    control = observed["control"]
    address = (observed["base"] + (observed["displacement"] if control & 16 else 0)) % (1 << 32)
    first = expected_mask(address, control & 3, False)
    second = expected_mask(address, control & 3, True)
    assert first and second and control & 4
    assert observed["observed_mask"] == second != first
    return {**observed, "effective_address": address, "expected_second": second, "mutant_first": first}

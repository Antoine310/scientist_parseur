"""Binary oracle for the three standalone forwarding selectors."""
from collections import Counter

PINS = ("regfile_we_wb_i", "regfile_alu_we_fw_i", "data_misaligned_i", "mult_multicycle_i",
        *(f"reg_d_{stage}_is_reg_{port}_i" for stage in ("wb", "alu") for port in "abc"))


def expected(vector, *, mutant=False):
    wb, ex, misaligned, multicycle, *matches = [(vector >> i) & 1 for i in range(len(PINS))]
    result = []
    for i, overrides in enumerate(([(misaligned, 1)], [(misaligned, 0)], [(multicycle and not misaligned, 1)])):
        forwarding = [(ex and matches[i + 3], 1), (wb and matches[i], 2)]
        if mutant:
            forwarding.reverse()
        result.append(next(source for available, source in [*overrides, *forwarding, (True, 0)] if available))
    return result


def replay(text):
    rows = [list(map(int, line.split()[1:])) for line in text.splitlines() if line.startswith("FWD ")]
    assert [row[0] for row in rows] == list(range(1 << len(PINS)))
    for vector, *values in rows:
        assert values == expected(vector)
    cells = Counter("".join(map(str, row[1:])) for row in rows)
    return {"valuations": len(rows), "selector_checks": len(rows) * 3, "output_histogram": dict(sorted(cells.items())),
            "valuations_changed_by_priority_mutant": sum(expected(i) != expected(i, mutant=True) for i in range(len(rows)))}

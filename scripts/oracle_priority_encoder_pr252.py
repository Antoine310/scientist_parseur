"""Reconcile exhaustive RTL samples and the reversed-priority counterexample."""
from scripts.oracle_controller_formal_pr199 import witness_values

WIDTHS = (2, 3, 5, 8)
NEGATIVE = "priority_encoder_pr252_negative"


def selection(value, lsb_first):
    active = [bit for bit in range(value.bit_length()) if value & (1 << bit)]
    return (min if lsb_first else max)(active) if active else None


def audit_vectors(log, width, lsb_first):
    rows = [tuple(map(int, line.split()[1:])) for line in log.splitlines() if line.startswith("VECTOR ")]
    assert [row[0] for row in rows] == list(range(1 << width))
    assert all(len(row) == 4 for row in rows)
    for value, valid, index, one_hot in rows:
        wanted = selection(value, lsb_first)
        assert valid == int(wanted is not None)
        if wanted is not None:
            assert (index, one_hot) == (wanted, 1 << wanted)
    return {"vectors": len(rows), "valid_vectors": len(rows) - 1, "invalid_sample": list(rows[0][1:])}


def audit_counterexample(raw):
    rows = witness_values(raw, (NEGATIVE,), ("bits", "valid", "index", "one_hot"))
    for row in rows:
        low = selection(row["bits"], True)
        high = selection(row["bits"], False)
        if row["valid"] == 1 and low != high and row["index"] == low and row["one_hot"] == 1 << low:
            return dict(row, reversed_oracle=high)
    raise ValueError("The VCD does not distinguish the priority directions")

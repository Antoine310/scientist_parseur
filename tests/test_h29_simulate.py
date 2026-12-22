import pytest

from scripts.h20_keys import key
from scripts.h29_simulate import check, small


def test_monitor_and_primary_are_checked_separately():
    rows = []
    for n in range(256):
        y, _ = key("mux", 1, n)
        a, b = bool(n & 2), bool(n & 1)
        parity = sum((n >> i) & 1 for i in [2, 3, 4, 5]) % 2
        rows.append(f"row {n} {y} {int((a and b) or parity)}")
    assert len(check("mux1", "\n".join(rows))) == 64
    for start in ("row 0 1 1", "row 0 0 0", "row 0 1 z", "row 1 1 0", "missing"):
        with pytest.raises(ValueError):
            check("mux1", "\n".join([start]+rows[1:]))
    with pytest.raises(ValueError, match="public fixture"):
        small("mux1", b"untrusted content")

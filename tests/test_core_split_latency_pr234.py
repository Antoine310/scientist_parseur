import pytest

from scripts.oracle_core_split_latency_pr234 import assembled_value


@pytest.mark.parametrize(("first", "second", "width", "extend", "expected"), (
    (0x78FFFFFF, 0xFF123456, 4, False, 0x12345678),
    (0xE5FFFFFF, 0xFFFFFF80, 2, True, 0xFFFF80E5),
    (0xE5FFFFFF, 0xFFFFFF80, 2, False, 0x80E5),
    (0xE5FFFFFF, 0xFFFFFF4F, 2, True, 0x4FE5),
))
def test_assembly_uses_only_the_bytes_from_the_two_responses(first, second, width, extend, expected):
    assert assembled_value(first, second, width, extend) == expected
    assert assembled_value(second, first, width, extend) != expected

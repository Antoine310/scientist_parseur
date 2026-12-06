import pytest

from scripts.oracle_core_split_store_pr238 import replay_ram


def test_first_store_grant_updates_only_its_active_bank_lanes():
    grants = {1: (0, 0xFFFFFFFF, 15), 2: (1, 0xFFFFFFFF, 15), 3: (0, 0xE5123456, 8), 5: (1, 0xABCDEF80, 1)}
    rows = [[1, 0, 0, 0xFFFFFFFF, 0], [2, 0xFFFFFFFF, 0, 0xFFFFFFFF, 0xFFFFFFFF],
            [3, 0xFFFFFFFF, 0xFFFFFFFF, 0xE5FFFFFF, 0xFFFFFFFF],
            [4, 0xE5FFFFFF, 0xFFFFFFFF, 0xE5FFFFFF, 0xFFFFFFFF],
            [5, 0xE5FFFFFF, 0xFFFFFFFF, 0xE5FFFFFF, 0xFFFFFF80]]
    assert replay_ram(rows, grants) == [0xE5FFFFFF, 0xFFFFFF80]
    rows[3][-1] = 0xFFFFFF80
    with pytest.raises(AssertionError):
        replay_ram(rows, grants)

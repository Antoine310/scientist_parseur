import pytest

from scripts.oracle_core_split_word_pr231 import reference


@pytest.mark.parametrize(("offset", "masks", "neighbors"), (
    (0, (15,), (0x12345678, 0xFFFFFFFF)),
    (1, (14, 1), (0x345678FF, 0xFFFFFF12)),
    (2, (12, 3), (0x5678FFFF, 0xFFFF1234)),
    (3, (8, 7), (0x78FFFFFF, 0xFF123456)),
))
def test_first_and_second_beats_cover_the_logical_word_and_preserve_neighbors(offset, masks, neighbors):
    ops = reference(offset)
    store = ops[2:2 + len(masks)]
    load = ops[2 + len(masks):2 + 2 * len(masks)]
    assert tuple(row[3] for row in store) == tuple(row[3] for row in load) == masks
    assert store[0][1] == load[0][1] == 0x40 + offset
    assert [row[2] for row in ops[-3:]] == [0x12345678, *neighbors]

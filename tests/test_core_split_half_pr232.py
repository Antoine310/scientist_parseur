import pytest

from scripts.oracle_core_split_half_pr232 import reference


@pytest.mark.parametrize(("offset", "masks"), ((0, [3]), (1, [6]), (2, [12]), (3, [8, 1])))
def test_halfword_split_uses_only_the_two_addressed_bytes(offset, masks):
    n = len(masks)
    ops = reference(offset, 0x80E5)
    assert [[r[3] for r in ops[2 + n*i:2 + n*(i+1)]] for i in range(3)] == [masks] * 3
    assert [r[2] for r in ops[-4:-2]] == [0xFFFF80E5, 0x80E5]
    assert [r[2] for r in reference(offset, 0x4FE5)[-4:-2]] == [0x4FE5, 0x4FE5]
    if offset == 3:
        assert [r[2] for r in ops[-2:]] == [0xE5FFFFFF, 0xFFFFFF80]

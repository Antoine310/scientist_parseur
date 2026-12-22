import pytest

from scripts.h26_memory_reference import Memory, vectors, check_diagnostics, WARNINGS


def test_pre_write_word_idle_and_async_reset():
    m = Memory(held=8, data=17, words={8: 0x1234, 0: 90})
    assert m.step((1, 1, 1, 8, 0x9876, 2)) == ((8, 17, 0x1234), (8, 0x1234, 0x9834))
    assert m.step((1, 0, 1, 0, 7, 255))[1] == (8, 0x9834, 90)
    assert m.step((0, 1, 1, 8, 7, 255))[0] == (0, 0x9834, 0x9834)
    assert m.step((1, 0, 0, 8, 7, 255))[1] == (0, 90, 0x9834)


def test_unknown_does_not_become_zero():
    m = Memory()
    assert m.step((0, 0, 0, 0, 0, 0))[1] == (0, None, None)
    with pytest.raises(ValueError, match="unknown untouched"):
        m.step((1, 1, 1, 0, 0, 1))


def test_full_sets_of_addresses_and_collision_masks():
    m, addresses, masks = Memory(), [], []
    for vector in vectors():
        rst, req, we, a, _, mask = vector
        pre, post = m.step(vector)
        if rst and req and not we:
            addresses.append(a)
        if rst and req and we and a == pre[0] and pre[2] is not None:
            masks.append(mask)
            assert post[1] == pre[2]
    assert set(addresses) == set(masks) == set(range(256))


@pytest.mark.parametrize("warnings", [WARNINGS[1:], WARNINGS+WARNINGS, WARNINGS+["%Warning-NEW"]])
def test_unexpected_or_missing_diagnostic(warnings):
    with pytest.raises(ValueError, match="diagnostics"):
        check_diagnostics("\n".join(warnings))


def test_dropped_or_corrupted_simulation_sample_is_not_a_pass():
    from scripts.h26_memory_reference import compare
    with pytest.raises(ValueError, match="missing sample"):
        compare([])
    rows = [f"ROW {n} {phase} 00 00 00" for n, _ in enumerate(vectors()) for phase in (0, 1)]
    with pytest.raises(ValueError, match="sample 2 phase 1 signal 2"):
        compare(rows)
    rows.reverse()
    with pytest.raises(ValueError, match="sample order"):
        compare(rows)

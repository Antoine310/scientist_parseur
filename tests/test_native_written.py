import pytest
from rtlprep.native_written import verify_words


def test_segments():
    raw = b"abc + x"
    stream = {(1, 1): (0, "", "abc"), (1, 5): (4, "", "+"), (1, 7): (6, "", "x")}
    a, op, b = [([0, i, j], t) for (i, j), (_, _, t) in stream.items()]
    assert verify_words(raw, [0], stream, [a, op, b]) == "exact"
    assert verify_words(raw, [0], stream, [a, b]) == "individual_tokens"
    assert verify_words(raw, [0], stream, [([0, 1, 1], "a"), ([0, 1, 2], "bc")]) == "individual_tokens"
    for bad in ([a, a], [b, a], [([0, 1, 2], "abc")], [a, ([1, 1, 7], "x")]):
        with pytest.raises(ValueError):
            verify_words(raw, [0], stream, bad)

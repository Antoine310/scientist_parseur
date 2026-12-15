import pytest

from rtlprep.vector_transitions import predict_word, word


@pytest.mark.parametrize("value", [None, -1, 4, True, "x"])
def test_invalid_two_bit_inputs(value):
    with pytest.raises(ValueError, match="invalid_word"):
        word(value, 2)


def test_no_implicit_hold_or_admission():
    record = {"target": "q", "width": 2, "status": "conditional_word_model",
              "paths": [{"write": None, "guards": []}]}
    population = {"items": [record], "scalar_signals": []}
    assert predict_word(population, "q", {"q": 2}) == {"post": 2, "writer": None}
    record["paths"] *= 2
    with pytest.raises(ValueError, match="ambiguous"):
        predict_word(population, "q", {"q": 2})
    record["status"] = "refused"
    with pytest.raises(ValueError, match="unavailable"):
        predict_word(population, "q", {"q": 2})

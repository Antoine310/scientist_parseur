from scripts.check_rq_native_search import classify


def test_candidate_coordinates():
    target = (1, 2, 3)
    other = [(0, 2, 3), (1, 1, 3), (1, 2, 4)]
    assert classify([], target) == "miss"
    assert classify(other, target) == "miss"
    assert classify([target], target) == "unique"
    assert classify([*other, target], target) == "ambiguous"

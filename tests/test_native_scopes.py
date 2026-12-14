from rtlprep.native_scopes import resolve


def test_repeated_arms():
    arms = {(1, "yes"): [[0, 1, 2], [0, 1, 4]], (5, "yes"): [[0, 1, 2], [0, 1, 4]]}
    actual = [[1, "yes"]]
    assert resolve(2, arms, {1: 2, 5: 3}, actual) == "resolved"
    assert resolve(2, arms, {1: 2, 5: 2}, actual) == "ambiguous"
    assert resolve(2, arms, {1: 2}, actual) == "unknown_process"
    assert resolve(None, arms, {1: 2, 5: 3}, actual) == "unknown_process"
    assert resolve(2, arms, {1: 3, 5: 2}, actual) == "ast_disagreement"
    arms[5, "yes"][1][2] = 5
    assert resolve(2, arms, {1: 2, 5: 3}, actual) == "ambiguous"

from rtlprep.native_chains import connect, contains


def test_cycle_and_alternatives():
    edges, paths = connect({0: 10, 1: 11, 2: 12, 3: 11},
                           {0: [11, 11], 1: [12], 2: [10], 3: [13]})
    assert edges == [[0, 2], [1, 0], [2, 1], [3, 0]]
    assert paths == 4


def test_identity_and_feedback():
    assert connect({1: 8}, {2: [9]}) == ([], 0)
    assert connect({1: 8, 2: 9}, {1: [8, 9], 2: [8]}) == ([[1, 1], [1, 2], [2, 1]], 0)


def test_branch_bounds():
    action = [[0, 1, 2], [0, 3, 4]]
    assert contains(action, action)
    assert not contains(action, [[0, 2, 1], [0, 3, 5]])
    assert not contains(action, [[1, 1, 2], [1, 3, 4]])

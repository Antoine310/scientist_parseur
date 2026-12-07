from scripts.oracle_register_file_pr220 import expected_step


def test_rf_priority_and_independent_writes():
    pins = dict(we_a=1, wa=3, da=11, we_b=1, wb=3, db=29)
    assert expected_step(pins, 3, False, 7) == 29
    assert expected_step(pins, 3, False, 7, a_wins=True) == 11
    assert expected_step(pins, 4, False, 43) == 43
    separated = {**pins, "wb": 35}
    assert expected_step(separated, 3, True, 7) == 11
    assert expected_step(separated, 35, True, 7) == 29
    assert expected_step(separated, 35, False, 7) == 0


def test_rf_integer_zero_and_distinct_fp_zero():
    pins = dict(we_a=1, wa=0, da=11, we_b=1, wb=32, db=29)
    assert expected_step(pins, 0, True, 7) == 0
    assert expected_step(pins, 32, True, 7) == 29
    assert expected_step(pins, 32, False, 7) == 0

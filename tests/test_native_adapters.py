from rtlprep.native_adapters import classify


def test_root_and_direction():
    assert classify("actual", "Out", True) == "output_adapter"
    assert classify("body", "Out", True) == "body_residual"
    assert classify("actual", "In", True) == "other_actual"
    assert classify("actual", None, True) == "other_actual"
    assert classify("actual", "Out", False) == "other_actual"

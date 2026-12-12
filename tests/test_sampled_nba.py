import pytest

from rtlprep.sampled_nba import evaluate


def test_scalar_guards_require_exact_binary_bindings():
    node = {"kind": "signal", "path": "top.flag"}
    condition = {"kind": "unary", "operator": "LogicalNot", "operand": node}
    assert evaluate(condition, {"top.flag": 0}, {"top.flag"}) == 1
    assert evaluate(condition, {"top.flag": 1}, {"top.flag"}) == 0
    with pytest.raises(ValueError, match="unavailable_binary_sample"):
        evaluate(condition, {"top.flag": True}, {"top.flag"})
    with pytest.raises(ValueError, match="unavailable_binary_sample"):
        evaluate(condition, {}, {"top.flag"})
    with pytest.raises(ValueError, match="unqualified_scalar_path_expression"):
        evaluate(condition, {"top.flag": 1}, set())


def test_rhs_refuses_unqualified_value_forms():
    bit = {"kind": "literal", "value": "1'b1"}
    assert evaluate({"kind": "conversion", "operand": bit}, {}, set()) == 1
    for value in ("1'bx", "2'b01", "1"):
        with pytest.raises(ValueError, match="unqualified_scalar_path_expression"):
            evaluate({**bit, "value": value}, {}, set())

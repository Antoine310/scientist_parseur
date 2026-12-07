import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.writer_nested_if_guards import project_guard
from scripts.oracle_writer_nested_if_pr183 import PROBES
from scripts.run_writer_nested_if_pr183 import verify_observations


def signal(name):
    return {"kind": "NamedValue", "type": "logic", "symbol": name}


def test_named_guard_and_scalar_literal_equality():
    operand = {"kind": "IntegerLiteral", "type": "bit[0:0]", "value": "1'b0", "constant": "1'b0"}
    rhs = {"kind": "Conversion", "type": "logic", "operand": operand, "constant": "1'b0"}
    compare = {"kind": "BinaryOp", "op": "Equality", "type": "logic", "left": signal("a"), "right": rhs}
    raw = {"a": "logic"}
    resolve = lambda node: node["symbol"]
    assert project_guard(signal("a"), resolve, raw)[1] == "01"
    assert project_guard(compare, resolve, raw)[1] == "10"
    rhs["constant"] = "1'b1"
    with pytest.raises(Unsupported):
        project_guard(compare, resolve, raw)


def test_composed_guard_is_indexed_by_bound_signal_names():
    guard = {"kind": "BinaryOp", "op": "LogicalAnd", "type": "logic", "left": signal("b"),
             "right": {"kind": "UnaryOp", "op": "BitwiseNot", "type": "logic", "operand": signal("a")}}
    inputs, result = project_guard(guard, lambda node: node["symbol"], {"a": "logic", "b": "logic"})
    assert [atom["signal"] for atom in inputs] == ["a", "b"]
    assert result == "0010"


def test_folded_instance_parameter_cannot_be_promoted():
    expression = {**signal("p"), "constant": "1'b0"}
    with pytest.raises(Unsupported, match="constant_if_requires_instance_provenance"):
        project_guard(expression, lambda _: None, {})


def test_observation_rejects_bad_guard_or_next_state():
    lines = ["NESTED " + " ".join(map(str, r)) for r in PROBES]
    assert verify_observations("\n".join(lines))["guard_observations"] == 72
    for mutant in ("NESTED 10 0 0 0 1 1 12", "NESTED 10 0 0 0 1 0 5"):
        copy = list(lines)
        copy[-2] = mutant
        with pytest.raises(AssertionError):
            verify_observations("\n".join(copy))

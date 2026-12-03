import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.composed_enum_guard_candidates import guard_expr
from rtlprep.non_selection_scalar_tree_candidates import binary_tree_model


def example():
    def signal(name):
        return {"kind": "NamedValue", "type": "logic", "symbol": name}

    return {"kind": "BinaryOp", "op": "LogicalOr", "type": "logic", "left": signal("a"), "right": signal("b")}


def test_single_operator_has_its_complete_binary_truth_table():
    names = {"a": "logic", "b": "logic"}
    model = binary_tree_model(example(), lambda e: e["symbol"], names)
    assert model["output_by_input_mask"] == "0111"
    assert [entry["signal"] for entry in model["inputs"]] == ["a", "b"]


def test_scalar_tree_contract_keeps_its_minimum():
    with pytest.raises(Unsupported, match="not_composed_scalar_tree"):
        binary_tree_model(example(), lambda e: e["symbol"], {"a": "logic", "b": "logic"}, min_operators=2)


@pytest.mark.parametrize("kind", ["ConditionalOp", "BinaryOp", "UnaryOp"])
def test_mixed_or_constant_guard_families_stay_outside_scope(kind):
    node = {"left": {"kind": "NamedValue", "type": "10 codes::state_t"},
            "right": {"kind": "ConditionalOp", "left": {"kind": "NamedValue"}, "right": {"kind": "NamedValue"},
                      "conditions": [{"expr": {"kind": kind, "op": "Equality"}}]}}
    assert guard_expr(node) is None

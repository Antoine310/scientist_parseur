import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.enum_conversion_candidates import enum_table
from rtlprep.non_selection_predicate_candidates import terms


def endpoint(typ="logic"):
    return {"kind": "NamedValue", "type": typ}


def example():
    return {"kind": "BinaryOp", "op": "LogicalAnd", "type": "logic", "right": endpoint(),
            "left": {"kind": "BinaryOp", "op": "Equality", "type": "logic",
                     "left": endpoint("logic[2:0]"), "right": endpoint("logic[2:0]")}}


def test_comparison_preserves_its_ast_path_and_is_a_single_scalar_push():
    result = terms(example(), "", [20])
    assert [(path, role) for path, _, role in result] == [
        ("/left", "compare"), ("/right", "input"), ("", "gate")]


@pytest.mark.parametrize("part, delta", [("left", {"op": "CaseEquality"}),
                                         ("right", {"type": "logic[1:0]"}),
                                         ("right", {"kind": "RangeSelect"})])
def test_unmodeled_leaves_are_outside_scope(part, delta):
    node = example()
    node[part].update(delta)
    with pytest.raises(Unsupported, match="not_composed_scalar_predicate"):
        terms(node, "", [20])


def test_exhausted_budget_is_explicit():
    with pytest.raises(Unsupported, match="predicate_node_budget"):
        terms(example(), "", [2])


def test_enum_base_extension_is_explicit_and_preserves_old_default():
    definition = {"baseType": "logic[11:0]", "members": [
        {"kind": "EnumValue", "addr": 1, "name": "OFF", "value": "12'd0"},
        {"kind": "EnumValue", "addr": 2, "name": "ON", "value": "12'd1"},
    ]}
    with pytest.raises(Unsupported, match="unsupported_enum_base"):
        enum_table(definition)
    assert enum_table(definition, max_width=16)[1:] == (12, {
        "1 OFF": ("OFF", 0, "implicit_declaration_order"),
        "2 ON": ("ON", 1, "implicit_declaration_order"),
    })

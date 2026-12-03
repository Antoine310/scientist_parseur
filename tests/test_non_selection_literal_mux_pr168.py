import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_literal_mux_candidates import expand, in_scope


def fixture():
    def named(name, typ):
        return {"kind": "NamedValue", "symbol": name, "type": typ}

    lhs = named("target", "logic[3:0]")
    guard = named("select", "logic")
    leaf = {"kind": "IntegerLiteral", "type": "bit[3:0]", "value": "4'b1001"}
    constant = {"kind": "Conversion", "type": "logic[3:0]", "constant": "4'b1001", "operand": leaf}
    name = named("word", "logic[3:0]")
    rhs = {"kind": "ConditionalOp", "type": lhs["type"], "conditions": [{"expr": guard}],
           "left": constant, "right": name}
    node = {"kind": "Assignment", "type": lhs["type"], "left": lhs, "right": rhs, "isNonBlocking": False}
    return node, lhs, guard, rhs, constant, leaf, name


def analyze(node, context="AlwaysComb"):
    layouts = {"target": "logic[3:0]", "word": "logic[3:0]", "select": "logic"}
    return expand(node, context, lambda e: e["symbol"] if e["symbol"] in layouts else None, layouts)


@pytest.mark.parametrize("swapped", [False, True])
def test_literal_position_and_runtime_position_remain_distinct(swapped):
    node, _, _, rhs, literal, _, word = fixture()
    if swapped:
        rhs["left"], rhs["right"] = word, literal
    result = analyze(node)
    row = result["coordinates"][3]
    assert row["when_false" if swapped else "when_true"] == {"literal_bit": 1}
    assert row["when_true" if swapped else "when_false"] == {"source_bit": 3}
    assert row["target_bit"] == 3 and row["select_bit"] == 0
    assert result["functional_influence"] == "not_proven"


@pytest.mark.parametrize("index, change, reason", [
    (0, {"isNonBlocking": True}, "unsupported_literal_mux_assignment"),
    (1, {"symbol": "word"}, "aliased_literal_mux_endpoints"),
    (2, {"type": "logic[0:0]"}, "literal_mux_type_disagreement"),
    (3, {"conditions": [{"pattern": {}}]}, "not_direct_literal_mux"),
    (4, {"constant": "4'b1000"}, "arithmetic_literal_fold_disagreement"),
    (5, {"value": "4'bx001"}, "unproven_enum_literal_width"),
    (6, {"symbol": "unresolved"}, "unproven_exact_signal_identity_or_type"),
])
def test_refusals_keep_unsupported_semantics_open(index, change, reason):
    nodes = fixture()
    nodes[index].update(change)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes[0])


def test_candidate_scope_requires_a_literal_and_excludes_composed_branches():
    _, _, _, rhs, _, _, word = fixture()
    rhs["left"] = word
    assert not in_scope(rhs)
    rhs["left"] = {"kind": "Conversion", "operand": word}
    assert not in_scope(rhs)

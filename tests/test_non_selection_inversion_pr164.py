import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_inversion_candidates import expand


def example(typ="logic", op="LogicalNot"):
    lhs = {"kind": "NamedValue", "type": typ, "symbol": "1 dst"}
    leaf = {"kind": "NamedValue", "type": typ, "symbol": "2 src"}
    return {"kind": "Assignment", "type": typ, "isNonBlocking": False,
            "left": lhs, "right": {"kind": "UnaryOp", "type": typ, "op": op, "operand": leaf}}


def analyze(node, context="AlwaysComb"):
    return expand(node, context, lambda e: {"1 dst": "top.dst", "2 src": "top.src"}.get(e.get("symbol")),
                  {"top.dst": node["left"]["type"], "top.src": node["right"]["operand"]["type"]})


@pytest.mark.parametrize("typ,op,n", [("logic", "LogicalNot", 1), ("logic", "BitwiseNot", 1),
                                     ("logic[3:0]", "BitwiseNot", 4), ("logic[31:0]", "BitwiseNot", 32)])
def test_direct_inversions(typ, op, n):
    result = analyze(example(typ, op))
    assert result["operator"] == op
    assert result["inverted_pairs"] == [{"target_bit": i, "source_bit": i} for i in range(n)]
    assert result["binary_truth_table"] == {"0": "1", "1": "0"}
    assert result["model_domain"] == "defined_binary_inputs_only"


@pytest.mark.parametrize("mutate,reason", [
    (lambda n: n.update(isNonBlocking=True), "unsupported_inversion_assignment"),
    (lambda n: n["right"].update(op="BitwiseOr"), "unsupported_unary_operator"),
    (lambda n: n["right"]["operand"].update(kind="BinaryOp"), "not_direct_named_operand"),
    (lambda n: n["right"]["operand"].update(type="logic[1:0]"), "inversion_type_disagreement"),
    (lambda n: n["right"].update(constant="1'b0"), "constant_tag_outside_dynamic_scope"),
    (lambda n: n["right"]["operand"].update(symbol="3 missing"), "unproven_exact_signal_identity_or_type"),
    (lambda n: n["right"]["operand"].update(symbol="1 dst"), "self_inversion_outside_scope"),
    (lambda n: n["right"]["operand"].update(constant="1'b0"), "constant_tag_outside_dynamic_scope"),
])
def test_refusals(mutate, reason):
    node = example()
    mutate(node)
    with pytest.raises(Unsupported, match=reason):
        analyze(node)


def test_logical_vector_and_temporal_context_refused():
    with pytest.raises(Unsupported, match="not_scalar_logical_not"):
        analyze(example("logic[3:0]"))
    with pytest.raises(Unsupported, match="unsupported_inversion_context"):
        analyze(example(), "AlwaysFF")

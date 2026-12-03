import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_binary_gate_candidates import expand, in_scope


def example(typ="logic", op="LogicalAnd"):
    def name(symbol):
        return {"kind": "NamedValue", "type": typ, "symbol": symbol}
    return {"kind": "Assignment", "type": typ, "isNonBlocking": False,
            "left": name("1 dst"), "right": {"kind": "BinaryOp", "type": typ, "op": op,
                                            "left": name("2 a"), "right": name("3 b")}}


def analyze(node, context="AlwaysComb"):
    rhs = node["right"]
    return expand(node, context, lambda e: {"1 dst": "top.dst", "2 a": "top.a", "3 b": "top.b"}.get(e.get("symbol")),
                  {"top.dst": node["left"]["type"], "top.a": rhs["left"]["type"], "top.b": rhs["right"]["type"]})


@pytest.mark.parametrize("typ,op,n,table", [
    ("logic", "LogicalAnd", 1, "0001"), ("logic", "LogicalOr", 1, "0111"),
    ("logic[3:0]", "BinaryAnd", 4, "0001"), ("logic[3:0]", "BinaryOr", 4, "0111"),
    ("logic[31:0]", "BinaryXor", 32, "0110"),
])
def test_gates(typ, op, n, table):
    result = analyze(example(typ, op))
    assert result["operator"] == op
    assert result["coordinates"] == [{"target_bit": i, "left_bit": i, "right_bit": i} for i in range(n)]
    assert result["binary_truth_table"] == dict(zip(("00", "01", "10", "11"), table))
    assert result["model_domain"] == "defined_binary_inputs_only"


@pytest.mark.parametrize("mutate,reason", [
    (lambda n: n.update(isNonBlocking=True), "unsupported_gate_assignment"),
    (lambda n: n["right"].update(op="Add"), "not_direct_named_binary_gate"),
    (lambda n: n["right"]["left"].update(kind="UnaryOp"), "not_direct_named_binary_gate"),
    (lambda n: n["right"]["right"].update(type="logic[1:0]"), "gate_type_disagreement"),
    (lambda n: n["right"].update(constant="1'b0"), "constant_tag_outside_dynamic_scope"),
    (lambda n: n["right"]["right"].update(symbol="4 parameter"), "unproven_exact_signal_identity_or_type"),
    (lambda n: n["right"]["left"].update(symbol="1 dst"), "self_gate_outside_scope"),
    (lambda n: n["right"]["right"].update(symbol="2 a"), "aliased_gate_operands_outside_scope"),
    (lambda n: n["right"]["left"].update(constant="1'b0"), "constant_tag_outside_dynamic_scope"),
])
def test_refusals(mutate, reason):
    node = example()
    mutate(node)
    with pytest.raises(Unsupported, match=reason):
        analyze(node)


def test_logical_vector_and_temporal_context_refused():
    with pytest.raises(Unsupported, match="not_scalar_logical_gate"):
        analyze(example("logic[3:0]"))
    with pytest.raises(Unsupported, match="unsupported_gate_context"):
        analyze(example(), "AlwaysLatch")


def test_scope_does_not_promote_compositions():
    rhs = example()["right"]
    assert in_scope(rhs)
    rhs["left"] = {"kind": "BinaryOp"}
    assert not in_scope(rhs)

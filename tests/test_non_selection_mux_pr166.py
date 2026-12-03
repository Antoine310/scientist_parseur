import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_mux_candidates import expand, in_scope


def example(typ="logic"):
    def name(symbol, t=typ):
        return {"kind": "NamedValue", "type": t, "symbol": symbol}
    return {"kind": "Assignment", "type": typ, "isNonBlocking": False,
            "left": name("1 dst"), "right": {"kind": "ConditionalOp", "type": typ,
            "conditions": [{"expr": name("2 sel", "logic")}],
            "left": name("3 a"), "right": name("4 b")}}


def analyze(node, context="AlwaysComb"):
    rhs = node["right"]
    return expand(node, context,
                  lambda e: {"1 dst": "top.dst", "2 sel": "top.sel",
                             "3 a": "top.a", "4 b": "top.b"}.get(e.get("symbol")),
                  {"top.dst": node["left"]["type"], "top.sel": rhs["conditions"][0]["expr"]["type"],
                   "top.a": rhs["left"]["type"], "top.b": rhs["right"]["type"]})


@pytest.mark.parametrize("typ,width", [("logic", 1), ("logic[3:0]", 4), ("logic[63:0]", 64)])
def test_mux(typ, width):
    candidate = analyze(example(typ))
    assert candidate["coordinates"] == [
        {"target_bit": i, "select_bit": 0, "true_bit": i, "false_bit": i} for i in range(width)]
    assert candidate["binary_truth_table"] == {
        f"{s}{a}{b}": str(a if s else b) for s in range(2) for a in range(2) for b in range(2)}
    assert candidate["table_input_order"] == ["select", "when_true", "when_false"]
    assert candidate["model_domain"] == "defined_binary_inputs_only"


@pytest.mark.parametrize("mutate,reason", [
    (lambda n: n.update(isNonBlocking=True), "unsupported_mux_assignment"),
    (lambda n: n["right"]["conditions"][0]["expr"].update(kind="UnaryOp"), "not_direct_named_mux"),
    (lambda n: n["right"]["conditions"][0].update(pattern={}), "not_direct_named_mux"),
    (lambda n: n["right"]["conditions"][0]["expr"].update(type="logic[1:0]"), "mux_type_disagreement"),
    (lambda n: n["right"]["right"].update(type="logic[1:0]"), "mux_type_disagreement"),
    (lambda n: n["right"].update(constant="1'b0"), "constant_tag_outside_dynamic_scope"),
    (lambda n: n["right"]["left"].update(constant="1'b0"), "constant_tag_outside_dynamic_scope"),
    (lambda n: n["right"]["left"].update(symbol="5 parameter"), "unproven_exact_signal_identity_or_type"),
    (lambda n: n["right"]["left"].update(symbol="1 dst"), "aliased_mux_endpoints_outside_scope"),
    (lambda n: n["right"]["right"].update(symbol="3 a"), "aliased_mux_endpoints_outside_scope"),
])
def test_refusals(mutate, reason):
    node = example()
    mutate(node)
    with pytest.raises(Unsupported, match=reason):
        analyze(node)


def test_context_and_budget():
    with pytest.raises(Unsupported, match="unsupported_mux_context"):
        analyze(example(), "AlwaysFF")
    with pytest.raises(Unsupported, match="conversion_layout_or_budget"):
        analyze(example("logic[64:0]"))


def test_scope():
    expr = example()["right"]
    assert in_scope(expr)
    expr["right"] = {"kind": "ConditionalOp"}
    assert not in_scope(expr)

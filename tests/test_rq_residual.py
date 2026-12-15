import pytest
from rtlprep.rq_residual import Unsupported, addresses, parameter, word


def test_width_and_unknown_bits():
    assert word("5'b11", "logic[4:0]") == (5, "3")
    for raw in ("5'b10z", "5'bx", "5'h20", "5'b2", "6'b11", "5'd32"):
        with pytest.raises(Unsupported):
            word(raw, "logic[4:0]")


def test_declared_value_needs_unique_identity_and_agreement():
    p = dict(kind="Parameter", name="W", addr=1, type="int", value="2", isLocal=False,
             isPort=True, initializer=dict(kind="IntegerLiteral", constant="2"))
    ast = [p]
    assert parameter(ast, "/0", addresses(ast))["hex"] == "2"
    ast.append(dict(p))
    with pytest.raises(Unsupported, match="identity"):
        parameter(ast, "/0", addresses(ast))
    ast.pop()
    p["initializer"]["constant"] = "3"
    with pytest.raises(Unsupported, match="disagreement"):
        parameter(ast, "/0", addresses(ast))


def test_packed_coordinates_use_declared_right_bound():
    from rtlprep.rq_indices import offsets
    assert offsets("logic[2:4][1:0]", "logic[1:0]", [2, 4]) == (2, [4, 0])
    assert offsets("bit[7:4]", "bit", [4, 6]) == (1, [0, 2])
    for typ, n in [("logic", 3), ("bit", 0), ("bit", 8)]:
        with pytest.raises(Unsupported):
            offsets("bit[7:4]", typ, [n])


def test_selector_does_not_bind_sibling_parameter():
    from rtlprep.rq_indices import element
    base = dict(kind="Variable", name="a", addr=1, type="logic[1:0]")
    index = dict(kind="Parameter", name="i", addr=2, type="integer", isLocal=True, value="1")
    expr = dict(kind="ElementSelect", type="logic", value=dict(kind="NamedValue", symbol="1 a", type=base["type"]),
                selector=dict(kind="NamedValue", symbol="2 i", type="integer", constant="1"))
    ast = dict(members=[base, dict(members=[index]), dict(members=[expr])])
    with pytest.raises(Unsupported, match="index_scope"):
        element(ast, "/members/2/members/0", addresses(ast), {})


def test_binary_recomputation_rejects_bad_tag_and_signed_result():
    from rtlprep.rq_evaluate import calculate

    def literal(x):
        return dict(kind="IntegerLiteral", type="bit[1:0]", value=f"2'd{x}")

    node = dict(kind="BinaryOp", op="Add", left=literal(3), right=literal(2), type="bit[1:0]")
    assert calculate({}, node, {}, None, {}) == 1
    for change in (dict(constant="2'b11"), dict(type="bit signed[1:0]"), dict(op="Divide")):
        with pytest.raises(Unsupported):
            calculate({}, dict(node, **change), {}, None, {})


def test_runtime_inputs_are_bound_to_the_loop():
    from rtlprep.rq_evaluate import runtime
    decl = dict(kind="Variable", name="i", addr=1, type="int")
    ref = dict(kind="NamedValue", symbol="1 i", type="int")
    ast = dict(decl=decl, loop=dict(steps=[dict(kind="UnaryOp", op="Postdecrement", operand=ref, type="int")]))
    order = dict(loop="/loop", iterator=["1", "i"], potential_order=[1, 0])

    def run(vector):
        return runtime(ast, "/loop/steps/0", addresses(ast), None, {"a": order}, [vector])[1]

    assert run({"i": 0}) == [[0, -1]]
    for vector in ({"i": 2}, {"j": 1}, {"i": 0, "j": 1}):
        with pytest.raises(Unsupported):
            run(vector)

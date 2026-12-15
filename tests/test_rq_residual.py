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

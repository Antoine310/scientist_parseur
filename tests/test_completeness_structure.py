import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.completeness_structure import binding


def bind(decl, **updates):
    ctx = "t.u", "t", {"x": decl}, {1: 1, 2: 0}, {1: 1}, {id(decl): "declaration"}
    return binding({"port": dict(decl), **updates}, "/site", ctx, None, {}, {})


PORT = dict(name="x", kind="Port", addr=1, direction="In", type="logic")


def test_open_requires_unique_matching_declaration():
    assert bind(PORT)["binding"] == "no_serialized_expression"
    for patch in ({"direction": "Out"}, {"type": "bit"}, {"name": "y"}, {"addr": 2}):
        with pytest.raises(Unsupported):
            bind(PORT, **{"port": {**PORT, **patch}})
    with pytest.raises(Unsupported):
        bind({**PORT, "direction": "InOut"})
    with pytest.raises(Unsupported):
        bind(PORT, expr=None)


def test_refuse_constant_disagreement_and_fake_output():
    expr = dict(kind="Conversion", type="logic", constant="1'b0",
                operand=dict(kind="IntegerLiteral", type="bit", value="1'b1"))
    with pytest.raises(Unsupported, match="disagreement"):
        bind(PORT, expr=expr)
    with pytest.raises(Unsupported, match="output_adapter"):
        bind({**PORT, "direction": "Out"}, expr=expr)

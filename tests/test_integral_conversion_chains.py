from copy import deepcopy

import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.integral_conversion_chains import value_chain


def rhs(leaf, *types):
    for typ in types:
        leaf = {"kind": "Conversion", "type": typ, "operand": leaf}
    return leaf


@pytest.mark.parametrize(("leaf_type", "value", "types", "modes", "expected"), [
    ("int", "1", ("logic signed[31:0]", "logic"), ("same_width", "truncate_msb"), "1"),
    ("bit[31:0]", "32'd29", ("logic[31:0]", "logic[2:0]"), ("binary_state_conversion", "truncate_msb"), "101"),
    ("bit signed[3:0]", "-4'sd1", ("bit signed[7:0]", "logic signed[7:0]"),
     ("sign_extend", "binary_state_conversion"), "11111111"),
    ("bit[3:0]", "4'hf", ("bit[7:0]", "logic[7:0]"), ("zero_extend", "binary_state_conversion"), "00001111"),
])
def test_modes_and_typed_values(leaf_type, value, types, modes, expected):
    node = rhs({"kind": "IntegerLiteral", "type": leaf_type, "value": value}, *types)
    conversion = value_chain(node, "/right")
    assert tuple(stage["mode"] for stage in conversion["stages"]) == modes
    assert conversion["leaf_ast_path"] == "/right/operand/operand"
    assert "".join(reversed(conversion["values_lsb_first"])) == expected


def test_refuse_ambiguous_extension_unknown_and_stale_annotation():
    node = rhs({"kind": "IntegerLiteral", "type": "bit signed[3:0]", "value": "-4'sd1"},
               "bit signed[7:0]", "logic signed[7:0]")
    bad = deepcopy(node)
    bad["operand"]["type"] = "bit[7:0]"
    with pytest.raises(Unsupported, match="signedness_ambiguous"):
        value_chain(bad, "/right")
    bad = deepcopy(node)
    bad["operand"]["operand"]["value"] = "4'sbx"
    with pytest.raises(Unsupported, match="unsupported_chain_literal"):
        value_chain(bad, "/right")
    bad = deepcopy(node)
    bad["constant"] = "8'sd1"
    with pytest.raises(Unsupported, match="chain_constant_disagreement"):
        value_chain(bad, "/right")

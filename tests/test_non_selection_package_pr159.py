import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_package_candidates import expand


TYPE = "logic[3:0]"


def fixture():
    left = {"kind": "NamedValue", "type": TYPE, "symbol": "1 output"}
    right = {"kind": "NamedValue", "type": TYPE, "symbol": "2 FOUR"}
    node = {"kind": "Assignment", "type": TYPE, "left": left, "right": right, "isNonBlocking": False}
    leaf = {"kind": "IntegerLiteral", "type": "bit[3:0]", "value": "4'b1010"}
    init = {"kind": "Conversion", "type": TYPE, "operand": leaf}
    decl = {"kind": "Parameter", "name": "FOUR", "type": TYPE, "addr": 2, "value": "4'd10",
            "isLocal": True, "isPort": False, "isBody": True, "initializer": init}
    return node, left, right, decl, init, leaf


def analyze(data, local=()):
    node, _, _, decl, _, _ = data
    names = {"1 output": "top.output"}
    return expand(node, "AlwaysComb", lambda e: names.get(e["symbol"]), {"top.output": TYPE},
                  {"2": ("test_pkg", decl)}, local)


def test_exact_package_initializer_value():
    result = analyze(fixture())
    assert result["package"] == "test_pkg" and result["parameter"] == "FOUR"
    assert result["values_lsb_first"] == list("0101")
    assert result["target"]["bits_lsb_first"] == list(range(4))
    assert result["permanent_constant"] == "not_inferred"


def test_rejects_instance_parameter_with_the_same_address():
    with pytest.raises(Unsupported, match="reference_is_instance_parameter"):
        analyze(fixture(), {"2"})


@pytest.mark.parametrize("index, changes, reason", [
    (0, {"op": "Add"}, "unsupported_package_assignment"),
    (1, {"symbol": "99 output"}, "unproven_exact_signal_identity_or_type"),
    (2, {"symbol": "3 FOUR"}, "unproven_package_localparam_declaration"),
    (2, {"symbol": "2 FIVE"}, "unproven_package_localparam_declaration"),
    (2, {"constant": "4'd9"}, "package_folded_value_disagreement"),
    (3, {"isLocal": False}, "unproven_package_localparam_declaration"),
    (3, {"value": "4'd9"}, "package_declaration_value_disagreement"),
    (4, {"kind": "BinaryOp"}, "unsupported_package_initializer"),
    (5, {"type": "bit[2:0]"}, "unsupported_package_initializer"),
])
def test_refuses_inconsistent_package_provenance(index, changes, reason):
    data = fixture()
    data[index].update(changes)
    with pytest.raises(Unsupported, match=reason):
        analyze(data)

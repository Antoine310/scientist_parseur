import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.omitted_selected_cast_candidates import expand


def fixture():
    raw = {"top.src": "logic[31:0]", "top.dst": "logic[31:0]"}
    declared = {name: ("logic", ((31, 0),), ()) for name in raw}
    selection = {"kind": "RangeSelect", "type": "logic[4:0]", "selectionKind": "Simple",
                 "value": {"kind": "NamedValue", "type": raw["top.src"], "symbol": "1 src"},
                 "left": {"kind": "IntegerLiteral", "type": "int", "value": "4"},
                 "right": {"kind": "IntegerLiteral", "type": "int", "value": "0"}}
    call = {"kind": "Call", "type": "logic[4:0]", "subroutine": "$unsigned", "arguments": [selection]}
    lhs = {"kind": "NamedValue", "type": raw["top.dst"], "symbol": "2 dst"}
    assignment = {"kind": "Assignment", "type": raw["top.dst"], "isNonBlocking": False,
                  "left": lhs, "right": {"kind": "Conversion", "type": raw["top.dst"], "operand": call}}
    ast = {"node": {"kind": "ContinuousAssign", "assignment": assignment}}
    receipt = {"ast_path": "/node/assignment", "context": "continuous",
               "selection_receipts": [{"path": "/right/operand/arguments/0", "inside_call_arguments": True}]}

    def resolve(n):
        return {"1 src": "top.src", "2 dst": "top.dst"}.get(n.get("symbol"))

    return (ast, receipt, resolve, raw, declared), assignment, call, selection


def test_unsigned_cast_zero_fills_upper_coordinates():
    inputs, _, _, _ = fixture()
    result = expand(*inputs)
    assert result["pairs"] == [{"source_bit": i, "target_bit": i} for i in range(5)]
    assert result["zero_fill_bits"] == list(range(5, 32))
    assert result["conversion_stages"][0]["mode"] == "zero_extend"


@pytest.mark.parametrize("node, overrides, reason", [
    (0, {"isNonBlocking": True}, "unsupported_assignment"),
    (1, {"subroutine": "42 $unsigned"}, "not_builtin_signedness_call"),
    (1, {"arguments": []}, "not_direct_selected_argument"),
    (1, {"type": "logic[5:0]"}, "signedness_call_type_disagreement"),
    (1, {"type": "bit[4:0]"}, "signedness_call_type_disagreement"),
    (1, {"subroutine": "$signed", "type": "logic signed[4:0]"}, "conversion_extension_signedness_ambiguous"),
    (2, {"selectionKind": "IndexedUp"}, "unsupported_packed_selection"),
    (2, {"constant": "5'b0"}, "unexpected_runtime_constant_tag"),
])
def test_rejects_altered_ast(node, overrides, reason):
    inputs, *nodes = fixture()
    nodes[node].update(overrides)
    with pytest.raises(Unsupported, match=reason):
        expand(*inputs)


def test_requires_matching_call_argument_receipt():
    inputs, *_ = fixture()
    inputs[1]["selection_receipts"][0]["path"] = "/right/operand"
    with pytest.raises(Unsupported, match="selection_receipt_disagreement"):
        expand(*inputs)

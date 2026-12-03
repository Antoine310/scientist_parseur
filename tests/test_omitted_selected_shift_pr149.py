import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.omitted_selected_shift_candidates import expand


def fixture():
    raw = {"top.src": "logic[7:0]", "top.amt": "logic[2:0]", "top.dst": "logic[2:0]"}
    declared = {name: ("logic", ((7 if name == "top.src" else 2, 0),), ()) for name in raw}

    def named(key, name):
        return {"kind": "NamedValue", "type": raw[f"top.{name}"], "symbol": f"{key} {name}"}

    def integer(n):
        return {"kind": "IntegerLiteral", "type": "int", "value": str(n)}

    selection = {"kind": "RangeSelect", "type": "logic[7:4]", "selectionKind": "Simple",
                 "value": named(1, "src"), "left": integer(7), "right": integer(4)}
    call = {"kind": "Call", "type": "logic signed[3:0]", "subroutine": "$signed", "arguments": [selection]}
    amount = named(2, "amt")
    op = {"kind": "BinaryOp", "op": "ArithmeticShiftRight", "type": call["type"], "left": call, "right": amount}
    lhs = named(3, "dst")
    rhs = {"kind": "Conversion", "type": lhs["type"], "operand": op}
    assignment = {"kind": "Assignment", "type": lhs["type"], "isNonBlocking": False,
                  "left": lhs, "right": rhs}
    ast = {"node": {"kind": "ContinuousAssign", "assignment": assignment}}
    receipt = {"ast_path": "/node/assignment", "context": "continuous",
               "selection_receipts": [{"path": "/right/operand/left/arguments/0", "inside_call_arguments": True}]}

    def resolve(n):
        return {"1 src": "top.src", "2 amt": "top.amt", "3 dst": "top.dst"}.get(n.get("symbol"))

    return (ast, receipt, resolve, raw, declared), (rhs, op, call, amount, selection)


def test_choices_include_overshift_and_exact_truncation():
    inputs, _ = fixture()
    result = expand(*inputs)
    assert result["choices"] == [
        {"amount": amount, "source_bits_lsb_first": coords}
        for amount, coords in enumerate([[4, 5, 6], [5, 6, 7], [6, 7, 7]] + [[7, 7, 7]] * 5)
    ]


@pytest.mark.parametrize("node, overrides, reason", [
    (0, {"isImplicit": False}, "unsupported_assignment"),
    (1, {"op": "LogicalShiftRight"}, "not_arithmetic_shift"),
    (1, {"type": "logic signed[4:0]"}, "not_builtin_signed_shift"),
    (2, {"subroutine": "$unsigned"}, "not_builtin_signed_shift"),
    (2, {"arguments": []}, "not_direct_selected_argument"),
    (3, {"symbol": "4 amt"}, "unproven_exact_signal_identity_or_type"),
    (4, {"selectionKind": "IndexedDown"}, "unsupported_packed_selection"),
    (4, {"constant": "4'b0"}, "unexpected_runtime_constant_tag"),
])
def test_refuses_unproven_shape(node, overrides, reason):
    inputs, nodes = fixture()
    nodes[node].update(overrides)
    with pytest.raises(Unsupported, match=reason):
        expand(*inputs)

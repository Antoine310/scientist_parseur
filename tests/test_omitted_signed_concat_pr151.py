import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.omitted_signed_concat_candidates import signed_word, word_bits


def fixture():
    raw = {"top.hi": "logic", "top.lo": "logic[3:0]"}
    declared = {"top.hi": ("logic", (), ()), "top.lo": ("logic", ((3, 0),), ())}
    hi = {"kind": "NamedValue", "type": "logic", "symbol": "1 hi"}
    lo = {"kind": "NamedValue", "type": "logic[3:0]", "symbol": "2 lo"}
    concat = {"kind": "Concatenation", "type": "logic[4:0]", "operands": [hi, lo]}
    call = {"kind": "Call", "type": "logic signed[4:0]", "subroutine": "$signed", "arguments": [concat]}

    def resolve(n):
        return {"1 hi": "top.hi", "2 lo": "top.lo"}.get(n.get("symbol"))

    return (call, concat, hi, lo), (resolve, raw, declared)


def test_concat_preserves_operand_order():
    (call, _, _, _), ctx = fixture()
    bits, receipts = signed_word(call, "/op", call["type"], *ctx)
    assert receipts == ["/op/arguments/0"]
    assert [(b["signal"], b["bit"]) for b in bits] == [("top.lo", i) for i in range(4)] + [("top.hi", 0)]


@pytest.mark.parametrize("index, change, reason", [
    (0, {"subroutine": "$unsigned"}, "not_builtin_signed_call"),
    (0, {"arguments": []}, "unsupported_signed_call_arity"),
    (1, {"operands": []}, "unsupported_signed_concat"),
    (1, {"type": "logic[3:0]"}, "signed_call_type_disagreement"),
    (2, {"symbol": "2 hi"}, "unproven_exact_signal_identity_or_type"),
    (3, {"constant": "4'b0"}, "unexpected_runtime_constant_tag"),
])
def test_concat_refuses_changed_provenance_or_types(index, change, reason):
    nodes, ctx = fixture()
    nodes[index].update(change)
    with pytest.raises(Unsupported, match=reason):
        signed_word(nodes[0], "/op", "logic signed[4:0]", *ctx)


def test_concat_gate_requires_exact_scalar_and():
    (_, _, hi, lo), ctx = fixture()
    node = {"kind": "BinaryOp", "op": "BinaryAnd", "type": "logic", "left": hi, "right": hi}
    bits, paths = word_bits(node, "/op", *ctx)
    assert not paths and bits == [{"operator": "and", "signals": ["top.hi", "top.hi"],
                                   "bits": [0, 0], "ast_path": "/op"}]
    with pytest.raises(Unsupported, match="unsupported_concat_and_operand"):
        word_bits(dict(node, right=lo), "/op", *ctx)
    with pytest.raises(Unsupported, match="unsupported_concat_bit_operator"):
        word_bits(dict(node, op="BinaryOr"), "/op", *ctx)

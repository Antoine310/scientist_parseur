import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.omitted_selected_sum_candidates import term


def fixture():
    raw = {"top.src": "logic[1:0][3:0]"}
    declared = {"top.src": ("logic", ((1, 0), (3, 0)), ())}
    base = {"kind": "NamedValue", "type": raw["top.src"], "symbol": "1 src"}
    arg = {"kind": "ElementSelect", "type": "logic[3:0]", "value": base,
           "selector": {"kind": "IntegerLiteral", "type": "int", "value": "1"}}
    call = {"kind": "Call", "type": "logic signed[3:0]", "subroutine": "$signed", "arguments": [arg]}
    conv = {"kind": "Conversion", "type": "logic signed[7:0]", "operand": call}

    def resolve(n):
        return "top.src" if n.get("symbol") == "1 src" else None

    return (conv, "/rhs/left", conv["type"], resolve, raw, declared), (conv, call, arg, base)


def test_sign_extension_keeps_the_packed_lane():
    args, _ = fixture()
    result = term(*args)
    assert result["source"]["outer_packed_indices"] == [1]
    assert result["source_bits_lsb_first"] == [0, 1, 2, 3, 3, 3, 3, 3]
    assert result["selection_ast_paths"] == ["/rhs/left/operand/arguments/0"]


@pytest.mark.parametrize("node, overrides, reason", [
    (0, {"isImplicit": False}, "unsupported_term_conversion"),
    (0, {"type": "logic[7:0]"}, "unsupported_term_conversion"),
    (1, {"subroutine": "$unsigned"}, "not_builtin_signed_term"),
    (1, {"type": "logic signed[4:0]"}, "signed_term_type_disagreement"),
    (1, {"arguments": []}, "unsupported_term_argument"),
    (2, {"type": "logic[1:0]"}, "signed_term_type_disagreement"),
    (2, {"type": "logic[4:1]"}, "selection_type_mismatch"),
    (3, {"symbol": "2 src"}, "unproven_exact_signal_identity_or_type"),
    (3, {"constant": "8'b0"}, "unexpected_runtime_constant_tag"),
])
def test_bad_term_is_refused(node, overrides, reason):
    args, nodes = fixture()
    nodes[node].update(overrides)
    with pytest.raises(Unsupported, match=reason):
        term(*args)

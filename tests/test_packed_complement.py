import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.composed_packed_casts import complement, compose


def test_complement_preserves_bit_origins_and_does_not_mutate_them():
    bits = [{"kind": "bit", "signal": "top.a", "bit": 3},
            {"kind": "constant_bit", "value": 0, "package": "pkg"}]
    changed = complement(bits, "/not")
    assert changed == [{**bits[0], "inverted": True}, {**bits[1], "value": 1}]
    assert complement(changed, "/outer") == bits
    assert complement([{"kind": "local_zero"}], "/not") == [
        {"kind": "constant_bit", "ast_path": "/not", "value": 1},
    ]


def test_arithmetic_and_unqualified_width_refuse():
    node = {"kind": "UnaryOp", "op": "BitwiseNot", "type": "logic[4:0]", "operand": {
        "kind": "NamedValue", "type": "logic[3:0]", "symbol": "a",
    }}
    with pytest.raises(Unsupported, match="packed_complement_type_disagreement"):
        compose(node, "/right", lambda e: e["symbol"], {"a": "logic[3:0]"}, {}, enable_complement=True)
    with pytest.raises(Unsupported, match="unsupported_packed_rhs_node"):
        compose({**node, "op": "Minus"}, "/right", lambda e: e["symbol"], {"a": "logic[3:0]"}, {},
                enable_complement=True)

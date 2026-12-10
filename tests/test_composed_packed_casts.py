import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.composed_packed_casts import compose


def test_concat_positions_keep_exact_source_identity_and_resolved_width():
    node = {"kind": "Concatenation", "type": "logic[2:0]", "operands": [
        {"kind": "NamedValue", "type": "logic[8:7]", "symbol": "a"},
        {"kind": "NamedValue", "type": "logic", "symbol": "b"},
    ]}
    origins, steps = compose(node, "/right", lambda e: e["symbol"], {"a": "logic[8:7]", "b": "logic"}, {})
    assert [(row["signal"], row["bit"]) for row in origins] == [("b", 0), ("a", 7), ("a", 8)]
    assert steps == [{"ast_path": "/right", "mode": "concatenate", "result_type": "logic[2:0]"}]
    with pytest.raises(Unsupported, match="unproven_exact_signal_identity_or_type"):
        compose(node, "/right", lambda e: e["symbol"], {"a": "logic[1:0]", "b": "logic"}, {})


def test_user_call_and_wrong_intrinsic_signedness_are_refused():
    expr = {"kind": "Call", "type": "logic", "subroutine": "user_identity", "arguments": [
        {"kind": "NamedValue", "type": "logic", "symbol": "a"},
    ]}
    with pytest.raises(Unsupported, match="unsupported_packed_signedness_call"):
        compose(expr, "/right", lambda e: e["symbol"], {"a": "logic"}, {})
    with pytest.raises(Unsupported, match="signedness_call_type_disagreement"):
        compose({**expr, "subroutine": "$signed"}, "/right", lambda e: e["symbol"], {"a": "logic"}, {})
